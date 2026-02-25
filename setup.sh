#!/bin/bash
# ============================================================
# Magic Storybook — Setup Script
# ============================================================
# Run this ONCE to install everything needed.
# Each step is explained so you understand what's happening.
#
# Usage:
#   chmod +x setup.sh    (make it executable)
#   ./setup.sh           (run it)
# ============================================================

set -e  # Stop immediately if any command fails

echo ""
echo "=================================================="
echo "  ✨ Magic Storybook — Setup"
echo "=================================================="
echo ""

# ---- STEP 1: System packages ----
# apt-get is Ubuntu's package manager (like an app store for Linux)
# We need these system-level tools before Python libraries

echo "📦 Step 1: Installing system packages..."
sudo apt-get update -q

sudo apt-get install -y \
    python3-venv \
    python3-pip \
    portaudio19-dev \
    ffmpeg \
    alsa-utils \
    libsndfile1 \
    wget \
    unzip

echo "   ✅ System packages installed"
echo ""

# ---- STEP 2: Python virtual environment ----
# Creates an isolated Python installation just for this project.
# This prevents conflicts with other Python projects on your system.

echo "🐍 Step 2: Creating Python virtual environment..."

if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "   ✅ Virtual environment created"
else
    echo "   ℹ️  Virtual environment already exists, skipping"
fi

# Activate the virtual environment
# After this, all 'pip install' commands install into our venv
source venv/bin/activate
echo "   ✅ Virtual environment activated"
echo ""

# ---- STEP 3: Python packages ----
# pip installs Python libraries into our virtual environment

echo "📚 Step 3: Installing Python packages..."
echo "   (This may take 10-15 minutes — models are large)"
echo ""

# Upgrade pip itself first
pip install --upgrade pip -q

# PyTorch — the foundation for running neural networks on GPU
# ⚠️  JETSON-SPECIFIC: Do NOT use the standard pytorch.org wheels.
# Those are built for x86 discrete GPUs and will not use the Jetson GPU.
# Use NVIDIA's Jetson AI Lab index which has ARM64 + CUDA 12.6 builds.
echo "   Installing PyTorch for Jetson (ARM64 + CUDA 12.6)..."
pip install torch==2.8.0 torchvision==0.23.0 \
    --index-url https://pypi.jetson-ai-lab.io/jp6/cu126 -q

# CLIP — vision model for analyzing drawings
echo "   Installing CLIP..."
pip install git+https://github.com/openai/CLIP.git -q

# OpenCV — camera capture and image display
# ⚠️  JETSON-SPECIFIC: Use the system OpenCV that JetPack installs,
# not pip's opencv-python which conflicts with JetPack's version.
# We install it system-wide and link it into our venv.
echo "   Installing OpenCV (system version for Jetson)..."
sudo apt-get install -y python3-opencv -q
# Link system OpenCV into our virtual environment
PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
CV2_PATH=$(find /usr/lib/python3 -name "cv2*.so" 2>/dev/null | head -1)
if [ -n "$CV2_PATH" ]; then
    ln -sf "$CV2_PATH" "venv/lib/python${PYTHON_VERSION}/site-packages/" 2>/dev/null || true
    echo "   ✅ OpenCV linked from system"
else
    echo "   ⚠️  System OpenCV not found, falling back to pip..."
    pip install opencv-python-headless -q
fi

# Whisper — multilingual speech recognition
echo "   Installing Whisper..."
pip install openai-whisper -q

# SoundDevice — microphone audio capture
echo "   Installing SoundDevice..."
pip install sounddevice -q

# Requests — HTTP calls to Ollama API
echo "   Installing Requests..."
pip install requests -q

# Piper TTS — offline English text-to-speech
# ⚠️  JETSON-SPECIFIC: pip install piper-tts has ARM64 compatibility issues.
# Use the pre-built aarch64 binary from the Piper GitHub releases instead.
echo "   Installing Piper TTS (aarch64 binary)..."
PIPER_VERSION="1.2.0"
PIPER_ARCHIVE="piper_linux_aarch64.tar.gz"
wget -q "https://github.com/rhasspy/piper/releases/download/${PIPER_VERSION}/${PIPER_ARCHIVE}" -O /tmp/${PIPER_ARCHIVE}
mkdir -p ~/piper
tar -xzf /tmp/${PIPER_ARCHIVE} -C ~/piper --strip-components=1
echo "   ✅ Piper binary installed to ~/piper"

