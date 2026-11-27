import pygame
import math
import json
import os
import sys
import array
from datetime import datetime

pygame.init()

# --- AUDIO ENGINE (PURE PYTHON / PYGAME MIXER) ---
SAMPLE_RATE = 22050
audio_enabled = False
audio_muted = False

try:
    pygame.mixer.pre_init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
    pygame.mixer.init()
    pygame.mixer.set_num_channels(8)
    audio_enabled = pygame.mixer.get_init() is not None
except pygame.error:
    audio_enabled = False

_sound_cache = {}

def synth_tone(freq, duration_sec, wave="square", volume=0.14):
    if not audio_enabled or freq <= 0 or duration_sec <= 0:
        return None
    key = (round(freq, 2), round(duration_sec, 4), wave, round(volume, 3))
    if key in _sound_cache:
        return _sound_cache[key]

    num_samples = max(1, int(SAMPLE_RATE * duration_sec))
    buf = array.array("h")
    attack = max(1, int(num_samples * 0.05))
    release = max(1, int(num_samples * 0.15))

    for i in range(num_samples):
        t = i / SAMPLE_RATE
        phase = (t * freq) % 1.0
        if wave == "square":
            raw = 1.0 if phase < 0.5 else -1.0
        elif wave == "triangle":
            raw = 4.0 * abs(phase - 0.5) - 1.0
        elif wave == "saw":
            raw = 2.0 * phase - 1.0
        else:
            raw = math.sin(2.0 * math.pi * freq * t)

        env = 1.0
        if i < attack:
            env = i / attack
        elif i > num_samples - release:
            env = max(0.0, (num_samples - i) / release)

        sample_val = int(max(-32767, min(32767, raw * env * volume * 32767)))
        buf.append(sample_val)

    snd = pygame.mixer.Sound(buffer=buf.tobytes())
    _sound_cache[key] = snd
    return snd

def play_sfx(kind):
    if not audio_enabled or audio_muted:
        return
    if kind == "jump":
        s = synth_tone(330, 0.08, "square", 0.11)
        if s:
            s.play()
    elif kind == "bounce":
        s = synth_tone(523.25, 0.11, "triangle", 0.15)
        if s:
            s.play()
    elif kind == "dot":
        s = synth_tone(659.25, 0.045, "square", 0.08)
        if s:
            s.play()
    elif kind == "fruit":
        s = synth_tone(880.0, 0.11, "square", 0.11)
        if s:
            s.play()
    elif kind == "powerup":
        s = synth_tone(587.33, 0.14, "square", 0.12)
        if s:
            s.play()
    elif kind == "crate":
        s = synth_tone(165.0, 0.09, "saw", 0.12)
        if s:
            s.play()
    elif kind == "warp":
        s = synth_tone(783.99, 0.13, "triangle", 0.13)
        if s:
            s.play()
    elif kind == "hurt":
        s = synth_tone(146.83, 0.18, "saw", 0.14)
        if s:
            s.play()
    elif kind == "clear":
        s = synth_tone(987.77, 0.22, "square", 0.13)
        if s:
            s.play()

NOTES = {
    "REST": 0.0,
    "C4": 261.63, "D4": 293.66, "Eb4": 311.13, "E4": 329.63,
    "F4": 349.23, "Fs4": 369.99, "G4": 392.00, "Ab4": 415.30,
    "A4": 440.00, "Bb4": 466.16, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "Eb5": 622.25, "E5": 659.25,
    "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
}

INTRO_PATTERN = [
    ("B4", 0.09), ("B5", 0.09), ("F5", 0.09), ("Eb5", 0.09),
    ("C5", 0.09), ("B5", 0.09), ("F5", 0.09), ("Eb5", 0.09),
    ("C5", 0.09), ("C5", 0.09), ("D5", 0.09), ("Eb5", 0.09),
    ("D5", 0.09), ("Eb5", 0.09), ("E5", 0.09), ("F5", 0.09),
    ("Fs4", 0.09), ("G4", 0.09), ("A4", 0.09), ("B5", 0.14),
]

LOOP_NORMAL = [
    ("C5", 0.13), ("G4", 0.13), ("A4", 0.13), ("B4", 0.13),
    ("C5", 0.13), ("E5", 0.13), ("D5", 0.13), ("C5", 0.13),
    ("A4", 0.13), ("E4", 0.13), ("F4", 0.13), ("G4", 0.13),
    ("A4", 0.13), ("C5", 0.13), ("B4", 0.13), ("G4", 0.13),
]

LOOP_POWER = [
    ("E5", 0.10), ("G5", 0.10), ("A5", 0.10), ("G5", 0.10),
    ("E5", 0.10), ("D5", 0.10), ("E5", 0.10), ("G5", 0.10),
    ("A5", 0.10), ("B5", 0.10), ("A5", 0.10), ("G5", 0.10),
    ("E5", 0.10), ("C5", 0.10), ("D5", 0.10), ("E5", 0.10),
]

music_mode = "intro"
music_step_idx = 0
music_step_timer = 0.0

def trigger_intro_music():
    global music_mode, music_step_idx, music_step_timer
    music_mode = "intro"
    music_step_idx = 0
    music_step_timer = 0.0

def update_arcade_music(dt, powered_up):
    global music_mode, music_step_idx, music_step_timer
    if not audio_enabled or audio_muted:
        return

    if music_mode != "intro":
        desired = "power" if powered_up else "normal"
        if desired != music_mode:
            music_mode = desired
            music_step_idx = 0
            music_step_timer = 0.0

    if music_mode == "intro":
        seq = INTRO_PATTERN
        wave = "square"
        vol = 0.075
    elif music_mode == "power":
        seq = LOOP_POWER
        wave = "square"
        vol = 0.065
    else:
        seq = LOOP_NORMAL
        wave = "triangle"
        vol = 0.08

    if music_step_timer <= 0.0:
        note_name, dur = seq[music_step_idx % len(seq)]
        freq = NOTES.get(note_name, 0.0)
        if freq > 0:
            tone = synth_tone(freq, dur * 0.9, wave, vol)
            if tone:
                tone.play()
        music_step_timer = dur
        music_step_idx += 1
        if music_mode == "intro" and music_step_idx >= len(seq):
            music_mode = "power" if powered_up else "normal"
            music_step_idx = 0
    else:
        music_step_timer = max(0.0, music_step_timer - dt)

# --- WINDOW SETUP ---
WIDTH, HEIGHT = 900, 680
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pac-Man World 2 x Super Mario: GBA Upgraded - 20 Levels")
clock = pygame.time.Clock()

SAVE_FILE = "save_profiles.json"
NUM_PROFILES = 3

# --- SHARED COLORS ---
PAC_YELLOW = (255, 225, 0)
ORANGE = (255, 130, 0)
RED = (225, 45, 45)
WHITE = (255, 255, 255)
BLACK = (20, 20, 25)
CYAN = (0, 235, 255)
GOLD_TOP = (255, 215, 50)
LAVA_RED = (245, 65, 20)
LAVA_GLOW = (255, 175, 35)
MUSHROOM_RED = (220, 35, 45)
STAR_GOLD = (255, 235, 55)
GREEN_1UP = (55, 215, 85)
DOOR_PURPLE = (145, 75, 215)

font_md = pygame.font.SysFont("arial", 20, bold=True)
font_sm = pygame.font.SysFont("arial", 16, bold=True)
font_win = pygame.font.SysFont("arial", 50, bold=True)

# --- 2.5D PROJECTION HELPER ---
def project(x, y, z, cam_x):
    sx = (x - cam_x) * 60 + 330 + (z * 26)
    sy = HEIGHT - 125 - (y * 54) + (z * 22)
    return int(sx), int(sy)

