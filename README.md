# ✨ Magic Storybook

A magical AI storytelling app for Ethan (age 4) running on NVIDIA Jetson AGX Orin.

Draw something. Say "3, 2, 1, Cheese!" (or "茄子!"). Hear a story where **you** are the hero.

---

## How It Works

```
[Camera]  →  CLIP vision model detects drawing
[Mic]     →  Whisper detects "cheese" or "茄子"
              + auto-detects English or Mandarin
                        ↓
              Qwen 2.5 7B generates story
                        ↓
              Safety check (blocklist + LLM judge)
                        ↓
         [Animation]          [TTS]
    mood-based colors     Piper (English)
    floating particles    Edge TTS (Mandarin)
                        ↓
                   TV / Monitor
```

---

## Setup

### First time only:
```bash
chmod +x setup.sh
./setup.sh
```

This installs everything and downloads all models (~5GB total).

---

## Running

```bash
# Terminal 1 — start Ollama (story generator)
ollama serve

# Terminal 2 — run the app
source venv/bin/activate
python magic_storybook.py
```

---

## Trigger Words

| Language | Say this |
|---|---|
| English | "3, 2, 1, Cheese!" |
| Mandarin | "一, 二, 三, 茄子!" |

The app **automatically detects** which language you're speaking — no button needed.

---

## Testing

Before running the full app, test each component:
```bash
source venv/bin/activate
python test_components.py
```

---

## What Ethan Will Experience

1. 🎨 Draws something on paper
2. 📺 Sees himself in the corner of the screen holding his drawing
3. 🗣️ Says "3, 2, 1, Cheese!" (or "茄子!")
4. 🔢 Hears the Orin count back "3... 2... 1... Cheese!"
5. 📸 Hears shutter click, sees white flash
6. 🖼️ Sees his drawing frozen on screen like a polaroid
7. 🌈 Sees colorful animated background appear
8. 📖 Hears a story where **Ethan** is the brave hero
9. ✨ Celebration colors at the end of the story

---

## Project Structure

```
magic_storybook/
├── magic_storybook.py      # Main application
├── test_components.py      # Component tests
├── setup.sh                # Installation script
├── shutter.wav             # Camera click sound (auto-generated)
├── venv/                   # Python virtual environment
└── README.md               # This file
```

---

## Models Used

| Model | Purpose | Size | Runs |
|---|---|---|---|
| CLIP ViT-B/32 | Drawing detection | ~350MB | On-device GPU |
| Whisper small | Speech recognition | ~150MB | On-device GPU |
| Qwen 2.5 7B | Story generation | ~4.5GB | On-device GPU |
| Piper en_US-lessac | English TTS | ~60MB | On-device CPU |
| Edge TTS zh-TW | Mandarin TTS | Cloud | Internet required |

---

## Safety

Stories are kept child-appropriate through two layers:

1. **Prompt engineering** — The story prompt explicitly instructs the model
   to avoid any violence, scary content, or inappropriate language

2. **Blocklist** — Fast check for specific words that trigger regeneration

If a story fails safety checks, it automatically regenerates up to 3 times,
then falls back to a hardcoded safe story.

---

## Customization

All settings are in the `CONFIG` dictionary at the top of `magic_storybook.py`:

- `child_name` — Change from "Ethan" to another name
- `child_name_mandarin` — Mandarin name
- `blocked_words` — Add words to the safety blocklist
- `story_temperature` — Higher = more creative stories (0.0 to 1.0)
- `max_particles` — More particles = more sparkly animation
- `things_kids_draw` — Add more things the camera can recognize

---

## Interview Talking Points (ARM)

This project demonstrates the full edge AI stack:

- **Hardware**: AGX Orin unified memory architecture enables simultaneous
  vision + LLM + audio on one device
- **Model selection**: Chose quantized small models fitting edge constraints
  (CLIP ViT-B/32, Whisper small, Qwen 2.5 7B)
- **ARM specifics**: ARM64 container compatibility, TensorRT-LLM as next
  optimization step
- **Privacy-first**: Fully offline except Mandarin TTS — no video of
  children sent to cloud
- **Multilingual**: Single Whisper model handles English + Mandarin;
  single Qwen model generates stories in both languages
- **Production patterns**: Threading for real-time audio+video, Queue
  for thread-safe communication, LLM-as-judge for safety evaluation
- **Extensibility**: Architecture supports adding image generation
  (Approach B), more languages, or physical GPIO button triggers

---

Made with ❤️ for Ethan
