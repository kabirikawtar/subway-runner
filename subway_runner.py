import array
import math
import os
import random
import sys

import pygame

WIDTH, HEIGHT = 480, 720
FPS = 60
CENTER_X = WIDTH // 2

ROAD_TOP_Y = HEIGHT * 0.22
ROAD_BOTTOM_Y = HEIGHT
TOP_ROAD_HALF = WIDTH * 0.06
BOTTOM_ROAD_HALF = WIDTH * 0.46

PLAYER_Y = HEIGHT * 0.80
HIT_BAND = 34

LANE_CENTERS = [-2 / 3, 0, 2 / 3]

BOOST_DUR = 5.0
MAGNET_DUR = 6.0
MAGNET_RANGE = 340

HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "subway_highscore.txt")
SKIN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "subway_skin.txt")

SKINS = [
    {"name": "Red",   "body": (225, 70, 70),  "head": (245, 200, 170)},
    {"name": "Blue",  "body": (60, 130, 230), "head": (245, 210, 180)},
    {"name": "Green", "body": (60, 190, 110), "head": (245, 220, 190)},
    {"name": "Gold",  "body": (240, 200, 40), "head": (255, 240, 200)},
    {"name": "Neon",  "body": (200, 60, 220), "head": (230, 200, 255)},
    {"name": "Kawtar", "body": (160, 205, 240),
     "head": (240, 195, 165),
     "hair": (55, 38, 28),
     "bob": True},
]

SKY_TOP = (120, 200, 235)
SKY_BOTTOM = (205, 235, 248)
GRASS = (70, 165, 80)
ROAD = (72, 74, 84)
ROAD_EDGE = (235, 235, 245)
LANE_LINE = (210, 210, 222)
RUNG = (180, 180, 195)
BARRIER_COLOR = (240, 180, 40)
OVERHEAD_COLOR = (90, 140, 240)
TRAIN_COLOR = (55, 90, 165)
TRAIN_WINDOW = (170, 210, 255)
COIN_COLOR = (255, 215, 0)
COIN_EDGE = (200, 160, 0)
TEXT_COLOR = (255, 255, 255)
TEXT_SHADOW = (30, 30, 40)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def road_half_at(t):
    return lerp(TOP_ROAD_HALF, BOTTOM_ROAD_HALF, t)


def lane_width_at(t):
    return road_half_at(t) * (2 / 3)


def y_to_t(y):
    return clamp((y - ROAD_TOP_Y) / (ROAD_BOTTOM_Y - ROAD_TOP_Y), 0.0, 1.0)


def lane_x(lane_norm, t):
    return CENTER_X + lane_norm * road_half_at(t)


def obj_scale(t):
    return lerp(0.25, 1.0, t)


SAMPLE_RATE = 22050


def _wave_val(wave, phase):
    s = math.sin(phase)
    if wave == "square":
        return 1.0 if s >= 0 else -1.0
    if wave == "triangle":
        return 2 * abs(2 * ((phase / (2 * math.pi)) % 1) - 1) - 1
    return s


def _tone(freq, dur, vol=0.3, wave="square", fade=0.012, f1=None):
    """A single tone (optionally sweeping from freq to f1)."""
    n = int(SAMPLE_RATE * dur)
    fa = max(1, int(SAMPLE_RATE * fade))
    buf = array.array("h")
    phase = 0.0
    for j in range(n):
        t = j / SAMPLE_RATE
        f = freq if f1 is None else lerp(freq, f1, t / dur)
        phase += 2 * math.pi * f / SAMPLE_RATE
        s = _wave_val(wave, phase)
        env = 1.0
        if j < fa:
            env = j / fa
        elif j > n - fa * 2:
            env = max(0.0, (n - j) / (fa * 2))
        buf.append(int(clamp(s * env * vol, -1, 1) * 32767))
    return buf


def _noise(dur, vol=0.3, fade=0.012, lowpass=True):
    n = int(SAMPLE_RATE * dur)
    fa = max(1, int(SAMPLE_RATE * fade))
    buf = array.array("h")
    prev = 0.0
    for j in range(n):
        r = random.uniform(-1, 1)
        if lowpass:
            r = (r + prev) / 2
            prev = r
        env = 1.0
        if j < fa:
            env = j / fa
        elif j > n - fa:
            env = max(0.0, (n - j) / fa)
        buf.append(int(clamp(r * env * vol, -1, 1) * 32767))
    return buf