# --- THEME TEMPLATES ---
THEMES = [
    {
        "key": "village",
        "title": "PAC-VILLAGE",
        "sky_top": (45, 135, 235),
        "sky_bot": (135, 205, 250),
        "hill_far": (55, 165, 95),
        "hill_near": (40, 140, 80),
        "plat_style": "grass",
        "move_style": "wood",
        "scenery_a": ("house", (235, 215, 175), (200, 55, 55)),
        "scenery_b": ("tree", None, None),
    },
    {
        "key": "forest",
        "title": "TREEWOOD FOREST",
        "sky_top": (22, 65, 55),
        "sky_bot": (65, 135, 95),
        "hill_far": (25, 85, 50),
        "hill_near": (18, 65, 40),
        "plat_style": "forest",
        "move_style": "wood",
        "scenery_a": ("giant_tree", None, None),
        "scenery_b": ("tree", None, None),
    },
    {
        "key": "bazaar",
        "title": "BAZAAR BASIN",
        "sky_top": (35, 95, 185),
        "sky_bot": (245, 185, 110),
        "hill_far": (185, 125, 65),
        "hill_near": (155, 95, 48),
        "plat_style": "stone",
        "move_style": "carpet",
        "scenery_a": ("stall", (215, 55, 55), (255, 205, 60)),
        "scenery_b": ("pillar", None, None),
    },
    {
        "key": "volcano",
        "title": "MAGMA SUMMIT",
        "sky_top": (45, 18, 28),
        "sky_bot": (185, 55, 25),
        "hill_far": (95, 28, 25),
        "hill_near": (65, 18, 18),
        "plat_style": "volcanic",
        "move_style": "carpet",
        "scenery_a": ("pillar", None, None),
        "scenery_b": ("stall", (195, 40, 30), (255, 140, 20)),
    },
    {
        "key": "frost",
        "title": "GLACIER PEAK",
        "sky_top": (30, 85, 155),
        "sky_bot": (165, 230, 255),
        "hill_far": (110, 175, 225),
        "hill_near": (80, 145, 195),
        "plat_style": "ice",
        "move_style": "wood",
        "scenery_a": ("giant_tree", None, None),
        "scenery_b": ("pillar", None, None),
    },
]

GHOST_COLORS = [
    (235, 45, 45),
    (255, 135, 185),
    (0, 210, 235),
    (255, 165, 35),
]

FRUIT_TYPES = [
    ("cherry", 25),
    ("strawberry", 50),
    ("orange", 75),
    ("apple", 100),
]

# Lava ball entry format:
# [base_x, base_y, z, launch_vel, period, phase, cur_x, cur_y, active]
def make_lava_ball(base_x, base_y, z=0.0, launch_vel=9.2, period=3.2, phase=0.0):
    return [base_x, base_y, z, launch_vel, period, phase, base_x, base_y, False]

# --- LEVEL DEFINITIONS ---
def build_level_1():
    return {
        "name": "LEVEL 1: PAC-VILLAGE",
        "theme": "village",
        "sky_top": (45, 135, 235),
        "sky_bot": (135, 205, 250),
        "hill_far": (55, 165, 95),
        "hill_near": (40, 140, 80),
        "platforms": [
            (0, 0, 0, 15.5, 1.5, 5.0, "grass"),
            (16.8, 0.6, 0, 6.4, 1.5, 4.8, "grass"),
            (24.4, 2.0, 0.2, 8.8, 1.5, 5.0, "grass"),
            (34.4, 2.0, 0, 11.8, 1.0, 4.6, "wood"),
            (47.4, 2.0, 0, 10.5, 1.5, 5.6, "goal"),
        ],
        "moving_platforms": [],
        "lava_pools": [
            (15.5, -1.2, 0, 1.3, 0.5, 4.8),
            (23.2, -1.2, 0, 1.2, 0.5, 4.8),
        ],
        "lava_balls": [
            make_lava_ball(39.8, 2.0, 0.0, launch_vel=8.4, period=3.4, phase=0.0),
        ],
        "scenery": [
            ("house", 2.0, 0, 1.5, (235, 215, 175), (200, 55, 55)),
            ("tree", 8.5, 0, 1.7, None, None),
            ("tree", 1.0, 0, -1.6, None, None),
            ("tree", 18.0, 0.6, 1.5, None, None),
            ("house", 26.5, 2.0, 1.6, (210, 225, 245), (55, 105, 200)),
            ("tree", 50.0, 2.0, 1.8, None, None),
            ("tree", 50.0, 2.0, -1.8, None, None),
        ],
        "crates": [
            [5.5, 0.55, 0, True],
            [6.6, 0.55, 0, True],
            [6.05, 1.6, 0, True],
            [25.0, 2.55, -0.8, True],
            [25.0, 2.55, 0.8, True],
        ],
        "bounce_pads": [(19.5, 0.65, 0)],
        "dots": [
            [3.5, 0.6, 0, False], [4.5, 0.6, 0, False], [10.0, 0.6, 0, False],
            [19.5, 2.6, 0, False], [19.5, 4.0, 0, False],
            [25.0, 2.6, 0.2, False], [29.5, 2.6, 0.2, False],
            [35.8, 2.6, 0, False], [39.8, 2.6, 0, False], [43.5, 2.6, 0, False],
            [48.8, 2.6, 0, False], [51.2, 2.6, 0, False],
        ],
        "fruits": [
            [12.5, 0.7, 0.0, "cherry", 25, False],
            [28.5, 2.7, 0.2, "strawberry", 50, False],
        ],
        "powerups": [
            [8.0, 0.7, 0.0, "mushroom", False],
            [26.5, 2.7, 0.4, "star", False],
        ],
        "hidden_doors": [
            {"x": 31.0, "y": 2.0, "z": -1.1, "dest_x": 48.5, "dest_y": 2.0, "dest_z": 0.0, "bonus_pts": 150, "used": False},
        ],
        "power_pellet": [27.5, 2.7, -0.8, False],
        "ghosts": [
            [37.2, 2.6, 0, 37.2, 1.5, 1, (235, 45, 45), True],
            [49.2, 2.6, 0, 49.2, 1.6, -1, (255, 135, 185), True],
        ],
        "goal_x": 51.2,
        "goal_y": 2.0,
    }

def build_level_2():
    return {
        "name": "LEVEL 2: TREEWOOD FOREST",
        "theme": "forest",
        "sky_top": (22, 65, 55),
        "sky_bot": (65, 135, 95),
        "hill_far": (25, 85, 50),
        "hill_near": (18, 65, 40),
        "platforms": [
            (0, 0, 0, 13.0, 1.5, 5.0, "forest"),
            (14.2, 0.9, 0, 6.4, 1.5, 4.8, "forest"),
            (21.8, 2.4, 0, 8.6, 1.5, 5.0, "forest"),
            (37.2, 2.2, 0, 10.4, 1.2, 4.8, "wood"),
            (48.8, 2.8, 0, 7.0, 1.5, 4.8, "forest"),
            (57.0, 2.8, 0, 10.5, 1.5, 5.6, "goal"),
        ],
        "moving_platforms": [
            [31.2, 2.3, 0, 5.2, 0.8, 3.8, 32.6, 1.8, 2.2, "wood"],
        ],
        "lava_pools": [
            (13.0, -1.0, 0, 1.2, 0.5, 4.8),
            (30.4, -1.0, 0, 6.8, 0.5, 4.8),
        ],
        "lava_balls": [
            make_lava_ball(42.5, 2.2, 0.0, launch_vel=8.8, period=3.2, phase=0.4),
        ],
        "scenery": [
            ("giant_tree", 1.5, 0, 1.8, None, None),
            ("giant_tree", 7.5, 0, 1.8, None, None),
            ("tree", 3.0, 0, -1.7, None, None),
            ("giant_tree", 23.5, 2.4, 1.8, None, None),
            ("tree", 40.0, 2.2, 1.7, None, None),
            ("giant_tree", 51.0, 2.8, 1.8, None, None),
            ("giant_tree", 60.5, 2.8, 1.8, None, None),
        ],
        "crates": [
            [5.0, 0.55, -0.7, True],
            [5.0, 0.55, 0.7, True],
            [22.5, 2.95, 0, True],
            [23.7, 2.95, 0, True],
            [23.1, 4.0, 0, True],
            [50.5, 3.35, 0, True],
        ],
        "bounce_pads": [
            (16.8, 0.95, 0),
            (45.5, 2.25, 0),
        ],
        "dots": [
            [3.0, 0.6, 0, False], [4.0, 0.6, 0, False], [8.5, 0.6, 0, False],
            [16.8, 2.9, 0, False], [16.8, 4.3, 0, False],
            [22.4, 3.0, 0, False], [27.2, 3.0, 0, False],
            [32.5, 2.9, 0, False], [34.2, 2.9, 0, False],
            [39.2, 2.8, 0, False], [42.5, 2.8, 0, False],
            [45.5, 4.3, 0, False],
            [51.5, 3.4, 0, False], [58.8, 3.4, 0, False], [61.2, 3.4, 0, False],
        ],
        "fruits": [
            [15.4, 1.6, 0.0, "strawberry", 50, False],
            [40.8, 2.9, 0.4, "orange", 75, False],
        ],
        "powerups": [
            [6.5, 0.7, 0.0, "1up", False],
            [25.5, 3.1, 0.4, "star", False],
        ],
        "hidden_doors": [
            {"x": 28.0, "y": 2.4, "z": -1.1, "dest_x": 58.0, "dest_y": 2.8, "dest_z": 0.0, "bonus_pts": 200, "used": False},
        ],
        "power_pellet": [24.8, 3.1, -0.9, False],
        "ghosts": [
            [25.5, 3.0, 0.4, 25.5, 1.6, 1, (235, 45, 45), True],
            [39.5, 2.8, 0, 39.5, 1.6, -1, (255, 135, 185), True],
            [59.5, 3.4, 0, 59.5, 1.6, 1, (0, 210, 235), True],
        ],
        "goal_x": 61.2,
        "goal_y": 2.8,
    }

