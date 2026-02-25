"""
Magic Storybook — Component Tests
===================================
Run this BEFORE running the full app to verify
each component works on your Orin.

Usage:
    python test_components.py

Tests each piece independently so you can identify
exactly which component has an issue if something fails.
"""

import sys
import time

def print_test(name):
    print(f"\n{'='*40}")
    print(f"  Testing: {name}")
    print('='*40)

def print_pass(msg=""):
    print(f"  ✅ PASS {msg}")

def print_fail(msg=""):
    print(f"  ❌ FAIL {msg}")

def print_skip(msg=""):
    print(f"  ⏭️  SKIP {msg}")


# ============================================================
# TEST 1: GPU availability
# ============================================================
print_test("GPU (CUDA)")
try:
    import torch
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1e9
        print_pass(f"GPU: {gpu_name} ({gpu_mem:.1f} GB)")
    else:
        print("  ⚠️  No GPU found — will use CPU (slower but works)")
except ImportError:
    print_fail("PyTorch not installed. Run: pip install torch")

# ============================================================
# TEST 2: Camera
# ============================================================
print_test("Camera (OpenCV)")
try:
    import cv2
    cap = cv2.VideoCapture(0)
    if cap.isOpened():
        ret, frame = cap.read()
        cap.release()
        if ret:
            h, w = frame.shape[:2]
            print_pass(f"Camera working, resolution: {w}x{h}")
        else:
            print_fail("Camera opened but could not read frame")
    else:
        print_fail("Camera not found. Check USB webcam connection.")
except ImportError:
    print_fail("OpenCV not installed. Run: pip install opencv-python")

# ============================================================
# TEST 3: Microphone
# ============================================================
print_test("Microphone (SoundDevice)")
try:
    import sounddevice as sd
    import numpy as np

    print("  Recording 1 second of audio...")
    audio = sd.rec(16000, samplerate=16000, channels=1, dtype=np.float32)
    sd.wait()

    volume = np.abs(audio).mean()
    if volume > 0.0001:
        print_pass(f"Microphone working (volume level: {volume:.4f})")
    else:
        print("  ⚠️  Microphone detected but very quiet — check if muted")

except ImportError:
    print_fail("SoundDevice not installed. Run: pip install sounddevice")
except Exception as e:
    print_fail(f"Microphone error: {e}")
    print("  Try: sudo apt-get install portaudio19-dev")

# ============================================================
# TEST 4: CLIP Vision Model
# ============================================================
print_test("CLIP Vision Model")
try:
    import clip
    import torch
    from PIL import Image
    import numpy as np

    print("  Loading CLIP model (first load takes ~30 seconds)...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, preprocess = clip.load("ViT-B/32", device=device)

    # Test with a simple image
    test_image = Image.fromarray(
        np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
    )
    image_tensor = preprocess(test_image).unsqueeze(0).to(device)
    text = clip.tokenize(["a drawing of a cat"]).to(device)

    with torch.no_grad():
        image_features = model.encode_image(image_tensor)
        text_features = model.encode_text(text)

    print_pass(f"CLIP working on {device}")

except ImportError:
    print_fail("CLIP not installed.")
    print("  Run: pip install git+https://github.com/openai/CLIP.git")
except Exception as e:
    print_fail(f"CLIP error: {e}")

# ============================================================
# TEST 5: Whisper Speech Recognition
# ============================================================
print_test("Whisper Speech Recognition")
try:
    import whisper
    import numpy as np

    print("  Loading Whisper small model (~30 seconds)...")
    model = whisper.load_model("small")

    # Test with silent audio (just checks loading works)
    silent_audio = np.zeros(16000, dtype=np.float32)
    result = model.transcribe(silent_audio, language=None)
    print_pass("Whisper model loaded and working")

except ImportError:
    print_fail("Whisper not installed.")
    print("  Run: pip install openai-whisper")
except Exception as e:
    print_fail(f"Whisper error: {e}")

# ============================================================
# TEST 6: Ollama + Qwen 2.5
# ============================================================
print_test("Ollama + Qwen 2.5 7B Story Generation")
try:
    import requests

    # Check Ollama is running
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        models = [m["name"] for m in response.json().get("models", [])]

        if any("qwen2.5" in m for m in models):
            # Test story generation
            print("  Generating test story...")
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "qwen2.5:7b",
                    "prompt": "Write one sentence: Once upon a time Ethan found a dragon.",
                    "stream": False,
                    "options": {"temperature": 0.5, "num_predict": 50}
                },
                timeout=30
            )
            story = response.json().get("response", "")
            if story:
                print_pass(f"Story generated: '{story[:60]}...'")
            else:
                print_fail("Empty response from Ollama")
        else:
            print_fail(f"qwen2.5:7b not found. Available: {models}")
            print("  Run: ollama pull qwen2.5:7b")

    except requests.exceptions.ConnectionError:
        print_fail("Ollama not running.")
        print("  Start it with: ollama serve")