# Edge TTS — Microsoft cloud TTS for Mandarin
echo "   Installing Edge TTS..."
pip install edge-tts -q

# NumPy + SciPy — for generating shutter sound
echo "   Installing NumPy and SciPy..."
pip install numpy scipy -q

echo "   ✅ All Python packages installed"
echo ""

# ---- STEP 4: Download Whisper model ----
# Whisper downloads its model automatically on first use,
# but we pre-download it here so startup is fast.

echo "🧠 Step 4: Pre-downloading Whisper speech model..."
echo "   (downloading ~150MB 'small' multilingual model)"
python3 -c "import whisper; whisper.load_model('small'); print('   ✅ Whisper model ready')"
echo ""

# ---- STEP 5: Download Piper English voice ----
# The voice model is what makes the text sound natural.

echo "🗣️  Step 5: Downloading Piper English voice..."
mkdir -p ~/piper/voices
wget -q "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx" \
    -O ~/piper/voices/en_US-lessac-medium.onnx
wget -q "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json" \
    -O ~/piper/voices/en_US-lessac-medium.onnx.json
echo "   ✅ English voice downloaded to ~/piper/voices/"
echo ""

# ---- STEP 6: Install and configure Ollama ----
# Ollama is the tool that runs Qwen 2.5 7B locally on the Orin.
# It installs as a background service.

echo "🤖 Step 6: Installing Ollama..."

if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
    echo "   ✅ Ollama installed"
else
    echo "   ℹ️  Ollama already installed, skipping"
fi

# Start Ollama service
echo "   Starting Ollama service..."
ollama serve &
OLLAMA_PID=$!
sleep 5  # Wait for service to start

# Download Qwen 2.5 7B model
echo "   Downloading Qwen 2.5 7B model (~4.5GB)..."
echo "   ⚠️  This will take several minutes on first run"
ollama pull qwen2.5:7b
echo "   ✅ Qwen 2.5 7B ready"
echo ""

# ---- STEP 7: Generate shutter sound ----

echo "🔊 Step 7: Generating shutter sound..."
python3 -c "
import numpy as np
from scipy.io import wavfile

sample_rate = 44100
click = np.random.uniform(-1, 1, int(sample_rate * 0.04))
click *= np.linspace(1.0, 0.0, len(click)) * 0.8
silence = np.zeros(int(sample_rate * 0.02))
clunk = np.random.uniform(-1, 1, int(sample_rate * 0.06))
clunk = np.convolve(clunk, np.ones(5)/5, mode='same')
clunk *= np.linspace(0.8, 0.0, len(clunk)) * 0.5
shutter = np.concatenate([click, silence, clunk])
wavfile.write('shutter.wav', sample_rate, (shutter * 32767).astype(np.int16))
print('   ✅ shutter.wav created')
"
echo ""

# ---- STEP 8: Test microphone ----

echo "🎤 Step 8: Testing microphone..."
echo "   Recording 2 seconds of audio..."
arecord -d 2 -f cd -q /tmp/mic_test.wav 2>/dev/null && \
    echo "   ✅ Microphone working" || \
    echo "   ⚠️  Microphone test failed — check USB microphone connection"
echo ""

# ---- STEP 9: Test camera ----

echo "📷 Step 9: Testing camera..."
python3 -c "
import cv2
cap = cv2.VideoCapture(0)
if cap.isOpened():
    ret, frame = cap.read()
    cap.release()
    if ret:
        print('   ✅ Camera working')
    else:
        print('   ⚠️  Camera opened but could not read frame')
else:
    print('   ⚠️  Camera not found — check USB webcam connection')
"
echo ""

# ---- DONE ----

echo "=================================================="
echo "  ✅ Setup Complete!"
echo "=================================================="
echo ""
echo "To run Magic Storybook:"
echo ""
echo "  1. Make sure Ollama is running:"
echo "     ollama serve"
echo ""
echo "  2. Activate virtual environment:"
echo "     source venv/bin/activate"
echo ""
echo "  3. Run the app:"
echo "     python magic_storybook.py"
echo ""
echo "  English trigger: '3, 2, 1, Cheese!'"
echo "  Mandarin trigger: '一, 二, 三, 茄子!'"
echo ""
echo "Have fun, Ethan! ✨"
echo ""