def build_level_3():
    return {
        "name": "LEVEL 3: BAZAAR BASIN",
        "theme": "bazaar",
        "sky_top": (35, 95, 185),
        "sky_bot": (245, 185, 110),
        "hill_far": (185, 125, 65),
        "hill_near": (155, 95, 48),
        "platforms": [
            (0, 0, 0, 12.5, 1.5, 5.0, "stone"),
            (13.8, 1.0, 0, 6.8, 1.5, 4.8, "stone"),
            (28.2, 2.1, 0, 9.2, 1.5, 5.0, "stone"),
            (45.2, 2.6, 0, 8.2, 1.5, 4.8, "wood"),
            (54.6, 2.6, 0, 10.8, 1.5, 5.6, "goal"),
        ],
        "moving_platforms": [
            [21.6, 1.6, 0, 5.2, 0.8, 3.8, 23.0, 1.8, 2.4, "carpet"],
            [38.4, 2.4, 0, 5.2, 0.8, 3.8, 39.8, 1.8, -2.5, "carpet"],
        ],
        "lava_pools": [
            (12.5, -1.0, 0, 1.3, 0.5, 4.8),
            (20.6, -1.0, 0, 7.6, 0.5, 4.8),
            (37.4, -1.0, 0, 7.8, 0.5, 4.8),
        ],
        "lava_balls": [
            make_lava_ball(32.8, 2.1, 0.0, launch_vel=8.8, period=3.1, phase=0.2),
            make_lava_ball(49.2, 2.6, 0.0, launch_vel=9.2, period=3.3, phase=1.5),
        ],
        "scenery": [
            ("stall", 2.2, 0, 1.6, (215, 55, 55), (255, 205, 60)),
            ("pillar", 7.5, 0, -1.7, None, None),
            ("stall", 15.0, 1.0, -1.6, (45, 145, 215), (255, 225, 120)),
            ("pillar", 31.0, 2.1, 1.8, None, None),
            ("stall", 47.5, 2.6, 1.7, (165, 65, 195), (255, 190, 70)),
            ("pillar", 57.5, 2.6, 1.8, None, None),
            ("pillar", 57.5, 2.6, -1.8, None, None),
        ],
        "crates": [
            [5.5, 0.55, 0, True],
            [6.6, 0.55, 0, True],
            [30.0, 2.65, -0.8, True],
            [30.0, 2.65, 0.8, True],
            [30.0, 3.7, 0, True],
            [48.5, 3.15, 0, True],
        ],
        "bounce_pads": [
            (17.8, 1.05, 0),
            (35.4, 2.15, 0),
        ],
        "dots": [
            [2.8, 0.6, 0, False], [4.2, 0.6, 0, False], [8.5, 0.6, 0, False],
            [14.4, 1.6, 0, False], [17.8, 3.2, 0, False], [17.8, 4.6, 0, False],
            [23.2, 2.3, 0, False], [29.4, 2.7, 0, False], [33.6, 2.7, 0, False],
            [35.4, 4.2, 0, False], [40.0, 3.1, 0, False], [47.2, 3.2, 0, False],
            [56.2, 3.2, 0, False], [58.8, 3.2, 0, False], [61.2, 3.2, 0, False],
        ],
        "fruits": [
            [15.4, 1.7, 0.3, "orange", 75, False],
            [46.8, 3.3, -0.3, "apple", 100, False],
        ],
        "powerups": [
            [14.4, 1.7, 0.0, "mushroom", False],
            [33.8, 2.8, 0.4, "star", False],
            [50.4, 3.3, 0.3, "1up", False],
        ],
        "hidden_doors": [
            {"x": 35.8, "y": 2.1, "z": -1.1, "dest_x": 55.8, "dest_y": 2.6, "dest_z": 0.0, "bonus_pts": 250, "used": False},
        ],
        "power_pellet": [31.5, 2.8, -0.9, False],
        "ghosts": [
            [16.0, 1.6, 0, 16.0, 1.5, 1, (235, 45, 45), True],
            [30.5, 2.7, 0.3, 30.5, 1.6, -1, (255, 135, 185), True],
            [47.5, 3.2, 0, 47.5, 1.6, 1, (0, 210, 235), True],
            [59.5, 3.2, 0, 59.5, 1.6, -1, (255, 165, 35), True],
        ],
        "goal_x": 61.2,
        "goal_y": 2.6,
    }

