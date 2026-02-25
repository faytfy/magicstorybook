"""
✨ Magic Storybook — Full Application
=====================================
Features:
  - CLIP vision model detects what Ethan drew
  - Whisper multilingual speech recognition
  - Auto language detection (English / Mandarin)
  - "Cheese!" or "茄子" trigger words
  - Qwen 2.5 7B story generation in both languages
  - Safety layer (prompt engineering + blocklist)
  - Approach C procedural animation (mood-based colors + particles)
  - Piper TTS for English / Edge TTS for Mandarin
  - Shutter sound + polaroid flash effect
  - Ethan is always the hero

Architecture:
  [Camera]  →  [CLIP]       →  object_name
  [Mic]     →  [Whisper]    →  language + trigger detection
                               ↓
                          [Qwen 2.5 7B]   →  story text
                               ↓
                          [Safety Check]  →  safe story
                               ↓
              ┌────────────────┴──────────────────┐
         [Animation]                          [TTS Engine]
     mood → colors/particles              Piper or Edge TTS
              └────────────────┬──────────────────┘
                               ↓
                         TV / Monitor
"""

# ============================================================
# IMPORTS
# ============================================================
# Standard Python libraries (built-in, no installation needed)
import os
import sys
import json
import time
import queue
import random
import threading
import subprocess
from pathlib import Path

# Third-party libraries (installed via pip)
import cv2                          # Camera capture and display
import clip                         # Vision model (CLIP)
import torch                        # GPU computation framework
import numpy as np                  # Numerical operations
import requests                     # HTTP calls to Ollama API
import sounddevice as sd            # Microphone audio capture
import whisper                      # Multilingual speech recognition
from PIL import Image               # Image format conversion
from PIL import ImageDraw, ImageFont  # Chinese text rendering

# ============================================================
# CONFIGURATION
# ============================================================
# All settings in one place — easy to adjust without
# hunting through the code.

CONFIG = {
    # --- Models ---
    "clip_model": "ViT-B/32",           # Vision model variant
    "whisper_model": "small",           # Whisper size (small = ~150MB, fast enough)
    "ollama_model": "qwen2.5:7b",       # Story generation model
    "piper_voice": "en_US-lessac-medium",  # English TTS voice

    # --- Audio ---
    "sample_rate": 16000,               # Hz — standard for speech recognition
    "audio_chunk_duration": 3,          # Seconds of audio per recognition chunk
    "trigger_words_english": ["cheese"],
    "trigger_words_mandarin": ["茄子", "茄子"],  # qiézi = eggplant (Taiwanese photo word)

    # --- Story ---
    "child_name": "Ethan",
    "child_name_mandarin": "楊嶼晴",    # Ethan's Mandarin name
    "story_temperature": 0.8,           # Creativity level
    "story_max_tokens": 250,

    # --- Safety blocklist ---
    # These words trigger story regeneration
    "blocked_words": [
        "death", "die", "kill", "blood", "weapon", "violence",
        "hurt", "pain", "scary", "frightening", "terrible",
        "horrible", "nightmare", "danger", "attack", "fight",
        "dead", "monster", "evil", "curse", "dark magic"
    ],

    # --- Display ---
    "window_name": "✨ Magic Storybook ✨",
    "display_width": 1280,
    "display_height": 720,

    # --- Paths ---
    "shutter_sound": "shutter.wav",
    "vosk_model_path": "vosk-model-small-en-us-0.15",
    "temp_audio_english": "/tmp/story_en.wav",
    "temp_audio_mandarin": "/tmp/story_zh.wav",
    "temp_announce": "/tmp/announce.wav",
}

# ============================================================
# THINGS KIDS DRAW
# ============================================================
# CLIP compares the drawing against these text descriptions
# and picks the closest match. Add more as you like.

THINGS_KIDS_DRAW = [
    "a drawing of a dragon",
    "a drawing of a house",
    "a drawing of a cat",
    "a drawing of a dog",
    "a drawing of a person",
    "a drawing of the sun",
    "a drawing of a tree",
    "a drawing of a car",
    "a drawing of a bird",
    "a drawing of a flower",
    "a drawing of a robot",
    "a drawing of a castle",
    "a drawing of a fish",
    "a drawing of a dinosaur",
    "a drawing of a princess",
    "a drawing of a spaceship",
    "a drawing of a rainbow",
    "a drawing of a butterfly",
    "a drawing of a train",
    "a drawing of a elephant",
    "a drawing of a lion",
    "a drawing of a superhero",
    "a drawing of a rocket",
    "a drawing of a heart",
    "a drawing of a star",
    "a drawing of a boat",
]

# ============================================================
# MOOD COLOR PALETTES
# ============================================================
# Each mood maps to a color palette used in the animation.
# Colors are in BGR format (Blue, Green, Red) because
# OpenCV uses BGR instead of the more common RGB.
# Why OpenCV uses BGR: historical reasons from early camera
# hardware — it's quirky but you get used to it.

