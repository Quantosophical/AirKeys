import pygame
import pygame.gfxdraw
import cv2
import numpy as np
import random
import time
import math

class Visualizer:
    def __init__(self, width=1920, height=1080):
        self.width = width
        self.height = height
        
        pygame.init()
        # Add RESIZABLE flag
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF)
        pygame.display.set_caption("AIRKEYS V3")
        
        self.top_h = int(self.height * 0.7)
        self.bot_h = self.height - self.top_h
        
        # Load premium-looking fonts
        try:
            self.font_title = pygame.font.SysFont("Segoe UI", 48, bold=True)
            self.font_mid = pygame.font.SysFont("SF Pro Display", 32)
            self.font_small = pygame.font.SysFont("Consolas", 20)
        except:
            self.font_title = pygame.font.SysFont("Arial", 48, bold=True)
            self.font_mid = pygame.font.SysFont("Arial", 32)
            self.font_small = pygame.font.SysFont("Consolas", 20)
            
        self.particles = []
        self.piano_roll = [] 
        
        self.is_black = [False, True, False, True, False, False, True, False, True, False, True, False] * 3
        self.num_white = sum(1 for x in self.is_black if not x)
        
        # Deep vibrant neon HSL-based palette
        self.note_colors = [
            (255, 60, 100),   # C - Pink-Red
            (255, 120, 50),   # C# 
            (255, 180, 40),   # D - Amber
            (255, 230, 40),   # D# 
            (230, 255, 40),   # E - Lime
            (80, 255, 120),   # F - Spring Green
            (40, 255, 200),   # F# 
            (40, 220, 255),   # G - Cyan
            (60, 140, 255),   # G# 
            (120, 80, 255),   # A - Indigo
            (180, 50, 255),   # A# 
            (230, 40, 200)    # B - Magenta
        ]
        
        self.clock = pygame.time.Clock()
        self.notes_played = 0
        self.start_time = time.time()
        self.flash_keys = {}
        
        # Pre-render Glow Orbs for performance
        self.glow_orbs = {}
        for idx, color in enumerate(self.note_colors):
            orb = pygame.Surface((300, 300), pygame.SRCALPHA)
            for r in range(150, 0, -5):
                alpha = int((150 - r) / 150.0 * 80)
                pygame.draw.circle(orb, color + (alpha,), (150, 150), r)
            self.glow_orbs[idx] = orb
            
        self.resize(self.width, self.height)

    def resize(self, w, h):
        self.width = w
        self.height = h
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF)
        self.top_h = int(self.height * 0.7)
        self.bot_h = self.height - self.top_h
        
        self.white_width = self.width / self.num_white
        self.black_width = self.white_width * 0.65
        self.black_height = self.bot_h * 0.65

    def trigger_particle_burst(self, note_idx, center_x, center_y):
        color = self.note_colors[note_idx % 12]
        # Bloom Additive Particles
        for _ in range(35): 
            dx = random.gauss(0, 4)
            dy = random.gauss(-8, 3) # Shoot up
            life = random.uniform(0.5, 1.8)
            radius = random.uniform(3, 10)
            self.particles.append({
                'x': center_x, 'y': center_y,
                'dx': dx, 'dy': dy,
                'color': color, 'life': life, 'max_life': life,
                'radius': radius
            })
            
        self.flash_keys[note_idx] = 1.0 # 100% glow
        self.notes_played += 1
        
        self.piano_roll.append({
            'note': note_idx,
            'x': self.width, 
            'length': 15,
            'color': color,
            'active': True 
        })

    def release_note(self, note_idx):
        for r in reversed(self.piano_roll):
            if r['note'] == note_idx and r['active']:
                r['active'] = False
                break

    def draw_neo_background(self):
        # Sweeping dark modern gradient
        time_ms = pygame.time.get_ticks() / 2000.0
        r1, g1, b1 = 8 + math.sin(time_ms)*4, 5 + math.cos(time_ms)*3, 20 + math.sin(time_ms*0.8)*10
        r2, g2, b2 = 15 + math.cos(time_ms*1.2)*8, 10 + math.sin(time_ms*1.5)*5, 35 + math.cos(time_ms)*15
        
        # Fake a quick gradient via thin rects scaled up
        grad_surf = pygame.Surface((1, 2))
        grad_surf.set_at((0, 0), (int(r1), int(g1), int(b1)))
        grad_surf.set_at((0, 1), (int(r2), int(g2), int(b2)))
        grad_surf = pygame.transform.smoothscale(grad_surf, (self.width, self.top_h))
        self.screen.blit(grad_surf, (0, 0))

    def draw_webcam(self, frame, active_notes, hands_data):
        # Convert BGR to Grayscale and multiply by Deep Blue to look cinematic
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frame_rgb = cv2.merge([gray, gray, gray])
        
        # Blend webcam smoothly via alpha (Low Opacity Ghost)
        transposed_frame = np.swapaxes(frame_rgb, 0, 1) # Correctly aligns (H,W,C) to PyGame's (W,H,C) without inverting
        surf = pygame.surfarray.make_surface(transposed_frame)
        surf = pygame.transform.scale(surf, (self.width, self.top_h))
        surf.set_alpha(60) 
        self.screen.blit(surf, (0, 0))
        
        # Premium Glow Skeletons
        for hand in hands_data:
            color = (80, 255, 255) if hand['label'] == 'Left' else (255, 210, 80)
            glow_color = (color[0], color[1], color[2], 100)
            
            lm = hand['landmarks']
            points = [(int(l.x * self.width), int(l.y * self.top_h)) for l in lm]
            
            # Draw lines and joints via antialiasing
            conns = [
                (0,1), (1,2), (2,3), (3,4), (0,5), (5,6), (6,7), (7,8),
                (0,9), (9,10), (10,11), (11,12), (0,13), (13,14), (14,15), (15,16),
                (0,17), (17,18), (18,19), (19,20), (5,9), (9,13), (13,17)
            ]
            
            # Create a dedicated surface for hand lines with BLEND_ADD
            hand_surf = pygame.Surface((self.width, self.top_h), pygame.SRCALPHA)
            for p1, p2 in conns:
                pygame.draw.line(hand_surf, glow_color, points[p1], points[p2], 8) # Thick glow
                pygame.draw.line(hand_surf, color + (255,), points[p1], points[p2], 3) # Core line
                
            for p in points:
                pygame.draw.circle(hand_surf, (255,255,255,255), p, 5) # Node core
                pygame.draw.circle(hand_surf, glow_color, p, 12) # Node glow
                
            self.screen.blit(hand_surf, (0,0), special_flags=pygame.BLEND_RGBA_ADD)

        # Draw glowing finger cursor hints mapped to the keyboard
        for note_data in active_notes:
            nx = int(note_data['x'] * self.width)
            ny = int(note_data['y'] * self.top_h)
            h_color = (150, 255, 255, 150) if note_data['label'] == 'Left' else (255, 200, 150, 150)
            
            pygame.gfxdraw.filled_circle(self.screen, nx, ny, 10, h_color)
            pygame.gfxdraw.aacircle(self.screen, nx, ny, 10, (255,255,255))
            pygame.gfxdraw.line(self.screen, nx, ny, nx, self.top_h, (255,255,255, 40)) # Guideline down to key

    def draw_particles(self, dt):
        particle_surf = pygame.Surface((self.width, self.top_h), pygame.SRCALPHA)
        
        for p in self.particles[:]:
            p['x'] += p['dx']
            p['dx'] *= 0.96 # Drag/Friction horizontally
            p['y'] += p['dy']
            p['dy'] += 0.4 # Gravity
            p['life'] -= dt
            
            if p['life'] <= 0:
                self.particles.remove(p)
                continue
                
            ratio = p['life'] / p['max_life']
            alpha = int(ratio * 255)
            r = int(p['radius'] * ratio)
            
            if r > 0:
                # Additive glow particle
                pygame.draw.circle(particle_surf, p['color'] + (alpha//2,), (int(p['x']), int(p['y'])), r*2) 
                pygame.draw.circle(particle_surf, (255, 255, 255, alpha), (int(p['x']), int(p['y'])), r)
                
        self.screen.blit(particle_surf, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    def draw_piano(self, hovered_notes):
        piano_y = self.top_h
        
        # Draw White Keys (3D Bevel style)
        white_idx = 0
        white_rects = []
        for i, is_b in enumerate(self.is_black):
            if not is_b:
                x = int(white_idx * self.white_width)
                w = int(self.white_width)
                rect = pygame.Rect(x, piano_y, w, self.bot_h)
                white_rects.append((i, rect, x))
                
                flash = self.flash_keys.get(i, 0)
                
                # Base gradient (white to light grey at bottom)
                base_color = (255, 255, 255) if flash > 0 else (240, 240, 245)
                shadow_color = (200, 200, 205) if flash == 0 else (255, 255, 255)
                
                # Simulate 3D key rounding using flat shaded rectangles
                pygame.draw.rect(self.screen, base_color, rect)
                pygame.draw.rect(self.screen, shadow_color, (x, piano_y + self.bot_h - 20, w, 20))
                pygame.draw.line(self.screen, (200,200,200), (x+w-1, piano_y), (x+w-1, piano_y+self.bot_h), 1) # Key separator
                
                # Active Glow
                if flash > 0:
                    glow_color = self.note_colors[i % 12] + (int(flash*200),)
                    s = pygame.Surface((w, self.bot_h), pygame.SRCALPHA)
                    s.fill(glow_color)
                    self.screen.blit(s, (x, piano_y), special_flags=pygame.BLEND_RGBA_ADD)
                    self.flash_keys[i] = max(0, flash - 0.04) # Smooth fade
                elif i in hovered_notes:
                    s = pygame.Surface((w, self.bot_h), pygame.SRCALPHA)
                    s.fill((100, 255, 255, 60))
                    self.screen.blit(s, (x, piano_y))
                
                white_idx += 1
                
        # Draw Black Keys (Raised 3D style)
        white_idx = 0
        for i, is_b in enumerate(self.is_black):
            if not is_b:
                white_idx += 1
            else:
                x = int(white_idx * self.white_width - (self.black_width / 2))
                w = int(self.black_width)
                h = int(self.black_height)
                rect = pygame.Rect(x, piano_y, w, h)
                
                flash = self.flash_keys.get(i, 0)
                
                # Shadow drop 
                pygame.draw.rect(self.screen, (0,0,0,150), (x+5, piano_y+5, w, h), border_radius=3)
                
                # Key body
                body_color = (20, 20, 25)
                pygame.draw.rect(self.screen, body_color, rect, border_radius=3)
                # Key highlight to look raised
                pygame.draw.rect(self.screen, (60, 60, 65), (x+2, piano_y+2, w-4, h-4), border_radius=2)
                pygame.draw.rect(self.screen, (10, 10, 15), (x, piano_y + h - 15, w, 15), border_bottom_left_radius=3, border_bottom_right_radius=3)
                
                # Active Glow
                if flash > 0:
                    glow_color = self.note_colors[i % 12] + (int(flash*255),)
                    s = pygame.Surface((w, h), pygame.SRCALPHA)
                    s.fill(glow_color)
                    self.screen.blit(s, (x, piano_y), special_flags=pygame.BLEND_RGBA_ADD)
                    
                    # Draw overlapping big orb
                    orb = self.glow_orbs[i%12].copy()
                    orb.set_alpha(int(flash * 200))
                    orb_rect = orb.get_rect(center=(x+w//2, piano_y + h - 10))
                    self.screen.blit(orb, orb_rect, special_flags=pygame.BLEND_RGBA_ADD)
                    
                    self.flash_keys[i] = max(0, flash - 0.04)
                elif i in hovered_notes:
                    s = pygame.Surface((w, h), pygame.SRCALPHA)
                    s.fill((100, 255, 255, 40))
                    self.screen.blit(s, (x, piano_y))

    def draw_piano_roll(self):
        roll_y_start = self.top_h + self.black_height + 25
        roll_height = self.bot_h - self.black_height - 35
        speed = 4.0
        
        # Background track lines for aesthetics
        for i in range(36):
            y_pos = roll_y_start + i * (roll_height / 36.0)
            pygame.draw.line(self.screen, (40, 40, 50), (0, y_pos), (self.width, y_pos))
        
        for r in self.piano_roll[:]:
            if not r['active']:
                r['x'] -= speed
            else:
                r['length'] += speed
                
            note_y = roll_y_start + (35 - r['note']) * (roll_height / 36.0)
            h = roll_height / 36.0
            
            # Rounded blocks for piano roll
            try:
                rect = pygame.Rect(r['x'] - r['length'], note_y, r['length'], h)
                pygame.draw.rect(self.screen, r['color'], rect, border_radius=2)
            except:
                pass # Prevent edge errors
                
            if r['x'] < 0:
                self.piano_roll.remove(r)

    def draw_glass_panel(self, rect):
        # Frosted glass effect
        s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        s.fill((20, 20, 30, 160))
        pygame.draw.rect(s, (255,255,255,40), s.get_rect(), 1, border_radius=8) # White highlight border
        self.screen.blit(s, rect.topleft)

    def draw_ui(self, fps, sustain, octave, res):
        # Left Panel (Stats)
        left_rect = pygame.Rect(20, 20, 200, 80)
        self.draw_glass_panel(left_rect)
        
        t1 = self.font_small.render(f"FPS : {int(fps)}", True, (150, 255, 150))
        t2 = self.font_small.render(f"RES : {res}", True, (200, 200, 200))
        self.screen.blit(t1, (left_rect.x + 15, left_rect.y + 15))
        self.screen.blit(t2, (left_rect.x + 15, left_rect.y + 40))
        
        # Right Panel (Performance Data)
        rw = 260
        right_rect = pygame.Rect(self.width - rw - 20, 20, rw, 110)
        self.draw_glass_panel(right_rect)
        
        minutes = (time.time() - self.start_time) / 60.0 + 0.001
        c_notes = self.font_small.render(f"NPM     : {int(self.notes_played / minutes)}", True, (150, 255, 255))
        c_oct = self.font_small.render(f"OCTAVE  : {'+' if octave>0 else ''}{octave}", True, (255, 220, 100))
        
        sus_color = (255, 100, 100) if sustain else (100, 100, 100)
        c_sus = self.font_small.render(f"SUSTAIN : {'ON' if sustain else 'OFF'}", True, sus_color)
        
        self.screen.blit(c_notes, (right_rect.x + 20, right_rect.y + 15))
        self.screen.blit(c_oct, (right_rect.x + 20, right_rect.y + 45))
        self.screen.blit(c_sus, (right_rect.x + 20, right_rect.y + 75))

    def draw_main_menu(self, menu_state, mouse_pos):
        self.draw_neo_background()
        
        # Title
        t1 = self.font_title.render("AIRKEYS V3", True, (255, 255, 255))
        rect = t1.get_rect(center=(self.width//2, self.height//3))
        self.screen.blit(t1, rect)
        
        # Draw selectable Camera IDs
        t2 = self.font_mid.render("Select Webcam:", True, (200, 200, 255))
        self.screen.blit(t2, t2.get_rect(center=(self.width//2, self.height//2 - 40)))
        
        button_y = self.height//2
        cam = menu_state.get('cam_id', 0)
        
        for i in range(3):
            # Camera buttons
            bx = self.width//2 - 150 + i * 150
            brect = pygame.Rect(bx - 50, button_y, 100, 50)
            
            # Hover check
            hover = brect.collidepoint(mouse_pos)
            color = (50, 200, 255) if i == cam else ((100, 100, 150) if hover else (50, 50, 80))
            
            pygame.draw.rect(self.screen, color, brect, border_radius=5)
            pygame.draw.rect(self.screen, (255,255,255,100), brect, 1, border_radius=5)
            
            tb = self.font_mid.render(f"Cam {i}", True, (255, 255, 255))
            self.screen.blit(tb, tb.get_rect(center=brect.center))
            
            # Store rect in state for click detection
            menu_state[f'btn_cam_{i}'] = brect
            
        # Start Button
        s_rect = pygame.Rect(self.width//2 - 100, self.height//2 + 100, 200, 70)
        s_hover = s_rect.collidepoint(mouse_pos)
        pygame.draw.rect(self.screen, (100, 255, 100) if s_hover else (50, 200, 50), s_rect, border_radius=10)
        ts = self.font_title.render("START", True, (0, 0, 0))
        self.screen.blit(ts, ts.get_rect(center=s_rect.center))
        menu_state['btn_start'] = s_rect
        
        # Quit Button
        q_rect = pygame.Rect(self.width//2 - 100, self.height//2 + 190, 200, 60)
        q_hover = q_rect.collidepoint(mouse_pos)
        pygame.draw.rect(self.screen, (255, 100, 100) if q_hover else (200, 50, 50), q_rect, border_radius=10)
        tq = self.font_mid.render("QUIT", True, (255, 255, 255))
        self.screen.blit(tq, tq.get_rect(center=q_rect.center))
        menu_state['btn_quit'] = q_rect

    def render(self, frame, hands_data):
        self.screen.fill((0, 0, 0))
        dt = self.clock.tick(60) / 1000.0 
        
        active_notes_data = hands_data.get('active_notes', [])
        hovered_notes = [n['note'] for n in active_notes_data]
        
        self.draw_neo_background()
        
        if frame is not None:
            self.draw_webcam(frame, active_notes_data, hands_data.get('hands', []))
            
        self.draw_particles(dt)
        self.draw_piano(hovered_notes)
        self.draw_piano_roll()
        
        res = f"{frame.shape[1]}x{frame.shape[0]}" if frame is not None else "N/A"
        self.draw_ui(self.clock.get_fps(), hands_data.get('sustain', False), hands_data.get('octave_shift', 0), res)
        
        pygame.display.flip()