def build_procedural_level(level_num):
    import random
    rnd = random.Random(level_num)
    t = THEMES[(level_num - 1) % len(THEMES)]
    layout = level_num % 6

    goal_x = 70.0

    if layout == 0:
        platforms=[(0,0,0,12,1.5,5,t["plat_style"]),(15,1,0,8,1.5,5,t["plat_style"]),(28,3,0,10,1.5,5,t["plat_style"]),(44,2,0,12,1.5,5,"wood"),(60,2,0,12,1.5,5,"goal")]
    elif layout == 1:
        platforms=[(0,0,0,12,1.5,5,t["plat_style"]),(18,0,0,6,1.5,5,t["plat_style"]),(30,0,0,6,1.5,5,t["plat_style"]),(42,0,0,6,1.5,5,t["plat_style"]),(58,0,0,12,1.5,5,"goal")]
    elif layout == 2:
        platforms=[(0,0,0,12,1.5,5,t["plat_style"]),(15,2,0,7,1.5,5,t["plat_style"]),(26,5,0,7,1.5,5,t["plat_style"]),(37,8,0,7,1.5,5,t["plat_style"]),(52,12,0,12,1.5,5,"goal")]
        goal_x=58
    elif layout == 3:
        platforms=[(0,0,0,12,1.5,5,t["plat_style"]),(60,3,0,12,1.5,5,"goal")]
    
    elif layout == 5:
        platforms=[(0,0,0,14,1.5,5,t["plat_style"]),(16,2,0,10,1.5,5,t["plat_style"]),(28,5,0,10,1.5,5,t["plat_style"]),(40,9,0,10,1.5,5,t["plat_style"]),(52,14,0,10,1.5,5,t["plat_style"]),(64,20,0,14,1.5,5,"goal")]
        goal_x=70

    else:
        platforms=[(0,0,0,11,1.5,5,t["plat_style"])]
        x=14
        for i in range(7):
            platforms.append((x,rnd.randint(0,5),0,rnd.randint(5,10),1.5,5,t["plat_style"]))
            x += rnd.randint(6,10)
        platforms.append((65,3,0,10,1.5,5,"goal"))

    moving_platforms=[]
    if layout in (3,4):
        for i in range(3):
            moving_platforms.append([18+i*12,1+i,0,5.2,0.8,3.8,20+i*12,2.5,rnd.choice([-3.5,-2.5,2.5,3.5]),t["move_style"]])

    dots=[]
    for plat in platforms:
        px, py, pz, pw, ph, pd, style = plat
        if style == "goal":
            continue
        count=max(3,int(pw/2))
        for i in range(count):
            x=px+1+(i*((pw-2)/max(1,count-1)))
            dots.append([x,py+1.0,pz,False])

    fruits=[]
    for i in range(2 + layout):
        fruit_y = 0.7
        for plat in platforms:
            px, py, pz, pw, ph, pd, style = plat
            if px <= 12 + i * 10 <= px + pw:
                fruit_y = py + 0.7
                break
        fruits.append([12+i*10,fruit_y,0,rnd.choice(FRUIT_TYPES)[0],50,False])

    ghosts=[]
    for i in range(3 + (level_num//10)):
        ghosts.append([15+i*12,2,0,15+i*12,2.5,rnd.choice([-1,1]),GHOST_COLORS[i%4],True])

    return {
      "name": f"LEVEL {level_num}: {t['title']}",
      "theme": t["key"],"sky_top": t["sky_top"],"sky_bot": t["sky_bot"],
      "hill_far": t["hill_far"],"hill_near": t["hill_near"],
      "platforms": platforms,
      "moving_platforms": moving_platforms,
      "lava_pools": [],
      "lava_balls": [],
      "scenery": [],
      "crates": [],
      "bounce_pads": [],
      "dots": dots,
      "fruits": fruits,
      "powerups": [[10,1,0,"mushroom",False],[35,2,0,"star",False]],
      "hidden_doors": [],
      "power_pellet": [40,2,0,False],
      "ghosts": ghosts,
      "goal_x": goal_x,
      "goal_y": 2,
    }

TOTAL_LEVELS = 20

def get_level_builder(num):
    if num == 1:
        return build_level_1()
    if num == 2:
        return build_level_2()
    if num == 3:
        return build_level_3()
    return build_procedural_level(num)

# --- SAVE PROFILES ---
def default_profile_data(idx):
    return {
        "name": f"PROFILE {idx}",
        "level": 1,
        "highest_level": 1,
        "score": 0,
        "hp": 4,
        "last_saved": "New",
    }

def load_all_profiles():
    profiles = {str(i): default_profile_data(i) for i in range(1, NUM_PROFILES + 1)}
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            for k, v in raw.get("profiles", {}).items():
                if k in profiles:
                    profiles[k]["level"] = max(1, min(TOTAL_LEVELS, int(v.get("level", 1))))
                    profiles[k]["highest_level"] = max(1, min(TOTAL_LEVELS, int(v.get("highest_level", profiles[k]["level"]))))
                    profiles[k]["score"] = max(0, int(v.get("score", 0)))
                    profiles[k]["hp"] = max(1, min(6, int(v.get("hp", 4))))
                    profiles[k]["last_saved"] = str(v.get("last_saved", "Saved"))
        except (OSError, ValueError, TypeError):
            pass
    return profiles

def persist_profiles():
    payload = {
        "active_profile": active_profile_id,
        "profiles": profiles_data,
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
    except OSError:
        pass

profiles_data = load_all_profiles()
active_profile_id = "1"
if os.path.exists(SAVE_FILE):
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as fh:
            saved_active = str(json.load(fh).get("active_profile", "1"))
            if saved_active in profiles_data:
                active_profile_id = saved_active
    except (OSError, ValueError):
        pass

# --- GAME STATE ---
current_level_num = profiles_data[active_profile_id]["level"]
level = get_level_builder(current_level_num)

player = {
    "x": 1.5, "y": 1.5, "z": 0.0,
    "vy": 0.0,
    "grounded": False,
    "coyote_timer": 0.0,
    "butt_bounce": False,
    "revving": False,
    "rev_charge": 0.0,
    "dash_speed": 0.0,
    "facing": 1,
    "hp": profiles_data[active_profile_id]["hp"],
    "score": profiles_data[active_profile_id]["score"],
    "power_timer": 0.0,
    "star_timer": 0.0,
    "invuln_timer": 0.0,
    "walk_anim": 0.0,
    "level_clear": False,
}

cam_x = 0.0
status_banner_timer = 0.0
status_banner_text = ""

def set_status_banner(msg, duration=2.0):
    global status_banner_timer, status_banner_text
    status_banner_text = msg
    status_banner_timer = duration

def save_current_profile(advance_level=None, announce=False):
    prof = profiles_data[active_profile_id]
    target_lvl = advance_level if advance_level is not None else current_level_num
    prof["level"] = max(1, min(TOTAL_LEVELS, target_lvl))
    prof["highest_level"] = max(prof["highest_level"], current_level_num, prof["level"])
    prof["score"] = player["score"]
    prof["hp"] = max(1, player["hp"]) if player["hp"] > 0 else 4
    prof["last_saved"] = datetime.now().strftime("%H:%M:%S")
    persist_profiles()
    if announce:
        set_status_banner(f"Saved {prof['name']} (Lv.{prof['level']})")

def switch_profile(prof_id):
    global active_profile_id
    if prof_id not in profiles_data:
        return
    save_current_profile(advance_level=current_level_num, announce=False)
    active_profile_id = prof_id
    prof = profiles_data[active_profile_id]
    player["score"] = prof["score"]
    player["hp"] = prof["hp"]
    load_level(prof["level"])
    persist_profiles()
    set_status_banner(f"Loaded {prof['name']} -> Level {prof['level']}")

def reset_active_profile():
    profiles_data[active_profile_id] = default_profile_data(int(active_profile_id))
    prof = profiles_data[active_profile_id]
    player["score"] = prof["score"]
    player["hp"] = prof["hp"]
    load_level(1)
    persist_profiles()
    set_status_banner(f"Reset {prof['name']} to Level 1")

def reset_player():
    player["x"], player["y"], player["z"] = 1.5, 1.5, 0.0
    player["vy"] = 0.0
    player["dash_speed"] = 0.0
    player["butt_bounce"] = False
    player["coyote_timer"] = 0.0

def damage_or_reset():
    if player["star_timer"] > 0 or player["invuln_timer"] > 0:
        return
    play_sfx("hurt")
    player["hp"] = max(0, player["hp"] - 1)
    player["invuln_timer"] = 1.0
    if player["hp"] == 0:
        player["hp"] = 4
        load_level(current_level_num)
        save_current_profile(advance_level=current_level_num, announce=False)
        set_status_banner("Out of HP — Restarted level with 4 HP")
    else:
        reset_player()
        save_current_profile(advance_level=current_level_num, announce=False)

def load_level(num):
    global current_level_num, level, cam_x
    current_level_num = max(1, min(TOTAL_LEVELS, num))
    level = get_level_builder(current_level_num)
    reset_player()
    player["power_timer"] = 0.0
    player["star_timer"] = 0.0
    player["invuln_timer"] = 0.0
    player["level_clear"] = False
    cam_x = 0.0
    trigger_intro_music()

trigger_intro_music()

# --- RENDERING HELPERS ---
def draw_sky_and_bg(cam_x):
    sky_top = level["sky_top"]
    sky_bot = level["sky_bot"]
    for y in range(0, HEIGHT, 4):
        t = y / HEIGHT
        r = int(sky_top[0] * (1 - t) + sky_bot[0] * t)
        g = int(sky_top[1] * (1 - t) + sky_bot[1] * t)
        b = int(sky_top[2] * (1 - t) + sky_bot[2] * t)
        pygame.draw.rect(screen, (r, g, b), (0, y, WIDTH, 4))

    if level["theme"] == "forest":
        for i in range(-1, 14):
            tx = i * 110 - int(cam_x * 16) % 110
            pygame.draw.rect(screen, (20, 55, 42), (tx, 90, 28, HEIGHT - 220))
            pygame.draw.ellipse(screen, (25, 75, 52), (tx - 35, 50, 98, 90))
    elif level["theme"] == "bazaar":
        pygame.draw.circle(screen, (255, 225, 130), (WIDTH - 160, 110), 52)
        for i in range(-1, 10):
            dx = i * 210 - int(cam_x * 10) % 210
            pygame.draw.rect(screen, (175, 115, 65), (dx + 20, HEIGHT - 260, 110, 120))
            pygame.draw.ellipse(screen, (215, 155, 85), (dx + 15, HEIGHT - 295, 120, 75))
    elif level["theme"] == "volcano":
        pygame.draw.circle(screen, (255, 110, 35), (WIDTH - 160, 110), 48)
        for i in range(-1, 10):
            vx = i * 230 - int(cam_x * 10) % 230
            pygame.draw.polygon(screen, (75, 24, 24), [(vx, HEIGHT - 150), (vx + 115, HEIGHT - 310), (vx + 230, HEIGHT - 150)])
    elif level["theme"] == "frost":
        pygame.draw.circle(screen, (220, 245, 255), (WIDTH - 160, 110), 46)
        for i in range(-1, 10):
            mx = i * 220 - int(cam_x * 10) % 220
            pygame.draw.polygon(screen, (145, 205, 240), [(mx, HEIGHT - 150), (mx + 110, HEIGHT - 300), (mx + 220, HEIGHT - 150)])

    for i in range(-1, 10):
        hx = i * 240 - int(cam_x * 12) % 240
        pygame.draw.ellipse(screen, level["hill_far"], (hx - 60, HEIGHT - 280, 340, 220))
        pygame.draw.ellipse(screen, level["hill_near"], (hx + 50, HEIGHT - 230, 300, 190))

    cloud_col = WHITE if level["theme"] in ("village", "frost") else ((165, 215, 190) if level["theme"] == "forest" else (255, 225, 175))
    for i in range(6):
        cx = (i * 260 - int(cam_x * 6)) % (WIDTH + 260) - 130
        cy = 70 + (i % 3) * 35
        pygame.draw.ellipse(screen, (210, 230, 235), (cx, cy + 12, 110, 36))
        pygame.draw.ellipse(screen, cloud_col, (cx + 15, cy, 80, 42))

def draw_3d_box(x, y, z, w, h, d, top_col, front_col, side_col, cam_x):
    p000 = project(x, y, z - d / 2, cam_x)
    p100 = project(x + w, y, z - d / 2, cam_x)
    p101 = project(x + w, y, z + d / 2, cam_x)
    p001 = project(x, y, z + d / 2, cam_x)

    p010 = project(x, y - h, z - d / 2, cam_x)
    p110 = project(x + w, y - h, z - d / 2, cam_x)
    p111 = project(x + w, y - h, z + d / 2, cam_x)
    p011 = project(x, y - h, z + d / 2, cam_x)

    pygame.draw.polygon(screen, front_col, [p001, p101, p111, p011])
    pygame.draw.polygon(screen, side_col, [p100, p101, p111, p110])
    pygame.draw.polygon(screen, top_col, [p000, p100, p101, p001])
    pygame.draw.polygon(screen, BLACK, [p000, p100, p101, p001], 2)

def draw_scenery_item(item, cam_x):
    kind, x, y, z, c1, c2 = item
    if kind == "tree":
        draw_3d_box(x - 0.25, y + 1.8, z, 0.5, 1.8, 0.5, (130, 80, 40), (110, 65, 30), (85, 50, 20), cam_x)
        sx, sy = project(x, y + 2.2, z, cam_x)
        pygame.draw.ellipse(screen, (35, 145, 50), (sx - 35, sy - 18, 70, 38))
        pygame.draw.ellipse(screen, (65, 195, 75), (sx - 28, sy - 25, 56, 30))    
    elif kind == "giant_tree":
        draw_3d_box(x - 0.45, y + 3.2, z, 0.9, 3.2, 0.9, (105, 60, 30), (85, 48, 22), (65, 35, 15), cam_x)
        sx, sy = project(x, y + 3.6, z, cam_x)
        pygame.draw.ellipse(screen, (25, 115, 45), (sx - 72, sy - 38, 144, 76))
        pygame.draw.ellipse(screen, (45, 155, 65), (sx - 56, sy - 46, 112, 60))
    elif kind == "house":
        draw_3d_box(x, y + 2.2, z, 2.8, 2.2, 2.6, c1, c1, (195, 180, 150), cam_x)
        draw_3d_box(x - 0.2, y + 2.7, z, 3.2, 0.5, 3.0, c2, c2, (145, 35, 35), cam_x)
        draw_3d_box(x + 0.3, y + 3.15, z, 2.2, 0.45, 2.0, c2, c2, (145, 35, 35), cam_x)
        dx, dy = project(x + 1.1, y + 1.1, z + 1.32, cam_x)
        pygame.draw.rect(screen, (95, 50, 25), (dx, dy, 22, 42))
    elif kind == "stall":
        draw_3d_box(x - 0.9, y + 1.6, z, 0.22, 1.6, 0.22, (125, 75, 35), (105, 60, 25), (80, 45, 20), cam_x)
        draw_3d_box(x + 0.9, y + 1.6, z, 0.22, 1.6, 0.22, (125, 75, 35), (105, 60, 25), (80, 45, 20), cam_x)
        draw_3d_box(x - 1.1, y + 1.9, z, 2.4, 0.35, 1.6, c1, c1, c2, cam_x)
    elif kind == "pillar":
        draw_3d_box(x - 0.35, y + 2.4, z, 0.7, 2.4, 0.7, (235, 205, 145), (205, 170, 110), (165, 135, 85), cam_x)
        draw_3d_box(x - 0.48, y + 2.65, z, 0.96, 0.25, 0.96, GOLD_TOP, (220, 180, 60), (175, 140, 40), cam_x)

def draw_pacman(cam_x):
    sx, sy = project(player["x"], player["y"] + 0.55, player["z"], cam_x)
    sh_x, sh_y = project(player["x"], player["y"], player["z"], cam_x)
    pygame.draw.ellipse(screen, (15, 20, 15), (sh_x - 30, sh_y - 8, 60, 16))
    pygame.draw.ellipse(screen, (30, 60, 45), (sh_x - 30, sh_y - 8, 60, 16),2,)

    stride = int(math.sin(player["walk_anim"]) * 8)
    pygame.draw.ellipse(screen, RED, (sx - 16 + stride, sy + 14, 18, 12))
    pygame.draw.ellipse(screen, RED, (sx - 2 - stride, sy + 14, 18, 12))

    radius = 32
    body_col = STAR_GOLD if player["star_timer"] > 0 else PAC_YELLOW
    pygame.draw.circle(screen, body_col, (sx, sy), radius)
    pygame.draw.circle(screen, BLACK, (sx, sy), radius, 2)

    mouth_open = abs(math.sin(player["walk_anim"] * 1.2)) * 28 if not player["revving"] else 10
    if mouth_open > 4:
        angle_center = 0 if player["facing"] >= 0 else 180
        a1 = math.radians(angle_center - mouth_open)
        a2 = math.radians(angle_center + mouth_open)
        p1 = (sx, sy)
        p2 = (sx + math.cos(a1) * radius, sy + math.sin(a1) * radius)
        p3 = (sx + math.cos(a2) * radius, sy + math.sin(a2) * radius)
        pygame.draw.polygon(screen, (60, 20, 20), [p1, p2, p3])

    eye_offset = 6 * player["facing"]
    pygame.draw.ellipse(screen, BLACK, (sx + eye_offset - 4, sy - 14, 6, 10))
    pygame.draw.ellipse(screen, BLACK, (sx + eye_offset + 5, sy - 14, 6, 10))

    pygame.draw.circle(screen, ORANGE, (sx - 25, sy + 8), 10)
    pygame.draw.circle(screen, ORANGE, (sx + 25, sy + 8), 10)

    if player["star_timer"] > 0:
        pygame.draw.circle(screen, STAR_GOLD, (sx, sy), radius + 9, 3)
    elif player["revving"] or abs(player["dash_speed"]) > 2:
        pygame.draw.circle(screen, CYAN, (sx, sy), radius + 6, 3)

# --- MAIN GAME LOOP ---
running = True
while running:
    dt = clock.tick(60) / 1000.0
    ticks = pygame.time.get_ticks() / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_current_profile(advance_level=current_level_num, announce=False)
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_m:
                audio_muted = not audio_muted
                set_status_banner("Music Muted" if audio_muted else "Music Unmuted")
            elif event.key in (pygame.K_1, pygame.K_F1):
                switch_profile("1")
            elif event.key in (pygame.K_2, pygame.K_F2):
                switch_profile("2")
            elif event.key in (pygame.K_3, pygame.K_F3):
                switch_profile("3")
            elif event.key == pygame.K_F5:
                save_current_profile(advance_level=current_level_num, announce=True)
            elif event.key == pygame.K_F9:
                reset_active_profile()
            elif event.key == pygame.K_SPACE and (player["grounded"] or player["coyote_timer"] > 0) and not player["revving"]:
                player["vy"] = 14.5
                player["grounded"] = False
                player["coyote_timer"] = 0.0
                play_sfx("jump")
            elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT) and not player["grounded"] and not player["butt_bounce"]:
                player["butt_bounce"] = True
                player["vy"] = -20.0
            elif event.key == pygame.K_r:
                load_level(current_level_num)
            elif event.key == pygame.K_n and player["level_clear"]:
                next_lvl = (current_level_num % TOTAL_LEVELS) + 1
                load_level(next_lvl)
                save_current_profile(advance_level=next_lvl, announce=False)

    keys = pygame.key.get_pressed()
    in_x = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
    in_z = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])

    # Rev-Roll Charge & Dash
    if keys[pygame.K_e] and player["grounded"]:
        player["revving"] = True
        player["rev_charge"] = min(player["rev_charge"] + dt * 28, 23.0)
        player["walk_anim"] += dt * 35
        if in_x != 0:
            player["facing"] = 1 if in_x > 0 else -1
    else:
        if player["revving"]:
            player["dash_speed"] = player["rev_charge"] * player["facing"]
            player["revving"] = False
            player["rev_charge"] = 0.0
            if abs(player["dash_speed"]) > 4.0:
                play_sfx("jump")

    if abs(player["dash_speed"]) > 0.5:
        player["x"] += player["dash_speed"] * dt
        player["dash_speed"] *= (1 - dt * 3.8)
        player["walk_anim"] += dt * 30
    elif not player["revving"]:
        if in_x != 0:
            player["facing"] = 1 if in_x > 0 else -1
            player["x"] += in_x * 8.4 * dt
            player["walk_anim"] += dt * 18
        if in_z != 0:
            player["z"] = max(-1.5, min(1.5, player["z"] + in_z * 6.8 * dt))
            player["walk_anim"] += dt * 18

    # Update Moving Platforms
    mp_deltas = []
    for mp in level["moving_platforms"]:
        old_x = mp[0]
        mp[0] += mp[8] * dt
        if abs(mp[0] - mp[6]) > mp[7]:
            mp[8] *= -1
        mp_deltas.append(mp[0] - old_x)

    # Update Lava Balls (Shoot Up From Ground & Fall Back Down)
    ball_grav = 18.0
    for lb in level["lava_balls"]:
        base_x, base_y, lz, launch_vel, period, phase = lb[0], lb[1], lb[2], lb[3], lb[4], lb[5]
        cycle_t = (ticks + phase) % period
        flight_t = max(0.0, cycle_t - 0.65)  # Brief ground telegraph before launch
        ball_y = base_y + launch_vel * flight_t - 0.5 * ball_grav * (flight_t ** 2)
        lb[6] = base_x
        if ball_y > base_y + 0.05:
            lb[7] = ball_y
            lb[8] = True
            if abs(player["x"] - lb[6]) < 0.38 and abs(player["z"] - lz) < 0.65 and abs(player["y"] + 0.35 - lb[7]) < 0.38:
                damage_or_reset()
        else:
            lb[7] = base_y
            lb[8] = False

    # Gravity & Platform Collision
    if player["grounded"]:
        player["dash_speed"] *= 0.85
    prev_y = player["y"]
    grav = 45.0 if player["butt_bounce"] else 23.0
    player["vy"] -= grav * dt
    player["y"] += player["vy"] * dt
    was_grounded = player["grounded"]
    player["grounded"] = False
    

    # Static Platforms
    for px, py, pz, pw, ph, pd, style in level["platforms"]:
        if px - 0.75 <= player["x"] <= px + pw + 0.75 and abs(player["z"] - pz) <= pd / 2 + 0.75:
            if (
    player["vy"] <= 0
    and prev_y >= py
    and player["y"] <= py + 0.60
):
                player["y"] = py
                player["vy"] = 0.0
                player["grounded"] = True
                player["butt_bounce"] = False

    # Moving Platforms (Carries Pac-Man smoothly)
    for idx, mp in enumerate(level["moving_platforms"]):
        px, py, pz, pw, ph, pd = mp[0], mp[1], mp[2], mp[3], mp[4], mp[5]
        if px - 0.75 <= player["x"] <= px + pw + 0.75 and abs(player["z"] - pz) <= pd / 2 + 0.75:
            if (
    player["vy"] <= 0
    and prev_y >= py
    and player["y"] <= py + 0.60
):
                player["y"] = py
                player["vy"] = 0.0
                player["grounded"] = True
                player["butt_bounce"] = False
                player["x"] += mp_deltas[idx]

    if player["grounded"]:
        player["coyote_timer"] = 0.14
    elif was_grounded:
        player["coyote_timer"] = 0.14
    else:
        player["coyote_timer"] = max(0.0, player["coyote_timer"] - dt)

    # Lava Pool Collision
    for lx, ly, lz, lw, lh, ld in level["lava_pools"]:
        if lx - 0.3 <= player["x"] <= lx + lw + 0.3 and abs(player["z"] - lz) <= ld / 2 + 0.4:
            if player["y"] <= ly + 0.65:
                if player["star_timer"] > 0:
                    player["vy"] = 12.0
                    player["butt_bounce"] = False
                    play_sfx("bounce")
                else:
                    damage_or_reset()

    # Fall Reset
    if player["y"] < -6.0:
        reset_player()

    # Bounce Pads
    for bx, by, bz in level["bounce_pads"]:
        if abs(player["x"] - bx) < 1.25 and abs(player["z"] - bz) < 1.25 and abs(player["y"] - by) < 0.85:
            player["vy"] = 16.5
            player["grounded"] = False
            player["butt_bounce"] = False
            play_sfx("bounce")

    # Hidden Doors (Warp + Bonus Points)
    for hd in level["hidden_doors"]:
        if not hd["used"]:
            if abs(player["x"] - hd["x"]) < 1.15 and abs(player["z"] - hd["z"]) < 1.25 and abs(player["y"] - hd["y"]) < 1.2:
                hd["used"] = True
                player["x"] = hd["dest_x"]
                player["y"] = hd["dest_y"]
                player["z"] = hd["dest_z"]
                player["vy"] = 0.0
                player["score"] += hd["bonus_pts"]
                play_sfx("warp")

    # Smash Crates
    for c in level["crates"]:
        if c[3]:
            if abs(player["x"] - c[0]) < 1.05 and abs(player["z"] - c[2]) < 1.05 and abs(player["y"] - c[1]) < 1.15:
                if player["butt_bounce"] or abs(player["dash_speed"]) > 4.0 or player["star_timer"] > 0:
                    c[3] = False
                    player["score"] += 1
                    play_sfx("crate")
                    if player["butt_bounce"]:
                        player["vy"] = 9.5

    # Collect Pac-Dots
    for d in level["dots"]:
        if not d[3]:
            if abs(player["x"] - d[0]) < 1.15 and abs(player["z"] - d[2]) < 1.15 and abs(player["y"] + 0.5 - d[1]) < 1.25:
                d[3] = True
                player["score"] += 1
                play_sfx("dot")

    # Collect Bonus Fruit
    for f in level["fruits"]:
        if not f[5]:
            if abs(player["x"] - f[0]) < 1.25 and abs(player["z"] - f[2]) < 1.25 and abs(player["y"] + 0.5 - f[1]) < 1.35:
                f[5] = True
                player["score"] += f[4]
                play_sfx("fruit")

    # Collect Mario Power-Ups (Mushroom, Star, 1-Up)
    for pu in level["powerups"]:
        if not pu[4]:
            if abs(player["x"] - pu[0]) < 1.25 and abs(player["z"] - pu[2]) < 1.25 and abs(player["y"] + 0.5 - pu[1]) < 1.35:
                pu[4] = True
                play_sfx("powerup")
                if pu[3] == "mushroom":
                    player["hp"] = min(6, player["hp"] + 1)
                    player["score"] += 100
                elif pu[3] == "star":
                    player["star_timer"] = 7.0
                    player["score"] += 150
                elif pu[3] == "1up":
                    player["hp"] = min(6, player["hp"] + 1)
                    player["score"] += 200

    # Power Pellet
    pp = level["power_pellet"]
    if not pp[3]:
        if abs(player["x"] - pp[0]) < 1.25 and abs(player["z"] - pp[2]) < 1.25 and abs(player["y"] + 0.5 - pp[1]) < 1.35:
            pp[3] = True
            player["power_timer"] = 8.0
            play_sfx("powerup")
    if player["power_timer"] > 0:
        player["power_timer"] = max(0.0, player["power_timer"] - dt)
    if player["star_timer"] > 0:
        player["star_timer"] = max(0.0, player["star_timer"] - dt)
    if player["invuln_timer"] > 0:
        player["invuln_timer"] = max(0.0, player["invuln_timer"] - dt)
    if status_banner_timer > 0:
        status_banner_timer = max(0.0, status_banner_timer - dt)

    update_arcade_music(dt, player["power_timer"] > 0 or player["star_timer"] > 0)

    # Ghost Patrol & Combat
    for g in level["ghosts"]:
        if not g[7]:
            continue
        g[0] += g[5] * 1.55 * dt
        if abs(g[0] - g[3]) > g[4]:
            g[5] *= -1
        if abs(player["x"] - g[0]) < 1.15 and abs(player["z"] - g[2]) < 1.15 and abs(player["y"] - g[1]) < 1.25:
            if player["power_timer"] > 0 or player["star_timer"] > 0 or player["butt_bounce"] or abs(player["dash_speed"]) > 5.0:
                g[7] = False
                player["vy"] = 10.5
                player["score"] += 5
                play_sfx("fruit")
            else:
                damage_or_reset()

    # Check Goal Archway (requires all Pac-Dots and the Power Pellet to be collected)
    all_dots_collected = all(d[3] for d in level["dots"])
    all_pellets_collected = all_dots_collected and pp[3]
    if all_pellets_collected and player["x"] >= level["goal_x"] - 0.6 and player["y"] >= level["goal_y"] - 0.5:
        if not player["level_clear"]:
            player["level_clear"] = True
            play_sfx("clear")
            next_lvl = (current_level_num % TOTAL_LEVELS) + 1
            save_current_profile(advance_level=next_lvl, announce=True)

    # Smooth Camera Tracking
    cam_x += (player["x"] - 3.5 - cam_x) * min(1.0, dt * 4.2)
    
    # --- RENDER SCENE ---
    draw_sky_and_bg(cam_x)

    # Draw Lava Pools
    for lx, ly, lz, lw, lh, ld in level["lava_pools"]:
        glow_shift = int(math.sin(ticks * 5.0) * 15)
        top_c = (255, min(255, 165 + glow_shift), 30)
        draw_3d_box(lx, ly, lz, lw, lh, ld, top_c, LAVA_RED, (150, 25, 10), cam_x)

    # Draw Static Platforms
    for px, py, pz, pw, ph, pd, style in level["platforms"]:
        if style == "grass":
            draw_3d_box(px, py, pz, pw, ph, pd, (80, 215, 90), (145, 90, 45), (110, 65, 30), cam_x)
        elif style == "forest":
            draw_3d_box(px, py, pz, pw, ph, pd, (45, 165, 75), (95, 65, 40), (70, 45, 25), cam_x)
        elif style == "stone":
            draw_3d_box(px, py, pz, pw, ph, pd, (225, 185, 115), (175, 125, 70), (135, 95, 52), cam_x)
        elif style == "volcanic":
            draw_3d_box(px, py, pz, pw, ph, pd, (215, 75, 30), (75, 35, 35), (50, 22, 22), cam_x)
        elif style == "ice":
            draw_3d_box(px, py, pz, pw, ph, pd, (165, 235, 255), (95, 175, 225), (65, 130, 180), cam_x)
        elif style == "wood":
            draw_3d_box(px, py, pz, pw, ph, pd, (195, 140, 75), (140, 90, 40), (110, 65, 30), cam_x)
        elif style == "goal":
            draw_3d_box(px, py, pz, pw, ph, pd, GOLD_TOP, (105, 115, 135), (75, 85, 100), cam_x)

    # Draw Moving Platforms
    for mp in level["moving_platforms"]:
        if mp[9] == "carpet":
            draw_3d_box(mp[0], mp[1], mp[2], mp[3], mp[4], mp[5], (195, 45, 65), (155, 30, 50), GOLD_TOP, cam_x)
        else:
            draw_3d_box(mp[0], mp[1], mp[2], mp[3], mp[4], mp[5], (215, 155, 80), (150, 95, 40), (115, 70, 28), cam_x)

    # Draw Scenery
    for item in level["scenery"]:
        draw_scenery_item(item, cam_x)

    # Draw Hidden Doors
    for hd in level["hidden_doors"]:
        if not hd["used"]:
            hx, hy = project(hd["x"], hd["y"] + 0.7, hd["z"], cam_x)
            shimmer = int(abs(math.sin(ticks * 4.0)) * 60)
            door_col = (min(255, DOOR_PURPLE[0] + shimmer), min(255, DOOR_PURPLE[1] + shimmer // 2), 235)
            pygame.draw.rect(screen, door_col, (hx - 14, hy - 22, 28, 36), border_radius=4)
            pygame.draw.rect(screen, GOLD_TOP, (hx - 14, hy - 22, 28, 36), 2, border_radius=4)
            pygame.draw.circle(screen, GOLD_TOP, (hx + 8, hy - 4), 3)

    # Draw Goal Archway
    gx_arch = level["goal_x"] + 0.2
    gy_arch = level["goal_y"] + 3.2
    draw_3d_box(gx_arch, gy_arch, -1.6, 0.5, 3.2, 0.5, ORANGE, ORANGE, (180, 85, 0), cam_x)
    draw_3d_box(gx_arch, gy_arch, 1.6, 0.5, 3.2, 0.5, ORANGE, ORANGE, (180, 85, 0), cam_x)
    draw_3d_box(gx_arch - 0.2, gy_arch + 0.6, 0.0, 0.8, 0.6, 3.8, RED, RED, (160, 25, 25), cam_x)

    # Draw Bounce Pads
    for bx, by, bz in level["bounce_pads"]:
        pad_top = (255, 90, 120) if level["theme"] == "forest" else GOLD_TOP
        draw_3d_box(bx - 0.7, by + 0.25, bz, 1.4, 0.25, 1.4, pad_top, RED, (160, 25, 25), cam_x)

    # Draw Lava Balls & Ground Vent Markers
    for lb in level["lava_balls"]:
        base_x, base_y, lz = lb[0], lb[1], lb[2]
        vx, vy = project(base_x, base_y + 0.03, lz, cam_x)
        pygame.draw.ellipse(screen, (95, 30, 20), (vx - 16, vy - 5, 32, 10))
        pygame.draw.ellipse(screen, LAVA_GLOW, (vx - 16, vy - 5, 32, 10), 2)
        if lb[8]:
            bx_s, by_s = project(lb[6], lb[7] + 0.25, lz, cam_x)
            pygame.draw.circle(screen, LAVA_RED, (bx_s, by_s), 13)
            pygame.draw.circle(screen, LAVA_GLOW, (bx_s, by_s), 8)
            pygame.draw.circle(screen, BLACK, (bx_s, by_s), 13, 2)

    # Draw Crates
    for c in level["crates"]:
        if c[3]:
            draw_3d_box(c[0] - 0.45, c[1] + 0.45, c[2], 0.9, 0.9, 0.9, (230, 170, 85), (195, 135, 55), (150, 95, 35), cam_x)

    # Draw Pac-Dots
    for d in level["dots"]:
        if not d[3]:
            dx, dy = project(d[0], d[1], d[2], cam_x)
            pygame.draw.circle(screen, (35, 35, 35), (dx + 3, dy + 3), 8)
            pygame.draw.circle(screen, GOLD_TOP, (dx, dy), 8)
            pygame.draw.circle(screen, BLACK, (dx, dy), 8, 1)

    # Draw Bonus Fruit
    for f in level["fruits"]:
        if not f[5]:
            fx, fy = project(f[0], f[1], f[2], cam_x)
            if f[3] == "cherry":
                pygame.draw.circle(screen, RED, (fx - 5, fy + 2), 6)
                pygame.draw.circle(screen, RED, (fx + 5, fy + 2), 6)
                pygame.draw.line(screen, (40, 160, 50), (fx - 5, fy - 2), (fx + 1, fy - 11), 2)
                pygame.draw.line(screen, (40, 160, 50), (fx + 5, fy - 2), (fx + 1, fy - 11), 2)
            elif f[3] == "strawberry":
                pygame.draw.polygon(screen, RED, [(fx - 8, fy - 5), (fx + 8, fy - 5), (fx, fy + 9)])
                pygame.draw.rect(screen, (50, 180, 60), (fx - 6, fy - 8, 12, 4))
            else:
                fruit_col = ORANGE if f[3] == "orange" else (210, 40, 55)
                pygame.draw.circle(screen, fruit_col, (fx, fy), 8)
                pygame.draw.circle(screen, BLACK, (fx, fy), 8, 1)
                pygame.draw.rect(screen, (50, 175, 60), (fx - 2, fy - 11, 4, 4))

    # Draw Mario Power-Ups
    for pu in level["powerups"]:
        if not pu[4]:
            px_s, py_s = project(pu[0], pu[1], pu[2], cam_x)
            if pu[3] == "mushroom":
                pygame.draw.rect(screen, (250, 230, 195), (px_s - 6, py_s + 2, 12, 9))
                pygame.draw.circle(screen, MUSHROOM_RED, (px_s, py_s - 2), 11)
                pygame.draw.circle(screen, WHITE, (px_s - 4, py_s - 5), 3)
                pygame.draw.circle(screen, WHITE, (px_s + 5, py_s - 3), 3)
            elif pu[3] == "star":
                pts = []
                for k in range(10):
                    ang = math.radians(k * 36 - 90 + ticks * 120)
                    r = 13 if k % 2 == 0 else 6
                    pts.append((px_s + math.cos(ang) * r, py_s + math.sin(ang) * r))
                pygame.draw.polygon(screen, STAR_GOLD, pts)
                pygame.draw.polygon(screen, BLACK, pts, 1)
            elif pu[3] == "1up":
                pygame.draw.rect(screen, (240, 250, 235), (px_s - 6, py_s + 2, 12, 9))
                pygame.draw.circle(screen, GREEN_1UP, (px_s, py_s - 2), 11)
                pygame.draw.circle(screen, WHITE, (px_s - 4, py_s - 4), 3)
                pygame.draw.circle(screen, WHITE, (px_s + 4, py_s - 4), 3)

    # Draw Power Pellet
    if not pp[3]:
        ppx, ppy = project(pp[0], pp[1], pp[2], cam_x)
        pulse = int(math.sin(pygame.time.get_ticks() * 0.01) * 3)
        pygame.draw.circle(screen, CYAN, (ppx, ppy), 14 + pulse)
        pygame.draw.circle(screen, WHITE, (ppx - 3, ppy - 3), 4)

    # Draw Ghosts
    for g in level["ghosts"]:
        if g[7]:
            float_offset = math.sin(ticks * 4 + g[0]) * 4 
            gx, gy = project(g[0],
                g[1] + 0.6 + (float_offset / 25),
                g[2],
                cam_x,
            )
            col = (40, 85, 245) if player["power_timer"] > 0 else g[6]
            pygame.draw.circle(screen, col, (gx, gy - 6), 20)
            pygame.draw.rect(screen, col, (gx - 20, gy - 6, 40, 22))
            pygame.draw.circle(screen, BLACK, (gx, gy - 6), 20, 2)
            pygame.draw.circle(screen, WHITE, (gx - 7, gy - 8), 5)
            pygame.draw.circle(screen, WHITE, (gx + 7, gy - 8), 5)
            pygame.draw.circle(screen, (20, 50, 200), (gx - 6, gy - 8), 2)
            pygame.draw.circle(screen, (20, 50, 200), (gx + 8, gy - 8), 2)

    # Draw Pac-Man
    draw_pacman(cam_x)

    # --- HUD ---
    prof = profiles_data[active_profile_id]
    remaining_dots = sum(1 for d in level["dots"] if not d[3])
    remaining_pellets = remaining_dots + (0 if pp[3] else 1)
    remaining_fruits = sum(1 for f in level["fruits"] if not f[5])
    audio_label = "OFF" if not audio_enabled else ("MUTED" if audio_muted else "ON")
    pygame.draw.rect(screen, (20, 30, 50), (14, 14, 370, 192), border_radius=8)
    screen.blit(font_md.render(level["name"], True, WHITE), (24, 20))
    screen.blit(font_md.render(f"SCORE: {player['score']}", True, GOLD_TOP), (24, 46))
    screen.blit(font_md.render(f"LIFE: {'O ' * player['hp']}", True, ORANGE), (24, 72))
    screen.blit(font_sm.render(f"PELLETS LEFT: {remaining_pellets}", True, CYAN if remaining_pellets == 0 else WHITE), (24, 100))
    screen.blit(font_sm.render(f"FRUIT LEFT: {remaining_fruits}", True, GOLD_TOP if remaining_fruits == 0 else WHITE), (24, 124))
    screen.blit(font_sm.render(f"{prof['name']} | MAX LVL: {prof['highest_level']}", True, GREEN_1UP), (24, 150))
    screen.blit(font_sm.render(f"AUDIO: {audio_label} (M to Toggle)", True, CYAN if audio_label == "ON" else WHITE), (24, 174))

    if player["star_timer"] > 0:
        screen.blit(font_md.render(f"STAR POWER: {player['star_timer']:.1f}s", True, STAR_GOLD), (400, 24))
    elif player["power_timer"] > 0:
        screen.blit(font_md.render(f"POWER PELLET: {player['power_timer']:.1f}s", True, CYAN), (400, 24))

    if status_banner_timer > 0:
        ban_surf = font_sm.render(status_banner_text, True, WHITE)
        pygame.draw.rect(screen, (20, 35, 55), (WIDTH - ban_surf.get_width() - 34, 18, ban_surf.get_width() + 20, 32), border_radius=6)
        screen.blit(ban_surf, (WIDTH - ban_surf.get_width() - 24, 25))

    if player["level_clear"]:
        win_surf = font_win.render(f"{level['name']} CLEAR!", True, GOLD_TOP)
        next_lvl_num = (current_level_num % TOTAL_LEVELS) + 1
        next_prompt = f"Press N for Level {next_lvl_num} | R to Replay"
        sub_surf = font_md.render(next_prompt, True, WHITE)
        pygame.draw.rect(screen, (15, 25, 40), (WIDTH // 2 - win_surf.get_width() // 2 - 20, HEIGHT // 2 - 55, win_surf.get_width() + 40, 125), border_radius=12)
        screen.blit(win_surf, (WIDTH // 2 - win_surf.get_width() // 2, HEIGHT // 2 - 42))
        screen.blit(sub_surf, (WIDTH // 2 - sub_surf.get_width() // 2, HEIGHT // 2 + 22))

    ctrl_text = font_sm.render("WASD/Arrows: Move | SPACE: Jump | SHIFT: Bounce | E: Rev-Roll | M: Audio | 1-3: Profile", True, WHITE)
    pygame.draw.rect(screen, (20, 30, 50), (0, HEIGHT - 32, WIDTH, 32))
    screen.blit(ctrl_text, (16, HEIGHT - 24))

    pygame.display.flip()

pygame.quit()
sys.exit()