MOOD_PALETTES = {
    "magical": {
        "bg_start": (180, 100, 255),    # Soft purple
        "bg_end":   (255, 200, 150),    # Warm peach
        "particles": [
            (255, 255, 150),             # Pale yellow stars
            (200, 150, 255),             # Lavender sparkles
            (150, 255, 200),             # Mint green
        ],
        "speed": 1.0,
    },
    "adventure": {
        "bg_start": (200, 150, 50),     # Deep blue
        "bg_end":   (50, 200, 100),     # Forest green
        "particles": [
            (255, 200, 50),              # Golden
            (100, 255, 255),             # Cyan
            (255, 255, 255),             # White
        ],
        "speed": 1.5,
    },
    "happy": {
        "bg_start": (100, 220, 255),    # Sky blue
        "bg_end":   (150, 255, 200),    # Mint
        "particles": [
            (50, 200, 255),              # Orange
            (100, 255, 150),             # Lime green
            (200, 100, 255),             # Pink
            (255, 255, 100),             # Yellow
        ],
        "speed": 1.2,
    },
    "wonder": {
        "bg_start": (255, 180, 100),    # Teal
        "bg_end":   (200, 255, 200),    # Pale green
        "particles": [
            (255, 255, 200),             # Cream
            (180, 255, 255),             # Light yellow
            (255, 200, 255),             # Pale pink
        ],
        "speed": 0.8,
    },
    "celebration": {
        "bg_start": (50, 150, 255),     # Bright orange
        "bg_end":   (200, 50, 255),     # Hot pink
        "particles": [
            (255, 50, 50),               # Red confetti
            (50, 255, 50),               # Green confetti
            (50, 50, 255),               # Blue confetti
            (255, 255, 50),              # Yellow confetti
            (255, 50, 255),              # Magenta confetti
        ],
        "speed": 2.0,
    },
}

# Maps keywords in story text to mood names
MOOD_KEYWORDS = {
    "magical":     ["magic", "magical", "sparkle", "glow", "enchanted",
                    "wizard", "fairy", "spell", "wish", "wonder",
                    "魔法", "神奇", "閃光", "仙女"],
    "adventure":   ["brave", "adventure", "journey", "quest", "explore",
                    "dragon", "castle", "sword", "hero", "discovered",
                    "勇敢", "冒險", "旅程", "探索", "英雄"],
    "happy":       ["happy", "joy", "laugh", "smile", "friend", "love",
                    "hug", "warm", "sunshine", "delicious", "fun",
                    "快樂", "開心", "笑", "朋友", "愛"],
    "wonder":      ["sky", "star", "moon", "cloud", "rainbow", "dream",
                    "beautiful", "amazing", "incredible", "soared",
                    "天空", "星星", "月亮", "彩虹", "美麗"],
    "celebration": ["celebrate", "party", "hooray", "victory", "proud",
                    "won", "treasure", "reward", "finally", "happily",
                    "慶祝", "派對", "勝利", "驕傲", "寶藏"],
}


# ============================================================
# PARTICLE SYSTEM
# ============================================================
# Particles are the floating dots/sparkles in the animation.
# Each particle has a position, velocity, size, color, and
# lifetime. Every frame we update their positions and draw them.

class Particle:
    """
    A single floating particle in the animation.
    Think of it like a soap bubble — it floats upward,
    slowly fades, then disappears.
    """
    def __init__(self, width, height, color, speed_multiplier=1.0):
        # Random starting position anywhere on screen
        self.x = random.uniform(0, width)
        self.y = random.uniform(0, height)

        # Velocity — how fast it moves each frame
        # Negative y = moving upward (screen coords go top-down)
        self.vx = random.uniform(-0.5, 0.5) * speed_multiplier
        self.vy = random.uniform(-2.0, -0.5) * speed_multiplier

        # Visual properties
        self.color = color
        self.size = random.randint(3, 10)
        self.shape = random.choice(["circle", "star", "square"])

        # Lifetime — how long before it fades out
        self.lifetime = random.uniform(0.5, 1.0)  # 0.0 = new, 1.0 = ready to die
        self.decay_rate = random.uniform(0.003, 0.008)  # How fast it fades

        self.width = width
        self.height = height

    def update(self):
        """Move the particle and age it."""
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= self.decay_rate

        # Slight upward acceleration (like a bubble rising)
        self.vy -= 0.02

        # Wrap around screen edges so particles keep appearing
        if self.x < 0:
            self.x = self.width
        elif self.x > self.width:
            self.x = 0
        if self.y < -20:
            self.y = self.height + 20

    def is_alive(self):
        return self.lifetime > 0

    def draw(self, frame):
        """Draw this particle onto the frame."""
        # Fade based on lifetime — older particles are more transparent
        alpha = max(0.0, self.lifetime)
        x, y = int(self.x), int(self.y)

        # Blend color with background for transparency effect
        blended_color = tuple(int(c * alpha) for c in self.color)

        if self.shape == "circle":
            cv2.circle(frame, (x, y), self.size, blended_color, -1)
        elif self.shape == "square":
            half = self.size // 2
            cv2.rectangle(frame, (x-half, y-half),
                         (x+half, y+half), blended_color, -1)
        elif self.shape == "star":
            # Draw a simple 4-point star using lines
            cv2.line(frame, (x-self.size, y), (x+self.size, y),
                    blended_color, 2)
            cv2.line(frame, (x, y-self.size), (x, y+self.size),
                    blended_color, 2)


# ============================================================
# ANIMATION ENGINE
# ============================================================

# CJK-capable font path (Noto Sans CJK comes with Ubuntu/JetPack)
CJK_FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

