import time
import numpy as np
import scipy.io.wavfile
from midiutil import MIDIFile
from sound import AudioEngine

class Recorder:
    def __init__(self, audio_engine: AudioEngine):
        self.audio_engine = audio_engine
        self.is_recording = False
        self.is_playing = False
        
        self.start_time = 0
        self.events = [] # Finished notes: {'note': int, 'time': float, 'duration': float, 'velocity': float}
        self.active_notes = {} # note_idx -> start_time
        
        self.playback_start_time = 0
        self.playback_events = []

    def toggle_recording(self):
        if not self.is_recording:
            print("Recording STARTED")
            self.is_recording = True
            self.start_time = time.time()
            self.events = []
            self.active_notes = {}
        else:
            print("Recording STOPPED")
            self.is_recording = False
            # Close out any active notes
            current_time = time.time() - self.start_time
            for note, start in self.active_notes.items():
                self.events.append({
                    'note': note,
                    'time': start,
                    'duration': current_time - start,
                    'velocity': 1.0 # default if lost
                })
            self.active_notes.clear()
            
            self.export_midi("output.mid")

    def record_note_on(self, note_idx, velocity):
        if self.is_recording:
            t = time.time() - self.start_time
            self.active_notes[note_idx] = t
            
    def record_note_off(self, note_idx):
        if self.is_recording and note_idx in self.active_notes:
            start = self.active_notes.pop(note_idx)
            duration = (time.time() - self.start_time) - start
            self.events.append({
                'note': note_idx,
                'time': start,
                'duration': max(0.1, duration),
                'velocity': 1.0
            })

    def export_midi(self, filename="airkeys_recording.mid"):
        if not self.events:
            print("Nothing to export!")
            return
            
        bpm = 120
        midi = MIDIFile(1)
        track = 0
        time_offset = 0
        midi.addTrackName(track, time_offset, "AIRKEYS Performance")
        midi.addTempo(track, time_offset, bpm)
        
        for ev in self.events:
            # map time from seconds to beats (120 bpm = 2 beats per second)
            beat_start = ev['time'] * (bpm / 60.0)
            beat_duration = ev['duration'] * (bpm / 60.0)
            
            # Map index 0-35 (C3-B5) to MIDI note 48-83
            midi_note = 48 + ev['note']
            
            pitch = midi_note
            velocity = int(ev['velocity'] * 127)
            
            midi.addNote(track, 0, pitch, beat_start, beat_duration, velocity)
            
        with open(filename, "wb") as output_file:
            midi.writeFile(output_file)
        print(f"Exported MIDI to {filename}")

    def export_wav(self, filename="airkeys_recording.wav"):
        if not self.events:
            print("Nothing to export!")
            return
            
        print("Rendering WAV offline. This may take a few seconds...")
        
        # Calculate total length
        max_time = max(e['time'] + e['duration'] for e in self.events) + 3.0 # +3s for reverb tail
        total_samples = int(max_time * self.audio_engine.sample_rate)
        
        # Stereo buffer
        mixed_audio = np.zeros((2, total_samples), dtype=np.float32)
        
        for ev in self.events:
            freq = self.audio_engine.freq_for_note(ev['note'])
            # Generate raw dry wave for exact duration matching
            # (Note: we synthesize a slightly longer wave to accommodate natural release tail)
            wave = self.audio_engine.generate_piano_wave(freq, ev['duration'] + 1.0)
            wave = wave * ev['velocity']
            
            start_sample = int(ev['time'] * self.audio_engine.sample_rate)
            end_sample = min(total_samples, start_sample + len(wave))
            num_samples = end_sample - start_sample
            
            if num_samples > 0:
                mixed_audio[0, start_sample:end_sample] += wave[:num_samples]
                mixed_audio[1, start_sample:end_sample] += wave[:num_samples]
                
        # Apply global reverb to the mixed track!
        if self.audio_engine.pedalboard:
            print("Applying Pedalboard Reverb...")
            effected = self.audio_engine.pedalboard(mixed_audio, self.audio_engine.sample_rate)
        else:
            print("pedalboard unavailable natively. Rendering dry mix offline...")
            effected = mixed_audio
        
        # Normalize to prevent clipping
        max_val = np.abs(effected).max()
        if max_val > 0.99:
            effected = effected * (0.99 / max_val)
            
        audio_int16 = (effected.T * 32767).astype(np.int16)
        scipy.io.wavfile.write(filename, self.audio_engine.sample_rate, audio_int16)
        print(f"Exported WAV to {filename}")

    def start_playback(self):
        if self.events:
            print("Starting playback...")
            self.is_playing = True
            self.playback_start_time = time.time()
            # Sort events by time
            self.playback_events = sorted(self.events, key=lambda x: x['time'])

    def stop_playback(self):
        self.is_playing = False
        
    def update_playback(self):
        playback_actions = [] # List of note indices to trigger visually
        if self.is_playing and self.playback_events:
            current_t = time.time() - self.playback_start_time
            
            while self.playback_events and self.playback_events[0]['time'] <= current_t:
                ev = self.playback_events.pop(0)
                # Play sound
                self.audio_engine.play_note(ev['note'], ev['velocity'])
                playback_actions.append(ev['note'])
                
            if not self.playback_events:
                self.is_playing = False
                print("Playback finished.")
                
        return playback_actions