def _concat(*bufs):
    out = array.array("h")
    for b in bufs:
        out.extend(b)
    return out


def _make_music():
    """A short looping chiptune (C-major, upbeat)."""
    bpm = 132
    eighth = 60 / bpm / 2
    melody = [
        659.25, 0, 783.99, 0, 659.25, 0, 523.25, 0,
        587.33, 0, 659.25, 0, 523.25, 0, 0, 0,
        440.00, 0, 523.25, 0, 440.00, 0, 392.00, 0,
        440.00, 0, 659.25, 0, 783.99, 0, 0, 0,
    ]
    bass = [
        130.81, 130.81, 196.00, 196.00, 220.00, 220.00, 164.81, 164.81,
        174.61, 174.61, 130.81, 130.81, 196.00, 196.00, 196.00, 196.00,
    ]
    total = int(len(melody) * eighth * SAMPLE_RATE)
    master = [0.0] * total

    def add(seq, wave, vol, stepdur):
        for i, f in enumerate(seq):
            if f <= 0:
                continue
            start = int(i * stepdur * SAMPLE_RATE)
            n = int(stepdur * SAMPLE_RATE)
            fa = max(1, int(SAMPLE_RATE * 0.012))
            phase = 0.0
            for j in range(n):
                phase += 2 * math.pi * f / SAMPLE_RATE
                s = _wave_val(wave, phase)
                env = 1.0
                if j < fa:
                    env = j / fa
                elif j > n - fa * 2:
                    env = max(0.0, (n - j) / (fa * 2))
                master[start + j] += s * env * vol

    add(melody, "square", 0.16, eighth)
    add(bass, "triangle", 0.20, eighth * 2)

    peak = max(1e-3, max(abs(v) for v in master))
    scale = 0.85 / peak
    out = array.array("h")
    for v in master:
        out.append(int(clamp(v * scale, -1, 1) * 32767))
    return out


class Audio:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.music = None
        self.sfx = {}
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16,
                              channels=1, buffer=1024)
            self.music = pygame.mixer.Sound(_make_music().tobytes())
            self.sfx = {
                "jump":    pygame.mixer.Sound(_tone(330, 0.30, 0.18, "square", 0.008, f1=720).tobytes()),
                "slide":   pygame.mixer.Sound(_tone(520, 0.26, 0.16, "sawtooth", 0.01, f1=180).tobytes()),
                "coin":    pygame.mixer.Sound(_concat(
                              _tone(988, 0.07, 0.25, "square"),
                              _tone(1319, 0.13, 0.25, "square")).tobytes()),
                "boost":   pygame.mixer.Sound(_concat(
                              _tone(523, 0.06, 0.25, "square"),
                              _tone(659, 0.06, 0.25, "square"),
                              _tone(784, 0.06, 0.25, "square"),
                              _tone(1047, 0.14, 0.25, "square")).tobytes()),
                "magnet":  pygame.mixer.Sound(_tone(700, 0.32, 0.22, "sine", 0.01, f1=1300).tobytes()),
                "powerup": pygame.mixer.Sound(_concat(
                              _tone(784, 0.05, 0.25, "square"),
                              _tone(1047, 0.05, 0.25, "square"),
                              _tone(1319, 0.12, 0.25, "square")).tobytes()),
                "smash":   pygame.mixer.Sound(_concat(
                              _noise(0.14, 0.30),
                              _tone(200, 0.16, 0.30, "square", 0.005, f1=420)).tobytes()),
                "crash":   pygame.mixer.Sound(_concat(
                              _noise(0.28, 0.35),
                              _tone(300, 0.40, 0.30, "square", 0.005, f1=70)).tobytes()),
            }
            self.enabled = True
        except Exception as ex:
            print("Audio disabled:", ex)

    def play(self, name):
        if not self.enabled or self.muted:
            return
        s = self.sfx.get(name)
        if s:
            s.play()

    def start_music(self):
        if not self.enabled or self.muted:
            return
        try:
            self.music.play(loops=-1)
        except Exception:
            pass

    def stop_music(self):
        if not self.enabled:
            return
        try:
            self.music.stop()
        except Exception:
            pass

    def toggle_mute(self):
        self.muted = not self.muted
        if self.muted:
            self.stop_music()
        return self.muted