except ImportError:
    print_fail("Requests not installed. Run: pip install requests")

# ============================================================
# TEST 7: Piper TTS (English)
# ============================================================
print_test("Piper TTS (English)")
try:
    from piper import PiperVoice
    from pathlib import Path
    import wave
    voice_model = str(Path.home() / "piper" / "voices" / "en_US-lessac-medium.onnx")
    if not Path(voice_model).exists():
        print_fail(f"Voice model not found at {voice_model}")
        print("  Run: mkdir -p ~/piper/voices && wget <voice_url> -O ~/piper/voices/en_US-lessac-medium.onnx")
    else:
        voice = PiperVoice.load(voice_model)
        with wave.open("/tmp/test_piper.wav", "wb") as wav_file:
            voice.synthesize_wav("Hello Ethan!", wav_file)
        print_pass("Piper TTS working")
except Exception as e:
    print_fail(f"Piper error: {e}")

# ============================================================
# TEST 8: Edge TTS (Mandarin)
# ============================================================
print_test("Edge TTS (Mandarin)")
try:
    import asyncio
    import edge_tts

    async def test_edge():
        communicate = edge_tts.Communicate(
            "從前從前，有一個勇敢的小男孩",
            voice="zh-TW-HsiaoChenNeural"
        )
        await communicate.save("/tmp/test_edge.wav")

    asyncio.run(test_edge())
    print_pass("Edge TTS working (internet required for Mandarin)")

except ImportError:
    print_fail("Edge TTS not installed. Run: pip install edge-tts")
except Exception as e:
    print_fail(f"Edge TTS error: {e}")
    print("  Check internet connection (Edge TTS requires internet)")

# ============================================================
# TEST 9: Audio playback
# ============================================================
print_test("Audio Playback (aplay)")
try:
    import subprocess
    result = subprocess.run(
        ["aplay", "--version"],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        print_pass("aplay available")
    else:
        print_fail("aplay not found")
        print("  Run: sudo apt-get install alsa-utils")
except FileNotFoundError:
    print_fail("aplay not found. Run: sudo apt-get install alsa-utils")

# ============================================================
# TEST 10: Language detection
# ============================================================
print_test("Language Detection")

def detect_language(text):
    if not text.strip():
        return "english"
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    total = len([c for c in text if c.strip() and c.isalpha()])
    if total == 0:
        return "english"
    return "mandarin" if (chinese_chars / total) > 0.3 else "english"

tests = [
    ("cheese", "english"),
    ("茄子", "mandarin"),
    ("hello world", "english"),
    ("從前從前有一個小男孩", "mandarin"),
    ("3 2 1 cheese", "english"),
]

all_passed = True
for text, expected in tests:
    result = detect_language(text)
    if result == expected:
        print(f"  ✓ '{text}' → {result}")
    else:
        print(f"  ✗ '{text}' → {result} (expected {expected})")
        all_passed = False

if all_passed:
    print_pass("Language detection working correctly")
else:
    print_fail("Some language detection tests failed")

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "="*40)
print("  Test Run Complete")
print("="*40)
print("""
If all tests passed: run the app with
  python magic_storybook.py

If some tests failed:
  - GPU fail: Normal if Jetson not set up yet
  - Camera fail: Check USB webcam
  - Microphone fail: Check USB microphone
  - Ollama fail: Run 'ollama serve' first
  - Edge TTS fail: Check internet connection

For help, check the README.md
""")