def put_text_unicode(frame, text, pos, font_size=32, color=(240, 230, 210), shadow=True):
    """
    Draw text on an OpenCV frame using PIL — supports Chinese/Unicode.
    cv2.putText only supports ASCII and renders Chinese as '??'.
    This converts frame → PIL → draw text → back to numpy array.
    """
    try:
        font = ImageFont.truetype(CJK_FONT_PATH, font_size)
    except Exception:
        font = ImageFont.load_default()

    # Convert OpenCV BGR to PIL RGB
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(frame_rgb)
    draw = ImageDraw.Draw(pil_img)

    x, y = pos
    # Draw shadow first
    if shadow:
        draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0))
    # Draw main text
    draw.text((x, y), text, font=font, fill=color)

    # Convert back to OpenCV BGR
    result = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    # Copy result back into the original frame (in-place)
    frame[:] = result[:]


class AnimationEngine:
    """
    Manages the procedural background animation.

    Approach C: mood-based color gradients + floating particles.
    No AI image generation — everything is mathematical.

    The animation runs in its own thread so it doesn't block
    the main application logic.
    """

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.current_mood = "magical"
        self.target_mood = "magical"
        self.particles = []
        self.max_particles = 80
        self.frame_count = 0

        # Mood transition
        # We smoothly blend between moods rather than snapping
        self.transition_progress = 1.0  # 1.0 = fully in current mood
        self.transition_speed = 0.02

        # Story display
        self.current_sentence = ""
        self.sentence_display_time = 0
        self.show_sentence = False

        # State flags
        self.is_active = False          # Whether to show animation
        self.show_ready_screen = True   # Show "Say cheese!" prompt
        self.show_polaroid = False      # Show captured photo
        self.polaroid_frame = None

    def set_mood(self, mood_name):
        """Smoothly transition to a new mood."""
        if mood_name in MOOD_PALETTES and mood_name != self.current_mood:
            self.target_mood = mood_name
            self.transition_progress = 0.0

    def detect_mood_from_text(self, text):
        """
        Look at story text and determine the dominant mood.
        Returns the mood name with the most keyword matches.
        """
        text_lower = text.lower()
        mood_scores = {mood: 0 for mood in MOOD_KEYWORDS}

        for mood, keywords in MOOD_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    mood_scores[mood] += 1

        # Return highest scoring mood, default to magical
        best_mood = max(mood_scores, key=mood_scores.get)
        if mood_scores[best_mood] == 0:
            return "magical"  # Default mood
        return best_mood

    def show_story_sentence(self, sentence):
        """Display a sentence on screen during the animation."""
        self.current_sentence = sentence
        self.show_sentence = True
        self.sentence_display_time = time.time()

        # Detect mood from this sentence
        mood = self.detect_mood_from_text(sentence)
        self.set_mood(mood)

    def _interpolate_color(self, color1, color2, t):
        """
        Blend two colors together.
        t=0 means all color1, t=1 means all color2.
        This is how smooth transitions work.
        """
        return tuple(int(c1 + (c2 - c1) * t)
                    for c1, c2 in zip(color1, color2))

    def _draw_gradient_background(self, frame, palette):
        """
        Draw a vertical gradient background.
        Top of screen = bg_start color
        Bottom of screen = bg_end color
        Each row is a blend between the two.
        """
        for y in range(self.height):
            t = y / self.height  # 0.0 at top, 1.0 at bottom
            color = self._interpolate_color(
                palette["bg_start"],
                palette["bg_end"],
                t
            )
            cv2.line(frame, (0, y), (self.width, y), color, 1)

    def _spawn_particles(self, palette):
        """Add new particles if we're below max count."""
        while len(self.particles) < self.max_particles:
            color = random.choice(palette["particles"])
            speed = palette["speed"]
            self.particles.append(
                Particle(self.width, self.height, color, speed)
            )

    def _draw_story_text(self, frame):
        """
        Display the current story sentence on screen.
        Uses PIL for text rendering to support Chinese characters.
        cv2.putText only supports ASCII and shows '??' for Chinese.
        """
        if not self.show_sentence or not self.current_sentence:
            return

        # Fade out after 8 seconds
        elapsed = time.time() - self.sentence_display_time
        if elapsed > 8.0:
            self.show_sentence = False
            return

        # Calculate alpha (fade out in last 2 seconds)
        alpha = 1.0 - max(0, (elapsed - 6.0) / 2.0)

        # Word wrap — split into lines of ~20 chars for Chinese, ~40 for English
        text = self.current_sentence
        is_chinese = any('\u4e00' <= c <= '\u9fff' for c in text)
        max_chars = 20 if is_chinese else 40
        font_size = 36

        words = text.split() if not is_chinese else list(text)
        lines = []
        current_line = ""
        for word in words:
            sep = "" if is_chinese else " "
            if len(current_line) + len(word) <= max_chars:
                current_line += (sep if current_line else "") + word
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)

        # Draw semi-transparent text box
        text_box_height = len(lines) * (font_size + 12) + 30
        text_box_y = self.height - text_box_height - 40
        overlay = frame.copy()
        cv2.rectangle(overlay, (40, text_box_y),
                     (self.width - 40, text_box_y + text_box_height),
                     (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5 * alpha, frame, 1 - 0.5 * alpha, 0, frame)

        # Draw each line using PIL (supports Chinese)
        for i, line in enumerate(lines):
            y_pos = text_box_y + 20 + i * (font_size + 12)
            text_color = tuple(int(c * alpha) for c in (240, 230, 210))
            put_text_unicode(frame, line, (50, y_pos),
                           font_size=font_size, color=text_color, shadow=True)

    def _draw_ready_screen(self, frame):
        """Show the 'Say cheese!' prompt when idle."""
        # Animated pulsing circle in center
        pulse = abs(np.sin(self.frame_count * 0.05))
        radius = int(80 + pulse * 20)

        cv2.circle(frame,
                  (self.width // 2, self.height // 2 - 50),
                  radius,
                  (200, 200, 255),
                  3)

        # Microphone icon (simple representation)
        cx, cy = self.width // 2, self.height // 2 - 50
        cv2.rectangle(frame, (cx-15, cy-30), (cx+15, cy+20),
                     (200, 200, 255), -1)
        cv2.ellipse(frame, (cx, cy+20), (25, 15),
                   0, 0, 180, (200, 200, 255), -1)
        cv2.line(frame, (cx, cy+35), (cx, cy+50),
                (200, 200, 255), 3)
        cv2.line(frame, (cx-15, cy+50), (cx+15, cy+50),
                (200, 200, 255), 3)

        # Instructions
        instructions_en = "Hold up your drawing!"
        instructions_trigger = "Press SPACE for English  |  Press M for Mandarin"

        # Center the text
        (w1, _), _ = cv2.getTextSize(instructions_en,
                                     cv2.FONT_HERSHEY_DUPLEX, 0.9, 2)
        (w2, _), _ = cv2.getTextSize(instructions_trigger,
                                     cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)

        cv2.putText(frame, instructions_en,
                   ((self.width - w1) // 2, self.height // 2 + 60),
                   cv2.FONT_HERSHEY_DUPLEX,
                   0.9, (255, 255, 255), 2)

        cv2.putText(frame, instructions_trigger,
                   ((self.width - w2) // 2, self.height // 2 + 100),
                   cv2.FONT_HERSHEY_SIMPLEX,
                   0.65, (220, 220, 255), 2)

    def render_frame(self):
        """
        Render one animation frame and return it.
        Called ~30 times per second by the display loop.
        """
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)

        # Handle mood transition
        if self.transition_progress < 1.0:
            self.transition_progress = min(
                1.0,
                self.transition_progress + self.transition_speed
            )
            if self.transition_progress >= 1.0:
                self.current_mood = self.target_mood

        # Get current palette (blend if transitioning)
        current_palette = MOOD_PALETTES[self.current_mood]

        if self.transition_progress < 1.0:
            target_palette = MOOD_PALETTES[self.target_mood]
            t = self.transition_progress
            # Blend the two palettes
            blended_palette = {
                "bg_start": self._interpolate_color(
                    current_palette["bg_start"],
                    target_palette["bg_start"], t),
                "bg_end": self._interpolate_color(
                    current_palette["bg_end"],
                    target_palette["bg_end"], t),
                "particles": target_palette["particles"],
                "speed": current_palette["speed"] + (
                    target_palette["speed"] - current_palette["speed"]) * t,
            }
        else:
            blended_palette = current_palette

        # Draw gradient background
        self._draw_gradient_background(frame, blended_palette)

        # Show polaroid if we just captured a photo
        if self.show_polaroid and self.polaroid_frame is not None:
            self._draw_polaroid(frame)
        elif self.show_ready_screen:
            self._draw_ready_screen(frame)

        # Spawn and update particles
        self._spawn_particles(blended_palette)
        self.particles = [p for p in self.particles if p.is_alive()]
        for particle in self.particles:
            particle.update()
            particle.draw(frame)

        # Draw story text on top of everything
        self._draw_story_text(frame)

        self.frame_count += 1
        return frame

    def _draw_polaroid(self, frame):
        """
        Draw the captured photo as a polaroid in the center
        of the animation background.
        """
        if self.polaroid_frame is None:
            return

        # Scale photo to fit nicely on screen
        photo_w = self.width // 2
        photo_h = int(photo_w * self.polaroid_frame.shape[0]
                     / self.polaroid_frame.shape[1])
        resized = cv2.resize(self.polaroid_frame, (photo_w, photo_h))

        # White polaroid border
        border = 15
        bottom_border = 50
        polaroid_w = photo_w + border * 2
        polaroid_h = photo_h + border + bottom_border

        # Center position
        px = (self.width - polaroid_w) // 2
        py = (self.height - polaroid_h) // 2

        # Draw white polaroid background
        cv2.rectangle(frame,
                     (px, py),
                     (px + polaroid_w, py + polaroid_h),
                     (245, 245, 245), -1)

        # Slight shadow
        cv2.rectangle(frame,
                     (px + 5, py + 5),
                     (px + polaroid_w + 5, py + polaroid_h + 5),
                     (150, 150, 150), -1)
        cv2.rectangle(frame,
                     (px, py),
                     (px + polaroid_w, py + polaroid_h),
                     (245, 245, 245), -1)

        # Place photo inside polaroid
        frame[py + border:py + border + photo_h,
              px + border:px + border + photo_w] = resized

        # "Creating your story..." text at bottom of polaroid
        text = "Creating your story..."
        (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        tx = px + (polaroid_w - tw) // 2
        ty = py + polaroid_h - 18
        cv2.putText(frame, text, (tx, ty),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)

    def flash_white(self, frame):
        """Return a white frame for the camera flash effect."""
        return np.ones((self.height, self.width, 3), dtype=np.uint8) * 255


# ============================================================
# SAFETY LAYER
# ============================================================

def is_story_safe(story_text):
    """
    Two-level safety check:
    Level 1: Blocklist — fast check for banned words
    Level 2: LLM judge — ask Qwen if the story is child-appropriate

    Returns (is_safe: bool, reason: str)
    """
    # Level 1 — Blocklist check
    story_lower = story_text.lower()
    for word in CONFIG["blocked_words"]:
        if word in story_lower:
            return False, f"Blocked word found: '{word}'"

    # Level 2 — LLM as safety judge
    # We use temperature=0 for deterministic safety checks
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": CONFIG["ollama_model"],
                "prompt": f"""Is this story completely safe and appropriate 
                for a 4-year-old child? No scary content, violence, or 
                anything inappropriate?
                Story: {story_text}
                Answer only YES or NO.""",
                "stream": False,
                "options": {"temperature": 0.0, "max_tokens": 5}
            },
            timeout=10
        )
        answer = response.json()["response"].strip().upper()
        if "NO" in answer:
            return False, "LLM safety judge flagged content"
    except Exception:
        # If safety check fails, be conservative and allow
        # (we already have prompt engineering as primary protection)
        pass

    return True, "safe"


# ============================================================
# LANGUAGE DETECTION
# ============================================================

def detect_language(transcribed_text):
    """
    Detect whether transcribed text is English or Mandarin
    by checking what fraction of characters are Chinese.

    Chinese Unicode range: 0x4E00 to 0x9FFF
    This range covers all common Traditional and Simplified characters.
    """
    if not transcribed_text.strip():
        return "english"

    chinese_chars = sum(
        1 for char in transcribed_text
        if '\u4e00' <= char <= '\u9fff'
    )

    total_meaningful = len([c for c in transcribed_text
                           if c.strip() and c.isalpha()])

    if total_meaningful == 0:
        return "english"

    chinese_ratio = chinese_chars / total_meaningful

    return "mandarin" if chinese_ratio > 0.3 else "english"


def check_trigger_word(transcribed_text):
    """
    Check if a trigger word was spoken.
    Returns (triggered: bool, language: str)
    """
    text_lower = transcribed_text.lower().strip()
    language = detect_language(transcribed_text)

    # Check English triggers
    for trigger in CONFIG["trigger_words_english"]:
        if trigger in text_lower:
            return True, "english"

    # Check Mandarin triggers
    for trigger in CONFIG["trigger_words_mandarin"]:
        if trigger in transcribed_text:
            return True, "mandarin"

    return False, language


# ============================================================
# VISION MODEL
# ============================================================

class VisionModel:
    """
    Wraps CLIP for drawing analysis.
    CLIP works by comparing an image against text descriptions
    and returning similarity scores.
    """

    def __init__(self):
        print("📷 Loading vision model (CLIP)...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"   Using device: {self.device}")

        self.model, self.preprocess = clip.load(
            CONFIG["clip_model"],
            device=self.device
        )

        # Pre-encode all text descriptions once at startup
        # This is faster than encoding them every time we analyze
        self.text_tokens = clip.tokenize(THINGS_KIDS_DRAW).to(self.device)
        with torch.no_grad():
            self.text_features = self.model.encode_text(self.text_tokens)
            self.text_features /= self.text_features.norm(dim=-1, keepdim=True)

        print("   ✅ Vision model ready!")

    def analyze(self, image_frame):
        """
        Analyze a camera frame and return what was drawn.
        Returns (object_name: str, confidence: float)
        """
        pil_image = Image.fromarray(
            cv2.cvtColor(image_frame, cv2.COLOR_BGR2RGB)
        )
        image_tensor = self.preprocess(pil_image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            image_features = self.model.encode_image(image_tensor)
            image_features /= image_features.norm(dim=-1, keepdim=True)
            similarity = (100.0 * image_features @ self.text_features.T)
            similarity = similarity.softmax(dim=-1)

        best_idx = similarity[0].argmax().item()
        confidence = similarity[0][best_idx].item()
        description = THINGS_KIDS_DRAW[best_idx]

        # Clean up description to just the object name
        object_name = (description
                      .replace("a drawing of a ", "")
                      .replace("a drawing of an ", "")
                      .replace("a drawing of ", ""))

        return object_name, confidence


# ============================================================
# SPEECH RECOGNITION
# ============================================================

class SpeechRecognizer:
    """
    Uses Whisper for multilingual speech recognition.
    Whisper handles both English and Mandarin in one model.

    Runs in a background thread, continuously listening.
    When a trigger word is detected, puts a message in the queue.
    """

    def __init__(self, trigger_queue):
        print("🎤 Loading speech recognition model (Whisper)...")
        self.model = whisper.load_model(CONFIG["whisper_model"])
        self.trigger_queue = trigger_queue
        self.is_running = False
        print("   ✅ Speech model ready!")

    def _record_chunk(self):
        """Record a short audio chunk from the microphone."""
        duration = CONFIG["audio_chunk_duration"]
        sample_rate = CONFIG["sample_rate"]
        samples = int(duration * sample_rate)

        audio = sd.rec(
            samples,
            samplerate=sample_rate,
            channels=1,
            dtype=np.float32
        )
        sd.wait()  # Wait until recording is done
        return audio.flatten()

    def listen_loop(self):
        """
        Main listening loop — runs in background thread.
        Continuously records chunks and transcribes them.
        """
        self.is_running = True
        print("🎤 Listening... say '3, 2, 1, Cheese!' or '3, 2, 1, 茄子!'")

        while self.is_running:
            try:
                # Record audio chunk
                audio_chunk = self._record_chunk()

                # Transcribe with Whisper
                # Whisper automatically detects the language
                result = self.model.transcribe(
                    audio_chunk,
                    language=None,      # Auto-detect language
                    task="transcribe",
                    fp16=torch.cuda.is_available()
                )

                transcribed = result.get("text", "").strip()

                if transcribed:
                    print(f"   Heard: '{transcribed}'")

                    # Check for trigger word
                    triggered, language = check_trigger_word(transcribed)

                    if triggered:
                        print(f"   🧀 Trigger detected! Language: {language}")
                        self.trigger_queue.put({
                            "type": "trigger",
                            "language": language,
                            "text": transcribed
                        })

            except Exception as e:
                print(f"   Speech recognition error: {e}")
                time.sleep(0.5)

    def start(self):
        thread = threading.Thread(target=self.listen_loop, daemon=True)
        thread.start()
        return thread

    def stop(self):
        self.is_running = False


# ============================================================
# STORY GENERATOR
# ============================================================

class StoryGenerator:
    """
    Uses Qwen 2.5 7B (via Ollama) to generate stories.
    Single model handles both English and Mandarin.
    Includes safety checking with automatic retry.
    """

    def generate(self, object_name, language="english", max_retries=3):
        """
        Generate a safe, age-appropriate story.
        Retries up to max_retries times if safety check fails.
        """
        for attempt in range(max_retries):
            story = self._call_ollama(object_name, language)

            if story:
                safe, reason = is_story_safe(story)
                if safe:
                    return story
                else:
                    print(f"   ⚠️  Safety check failed (attempt {attempt+1}): {reason}")
                    print(f"   Regenerating story...")

        # Fallback story if all attempts fail
        return self._fallback_story(object_name, language)

    def _call_ollama(self, object_name, language):
        """Make the actual API call to Ollama."""
        prompt = self._build_prompt(object_name, language)

        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": CONFIG["ollama_model"],
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": CONFIG["story_temperature"],
                        "num_predict": CONFIG["story_max_tokens"],
                    }
                },
                timeout=60
            )
            return response.json().get("response", "").strip()

        except Exception as e:
            print(f"   Ollama error: {e}")
            return None

    def _build_prompt(self, object_name, language):
        """
        Build the story prompt.
        Safety instructions are embedded in the prompt itself
        (Level 2 safety — prompt engineering).
        """
        name = CONFIG["child_name"]
        name_zh = CONFIG["child_name_mandarin"]

        if language == "english":
            return f"""Write a magical 4-sentence children's story for a 4-year-old boy named {name}.

The story is about: {object_name}
{name} is the brave and kind hero of the story.

You MUST follow these rules:
- Use only gentle, positive, age-appropriate language
- No violence, danger, scary moments, or sad content
- No death, injury, weapons, or frightening creatures
- Keep sentences short and simple (4-year-old vocabulary)
- Make it warm, funny, and magical
- Start exactly with: "Once upon a time, a brave boy named {name}..."
- End with {name} feeling proud, happy, and loved

Write only the story, nothing else."""

        elif language == "mandarin":
            return f"""請用繁體中文為一個四歲的小男孩寫一個四句話的魔法故事。

小男孩的名字叫{name_zh}（{name}）。
故事主題是：{object_name}
{name_zh}是故事中勇敢善良的主角。

你必須遵守以下規則：
- 只使用溫柔、正面、適合兒童的語言
- 沒有暴力、危險、恐怖或悲傷的內容
- 沒有死亡、受傷、武器或嚇人的東西
- 句子要短，用四歲小孩能理解的詞語
- 故事要溫暖、有趣、充滿魔法
- 以「從前從前，有一個勇敢的小男孩叫{name_zh}...」開頭
- 以{name_zh}感到驕傲、快樂和被愛結束

只寫故事本身，不要其他內容。"""

    def _fallback_story(self, object_name, language):
        """Safe hardcoded fallback if generation fails."""
        name = CONFIG["child_name"]
        name_zh = CONFIG["child_name_mandarin"]

        if language == "english":
            return (f"Once upon a time, a brave boy named {name} "
                   f"discovered a magical {object_name} that could grant wishes. "
                   f"{name} wished for everyone to be happy, and the whole world "
                   f"filled with rainbows and laughter. "
                   f"The magical {object_name} gave {name} a big sparkly hug. "
                   f"And {name} went home the happiest, proudest boy in the whole wide world!")
        else:
            return (f"從前從前，有一個勇敢的小男孩叫{name_zh}，"
                   f"他發現了一個神奇的{object_name}。"
                   f"{name_zh}許了一個讓所有人都快樂的願望，"
                   f"整個世界都充滿了彩虹和笑聲。"
                   f"神奇的{object_name}給了{name_zh}一個大大的擁抱，"
                   f"{name_zh}成為了全世界最快樂、最驕傲的小男孩！")

    def split_into_sentences(self, story_text, language="english"):
        """
        Split story into sentences for synchronized display.
        Each sentence gets its own animation mood.
        """
        if language == "mandarin":
            # Chinese sentence delimiters
            import re
            sentences = re.split(r'[。！？]', story_text)
        else:
            import re
            sentences = re.split(r'(?<=[.!?])\s+', story_text)

        # Clean and filter empty sentences
        return [s.strip() for s in sentences if s.strip()]


# ============================================================
# TEXT TO SPEECH
# ============================================================

class TTSEngine:
    """
    Handles text-to-speech for both languages.
    English: Piper TTS (fully offline)
    Mandarin: Edge TTS (Microsoft, requires internet for TTS only)
    """

    def speak(self, text, language="english"):
        """Speak text in the appropriate language."""
        if language == "english":
            self._speak_english(text)
        else:
            self._speak_mandarin(text)

    def _speak_english(self, text):
        """Piper TTS — fully offline English speech.
        Uses piper-tts Python module (pip install piper-tts==1.4.1).
        """
        try:
            from piper import PiperVoice
            import wave
            voice_model = str(Path.home() / "piper" / "voices" / "en_US-lessac-medium.onnx")
            voice = PiperVoice.load(voice_model)
            with wave.open(CONFIG["temp_audio_english"], "wb") as wav_file:
                voice.synthesize_wav(text, wav_file)
            subprocess.run(["paplay", CONFIG["temp_audio_english"]], check=True)
        except Exception as e:
            print(f"   English TTS error: {e}")

    def _speak_mandarin(self, text):
        """
        Edge TTS — Microsoft cloud TTS for Mandarin.
        Uses zh-TW voice (Traditional Chinese / Taiwan).
        Edge TTS outputs MP3, not WAV.
        """
        try:
            import asyncio
            import edge_tts
            import os

            mp3_path = "/tmp/story_zh.mp3"

            async def _generate():
                communicate = edge_tts.Communicate(
                    text,
                    voice="zh-TW-HsiaoChenNeural"
                )
                await communicate.save(mp3_path)

            asyncio.run(_generate())

            file_size = os.path.getsize(mp3_path)
            print(f"   Mandarin audio generated: {file_size} bytes")
            if file_size < 100:
                raise Exception(f"Audio file too small ({file_size} bytes)")

            subprocess.run(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", mp3_path],
                check=True
            )

        except Exception as e:
            print(f"   Mandarin TTS error: {e}")
            print(f"   Text was: {text[:50]}")

    def announce(self, text, language="english"):
        """Speak a short announcement (countdown, etc.).
        Always uses Piper (fast, offline) regardless of language
        to avoid Edge TTS network latency during countdown.
        """
        self._speak_english(text)


# ============================================================
# SHUTTER SOUND
# ============================================================

def generate_shutter_sound():
    """Generate shutter.wav if it doesn't exist."""
    if Path(CONFIG["shutter_sound"]).exists():
        return

    print("🔧 Generating shutter sound...")
    try:
        import numpy as np
        from scipy.io import wavfile

        sample_rate = 44100
        click_duration = 0.04
        click_samples = int(sample_rate * click_duration)
        click = np.random.uniform(-1, 1, click_samples)
        click_envelope = np.linspace(1.0, 0.0, click_samples)
        click = click * click_envelope * 0.8

        silence = np.zeros(int(sample_rate * 0.02))

        clunk_duration = 0.06
        clunk_samples = int(sample_rate * clunk_duration)
        clunk = np.random.uniform(-1, 1, clunk_samples)
        clunk = np.convolve(clunk, np.ones(5)/5, mode='same')
        clunk_envelope = np.linspace(0.8, 0.0, clunk_samples)
        clunk = clunk * clunk_envelope * 0.5

        shutter = np.concatenate([click, silence, clunk])
        shutter_int16 = (shutter * 32767).astype(np.int16)
        wavfile.write(CONFIG["shutter_sound"], sample_rate, shutter_int16)
        print("   ✅ shutter.wav created!")

    except ImportError:
        print("   scipy not installed, skipping shutter sound generation")


def play_shutter_sound():
    """Play the shutter click sound."""
    if Path(CONFIG["shutter_sound"]).exists():
        subprocess.Popen(["paplay", CONFIG["shutter_sound"]])


# ============================================================
# COUNTDOWN
# ============================================================

def do_countdown(tts, language, animation_engine, camera):
    """
    Speak the countdown, capture frame, play shutter + flash.
    Returns (success: bool, frame: np.ndarray)
    """
    # Countdown numbers
    if language == "english":
        tts.announce("3", language)
        time.sleep(0.7)
        tts.announce("2", language)
        time.sleep(0.7)
        tts.announce("1", language)
        time.sleep(0.7)
        tts.announce("Cheese!", language)
    else:
        tts.announce("三", language)
        time.sleep(0.7)
        tts.announce("二", language)
        time.sleep(0.7)
        tts.announce("一", language)
        time.sleep(0.7)
        tts.announce("茄子！", language)

    time.sleep(0.3)

    # Capture frame
    success, frame = camera.read()

    if success:
        # Play shutter sound + flash simultaneously
        threading.Thread(target=play_shutter_sound, daemon=True).start()

        # Show flash frames
        for _ in range(6):  # ~200ms of white flash
            flash = animation_engine.flash_white(frame)
            cv2.imshow(CONFIG["window_name"], flash)
            cv2.waitKey(30)

        # Show polaroid
        animation_engine.polaroid_frame = frame.copy()
        animation_engine.show_polaroid = True
        animation_engine.show_ready_screen = False

    return success, frame


# ============================================================
# MAIN APPLICATION
# ============================================================

def main():
    print("\n" + "="*50)
    print("  ✨ Magic Storybook — Starting Up ✨")
    print("="*50 + "\n")

    # Generate shutter sound if needed
    generate_shutter_sound()

    # Initialize all components
    vision = VisionModel()

    print("📖 Loading story generator (Qwen 2.5 7B via Ollama)...")
    print("   (Make sure Ollama is running: 'ollama serve')")
    story_gen = StoryGenerator()
    tts = TTSEngine()

    # Communication queue no longer needed - using direct threading
    # trigger_queue = queue.Queue()

    # Speech recognizer disabled (no microphone) — using keyboard trigger instead
    # speech = SpeechRecognizer(trigger_queue)

    # Animation engine
    animation = AnimationEngine(
        CONFIG["display_width"],
        CONFIG["display_height"]
    )

    # Open camera
    print("📷 Opening camera...")
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        print("❌ Error: Could not open camera")
        sys.exit(1)

    # Set up display window
    cv2.namedWindow(CONFIG["window_name"], cv2.WINDOW_NORMAL)
    cv2.resizeWindow(CONFIG["window_name"],
                    CONFIG["display_width"],
                    CONFIG["display_height"])

    # Start speech recognition in background
    # speech.start()  # disabled — using keyboard trigger instead

    print("\n✨ Magic Storybook is ready!")
    print(f"   Press SPACE for English story")
    print(f"   Press M for Mandarin story")
    print(f"   Press Q to quit\n")

    is_processing = False
    processing_thread = None

    # ---- MAIN LOOP ----
    while True:

        # Get camera frame
        camera_success, camera_frame = camera.read()

        # Render animation frame
        anim_frame = animation.render_frame()

        # When showing ready screen, blend camera feed into corner
        if animation.show_ready_screen and camera_success:
            preview_w = CONFIG["display_width"] // 4
            preview_h = CONFIG["display_height"] // 4
            preview = cv2.resize(camera_frame, (preview_w, preview_h))
            preview = cv2.copyMakeBorder(
                preview, 3, 3, 3, 3,
                cv2.BORDER_CONSTANT,
                value=(255, 255, 255)
            )
            px = CONFIG["display_width"] - preview_w - 25
            py = 20
            anim_frame[py:py+preview.shape[0],
                       px:px+preview.shape[1]] = preview

        # Display the frame
        cv2.imshow(CONFIG["window_name"], anim_frame)

        # Check for key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("\n👋 Goodbye!")
            break

        # Spacebar triggers English, 'm' triggers Mandarin
        if (key == ord(' ') or key == ord('m')) and not is_processing:
            language = "english" if key == ord(' ') else "mandarin"
            is_processing = True

            # Capture current frame immediately
            _, photo_frame = camera.read()

            # Run all heavy processing in background thread
            def process_story(photo_frame, language):
                print(f"\n🎯 Processing in language: {language}")

                # Announce and countdown (audio only, no blocking display)
                if language == "english":
                    tts.announce("3", language); time.sleep(0.7)
                    tts.announce("2", language); time.sleep(0.7)
                    tts.announce("1", language); time.sleep(0.7)
                    tts.announce("Snap!", language)
                else:
                    tts.announce("3", language); time.sleep(0.7)
                    tts.announce("2", language); time.sleep(0.7)
                    tts.announce("1", language); time.sleep(0.7)
                    tts.announce("Snap!", language)

                time.sleep(0.3)

                # Flash effect
                play_shutter_sound()
                animation.polaroid_frame = photo_frame.copy()
                animation.show_polaroid = True
                animation.show_ready_screen = False

                # Analyze drawing
                print("🔍 Analyzing drawing...")
                object_name, confidence = vision.analyze(photo_frame)
                print(f"   Detected: {object_name} ({confidence:.1%} confidence)")

                # Generate story
                print("📖 Generating story...")
                story = story_gen.generate(object_name, language)
                print(f"\n   Story:\n{story}\n")

                sentences = story_gen.split_into_sentences(story, language)
                animation.show_polaroid = False

                # Speak story sentence by sentence
                print("🔊 Telling the story...")
                for sentence in sentences:
                    animation.show_story_sentence(sentence)
                    tts.speak(sentence, language)
                    time.sleep(0.5)

                # Celebration
                animation.set_mood("celebration")
                time.sleep(3.0)

                # Back to ready
                animation.show_ready_screen = True
                animation.set_mood("magical")
                print("\n✨ Ready for the next drawing!")
                print("   Press SPACE for English, M for Mandarin")

                nonlocal is_processing
                is_processing = False

            processing_thread = threading.Thread(
                target=process_story,
                args=(photo_frame, language),
                daemon=True
            )
            processing_thread.start()

    # Cleanup
    # speech.stop()
    camera.release()
    cv2.destroyAllWindows()
    print("Goodbye! 再見!")


if __name__ == "__main__":
    main()