def draw_text(screen, text, size, x, y, color=TEXT_COLOR, shadow=True,
              center=True, font_name="arial"):
    font = pygame.font.SysFont(font_name, size, bold=True)
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=(x, y)) if center else surf.get_rect(topleft=(x, y))
    if shadow:
        shadow_surf = font.render(text, True, TEXT_SHADOW)
        screen.blit(shadow_surf, rect.move(2, 2))
    screen.blit(surf, rect)


def draw_avatar(screen, x, base_y, w, scale, skin, sliding=False):
    hair = skin.get("hair")

    if sliding:
        h = 26 * scale
        body = pygame.Rect(x - w / 2, base_y - h, w, h)
        _draw_shirt(screen, body, skin)
        head_r = w * 0.42
        _draw_head(screen, x + w * 0.3, base_y - h + head_r, head_r, skin, hair)
        return

    h = 64 * scale
    body_h = h * 0.68
    body = pygame.Rect(x - w / 2, base_y - body_h, w, body_h)
    _draw_shirt(screen, body, skin)
    head_r = w * 0.45
    _draw_head(screen, x, base_y - body_h - head_r * 0.5, head_r, skin, hair)


def _draw_shirt(screen, body, skin):
    pygame.draw.rect(screen, skin["body"], body, border_radius=10)


def _draw_head(screen, x, y, r, skin, hair):
    if skin.get("bob") and hair:
        pygame.draw.circle(screen, hair, (x, y - r * 0.05), r * 1.15)
        pygame.draw.circle(screen, skin["head"], (x, y + r * 0.08), r * 0.9)
    else:
        pygame.draw.circle(screen, skin["head"], (x, y), r)


class Player:
    JUMP_DUR = 0.7
    SLIDE_DUR = 0.6
    JUMP_HEIGHT = 75

    def __init__(self):
        self.lane = 1
        self.lane_norm = LANE_CENTERS[self.lane]
        self.jumping = False
        self.jump_t = 0.0
        self.sliding = False
        self.slide_t = 0.0
        self.boost_t = 0.0
        self.magnet_t = 0.0

    def move_lane(self, direction):
        if self.sliding:
            return
        self.lane = clamp(self.lane + direction, 0, 2)

    def jump(self):
        if not self.jumping and not self.sliding:
            self.jumping = True
            self.jump_t = 0.0

    def slide(self):
        if not self.sliding and not self.jumping:
            self.sliding = True
            self.slide_t = 0.0

    def update(self, dt):
        target = LANE_CENTERS[self.lane]
        self.lane_norm += (target - self.lane_norm) * min(1.0, dt * 14)

        if self.jumping:
            self.jump_t += dt
            if self.jump_t >= self.JUMP_DUR:
                self.jumping = False
                self.jump_t = 0.0
        if self.sliding:
            self.slide_t += dt
            if self.slide_t >= self.SLIDE_DUR:
                self.sliding = False
                self.slide_t = 0.0
        if self.boost_t > 0:
            self.boost_t = max(0.0, self.boost_t - dt)
        if self.magnet_t > 0:
            self.magnet_t = max(0.0, self.magnet_t - dt)

    def jump_offset(self):
        if not self.jumping:
            return 0
        p = self.jump_t / self.JUMP_DUR
        return -self.JUMP_HEIGHT * math.sin(math.pi * p)

    def draw(self, screen, skin):
        t = y_to_t(PLAYER_Y)
        scale = obj_scale(t)
        x = lane_x(self.lane_norm, t)
        base_y = PLAYER_Y + self.jump_offset()
        w = lane_width_at(t) * 0.55

        if self.boost_t > 0:
            pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 90)
            glow = pygame.Surface((int(w * 3), int(90 * scale)), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (255, 170, 60, int(70 + 60 * pulse)),
                                glow.get_rect())
            screen.blit(glow, (x - w * 1.5, base_y - 80 * scale))
        if self.magnet_t > 0:
            for k in (1, 2):
                r = (w * 0.9) * k + 6 * math.sin(pygame.time.get_ticks() / 200 + k)
                pygame.draw.circle(screen, (180, 90, 220, 90), (x, PLAYER_Y),
                                   abs(r), 2)

        shadow = pygame.Surface((int(w), int(10 * scale)), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 80))
        screen.blit(shadow, (x - w / 2, PLAYER_Y + 4))

        draw_avatar(screen, x, base_y, w, scale, skin, self.sliding)


