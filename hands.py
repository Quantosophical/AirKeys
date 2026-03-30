import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import time
import os

class HandTracker:
    def __init__(self):
        # We use the modernized Tasks API since solutions is deprecated in newer python wheels
        model_path = os.path.join(os.path.dirname(__file__), 'hand_landmarker.task')
        if not os.path.exists(model_path):
            print("WARNING: hand_landmarker.task not found! Downloading it...")
            import urllib.request
            urllib.request.urlretrieve('https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task', model_path)
            
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=2,
            min_hand_detection_confidence=0.7,
            min_hand_presence_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.mp = mp
        
        # 4=Thumb, 8=Index, 12=Middle, 16=Ring, 20=Pinky
        self.fingertips = [4, 8, 12, 16, 20]
        self.knuckles = [3, 7, 11, 15, 19] # Using PIP joints as knuckles reference
        
        # Cooldown management
        self.cooldowns = {}
        self.cooldown_time = 0.08 # 80ms
        
        # Previous Y positions for velocity
        self.prev_y = {}
        
        # Track currently held notes per finger: (hand_label, finger_idx) -> note_idx
        self.held_notes = {}
        
        self.dy_ema = {}
        self.octave_shift = 0 
        self.last_octave_shift_time = 0
        self.fixed_palm_length = None
        
    def process_frame(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, c = frame.shape
        
        # Convert to MediaPipe Image
        mp_image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb_frame)
        detection_result = self.detector.detect(mp_image)
        
        events = []
        active_notes = []
        
        sustain_active = False
        master_volume = 1.0 # Default
        
        parsed_hands = []
        
        if detection_result.hand_landmarks:
            for i, hand_landmarks in enumerate(detection_result.hand_landmarks):
                # category_name contains 'Left' or 'Right'
                handedness_list = detection_result.handedness[i]
                label = handedness_list[0].category_name if handedness_list else 'Right'
                
                # Master Volume from Right Hand Wrist Y
                wrist_y = hand_landmarks[0].y
                if label == 'Right':
                    master_volume = 1.0 - (wrist_y - 0.3) / 0.5
                    master_volume = max(0.2, min(1.0, master_volume))
                
                # Octave shift from palm raise/lower
                palm_y = sum([hand_landmarks[j].y for j in [0, 5, 9, 13, 17]]) / 5.0
                if time.time() - self.last_octave_shift_time > 1.0:
                    if palm_y < 0.2:
                        self.octave_shift = min(1, self.octave_shift + 1)
                        self.last_octave_shift_time = time.time()
                    elif palm_y > 0.8:
                        self.octave_shift = max(-1, self.octave_shift - 1)
                        self.last_octave_shift_time = time.time()
                        
                # Sustain from thumb pinch
                thumb_tip = hand_landmarks[4]
                index_pip = hand_landmarks[6]
                dist = ((thumb_tip.x - index_pip.x)**2 + (thumb_tip.y - index_pip.y)**2)**0.5
                if dist < 0.05:
                    sustain_active = True
                
                parsed_hands.append({
                    'label': label,
                    'landmarks': hand_landmarks
                })
                
                # Calculate palm size for proportional tracking
                wrist = hand_landmarks[0]
                middle_kn = hand_landmarks[9]
                
                if self.fixed_palm_length:
                    palm_length = self.fixed_palm_length
                else:
                    palm_length = ((wrist.x - middle_kn.x)**2 + (wrist.y - middle_kn.y)**2)**0.5
                    
                drop_threshold = max(0.01, palm_length * 0.25) # 25% of palm length

                # Finger Drops
                for j in range(1, 5): 
                    tip_idx = self.fingertips[j]
                    knuckle_idx = self.knuckles[j]
                    
                    tip = hand_landmarks[tip_idx]
                    knuckle = hand_landmarks[knuckle_idx]
                    
                    note_idx = int(tip.x * 23.99)
                    if label == 'Right':
                        note_idx += 12
                    note_idx += self.octave_shift * 12
                    note_idx = max(0, min(35, note_idx))
                    
                    active_notes.append({'note': note_idx, 'x': tip.x, 'y': tip.y, 'label': label})
                    
                    # Instead of flat 0.02, use dynamic drop_threshold
                    dropped = tip.y > knuckle.y + drop_threshold
                    
                    key = (label, j)
                    current_time = time.time()
                    prev_y = self.prev_y.get(key, tip.y)
                    
                    dy = tip.y - prev_y
                    self.prev_y[key] = tip.y
                    
                    # Apply EMA for smoothness
                    smoothed_dy = self.dy_ema.get(key, 0) * 0.4 + dy * 0.6
                    self.dy_ema[key] = smoothed_dy
                    
                    last_trigger = self.cooldowns.get(key, 0)
                    
                    if dropped:
                        if (current_time - last_trigger > self.cooldown_time):
                            # Ensure hand momentum is distinctly downwards
                            if key not in self.held_notes and smoothed_dy > palm_length * 0.05: 
                                velocity = min(1.0, smoothed_dy * (15.0 / max(0.01, palm_length)))
                                events.append({
                                    'type': 'note_on',
                                    'note': note_idx,
                                    'velocity': velocity,
                                    'hand': label,
                                    'x': tip.x,
                                    'y': tip.y
                                })
                                self.cooldowns[key] = current_time
                                self.held_notes[key] = note_idx
                    else:
                        if key in self.held_notes:
                            released_note = self.held_notes.pop(key)
                            events.append({
                                'type': 'note_off',
                                'note': released_note
                            })

        return {
            'events': events,
            'active_notes': active_notes,
            'sustain': sustain_active,
            'volume': master_volume,
            'octave_shift': self.octave_shift,
            'hands': parsed_hands,
            'results': detection_result
        }
