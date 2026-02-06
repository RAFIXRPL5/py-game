import pygame
import sys
import random
import math
import os
import array
import json
from datetime import date

# ======================
# KONFIGURASI GLOBAL
# ======================
pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
PLAYER_SPEED = 6
BASE_ENEMY_SPEED = 2.4
MAX_ENEMY_SPEED = 5.0
PLAYER_SIZE = 40
ENEMY_SIZE = 35
COIN_SIZE = 20
POWERUP_SIZE = 25
MAX_HP = 3
TRAIL_LENGTH = 10

BACKGROUND_COLOR = (10, 10, 20)
TEXT_COLOR = (240, 240, 240)
UI_BG_COLOR = (15, 15, 30, 200)
UI_BORDER_COLOR = (90, 120, 220)

CHARACTER_THEMES = {
    "blue": {"body": (60, 160, 255), "accent": (120, 220, 255), "highlight": (200, 240, 255), "hat": (200, 220, 255)},
    "red": {"body": (255, 80, 80), "accent": (255, 150, 150), "highlight": (255, 220, 220), "hat": (255, 200, 100)},
    "green": {"body": (80, 220, 120), "accent": (140, 240, 180), "highlight": (220, 255, 230), "hat": (180, 255, 150)}
}

HATS = {
    "default": "Default",
    "crown": "Crown",
    "cowboy": "Cowboy Hat",
    "alien": "Alien Antenna",
    "cosmic": "Cosmic Explorer",
    "secret": "Mystery Hat"
}

POWERUP_TYPES = {
    "speed": {"color": (100, 255, 100), "duration": 300},
    "shield": {"color": (100, 100, 255), "duration": 180},
    "magnet": {"color": (255, 100, 255), "duration": 240}
}

GAME_MODES = ["Classic", "Time Attack", "Survival"]
MODE_COLORS = {"Classic": (100, 200, 255), "Time Attack": (255, 200, 100), "Survival": (255, 100, 100)}

# ======================
# FUNGSI UTILITAS
# ======================
def load_high_score():
    try:
        with open("highscore.txt", "r") as f:
            return int(f.read().strip())
    except:
        return 0

def save_high_score(score):
    with open("highscore.txt", "w") as f:
        f.write(str(score))

def load_leaderboard():
    try:
        with open("leaderboard.json", "r") as f:
            return json.load(f)
    except:
        return []

def save_leaderboard(board):
    with open("leaderboard.json", "w") as f:
        json.dump(board, f)

def load_unlocks():
    try:
        with open("unlocks.json", "r") as f:
            data = json.load(f)
            if "secret_hat" not in data: 
                data["secret_hat"] = False
            return data
    except:
        return {"hats": ["default"], "secret_hat": False}

def save_unlocks(unlocks):
    with open("unlocks.json", "w") as f:
        json.dump(unlocks, f)

def get_daily_seed():
    return str(date.today())

def make_sound(freq, duration=0.1, volume=0.3):
    sample_rate = 22050
    n_samples = int(round(duration * sample_rate))
    buf = array.array('h', [int(4096 * volume * math.sin(2 * math.pi * freq * x / sample_rate)) for x in range(n_samples)])
    return pygame.mixer.Sound(buffer=buf)

def generate_bgm(melody_notes, tempo=120, loop=True):
    sample_rate = 22050
    beat_duration = 60.0 / tempo
    total_samples = 0
    
    for freq, beats in melody_notes:
        if freq > 0:
            total_samples += int(beat_duration * beats * sample_rate)
    
    if total_samples == 0:
        return None
        
    samples = array.array('h', [0] * total_samples)
    pos = 0
    
    for freq, beats in melody_notes:
        if freq <= 0:
            duration = int(beat_duration * beats * sample_rate)
            pos += duration
        else:
            duration = int(beat_duration * beats * sample_rate)
            for i in range(duration):
                t = (pos + i) / sample_rate
                val = int(6000 * math.sin(2 * math.pi * freq * t))
                if pos + i < len(samples):
                    samples[pos + i] = val
            pos += duration
            
    sound = pygame.mixer.Sound(buffer=samples)
    sound.set_volume(0.18)
    return sound

# ======================
# KELAS UTAMA
# ======================
class Particle:
    def __init__(self, x, y, color, size=3, life=20, vx=0, vy=0):
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.life = life
        self.vx = vx
        self.vy = vy
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        
    def draw(self, screen):
        if self.life > 0:
            alpha = min(255, self.life * 12)
            s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color[:3], alpha), (self.size, self.size), self.size)
            screen.blit(s, (self.x - self.size, self.y - self.size))
        
    def is_dead(self):
        return self.life <= 0

class Star:
    def __init__(self, speed_multiplier=1.0):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.speed = random.uniform(0.1, 0.5) * speed_multiplier
        self.brightness = random.randint(150, 255)
        self.size = random.uniform(0.5, 2.0)
        
    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)
            
    def draw(self, screen):
        color = (self.brightness, self.brightness, min(255, self.brightness + 40))
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), int(self.size))

