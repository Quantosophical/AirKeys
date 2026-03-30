import cv2
import pygame
import sys
import time
import os
import numpy as np
from sound import AudioEngine
from hands import HandTracker
from visualizer import Visualizer
from recorder import Recorder

STATE_INIT = 0
STATE_MENU = 1
STATE_CALIBRATE = 2
STATE_PLAY = 3

def run():
    pygame.init()
    
    # We delay creating full Visualizer until we show a basic loading screen
    screen = pygame.display.set_mode((1920, 1080), pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF)
    pygame.display.set_caption("AIRKEYS V3")
    font = pygame.font.SysFont("Arial", 48, bold=True)
    
    def draw_loading(msg):
        screen.fill((5, 5, 10))
        t1 = font.render("AIRKEYS V3", True, (0, 255, 255))
        screen.blit(t1, t1.get_rect(center=(screen.get_width()//2, screen.get_height()//2 - 50)))
        t2 = pygame.font.SysFont("Arial", 24).render(msg, True, (200, 200, 200))
        screen.blit(t2, t2.get_rect(center=(screen.get_width()//2, screen.get_height()//2 + 50)))
        pygame.display.flip()

    draw_loading("Initializing Audio Engine (High-Fidelity FM Modeling)...")
    audio_engine = AudioEngine()
    audio_engine.synthesize_sounds()
    
    draw_loading("Initializing Tracker and Visuals...")
    hand_tracker = HandTracker()
    vis = Visualizer(screen.get_width(), screen.get_height())
    vis.screen = screen # sync references
    recorder = Recorder(audio_engine)
    
    # State logic variables
    state = STATE_MENU
    menu_state = {'cam_id': 0, 'btn_start': None}
    
    cap = None
    calib_frames = []
    calib_start_time = 0

    clock = pygame.time.Clock()
    fullscreen = False

    running = True
    while running:
        mouse_pos = pygame.mouse.get_pos()
        dt = clock.tick(60) / 1000.0
        
        # System updates
        audio_engine.update_metronome(dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.VIDEORESIZE:
                if not fullscreen:
                    vis.resize(event.w, event.h)
                    
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state == STATE_PLAY:
                        # Return to menu
                        state = STATE_MENU
                        if cap:
                            cap.release()
                            cap = None
                    else:
                        running = False
                elif event.key == pygame.K_f:
                    fullscreen = not fullscreen
                    if fullscreen:
                        vis.screen = pygame.display.set_mode((vis.width, vis.height), pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF)
                    else:
                        vis.screen = pygame.display.set_mode((vis.width, vis.height), pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF)
                        
                # Play state specific keys
                if state == STATE_PLAY:
                    if event.key == pygame.K_r:
                        recorder.toggle_recording()
                    elif event.key == pygame.K_p:
                        if recorder.is_playing:
                            recorder.stop_playback()
                        else:
                            recorder.start_playback()
                    elif event.key == pygame.K_e:
                        recorder.export_wav()
                    elif event.key == pygame.K_m:
                        audio_engine.toggle_metronome()
                    elif event.key == pygame.K_s:
                        if not os.path.exists("screenshots"):
                            os.makedirs("screenshots")
                        pygame.image.save(vis.screen, f"screenshots/v3_{int(time.time())}.png")

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == STATE_MENU:
                    # Check cam buttons
                    for i in range(3):
                        if f'btn_cam_{i}' in menu_state and menu_state[f'btn_cam_{i}'].collidepoint(event.pos):
                            menu_state['cam_id'] = i
                    # Check quit
                    if 'btn_quit' in menu_state and menu_state['btn_quit'].collidepoint(event.pos):
                        running = False
                    
                    # Check start
                    if 'btn_start' in menu_state and menu_state['btn_start'].collidepoint(event.pos):
                        draw_loading(f"Connecting to Webcam {menu_state['cam_id']}...")
                        cap = cv2.VideoCapture(menu_state['cam_id'])
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                        
                        if cap.isOpened():
                            state = STATE_CALIBRATE
                            calib_start_time = time.time()
                            calib_frames = []
                            hand_tracker.fixed_palm_length = None
                        else:
                            print(f"Failed to open camera {menu_state['cam_id']}")

        # --- STATE MACHINE LOOP ---
        if state == STATE_MENU:
            vis.draw_main_menu(menu_state, mouse_pos)
            pygame.display.flip()

        elif state == STATE_CALIBRATE:
            ret, frame = cap.read()
            if not ret:
                state = STATE_MENU
                continue
                
            frame = cv2.flip(frame, 1)
            hands_data = hand_tracker.process_frame(frame)
            
            # Calibration logic
            if hands_data['hands']:
                # Pull raw palm length for average
                lms = hands_data['hands'][0]['landmarks']
                plen = ((lms[0].x - lms[9].x)**2 + (lms[0].y - lms[9].y)**2)**0.5
                calib_frames.append(plen)
            
            # Render simple view
            vis.render(frame, hands_data)
            
            # Overlay instructions
            time_left = max(0, 5.0 - (time.time() - calib_start_time))
            msg = f"HOLD FLAT HANDS TO CAMERA... {time_left:.1f}s"
            txt = pygame.font.SysFont("Arial", 40, bold=True).render(msg, True, (255, 255, 50))
            vis.screen.blit(txt, txt.get_rect(center=(vis.width//2, vis.height//2)))
            pygame.display.flip()
            
            if time.time() - calib_start_time > 5.0:
                if len(calib_frames) > 10:
                    hand_tracker.fixed_palm_length = sum(calib_frames) / len(calib_frames)
                    print(f"Calibrated Palm Length: {hand_tracker.fixed_palm_length:.4f}")
                else:
                    print("Calibration failed (no hands seen). Using dynamic fallback.")
                state = STATE_PLAY

        elif state == STATE_PLAY:
            ret, frame = cap.read()
            if not ret:
                continue
                
            frame = cv2.flip(frame, 1)
            hands_data = hand_tracker.process_frame(frame)
            
            audio_engine.set_master_volume(hands_data['volume'])
            audio_engine.set_sustain(hands_data['sustain'])
            
            for ev in hands_data['events']:
                if ev['type'] == 'note_on':
                    audio_engine.play_note(ev['note'], ev['velocity'])
                    vis.trigger_particle_burst(ev['note'], ev['x'] * vis.width, ev['y'] * vis.top_h)
                    recorder.record_note_on(ev['note'], ev['velocity'])
                elif ev['type'] == 'note_off':
                    audio_engine.stop_note(ev['note'])
                    vis.release_note(ev['note'])
                    recorder.record_note_off(ev['note'])
                    
            pb_notes = recorder.update_playback()
            for note in pb_notes:
                vis.trigger_particle_burst(note, vis.width/2, vis.top_h/2)
                vis.release_note(note)

            vis.render(frame, hands_data)

            if audio_engine.metronome_active:
                m_txt = pygame.font.SysFont("Arial", 20, bold=True).render(f"METRONOME: {audio_engine.bpm} BPM", True, (255, 100, 100))
                vis.screen.blit(m_txt, (vis.width - 250, 140))
                pygame.display.flip() # flip again for metronome overlay
                
    if cap:
        cap.release()
    pygame.quit()

if __name__ == "__main__":
    run()
