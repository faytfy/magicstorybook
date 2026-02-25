# 🛠️ Magic Storybook — Complete Setup Checklist
# From Windows Desktop → Ubuntu → AGX Orin → Running App
# ============================================================
# Print this out or keep it open on your phone while working
# Check each box as you complete it
# ============================================================

---

## BEFORE YOU START

[ ] Back up important Windows files to external drive or cloud
[ ] Have a USB drive ready (8GB minimum — will be completely erased)
[ ] Have your AGX Orin, USB-C data cable, and ethernet cable ready
[ ] Connected to home internet (you'll download ~20GB total)
[ ] Orin connected to TV or monitor via HDMI

---

## PHASE 1 — Make Space on Your Windows Disk

[ ] Press Windows + X → open Disk Management
[ ] Right-click C: drive → Shrink Volume
[ ] Enter shrink amount: 512000 (= 500GB for Ubuntu)
[ ] Click Shrink
[ ] Confirm you see "Unallocated" dark block on the disk map
    ⚠️  Do NOT create a new partition from it — leave it unallocated

---

## PHASE 2 — Create Ubuntu USB Installer

[ ] Download Ubuntu 22.04 LTS from ubuntu.com/download/desktop
    └── File will be ~3.5GB, named something like ubuntu-22.04.3-desktop-amd64.iso

[ ] Download Rufus from rufus.ie
    └── Free, no installation needed, just run the .exe

[ ] Plug in your USB drive

[ ] Open Rufus and configure:
    [ ] Device: your USB drive (double check it's the right one!)
    [ ] Boot selection: click SELECT → choose the Ubuntu .iso
    [ ] Partition scheme: GPT
    [ ] Target system: UEFI (non CSM)
    [ ] Click START → OK to confirm USB will be erased

[ ] Wait for Rufus to show "READY" at the bottom (~5 min)
[ ] Leave USB plugged in

---

## PHASE 3 — Windows Settings Before Rebooting

[ ] Disable Fast Startup:
    Start → Settings → System → Power & Sleep →
    Additional power settings → Choose what power buttons do →
    Turn on fast startup → UNCHECK IT → Save changes

---

## PHASE 4 — BIOS Changes

[ ] Restart desktop
[ ] Repeatedly press BIOS key as it starts up:
    ASUS/MSI/Gigabyte/ASRock = Delete or F2
    Dell = F2    HP = F10 or Esc

[ ] In BIOS — Disable Secure Boot:
    Find Security or Boot tab → Secure Boot → set to Disabled

[ ] In BIOS — Set USB as first boot device:
    Find Boot Order / Boot Priority → move USB to position #1

[ ] Save and Exit (usually F10 → Yes)

---

## PHASE 5 — Boot Ubuntu Installer

[ ] Desktop restarts and boots from USB
    (if it boots into Windows instead: restart, press F11 or F12
     for one-time boot menu, select your USB drive)

[ ] Select "Try or Install Ubuntu" → press Enter
[ ] Wait for Ubuntu to load from USB (~2 min)
[ ] Install Ubuntu window appears (or double-click it on desktop)

---

## PHASE 6 — Install Ubuntu

[ ] Language: English → Continue
[ ] Installation type: Normal installation → Continue
[ ] Check: Download updates while installing ✅
[ ] Check: Install third-party software ✅
[ ] Continue

[ ] ⚠️  CRITICAL STEP — Installation type screen:
    Select: "Install Ubuntu alongside Windows Boot Manager"
    DO NOT select "Erase disk and install Ubuntu"
    └── Slider appears — leave it as default (Ubuntu picked your unallocated space)
    └── Click Install Now → Continue

[ ] Timezone: select yours → Continue

[ ] Create your account:
    [ ] Your name: (your name)
    [ ] Computer name: jetson-dev
    [ ] Username: (simple, lowercase, no spaces — e.g. fay)
    [ ] Password: (something you'll remember)
    [ ] Require password to log in ✅
    [ ] Continue

[ ] Wait for installation (~15-20 min)
[ ] Click Restart Now when prompted
[ ] Remove USB drive when asked → press Enter

---

## PHASE 7 — Verify Dual Boot Works

[ ] GRUB boot menu appears with:
    - Ubuntu
    - Ubuntu (recovery mode)
    - Windows Boot Manager

[ ] Select Ubuntu → log in → Ubuntu loads ✅

[ ] Restart → select Windows Boot Manager → Windows loads ✅
    (Windows is completely intact)

[ ] Restart → select Ubuntu again (you'll work here from now on)

---

## PHASE 8 — Configure Ubuntu

Open terminal: Ctrl + Alt + T

[ ] Update system:
    sudo apt-get update && sudo apt-get upgrade -y
    (enter your password when prompted, type Y when asked)

[ ] Install development tools:
    sudo apt-get install -y git curl wget build-essential \
    python3-pip python3-venv ssh net-tools

[ ] Download SDK Manager:
    Go to developer.nvidia.com/sdk-manager in Firefox
    Create free NVIDIA developer account if you don't have one
    Download the .deb file

[ ] Install SDK Manager:
    cd ~/Downloads
    sudo dpkg -i sdkmanager_*.deb
    sudo apt-get install -f

---

## PHASE 9 — Flash AGX Orin

[ ] Put Orin in recovery mode:
    [ ] Make sure Orin is powered OFF
    [ ] Hold RECOVERY button
    [ ] While holding RECOVERY — press and release POWER button
    [ ] Keep holding RECOVERY for 2 more seconds
    [ ] Release RECOVERY
    (Orin screen stays blank — that's normal)

[ ] Connect Orin to desktop:
    USB-C data cable → Orin's USB-C port → Desktop's USB port
    ⚠️  Use the cable that came with the Orin — not all USB-C cables carry data

[ ] Run SDK Manager:
    sdkmanager
    Log in with NVIDIA developer account

[ ] In SDK Manager select:
    [ ] Product: Jetson
    [ ] Hardware: Jetson AGX Orin
    [ ] OS: JetPack 5.1.3 (or latest stable)
    [ ] Click Continue

[ ] Wait for download + flash (~1-2 hours)
    (SDK Manager downloads JetPack then flashes it to Orin over USB)

[ ] When prompted, set Orin credentials:
    [ ] Username: (e.g. fay)
    [ ] Password: (something simple, you'll type this a lot)

[ ] Wait for Orin to reboot
    Ubuntu desktop appears on your TV/monitor ✅

---

## PHASE 10 — Connect to Orin via SSH

[ ] Connect Orin to router via ethernet cable

[ ] On Orin's screen (via TV), open terminal:
    Ctrl + Alt + T
    ip addr show eth0 | grep inet
    Note the IP address (looks like 192.168.1.xxx)

[ ] On your Ubuntu desktop terminal:
    ssh yourusername@<orin-ip-address>
    Type yes → enter Orin password

[ ] You're now controlling Orin from your desktop ✅
    (You'll see something like: fay@jetson-orin:~$)

[ ] Connect USB webcam to Orin's USB-A port

[ ] Verify webcam detected on Orin:
    ls /dev/video*
    Should show: /dev/video0

---

## PHASE 11 — Transfer and Run Magic Storybook

[ ] On Ubuntu desktop — transfer project files to Orin:
    scp -r ~/magic_storybook/ yourusername@<orin-ip>:~/

[ ] In SSH session (on Orin):
    cd ~/magic_storybook
    chmod +x setup.sh
    ./setup.sh
    (Takes 20-40 min — downloads AI models)

[ ] Test all components:
    source venv/bin/activate
    python test_components.py
    All 10 tests should pass ✅

[ ] Start Ollama in one terminal:
    ollama serve

[ ] Open second SSH session, run the app:
    source venv/bin/activate
    python magic_storybook.py

[ ] ✨ Magic Storybook is running!
    English: "3, 2, 1, Cheese!"
    Mandarin: "一, 二, 三, 茄子!"

---

## TROUBLESHOOTING QUICK REFERENCE

Problem: Installer doesn't show "alongside Windows" option
Fix: Unallocated space wasn't created. Go back to Disk Management
     and redo Phase 1. Make sure it shows as "Unallocated" not "Free space"

Problem: Desktop boots straight to Windows, ignores USB
Fix: Either Secure Boot still on, or boot order wasn't saved.
     Re-enter BIOS, confirm both changes, save with F10.

Problem: SDK Manager says "device not found"
Fix 1: Recovery mode wasn't done correctly. Power OFF Orin completely,
       wait 10 seconds, try the button sequence again.
Fix 2: USB-C cable is charge-only. Swap for the cable that came with Orin.
Fix 3: Try a different USB port on your desktop.

Problem: SSH connection refused
Fix: Orin not on network yet. Check ethernet cable is plugged in.
     Check IP address by looking at Orin's screen directly.

Problem: test_components.py — Ollama test fails
Fix: Ollama isn't running. Open another terminal and run: ollama serve
     Then re-run the tests.

Problem: test_components.py — Camera test fails
Fix: Check webcam is plugged into Orin (not desktop).
     Run: ls /dev/video* to confirm it's detected.

Problem: GRUB menu doesn't appear on reboot
Fix: Boot directly into Ubuntu BIOS → confirm Ubuntu is in boot order.
     Or boot from USB again → try boot repair tool.

---

## TOTAL TIME ESTIMATE

Phase 1-3  (Windows prep + USB)          30 min
Phase 4    (BIOS changes)                10 min
Phase 5-7  (Install Ubuntu)              45 min
Phase 8    (Configure Ubuntu)            20 min
Phase 9    (Flash Orin)                  90 min  ← mostly waiting for downloads
Phase 10   (SSH setup)                   15 min
Phase 11   (Project setup)               40 min  ← mostly waiting for model downloads

TOTAL                               ~4.5 hours
Actual hands-on time                ~1.5 hours
Waiting for downloads               ~3 hours   ← good time for coffee ☕

---

## WHAT YOU'VE BUILT WHEN DONE

Windows Desktop (1.3TB)
└── Still works exactly as before

Ubuntu Desktop (500GB) — for development
├── SDK Manager — used to flash Orin
├── SSH terminal → controls Orin remotely
└── Your development workspace

AGX Orin — the AI edge computer
├── JetPack OS (Ubuntu + NVIDIA GPU stack)
├── CLIP (sees Ethan's drawings)
├── Whisper (hears "cheese" or "茄子")
├── Qwen 2.5 7B (writes the story)
├── Piper TTS (English voice)
├── Edge TTS (Mandarin voice)
├── USB Webcam
└── HDMI → TV

✨ Ethan draws → says cheese → hears his story ✨