class Player:
    def __init__(self, player_type="blue", name="Player", hat="default"):
        self.player_type = player_type
        self.name = name
        self.hat = hat
        self.theme = CHARACTER_THEMES[player_type]
        self.reset()
        self.flash_timer = 0
        self.trail = []
        self.shake_offset = (0, 0)
        self.shake_timer = 0
        self.last_direction = (0, 0)
        self.unlocks = load_unlocks()
        
    def reset(self):
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT // 2
        self.rect = pygame.Rect(self.x, self.y, PLAYER_SIZE, PLAYER_SIZE)
        self.thrust_particles = []
        self.trail = []
        self.speed_boost = False
        self.shield_active = False
        self.magnet_active = False
        self.speed_timer = 0
        self.shield_timer = 0
        self.magnet_timer = 0
        self.last_direction = (0, 0)
        
    def update(self, keys, mouse_pos=None, use_mouse=False):
        moving = False
        dx, dy = 0, 0
        
        if use_mouse and mouse_pos:
            target_x, target_y = mouse_pos
            angle = math.atan2(target_y - (self.y + PLAYER_SIZE//2), target_x - (self.x + PLAYER_SIZE//2))
            dx = math.cos(angle) * PLAYER_SPEED
            dy = math.sin(angle) * PLAYER_SPEED
            moving = True
            self.last_direction = (dx, dy)
        else:
            if keys[pygame.K_w]:
                dy -= PLAYER_SPEED
                moving = True
            if keys[pygame.K_s]:
                dy += PLAYER_SPEED
                moving = True
            if keys[pygame.K_a]:
                dx -= PLAYER_SPEED
                moving = True
            if keys[pygame.K_d]:
                dx += PLAYER_SPEED
                moving = True
            if moving:
                self.last_direction = (dx, dy)
                
        current_speed = PLAYER_SPEED * (1.8 if self.speed_boost else 1.0)
        self.x += dx * (current_speed / PLAYER_SPEED)
        self.y += dy * (current_speed / PLAYER_SPEED)
        
        self.x = max(0, min(SCREEN_WIDTH - PLAYER_SIZE, self.x))
        self.y = max(0, min(SCREEN_HEIGHT - PLAYER_SIZE, self.y))
        self.rect.topleft = (self.x, self.y)
        
        if moving and random.random() < 0.6:
            trail_color = (
                random.randint(100, 255),
                random.randint(100, 255),
                random.randint(100, 255)
            )
            px = self.x + PLAYER_SIZE//2
            py = self.y + PLAYER_SIZE
            vx = self.last_direction[0] * 0.3 + random.uniform(-1, 1)
            vy = self.last_direction[1] * 0.3 + random.uniform(-1, 1) + 2
            self.thrust_particles.append(Particle(px, py, trail_color, size=2, life=15, vx=vx, vy=vy))
                
        self.thrust_particles = [p for p in self.thrust_particles if not p.is_dead()]
        for p in self.thrust_particles:
            p.update()
            
        if self.speed_boost:
            self.speed_timer -= 1
            if self.speed_timer <= 0:
                self.speed_boost = False
        if self.shield_active:
            self.shield_timer -= 1
            if self.shield_timer <= 0:
                self.shield_active = False
        if self.magnet_active:
            self.magnet_timer -= 1
            if self.magnet_timer <= 0:
                self.magnet_active = False
                
        if self.flash_timer > 0:
            self.flash_timer -= 1
            
        if self.shake_timer > 0:
            self.shake_timer -= 1
            self.shake_offset = (random.randint(-2, 2), random.randint(-2, 2))
        else:
            self.shake_offset = (0, 0)
            
    def activate_powerup(self, ptype):
        if ptype == "speed":
            self.speed_boost = True
            self.speed_timer = POWERUP_TYPES[ptype]["duration"]
        elif ptype == "shield":
            self.shield_active = True
            self.shield_timer = POWERUP_TYPES[ptype]["duration"]
        elif ptype == "magnet":
            self.magnet_active = True
            self.magnet_timer = POWERUP_TYPES[ptype]["duration"]
            
    def draw(self, screen):
        offset_x, offset_y = self.shake_offset
        draw_x = self.x + offset_x
        draw_y = self.y + offset_y
        center_x = draw_x + PLAYER_SIZE//2
        center_y = draw_y + PLAYER_SIZE//2
        
        if self.last_direction != (0, 0):
            for i in range(2):
                radius = PLAYER_SIZE//2 + 4 + i
                alpha = 80 - i * 40
                glow = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
                pygame.draw.circle(glow, (*self.theme["accent"][:3], alpha), (radius, radius), radius, 1)
                screen.blit(glow, (center_x - radius, center_y - radius))
        
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(200 * (i / len(self.trail)))
            radius = max(1, int(2 * (i / len(self.trail))))
            color = (
                self.theme["accent"][0],
                self.theme["accent"][1],
                self.theme["accent"][2],
                alpha
            )
            pygame.draw.circle(screen, color, (int(tx + offset_x), int(ty + offset_y)), radius)
        
        if self.flash_timer > 0 and self.flash_timer % 3 < 2:
            pygame.draw.rect(screen, (255, 255, 255), (draw_x-4, draw_y-4, PLAYER_SIZE+8, PLAYER_SIZE+8), border_radius=12)
            return
            
        if self.shield_active:
            pygame.draw.circle(screen, (100, 100, 255, 120), (int(center_x), int(center_y)), PLAYER_SIZE//2 + 10, 3)
            
        t = self.theme
        pygame.draw.rect(screen, t["body"], (draw_x, draw_y, PLAYER_SIZE, PLAYER_SIZE), border_radius=10)
        pygame.draw.rect(screen, t["highlight"], (draw_x, draw_y, PLAYER_SIZE, PLAYER_SIZE), 2, border_radius=10)
        pygame.draw.rect(screen, t["accent"], (draw_x+8, draw_y+8, PLAYER_SIZE-16, 8), border_radius=3)
        
        ey = draw_y + 20
        pygame.draw.circle(screen, (240,240,255), (draw_x+12, ey), 5)
        pygame.draw.circle(screen, (240,240,255), (draw_x+PLAYER_SIZE-12, ey), 5)
        pygame.draw.circle(screen, (30,50,100), (draw_x+12, ey), 2)
        pygame.draw.circle(screen, (30,50,100), (draw_x+PLAYER_SIZE-12, ey), 2)
        
        hat_y = draw_y - 8
        if self.hat == "crown":
            pygame.draw.polygon(screen, (255, 215, 0), [
                (draw_x + 10, hat_y - 5),
                (draw_x + 20, hat_y + 5),
                (draw_x + PLAYER_SIZE - 20, hat_y + 5),
                (draw_x + PLAYER_SIZE - 10, hat_y - 5)
            ])
            for i in range(3):
                x = draw_x + 15 + i * 8
                pygame.draw.circle(screen, (255, 255, 200), (x, hat_y - 7), 2)
        elif self.hat == "cowboy":
            pygame.draw.ellipse(screen, (139, 69, 19), (draw_x + 5, hat_y - 3, PLAYER_SIZE - 10, 8))
            pygame.draw.rect(screen, (101, 67, 33), (draw_x + 12, hat_y - 1, PLAYER_SIZE - 24, 4))
        elif self.hat == "alien":
            pygame.draw.line(screen, (100, 255, 150), (draw_x + PLAYER_SIZE//2, hat_y - 10), (draw_x + PLAYER_SIZE//2, hat_y + 2), 2)
            pygame.draw.circle(screen, (100, 255, 150), (draw_x + PLAYER_SIZE//2, hat_y - 12), 4)
        elif self.hat == "cosmic":
            pygame.draw.circle(screen, (200, 100, 255), (draw_x + PLAYER_SIZE//2, hat_y - 5), 6)
            pygame.draw.circle(screen, (255, 255, 200), (draw_x + PLAYER_SIZE//2, hat_y - 5), 2)
        elif self.hat == "secret":
            angle = pygame.time.get_ticks() / 200
            points = []
            for i in range(5):
                a = angle + i * math.pi * 2 / 5
                r = 8 if i % 2 == 0 else 5
                px = draw_x + PLAYER_SIZE//2 + math.cos(a) * r
                py = hat_y + math.sin(a) * r
                points.append((px, py))
            pygame.draw.polygon(screen, (255, 105, 180), points)
        else:
            if self.player_type == "blue":
                pygame.draw.rect(screen, t["hat"], (draw_x + 8, hat_y, PLAYER_SIZE - 16, 6), border_radius=3)
                pygame.draw.circle(screen, (220, 230, 255), (draw_x + PLAYER_SIZE//2, hat_y + 3), 4)
            elif self.player_type == "red":
                pygame.draw.ellipse(screen, t["hat"], (draw_x + 5, hat_y - 2, PLAYER_SIZE - 10, 10))
                pygame.draw.rect(screen, (30, 30, 40), (draw_x + 15, hat_y + 1, PLAYER_SIZE - 30, 3), border_radius=1)
            elif self.player_type == "green":
                pygame.draw.circle(screen, t["hat"], (draw_x + 10, hat_y), 6)
                pygame.draw.circle(screen, t["hat"], (draw_x + PLAYER_SIZE - 10, hat_y), 6)
                pygame.draw.line(screen, t["hat"], (draw_x + PLAYER_SIZE//2, hat_y - 5), (draw_x + PLAYER_SIZE//2, hat_y + 5), 2)
        
        self.trail.append((self.x + PLAYER_SIZE//2, self.y + PLAYER_SIZE//2))
        if len(self.trail) > TRAIL_LENGTH:
            self.trail.pop(0)

class Enemy:
    def __init__(self):
        self.reset()
        self.pulse = 0
        
    def reset(self):
        side = random.choice(['top', 'bottom', 'left', 'right'])
        margin = 50
        if side == 'top':
            self.x = random.randint(0, SCREEN_WIDTH)
            self.y = -ENEMY_SIZE - margin
        elif side == 'bottom':
            self.x = random.randint(0, SCREEN_WIDTH)
            self.y = SCREEN_HEIGHT + margin
        elif side == 'left':
            self.x = -ENEMY_SIZE - margin
            self.y = random.randint(0, SCREEN_HEIGHT)
        else:
            self.x = SCREEN_WIDTH + margin
            self.y = random.randint(0, SCREEN_HEIGHT)
        self.rect = pygame.Rect(self.x, self.y, ENEMY_SIZE, ENEMY_SIZE)
        self.pulse = 0
        
    def update(self, px, py, spd):
        dx, dy = px - self.x, py - self.y
        dist = max(1, math.hypot(dx, dy))
        self.x += dx / dist * spd
        self.y += dy / dist * spd
        self.rect.topleft = (self.x, self.y)
        self.pulse = (self.pulse + 0.15) % (2 * math.pi)
        
    def draw(self, screen):
        sz = ENEMY_SIZE + math.sin(self.pulse) * 2
        cx, cy = self.x + ENEMY_SIZE//2, self.y + ENEMY_SIZE//2
        pygame.draw.circle(screen, (230,70,70), (cx, cy), sz//2)
        pygame.draw.circle(screen, (180,40,40), (cx, cy), sz//2, 2)
        eo = sz * 0.32
        le = (cx - eo, cy - 2)
        re = (cx + eo, cy - 2)
        er = sz * 0.22
        pygame.draw.circle(screen, (25,25,35), le, er)
        pygame.draw.circle(screen, (25,25,35), re, er)
        pygame.draw.circle(screen, (255,220,100), le, er*0.7)
        pygame.draw.circle(screen, (255,220,100), re, er*0.7)

class Coin:
    def __init__(self):
        self.reset()
        self.rotation = 0
        self.sparkle_timer = 0
        self.particles = []
        self.is_secret = False
        
    def reset(self, is_secret=False):
        if is_secret:
            self.x = SCREEN_WIDTH - COIN_SIZE * 3
            self.y = COIN_SIZE * 3
            self.is_secret = True
        else:
            self.x = random.randint(COIN_SIZE * 2, SCREEN_WIDTH - COIN_SIZE * 2)
            self.y = random.randint(COIN_SIZE * 2, SCREEN_HEIGHT - COIN_SIZE * 2)
            self.is_secret = False
        self.rect = pygame.Rect(self.x, self.y, COIN_SIZE, COIN_SIZE)
        self.sparkle_timer = 0
        
    def collect(self):
        for _ in range(10):
            self.particles.append(Particle(self.x + COIN_SIZE//2, self.y + COIN_SIZE//2, (255, 220, 100), size=2, life=15))
            
    def update(self):
        self.rotation = (self.rotation + 8) % 360
        self.sparkle_timer = (self.sparkle_timer + 1) % 30
        self.particles = [p for p in self.particles if not p.is_dead()]
        for p in self.particles:
            p.update()
            
    def draw(self, screen):
        cx, cy = self.x + COIN_SIZE//2, self.y + COIN_SIZE//2
        color = (255, 215, 0)
        if self.is_secret:
            color = (255, 105, 180)
        pygame.draw.circle(screen, color, (cx, cy), COIN_SIZE//2)
        pygame.draw.circle(screen, (255,255,200), (cx, cy), COIN_SIZE//2 - 3)
        pygame.draw.circle(screen, (200,160,0), (cx, cy), COIN_SIZE//2 - 8)
        if self.sparkle_timer < 12:
            a = math.radians(self.rotation)
            ex, ey = cx + math.cos(a)*(COIN_SIZE//2+5), cy + math.sin(a)*(COIN_SIZE//2+5)
            pygame.draw.line(screen, (255,255,220), (cx,cy), (ex,ey), 2)
        for p in self.particles:
            p.draw(screen)

class PowerUp:
    def __init__(self, ptype, x, y):
        self.type = ptype
        self.x = x
        self.y = y
        self.rect = pygame.Rect(x, y, POWERUP_SIZE, POWERUP_SIZE)
        self.color = POWERUP_TYPES[ptype]["color"]
        self.pulse = 0
        
    def update(self):
        self.pulse = (self.pulse + 0.1) % (2 * math.pi)
        
    def draw(self, screen):
        size = POWERUP_SIZE + math.sin(self.pulse) * 3
        pygame.draw.circle(screen, self.color, (self.x + POWERUP_SIZE//2, self.y + POWERUP_SIZE//2), size//2)
        pygame.draw.circle(screen, (255,255,255), (self.x + POWERUP_SIZE//2, self.y + POWERUP_SIZE//2), size//2 - 5)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Cosmic Collector")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('Arial', 26, bold=True)
        self.big_font = pygame.font.SysFont('Arial', 56, bold=True)
        self.small_font = pygame.font.SysFont('Arial', 20)
        self.stars_near = [Star(1.0) for _ in range(60)]
        self.stars_far = [Star(0.4) for _ in range(40)]
        self.character_options = ["blue", "red", "green"]
        self.selected_char_index = 0
        self.game_modes = GAME_MODES
        self.selected_mode_index = 0
        self.player_name = "Player"
        self.input_active = False
        self.high_score = load_high_score()
        self.new_high_score = False
        self.use_mouse_control = False
        self.easter_egg = False
        self.unlocks = load_unlocks()
        self.selected_hat = "default"
        self.daily_challenge = self.generate_daily_challenge()
        self.story_text = ""
        self.story_timer = 0
        self.typing_index = 0
        self.secret_coin_spawned = False
        self.leaderboard = load_leaderboard()
        self.game_state = "MENU"  # Bisa: MENU, STORY, PLAYING, GAME_OVER
        self.story_lines = [
            "In the year 3024, Earth's energy crystals have scattered across the galaxy...",
            "You are the last Cosmic Collector. Retrieve them before the Red Drones consume everything!",
            "Use WASD to move. Avoid enemies. Collect coins. Survive as long as you can.",
            "Press ENTER to begin your mission..."
        ]
        self.current_story_line = 0
        
        self.menu_music = None
        self.game_music = None
        self._setup_music()
        
        self.coin_sound = None
        self.powerup_sound = None
        self.hit_sound = None
        self.level_up_sound = None
        
        try:
            if pygame.mixer.get_init():
                self.coin_sound = make_sound(800, 0.15)
                self.powerup_sound = make_sound(1000, 0.2)
                self.hit_sound = make_sound(200, 0.3)
                self.level_up_sound = make_sound(600, 0.2)
        except Exception:
            pass
        
    def _setup_music(self):
        # 🎵 Menu Melody (Cosmic Mystery - A Minorish)
        menu_melody = [
            (220.00, 0.5), (261.63, 0.5), (329.63, 0.5), (440.00, 1.0), # A C E A
            (392.00, 0.5), (329.63, 0.5), (293.66, 1.0), # G E D
            (261.63, 0.5), (293.66, 0.5), (329.63, 0.5), (261.63, 0.5), # C D E C
            (220.00, 2.0) # A
        ] * 2
        
        # 🎵 Game Melody (Energetic Space Adventure)
        game_melody = [
            # Part A
            (261.63, 0.25), (261.63, 0.25), (392.00, 0.25), (392.00, 0.25), # C C G G
            (440.00, 0.25), (392.00, 0.25), (329.63, 0.5), # A G E
            (349.23, 0.25), (349.23, 0.25), (329.63, 0.25), (329.63, 0.25), # F F E E
            (293.66, 0.5), (392.00, 0.5), # D G
            # Part B
            (523.25, 0.25), (493.88, 0.25), (440.00, 0.25), (392.00, 0.25), # C B A G
            (349.23, 0.25), (329.63, 0.25), (293.66, 0.5), # F E D
            (261.63, 0.5), (329.63, 0.5), (392.00, 0.5), (523.25, 0.5) # C E G C
        ]
        
        try:
            self.menu_music = generate_bgm(menu_melody, tempo=90)
            self.game_music = generate_bgm(game_melody, tempo=130)
            
            if self.menu_music:
                self.menu_music.play(-1)
        except Exception:
            pass
        
    def generate_daily_challenge(self):
        seed = get_daily_seed()
        random.seed(seed)
        challenge = {
            "mode": random.choice(GAME_MODES),
            "enemy_speed": BASE_ENEMY_SPEED + random.uniform(0.2, 0.8),
            "coin_spawn": random.uniform(0.7, 1.3)
        }
        random.seed()
        return challenge
        
    def reset_game(self):
        selected_type = self.character_options[self.selected_char_index]
        self.player = Player(selected_type, self.player_name, self.selected_hat)
        self.enemies = [Enemy()]
        self.coin = Coin()
        self.coin.reset()
        self.powerups = []
        self.score = 0
        self.hp = MAX_HP
        self.level = 1
        self.invincible = False
        self.invincible_timer = 0
        self.time_left = 60 * FPS
        self.spawn_timer = 0
        self.powerup_spawn_timer = 0
        self.new_high_score = False
        self.secret_coin_spawned = False
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if self.game_state == "MENU":
                    if event.key == pygame.K_RETURN:
                        if self.input_active:
                            self.input_active = False
                        else:
                            self.game_state = "STORY"
                            self.current_story_line = 0
                            self.story_timer = 0
                            self.typing_index = 0
                    elif event.key == pygame.K_ESCAPE:
                        return False
                    elif event.key == pygame.K_LEFT:
                        if not self.input_active:
                            self.selected_char_index = (self.selected_char_index - 1) % len(self.character_options)
                    elif event.key == pygame.K_RIGHT:
                        if not self.input_active:
                            self.selected_char_index = (self.selected_char_index + 1) % len(self.character_options)
                    elif event.key == pygame.K_UP:
                        if not self.input_active:
                            self.selected_mode_index = (self.selected_mode_index - 1) % len(self.game_modes)
                    elif event.key == pygame.K_DOWN:
                        if not self.input_active:
                            self.selected_mode_index = (self.selected_mode_index + 1) % len(self.game_modes)
                    elif event.key == pygame.K_n:
                        if not self.input_active:
                            self.input_active = True
                            self.player_name = ""
                    elif event.key == pygame.K_BACKSPACE:
                        if self.input_active and self.player_name:
                            self.player_name = self.player_name[:-1]
                    else:
                        if self.input_active and len(self.player_name) < 12:
                            self.player_name += event.unicode
                elif self.game_state == "STORY":
                    if event.key == pygame.K_RETURN:
                        self.current_story_line += 1
                        if self.current_story_line >= len(self.story_lines):
                            # Mulai game
                            self.reset_game()
                            self.game_state = "PLAYING"
                            if self.menu_music:
                                self.menu_music.stop()
                            if self.game_music:
                                self.game_music.play(-1)
                elif self.game_state == "GAME_OVER":
                    if event.key == pygame.K_r:
                        self.reset_game()
                        self.game_state = "PLAYING"
                        if self.menu_music:
                            self.menu_music.stop()
                        if self.game_music:
                            self.game_music.play(-1)
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state = "MENU"
                        if self.game_music:
                            self.game_music.stop()
                        if self.menu_music:
                            self.menu_music.play(-1)
                if event.key == pygame.K_k:
                    self.easter_seq = "k"
                elif hasattr(self, 'easter_seq') and self.easter_seq == "k" and event.key == pygame.K_o:
                    self.easter_seq = "ko"
                elif hasattr(self, 'easter_seq') and self.easter_seq == "ko" and event.key == pygame.K_d:
                    self.easter_seq = "kod"
                elif hasattr(self, 'easter_seq') and self.easter_seq == "kod" and event.key == pygame.K_e:
                    self.easter_egg = True
                    self.player.theme = {"body": (200, 100, 255), "accent": (255, 200, 100), "highlight": (255, 255, 200), "hat": (255, 255, 200)}
        return True
        
    def update(self):
        for star in self.stars_near:
            star.update()
        for star in self.stars_far:
            star.update()
            
        if self.game_state == "PLAYING":
            keys = pygame.key.get_pressed()
            mouse_pos = pygame.mouse.get_pos() if self.use_mouse_control else None
            self.player.update(keys, mouse_pos, self.use_mouse_control)
            
            self.coin.update()
            
            for pu in self.powerups:
                pu.update()
                
            enemy_speed = BASE_ENEMY_SPEED + min(self.score / 40.0, MAX_ENEMY_SPEED - BASE_ENEMY_SPEED)
            
            for enemy in self.enemies:
                enemy.update(self.player.x, self.player.y, enemy_speed)
                
            self.spawn_timer += 1
            if self.spawn_timer >= 300 and len(self.enemies) < 1 + self.level // 2:
                self.enemies.append(Enemy())
                self.spawn_timer = 0
                
            self.powerup_spawn_timer += 1
            if self.powerup_spawn_timer >= 900 and random.random() < 0.3:
                ptype = random.choice(list(POWERUP_TYPES.keys()))
                x = random.randint(POWERUP_SIZE * 2, SCREEN_WIDTH - POWERUP_SIZE * 2)
                y = random.randint(POWERUP_SIZE * 2, SCREEN_HEIGHT - POWERUP_SIZE * 2)
                self.powerups.append(PowerUp(ptype, x, y))
                self.powerup_spawn_timer = 0
                
            if not self.secret_coin_spawned and self.score > 0 and self.time_left % (30 * FPS) < 2:
                self.secret_coin = Coin()
                self.secret_coin.reset(is_secret=True)
                self.secret_coin_spawned = True
                
            if self.player.rect.colliderect(self.coin.rect):
                if self.coin_sound:
                    self.coin_sound.play()
                self.coin.collect()
                self.score += 10
                self.coin.reset()
                
                if self.score >= 500 and "crown" not in self.unlocks["hats"]:
                    self.unlocks["hats"].append("crown")
                    save_unlocks(self.unlocks)
                if self.score >= 1000 and "cosmic" not in self.unlocks["hats"]:
                    self.unlocks["hats"].append("cosmic")
                    save_unlocks(self.unlocks)
                
                if self.score % 100 == 0 and self.score > 0:
                    self.level += 1
                    if self.level_up_sound:
                        self.level_up_sound.play()
                        
            if self.secret_coin_spawned and self.player.rect.colliderect(self.secret_coin.rect):
                if self.coin_sound:
                    self.coin_sound.play()
                self.secret_coin.collect()
                self.score += 50
                self.secret_coin_spawned = False
                if not self.unlocks["secret_hat"]:
                    self.unlocks["secret_hat"] = True
                    self.unlocks["hats"].append("secret")
                    save_unlocks(self.unlocks)
                    
            for pu in self.powerups[:]:
                if self.player.rect.colliderect(pu.rect):
                    if self.powerup_sound:
                        self.powerup_sound.play()
                    self.player.activate_powerup(pu.type)
                    self.powerups.remove(pu)
                    
            hit = False
            for enemy in self.enemies:
                if self.player.rect.colliderect(enemy.rect):
                    if not self.invincible and not self.player.shield_active:
                        hit = True
                        self.player.shake_timer = 8
                        break
                        
            if hit:
                self.hp -= 1
                self.invincible = True
                self.invincible_timer = 60
                self.player.flash_timer = 60
                if self.hit_sound:
                    self.hit_sound.play()
                    
            if self.invincible:
                self.invincible_timer -= 1
                if self.invincible_timer <= 0:
                    self.invincible = False
                    
            if self.player.magnet_active:
                dx = self.coin.x - self.player.x
                dy = self.coin.y - self.player.y
                dist = math.hypot(dx, dy)
                if dist > 0 and dist < 150:
                    force = 1.5
                    self.coin.x -= dx / dist * force
                    self.coin.y -= dy / dist * force
                    self.coin.rect.topleft = (self.coin.x, self.coin.y)
                    
            current_mode = self.game_modes[self.selected_mode_index]
            if current_mode == "Time Attack":
                self.time_left -= 1
                if self.time_left <= 0:
                    self.game_state = "GAME_OVER"
                    if self.game_music:
                        self.game_music.stop()
                    if self.menu_music:
                        self.menu_music.play(-1)
                    
            if self.hp <= 0:
                self.game_state = "GAME_OVER"
                if self.game_music:
                    self.game_music.stop()
                if self.menu_music:
                    self.menu_music.play(-1)
                if self.score > self.high_score:
                    self.high_score = self.score
                    save_high_score(self.score)
                    self.new_high_score = True
                self.leaderboard.append({"name": self.player_name, "score": self.score})
                self.leaderboard = sorted(self.leaderboard, key=lambda x: x["score"], reverse=True)[:10]
                save_leaderboard(self.leaderboard)
                    
    def draw_background(self):
        self.screen.fill(BACKGROUND_COLOR)
        for star in self.stars_far:
            star.draw(self.screen)
        for star in self.stars_near:
            star.draw(self.screen)
            
    def draw_ui_panel(self, x, y, width, height, title=""):
        panel = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(panel, UI_BG_COLOR, (0, 0, width, height), border_radius=10)
        pygame.draw.rect(panel, UI_BORDER_COLOR, (0, 0, width, height), 2, border_radius=10)
        self.screen.blit(panel, (x, y))
        if title:
            title_surf = self.font.render(title, True, TEXT_COLOR)
            self.screen.blit(title_surf, (x + 12, y + 12))
            
    def draw_menu(self):
        self.draw_background()
        
        title = self.big_font.render("COSMIC COLLECTOR", True, (100, 220, 255))
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 30))
        
        daily_text = self.small_font.render(f"🌟 DAILY CHALLENGE: {self.daily_challenge['mode']} Mode", True, (255, 215, 0))
        self.screen.blit(daily_text, (SCREEN_WIDTH//2 - daily_text.get_width()//2, 85))
        
        name_text = self.font.render(f"Player: {self.player_name}", True, (180, 220, 255))
        self.screen.blit(name_text, (SCREEN_WIDTH//2 - name_text.get_width()//2, 115))
        if self.input_active:
            pygame.draw.rect(self.screen, (100, 200, 255), (SCREEN_WIDTH//2 - name_text.get_width()//2 - 4, 115 + name_text.get_height() - 4, name_text.get_width() + 8, 2), 2)
        
        select_text = self.font.render("Choose Your Character:", True, TEXT_COLOR)
        self.screen.blit(select_text, (SCREEN_WIDTH//2 - select_text.get_width()//2, 160))
        
        char_names = {"blue": "Blue Bot", "red": "Red Racer", "green": "Green Guardian"}
        x_start = 140
        for i, char in enumerate(self.character_options):
            color = (255, 255, 100) if i == self.selected_char_index else (180, 180, 200)
            name = char_names[char]
            text = self.font.render(name, True, color)
            self.screen.blit(text, (x_start + i * 200, 210))
            
            preview_x = x_start + i * 200 + 50
            preview_y = 250
            theme = CHARACTER_THEMES[char]
            pygame.draw.rect(self.screen, theme["body"], (preview_x, preview_y, 30, 30), border_radius=8)
            pygame.draw.rect(self.screen, theme["highlight"], (preview_x, preview_y, 30, 30), 2, border_radius=8)
            if self.selected_hat == "crown":
                pygame.draw.polygon(self.screen, (255, 215, 0), [(preview_x+8, preview_y-5), (preview_x+15, preview_y), (preview_x+22, preview_y-5)])
            elif self.selected_hat == "cowboy":
                pygame.draw.ellipse(self.screen, (139, 69, 19), (preview_x+5, preview_y-5, 20, 8))
            elif self.selected_hat == "alien":
                pygame.draw.line(self.screen, (100, 255, 150), (preview_x+15, preview_y-8), (preview_x+15, preview_y), 1)
                pygame.draw.circle(self.screen, (100, 255, 150), (preview_x+15, preview_y-10), 2)
            elif self.selected_hat == "secret":
                angle = pygame.time.get_ticks() / 300
                points = []
                for j in range(5):
                    a = angle + j * math.pi * 2 / 5
                    r = 6 if j % 2 == 0 else 4
                    px = preview_x + 15 + math.cos(a) * r
                    py = preview_y - 2 + math.sin(a) * r
                    points.append((px, py))
                pygame.draw.polygon(self.screen, (255, 105, 180), points)
            else:
                if char == "blue":
                    pygame.draw.rect(self.screen, theme["hat"], (preview_x+8, preview_y-4, 14, 3), border_radius=1)
                elif char == "red":
                    pygame.draw.ellipse(self.screen, theme["hat"], (preview_x+5, preview_y-5, 20, 8))
                elif char == "green":
                    pygame.draw.circle(self.screen, theme["hat"], (preview_x+8, preview_y-3), 4)
                    pygame.draw.circle(self.screen, theme["hat"], (preview_x+22, preview_y-3), 4)
        
        hat_text = self.font.render("Hat:", True, TEXT_COLOR)
        self.screen.blit(hat_text, (100, 320))
        x = 180
        for hat_key in self.unlocks["hats"]:
            color = (255, 255, 100) if hat_key == self.selected_hat else (200, 200, 200)
            text = self.small_font.render(HATS[hat_key], True, color)
            self.screen.blit(text, (x, 320))
            x += 140
        
        mode_text = self.font.render("Game Mode:", True, TEXT_COLOR)
        self.screen.blit(mode_text, (SCREEN_WIDTH//2 - mode_text.get_width()//2, 390))
        
        for i, mode in enumerate(self.game_modes):
            color = MODE_COLORS[mode] if i == self.selected_mode_index else (180, 180, 200)
            text = self.font.render(mode, True, color)
            self.screen.blit(text, (SCREEN_WIDTH//2 - 110 + i * 130, 430))
        
        self.draw_ui_panel(SCREEN_WIDTH//2 - 220, 470, 440, 110)
        start_text = self.font.render("Press ENTER to Start", True, (140, 255, 160))
        move_hint = self.small_font.render("Use ←→ to choose | ↑↓ for mode", True, TEXT_COLOR)
        self.screen.blit(start_text, (SCREEN_WIDTH//2 - start_text.get_width()//2, 485))
        self.screen.blit(move_hint, (SCREEN_WIDTH//2 - move_hint.get_width()//2, 515))
        
        hs_text = self.small_font.render(f"🏆 High Score: {self.high_score}", True, (255, 215, 0))
        self.screen.blit(hs_text, (20, 20))
        
        lb_title = self.small_font.render("LEADERBOARD", True, (255, 215, 0))
        self.screen.blit(lb_title, (SCREEN_WIDTH - 200, 20))
        for i, entry in enumerate(self.leaderboard[:5]):
            text = self.small_font.render(f"{i+1}. {entry['name']}: {entry['score']}", True, (200, 220, 255))
            self.screen.blit(text, (SCREEN_WIDTH - 200, 50 + i * 25))
        
    def draw_story(self):
        self.draw_background()
        
        # Panel cerita
        panel_width = 600
        panel_height = 300
        panel_x = (SCREEN_WIDTH - panel_width) // 2
        panel_y = (SCREEN_HEIGHT - panel_height) // 2
        
        panel = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (10, 10, 25, 220), (0, 0, panel_width, panel_height), border_radius=12)
        pygame.draw.rect(panel, (100, 150, 255), (0, 0, panel_width, panel_height), 3, border_radius=12)
        self.screen.blit(panel, (panel_x, panel_y))
        
        # Judul
        title = self.big_font.render("MISSION BRIEFING", True, (100, 220, 255))
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, panel_y + 20))
        
        # Tampilkan baris cerita saat ini dengan efek ketik
        if self.current_story_line < len(self.story_lines):
            line = self.story_lines[self.current_story_line]
            self.typing_index = min(self.typing_index + 0.8, len(line))
            typed_text = line[:int(self.typing_index)]
            text_surf = self.font.render(typed_text, True, (240, 240, 240))
            self.screen.blit(text_surf, (panel_x + 40, panel_y + 100))
            
            # Petunjuk lanjut
            if self.typing_index >= len(line):
                continue_text = self.small_font.render("Press ENTER to continue...", True, (180, 220, 255))
                self.screen.blit(continue_text, (SCREEN_WIDTH//2 - continue_text.get_width()//2, panel_y + panel_height - 50))
        else:
            # Ini seharusnya tidak terjadi karena langsung ke PLAYING
            pass
        
    def draw_playing(self):
        self.draw_background()
        
        self.coin.draw(self.screen)
        if self.secret_coin_spawned:
            self.secret_coin.draw(self.screen)
        for pu in self.powerups:
            pu.draw(self.screen)
        for enemy in self.enemies:
            enemy.draw(self.screen)
        self.player.draw(self.screen)
        
        current_mode = self.game_modes[self.selected_mode_index]
        mode_color = MODE_COLORS[current_mode]
        mode_text = self.font.render(current_mode, True, mode_color)
        self.screen.blit(mode_text, (20, 20))
        
        score_text = self.font.render(f"Score: {self.score}", True, TEXT_COLOR)
        self.screen.blit(score_text, (20, 55))
        
        level_text = self.font.render(f"Level: {self.level}", True, (180, 220, 255))
        self.screen.blit(level_text, (20, 90))
        
        hp_text = self.font.render("HP:", True, TEXT_COLOR)
        self.screen.blit(hp_text, (20, 125))
        for i in range(MAX_HP):
            color = (255, 50, 50) if i < self.hp else (80, 40, 40)
            pygame.draw.circle(self.screen, color, (70 + i * 28, 140), 9)
            
        if current_mode == "Time Attack":
            seconds = self.time_left // FPS
            timer_text = self.font.render(f"⏱️ Time: {seconds}s", True, (255, 200, 100))
            self.screen.blit(timer_text, (20, 170))
            
        y_offset = 210
        if self.player.speed_boost:
            speed_text = self.small_font.render("⚡ Speed Boost", True, (100, 255, 100))
            self.screen.blit(speed_text, (20, y_offset))
            y_offset += 22
        if self.player.shield_active:
            shield_text = self.small_font.render("🛡️ Shield Active", True, (100, 100, 255))
            self.screen.blit(shield_text, (20, y_offset))
            y_offset += 22
        if self.player.magnet_active:
            magnet_text = self.small_font.render("🧲 Magnet On", True, (255, 100, 255))
            self.screen.blit(magnet_text, (20, y_offset))
            
        map_size = 110
        pygame.draw.rect(self.screen, (20, 20, 35, 180), (SCREEN_WIDTH - map_size - 10, 10, map_size, map_size), border_radius=8)
        scale = map_size / SCREEN_WIDTH
        px = SCREEN_WIDTH - map_size - 10 + int(self.player.x * scale)
        py = 10 + int(self.player.y * scale)
        pygame.draw.circle(self.screen, (100, 200, 255), (px, py), 4)
        for enemy in self.enemies:
            ex = SCREEN_WIDTH - map_size - 10 + int(enemy.x * scale)
            ey = 10 + int(enemy.y * scale)
            pygame.draw.circle(self.screen, (230, 70, 70), (ex, ey), 3)
        cx = SCREEN_WIDTH - map_size - 10 + int(self.coin.x * scale)
        cy = 10 + int(self.coin.y * scale)
        pygame.draw.circle(self.screen, (255, 215, 0), (cx, cy), 2)
        if self.secret_coin_spawned:
            scx = SCREEN_WIDTH - map_size - 10 + int(self.secret_coin.x * scale)
            scy = 10 + int(self.secret_coin.y * scale)
            pygame.draw.circle(self.screen, (255, 105, 180), (scx, scy), 2)
        
    def draw_game_over(self):
        self.draw_background()
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill(UI_BG_COLOR)
        self.screen.blit(overlay, (0, 0))
        
        game_over = self.big_font.render("MISSION FAILED", True, (255, 100, 100))
        self.screen.blit(game_over, (SCREEN_WIDTH//2 - game_over.get_width()//2, 90))
        
        score_text = self.font.render(f"Final Score: {self.score}", True, TEXT_COLOR)
        self.screen.blit(score_text, (SCREEN_WIDTH//2 - score_text.get_width()//2, 160))
        
        if self.new_high_score:
            hs_text = self.font.render("🎉 NEW HIGH SCORE! 🎉", True, (255, 215, 0))
            self.screen.blit(hs_text, (SCREEN_WIDTH//2 - hs_text.get_width()//2, 200))
        
        self.draw_ui_panel(SCREEN_WIDTH//2 - 200, 250, 400, 150)
        restart_text = self.font.render("Press R to Retry", True, (140, 255, 160))
        menu_text = self.font.render("Press ESC for Menu", True, (180, 200, 255))
        self.screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, 265))
        self.screen.blit(menu_text, (SCREEN_WIDTH//2 - menu_text.get_width()//2, 305))
        
        hs_text = self.font.render(f"🏆 High Score: {self.high_score}", True, (255, 215, 0))
        self.screen.blit(hs_text, (SCREEN_WIDTH//2 - hs_text.get_width()//2, 355))
        
    def draw(self):
        if self.game_state == "MENU":
            self.draw_menu()
        elif self.game_state == "STORY":
            self.draw_story()
        elif self.game_state == "PLAYING":
            self.draw_playing()
        elif self.game_state == "GAME_OVER":
            self.draw_game_over()
        pygame.display.flip()
        
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()