class Entity:
    def __init__(self, y, lane, kind):
        self.y = y
        self.prev_y = y
        self.lane = lane
        self.lane_f = LANE_CENTERS[lane]
        self.kind = kind
        self.collected = False

    def update(self, dy):
        self.prev_y = self.y
        self.y += dy


class Game:
    def __init__(self, screen, audio):
        self.screen = screen
        self.audio = audio
        self.state = "menu"
        self.player = Player()
        self.entities = []
        self.speed = 300.0
        self.elapsed = 0.0
        self.score = 0.0
        self.coins = 0
        self.spawn_timer = 0.0
        self.scroll = 0.0
        self.highscore = self._load_int(HIGHSCORE_FILE)
        self.skin = self._load_int(SKIN_FILE) % len(SKINS)

    @staticmethod
    def _load_int(path, default=0):
        try:
            with open(path) as f:
                return int(f.read().strip() or default)
        except (FileNotFoundError, ValueError):
            return default

    def _save_int(self, path, value):
        try:
            with open(path, "w") as f:
                f.write(str(int(value)))
        except OSError:
            pass

    def reset(self):
        self.player = Player()
        self.entities = []
        self.speed = 300.0
        self.elapsed = 0.0
        self.score = 0.0
        self.coins = 0
        self.spawn_timer = 0.0
        self.scroll = 0.0

    def start(self):
        self.reset()
        self.state = "play"
        self.audio.start_music()

    def cycle_skin(self):
        self.skin = (self.skin + 1) % len(SKINS)
        self._save_int(SKIN_FILE, self.skin)

    def spawn(self):
        r = random.random()
        if r < 0.12:
            kind = random.choice(["boost", "magnet"])
            self.entities.append(Entity(ROAD_TOP_Y - 20, random.randint(0, 2), kind))
        elif r < 0.42:
            lane = random.randint(0, 2)
            for i in range(5):
                self.entities.append(Entity(ROAD_TOP_Y - 30 - i * 46, lane, "coin"))
        else:
            lane = random.randint(0, 2)
            kind = random.choices(
                ["barrier", "overhead", "train"], weights=[0.42, 0.30, 0.28]
            )[0]
            self.entities.append(Entity(ROAD_TOP_Y - 20, lane, kind))

    def update(self, dt):
        if self.state != "play":
            return

        self.elapsed += dt
        self.speed = 300.0 + min(420.0, self.elapsed * 9.0)
        if self.player.boost_t > 0:
            self.speed *= 1.3
        self.score += self.speed * dt * 0.02
        self.scroll = (self.scroll + self.speed * dt) % 60

        self.player.update(dt)

        if self.player.magnet_t > 0:
            for e in self.entities:
                if (e.kind == "coin" and not e.collected
                        and (PLAYER_Y - e.y) < MAGNET_RANGE
                        and e.y <= PLAYER_Y + HIT_BAND + 20):
                    e.lane_f += (self.player.lane_norm - e.lane_f) * min(1.0, dt * 7)

        dy = self.speed * dt
        for e in self.entities:
            e.update(dy)

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn()
            self.spawn_timer = max(0.45, 0.95 - self.elapsed * 0.006)

        self._collide()
        self.entities = [e for e in self.entities if e.y < HEIGHT + 80]

    def _collide(self):
        p = self.player
        for e in self.entities:
            if e.collected:
                continue
            if abs(e.y - PLAYER_Y) > HIT_BAND:
                continue
            in_lane = abs(e.lane_f - p.lane_norm) < 0.45

            if e.kind == "coin":
                if (p.magnet_t > 0 and in_lane) or (e.lane == p.lane):
                    e.collected = True
                    self.coins += 1
                    self.score += 10
                    self.audio.play("coin")
                continue

            if e.kind in ("boost", "magnet"):
                if e.lane == p.lane:
                    e.collected = True
                    if e.kind == "boost":
                        p.boost_t = BOOST_DUR
                        self.audio.play("boost")
                    else:
                        p.magnet_t = MAGNET_DUR
                        self.audio.play("magnet")
                    self.score += 20
                continue

            if e.lane != p.lane:
                continue
            if p.boost_t > 0:
                e.collected = True
                self.score += 15
                self.audio.play("smash")
            elif e.kind == "barrier" and not p.jumping:
                self._crash()
                return
            elif e.kind == "overhead" and not p.sliding:
                self._crash()
                return
            elif e.kind == "train":
                self._crash()
                return

    def _crash(self):
        self.state = "over"
        self.audio.play("crash")
        self.audio.stop_music()
        if self.score > self.highscore:
            self.highscore = int(self.score)
            self._save_int(HIGHSCORE_FILE, self.highscore)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if self.state in ("menu", "over"):
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.start()
                elif event.key == pygame.K_c:
                    self.cycle_skin()
                return

            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.player.move_lane(-1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.player.move_lane(1)
            elif event.key in (pygame.K_UP, pygame.K_SPACE, pygame.K_w):
                self.player.jump()
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.player.slide()
            elif event.key == pygame.K_m:
                self.audio.toggle_mute()

    def draw_background(self):
        for yy in range(0, int(ROAD_TOP_Y), 4):
            f = yy / ROAD_TOP_Y
            col = (int(lerp(SKY_TOP[0], SKY_BOTTOM[0], f)),
                   int(lerp(SKY_TOP[1], SKY_BOTTOM[1], f)),
                   int(lerp(SKY_TOP[2], SKY_BOTTOM[2], f)))
            pygame.draw.rect(self.screen, col, (0, yy, WIDTH, 4))

        pygame.draw.circle(self.screen, (255, 240, 180),
                           (WIDTH - 70, ROAD_TOP_Y * 0.4), 34)

        random.seed(7)
        bx = 0
        while bx < WIDTH:
            bw = random.randint(28, 60)
            bh = random.randint(20, 70)
            pygame.draw.rect(self.screen, (150, 160, 185),
                             (bx, ROAD_TOP_Y - bh, bw, bh))
            bx += bw + random.randint(4, 14)
        random.seed()

        pygame.draw.rect(self.screen, GRASS,
                         (0, ROAD_TOP_Y, WIDTH, HEIGHT - ROAD_TOP_Y))

        tl = (lane_x(-1, 0), ROAD_TOP_Y)
        tr = (lane_x(1, 0), ROAD_TOP_Y)
        br = (lane_x(1, 1), ROAD_BOTTOM_Y)
        bl = (lane_x(-1, 1), ROAD_BOTTOM_Y)
        pygame.draw.polygon(self.screen, ROAD, [tl, tr, br, bl])

        for yy in range(int(ROAD_TOP_Y), int(ROAD_BOTTOM_Y), 60):
            y = yy + self.scroll
            if y > ROAD_BOTTOM_Y:
                continue
            t = y_to_t(y)
            pygame.draw.line(self.screen, RUNG, (lane_x(-1, t), y),
                             (lane_x(1, t), y), 2)

        pygame.draw.line(self.screen, ROAD_EDGE, tl, bl, 4)
        pygame.draw.line(self.screen, ROAD_EDGE, tr, br, 4)
        for p in (-1 / 3, 1 / 3):
            pygame.draw.line(self.screen, LANE_LINE,
                             (lane_x(p, 0), ROAD_TOP_Y),
                             (lane_x(p, 1), ROAD_BOTTOM_Y), 2)

    def draw_entity(self, e):
        t = y_to_t(e.y)
        scale = obj_scale(t)
        x = lane_x(e.lane_f, t)
        w = lane_width_at(t) * 0.72

        if e.kind == "coin":
            if e.collected:
                return
            r = 11 * scale
            cy = e.y - 18 * scale
            pygame.draw.circle(self.screen, COIN_EDGE, (x, cy), r)
            pygame.draw.circle(self.screen, COIN_COLOR, (x, cy), r * 0.78)
            pygame.draw.line(self.screen, COIN_EDGE, (x, cy - r * 0.6),
                             (x, cy + r * 0.6), max(1, int(r * 0.25)))
            return

        if e.kind == "boost":
            r = 18 * scale
            glow = pygame.Surface((int(r * 3), int(r * 3)), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 160, 40, 90), (r * 1.5, r * 1.5), r * 1.5)
            self.screen.blit(glow, (x - r * 1.5, e.y - 20 * scale - r * 1.5))
            pygame.draw.circle(self.screen, (255, 140, 30), (x, e.y - 20 * scale), r)
            pygame.draw.circle(self.screen, (255, 220, 120), (x, e.y - 20 * scale), r * 0.6)
            bx, by = x, e.y - 20 * scale
            bolt = [(bx - 3 * scale, by - 9 * scale), (bx + 4 * scale, by - 9 * scale),
                    (bx, by - 1 * scale), (bx + 5 * scale, by - 1 * scale),
                    (bx - 4 * scale, by + 10 * scale), (bx + 1 * scale, by + 1 * scale),
                    (bx - 3 * scale, by + 1 * scale)]
            pygame.draw.polygon(self.screen, (255, 255, 200), bolt)
            return

        if e.kind == "magnet":
            r = 18 * scale
            glow = pygame.Surface((int(r * 3), int(r * 3)), pygame.SRCALPHA)
            pygame.draw.circle(glow, (180, 90, 230, 90), (r * 1.5, r * 1.5), r * 1.5)
            self.screen.blit(glow, (x - r * 1.5, e.y - 20 * scale - r * 1.5))
            cx, cy = x, e.y - 20 * scale
            rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
            pygame.draw.arc(self.screen, (220, 60, 60), rect, math.pi, 2 * math.pi, 6)
            pygame.draw.arc(self.screen, (60, 120, 230), rect, 0, math.pi, 6)
            return

        if e.kind == "barrier":
            h = 22 * scale
            rect = pygame.Rect(x - w / 2, e.y - h, w, h)
            pygame.draw.rect(self.screen, BARRIER_COLOR, rect, border_radius=4)
            pygame.draw.rect(self.screen, (200, 140, 20), rect, 3)
            return

        if e.kind == "overhead":
            bar_h = 14 * scale
            bar_y = e.y - 78 * scale
            rect = pygame.Rect(x - w / 2, bar_y, w, bar_h)
            pygame.draw.rect(self.screen, OVERHEAD_COLOR, rect, border_radius=4)
            pygame.draw.line(self.screen, OVERHEAD_COLOR,
                             (x - w / 2, bar_y), (x - w / 2, e.y), 4)
            pygame.draw.line(self.screen, OVERHEAD_COLOR,
                             (x + w / 2, bar_y), (x + w / 2, e.y), 4)
            return

        if e.kind == "train":
            h = 135 * scale
            rect = pygame.Rect(x - w / 2, e.y - h, w, h)
            pygame.draw.rect(self.screen, TRAIN_COLOR, rect, border_radius=6)
            pygame.draw.rect(self.screen, (30, 55, 105), rect, 3)
            win_w = w * 0.6
            win_h = 18 * scale
            for i in range(3):
                wy = e.y - h + 14 * scale + i * (win_h + 12 * scale)
                pygame.draw.rect(self.screen, TRAIN_WINDOW,
                                 (x - win_w / 2, wy, win_w, win_h), border_radius=3)
            return

    def draw_hud(self):
        p = self.player
        draw_text(self.screen, f"Score {int(self.score)}", 26, 12, 14, center=False)
        draw_text(self.screen, f"Coins {self.coins}", 22, 12, 44,
                  color=COIN_COLOR, center=False)
        draw_text(self.screen, f"Best {self.highscore}", 20, WIDTH - 12, 14, center=False)

        if p.boost_t > 0:
            self._power_bar("BOOST", (255, 150, 40), p.boost_t / BOOST_DUR, 72)
        if p.magnet_t > 0:
            self._power_bar("MAGNET", (190, 110, 230), p.magnet_t / MAGNET_DUR, 96)
        if self.audio.muted:
            draw_text(self.screen, "MUTED", 18, WIDTH / 2, 16, color=(255, 120, 120))

    def _power_bar(self, label, color, frac, y):
        frac = clamp(frac, 0, 1)
        x, w, h = 12, 150, 16
        pygame.draw.rect(self.screen, (0, 0, 0, 150), (x, y, w, h), border_radius=6)
        pygame.draw.rect(self.screen, color, (x, y, int(w * frac), h), border_radius=6)
        draw_text(self.screen, label, 14, x + 6, y + h / 2, center=False)

    def draw_skin_preview(self, x, y, scale):
        w = 60 * scale
        draw_avatar(self.screen, x, y, w, scale, SKINS[self.skin], False)

    def draw_menu(self):
        self.draw_background()
        pygame.draw.rect(self.screen, (0, 0, 0, 90), (0, 0, WIDTH, HEIGHT))
        draw_text(self.screen, "SUBWAY DASH", 52, WIDTH / 2, HEIGHT * 0.24)
        draw_text(self.screen, "Endless Runner", 24, WIDTH / 2, HEIGHT * 0.31,
                  color=(220, 220, 230))

        self.draw_skin_preview(WIDTH / 2, HEIGHT * 0.45, 1.0)
        draw_text(self.screen, f"Skin: {SKINS[self.skin]['name']}", 22,
                  WIDTH / 2, HEIGHT * 0.54, color=SKINS[self.skin]["body"])
        draw_text(self.screen, "Press C to change skin", 16, WIDTH / 2,
                  HEIGHT * 0.58, color=(210, 210, 220))

        lines = [
            "LEFT / RIGHT  -  change lane",
            "UP / SPACE    -  jump barriers",
            "DOWN          -  slide under bars",
            "Grab BOOST (invincible) & MAGNET (coins)",
            "M mutes audio",
        ]
        for i, line in enumerate(lines):
            draw_text(self.screen, line, 18, WIDTH / 2,
                      HEIGHT * 0.64 + i * 26, color=(235, 235, 245),
                      font_name="consolas")
        draw_text(self.screen, "Press SPACE to start", 26, WIDTH / 2,
                  HEIGHT * 0.86, color=(255, 230, 120))

    def draw_over(self):
        self.draw_background()
        for e in self.entities:
            self.draw_entity(e)
        self.player.draw(self.screen, SKINS[self.skin])
        pygame.draw.rect(self.screen, (0, 0, 0, 130), (0, 0, WIDTH, HEIGHT))
        draw_text(self.screen, "GAME OVER", 54, WIDTH / 2, HEIGHT * 0.34)
        draw_text(self.screen, f"Score  {int(self.score)}", 30, WIDTH / 2, HEIGHT * 0.46)
        draw_text(self.screen, f"Coins  {self.coins}", 26, WIDTH / 2,
                  HEIGHT * 0.52, color=COIN_COLOR)
        draw_text(self.screen, f"Best   {self.highscore}", 24, WIDTH / 2, HEIGHT * 0.58)
        draw_text(self.screen, "Press SPACE to retry", 26, WIDTH / 2,
                  HEIGHT * 0.72, color=(255, 230, 120))

    def draw(self):
        if self.state == "menu":
            self.draw_menu()
            return
        if self.state == "over":
            self.draw_over()
            return
        self.draw_background()
        for e in sorted(self.entities, key=lambda e: e.y):
            self.draw_entity(e)
        self.player.draw(self.screen, SKINS[self.skin])
        self.draw_hud()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Subway Dash")
    clock = pygame.time.Clock()
    audio = Audio()
    game = Game(screen, audio)

    while True:
        dt = min(0.05, clock.tick(FPS) / 1000.0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            game.handle_event(event)

        game.update(dt)
        game.draw()
        pygame.display.flip()


if __name__ == "__main__":
    main()
