import numpy as np
import pygame
import os

try:
    from pedalboard import Pedalboard, Reverb
    HAS_PEDALBOARD = True
except ImportError:
    print("WARNING: 'pedalboard' failed to load. Reverb effect will use lightweight Numpy fallback.")
    HAS_PEDALBOARD = False

class AudioEngine:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        pygame.mixer.pre_init(frequency=sample_rate, size=-16, channels=2, buffer=512)
        pygame.mixer.init()
        pygame.mixer.set_num_channels(64)  # Boosted polyphony
        
        if HAS_PEDALBOARD:
            self.pedalboard = Pedalboard([Reverb(room_size=0.7, damping=0.3, wet_level=0.3, dry_level=0.8)])
        else:
            self.pedalboard = None

        self.sounds = {}
        self.playing_channels = {}
        self.sustain_pedal = False
        
        # Metronome Logic
        self.metronome_active = False
        self.bpm = 120
        self.time_since_last_tick = 0.0
        self.sec_per_beat = 60.0 / self.bpm
        self.tick_sound = self.generate_tick_sound()

    def generate_tick_sound(self):
        duration = 0.05
        t = np.linspace(0, duration, int(self.sample_rate * duration), endpoint=False)
        # Sharp high-pitched click (1000 Hz)
        wave = np.sin(2 * np.pi * 1000 * t) * np.exp(-t * 80)
        wave_2d = np.vstack((wave, wave)).astype(np.float32)
        audio_int16 = np.ascontiguousarray((wave_2d.T * 32767).astype(np.int16))
        return pygame.sndarray.make_sound(audio_int16)

    def toggle_metronome(self):
        self.metronome_active = not self.metronome_active
        self.time_since_last_tick = 0.0
        if self.metronome_active:
            print(f"Metronome ON ({self.bpm} BPM)")
        else:
            print("Metronome OFF")

    def update_metronome(self, dt):
        if not self.metronome_active:
            return
        
        self.time_since_last_tick += dt
        if self.time_since_last_tick >= self.sec_per_beat:
            self.tick_sound.set_volume(0.5)
            self.tick_sound.play()
            self.time_since_last_tick -= self.sec_per_beat

    def freq_for_note(self, note_index):
        # A4 = 440 Hz is MIDI 69. note_index 0 = C3 (MIDI 48)
        return 440.0 * (2.0 ** ((48 + note_index - 69) / 12.0))

    def generate_piano_wave(self, freq, duration=4.0):
        t = np.linspace(0, duration, int(self.sample_rate * duration), endpoint=False)
        
        # Advanced FM Synthesis for a lush electric/grand piano tone
        # No more harsh additive harmonics clipping!
        modulator_ratio = 1.0
        modulation_index_decay = np.exp(-t * 3.0) # Modulator decays faster than carrier, mimicking strike
        modulation_index = 2.0 * modulation_index_decay 
        
        modulator = np.sin(2 * np.pi * freq * modulator_ratio * t)
        carrier = np.sin(2 * np.pi * freq * t + modulation_index * modulator)
        
        # Add slight chorusing for width and acoustic resonance detune
        freq_detune = freq * 1.001
        modulator2 = np.sin(2 * np.pi * freq_detune * modulator_ratio * t)
        carrier2 = np.sin(2 * np.pi * freq_detune * t + modulation_index * modulator2)
        
        wave = (carrier + carrier2 * 0.5) * 0.5
        
        # Very smooth, long ADSR envelope for realistic piano decay
        attack = 0.01 # Sharp strike
        decay = 3.9   # Long, slow decay
        
        attack_samples = int(attack * self.sample_rate)
        env = np.ones_like(wave)
        
        if attack_samples > 0:
            env[:attack_samples] = np.linspace(0, 1, attack_samples)
            
        # Exponential decay for the rest of the note
        decay_curve = np.exp(-np.linspace(0, 5, len(t) - attack_samples))
        env[attack_samples:] = decay_curve
        
        wave = wave * env
        
        # Normalization to strictly absolutely prevent ANY clipping or hurtful sound
        max_amplitude = np.max(np.abs(wave))
        if max_amplitude > 0:
            wave = wave / max_amplitude
            
        # Scale down overall volume globally so multiple notes don't clip when mixed by Pygame
        wave = wave * 0.15 
        return wave

    def synthesize_sounds(self, num_notes=36):
        print("Synthesizing ultra-high fidelity acoustic piano waves...")
        for i in range(num_notes):
            freq = self.freq_for_note(i)
            wave = self.generate_piano_wave(freq)
            
            wave_2d = np.vstack((wave, wave)).astype(np.float32)
            
            if self.pedalboard:
                effected = self.pedalboard(wave_2d, self.sample_rate)
            else:
                # Built-in delay-based reverb fallback (very clean, no clipping)
                delay_samples = int(0.04 * self.sample_rate) # 40ms slap/room
                if len(wave) > delay_samples:
                    wave_echo = np.zeros_like(wave)
                    wave_echo[delay_samples:] = wave[:-delay_samples] * 0.2
                    wave += wave_echo
                effected = np.vstack((wave, wave)).astype(np.float32)

            # Prevent clipping one final time after effects
            effected = np.clip(effected, -1.0, 1.0)
            audio_int16 = (effected.T * 32767).astype(np.int16)
            audio_int16 = np.ascontiguousarray(audio_int16)
            
            self.sounds[i] = pygame.sndarray.make_sound(audio_int16)
        print("Acoustic Sound Cache Ready!")

    def play_note(self, note_index, velocity=1.0):
        note_index = int(note_index)
        if note_index in self.sounds:
            sound = self.sounds[note_index]
            # Smooth velocity curve
            vol = max(0.1, min(1.0, velocity ** 1.5))
            sound.set_volume(vol)
            channel = sound.play()
            if channel:
                self.playing_channels[note_index] = channel

    def stop_note(self, note_index):
        note_index = int(note_index)
        if not self.sustain_pedal and note_index in self.playing_channels:
            channel = self.playing_channels.get(note_index)
            if channel and channel.get_sound() == self.sounds.get(note_index):
                channel.fadeout(400) # Soft acoustic-style dampening

    def set_sustain(self, sustain_on):
        self.sustain_pedal = sustain_on
        if not sustain_on:
            for note_idx, channel in self.playing_channels.items():
                if channel.get_busy():
                    channel.fadeout(600)

    def set_master_volume(self, volume):
        vol = max(0.0, min(1.0, volume))
        for sound in self.sounds.values():
            sound.set_volume(vol)
