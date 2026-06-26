# Storage Report Bot

> **Advanced Storage Scanner & Cleanup Tool for Windows, macOS, and Linux**

DiskHawk scans your drives, finds what's eating your space, and cleans out the junk — all with a beautiful terminal interface.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📊 **Disk Usage Overview** | See all drives, total/used/free space, usage % |
| 📁 **Top Space Consumers** | Largest directories ranked with visual bars |
| 🗂️ **Large Files Finder** | Finds files above any size threshold (default 50MB) |
| 🧹 **Temp & Cache Scanner** | System temp, browser caches, thumbnails, logs, pip cache |
| 🌐 **Browser Cache Detector** | Chrome, Edge, Firefox, Brave, Opera, Safari |
| 📅 **Old Files Finder** | Files not accessed in 30+ days |
| 🔁 **Duplicate Detector** | Finds duplicate files by hash |
| ⚡ **Advanced Cleanup** | Dry-run preview + live deletion of temp/cache/old files |
| 💾 **JSON Export** | Save reports for tracking over time |
| 🖥️ **Interactive Menu** | Easy menu — no need to remember commands |
| 🪟 **Windows .BAT Launcher** | Double-click to run |

---

## 🚀 Quick Start

### Option 1: Double-Click (Windows)
1. Download `storage_bot.py` and `Run_Storage_Bot.bat`
2. Put them in the same folder
3. Double-click `Run_Storage_Bot.bat`
4. Pick from the menu!

### Option 2: Command Line
```bash
# Install dependencies
pip install psutil humanize rich

# Run interactive menu
python storage_bot.py

# Scan a specific folder
python storage_bot.py --scan "C:\Users\Kene\Downloads"

# Full PC scan (all drives)
python storage_bot.py --full

# Preview cleanup (dry run — safe!)
python storage_bot.py --cleanup

# Actually clean files (⚠️ deletes!)
python storage_bot.py --cleanup-live

# Export to JSON
python storage_bot.py --export
```

---

## 📋 Requirements

- **Python 3.8+**
- **pip** (comes with Python)

### Install Dependencies
```bash
pip install psutil humanize rich
```

| Package | Purpose |
|---------|---------|
| `psutil` | Cross-platform system monitoring (disk, processes) |
| `humanize` | Converts bytes → "1.5 GB", "2 hours ago" |
| `rich` | Beautiful terminal tables, colors, and progress bars |

---

## 📸 Screenshot

```
╭──────────────────────────────────────────╮
│  STORAGE REPORT BOT                      │
│  2026-06-26 18:11:53 | Windows           │
╰──────────────────────────────────────────╯

📊 DISK USAGE
┌────────┬───────┬───────────┬──────────┬──────────┬────────┐
│ Device │ Mount │     Total │     Used │     Free │  Usage │
├────────┼───────┼───────────┼──────────┼──────────┼────────┤
│ C:\    │ C:\   │ 118.2 GiB │ 38.1 GiB │ 80.2 GiB │ 32.2%  │
└────────┴───────┴───────────┴──────────┴──────────┴────────┘

📁 TOP SPACE CONSUMERS
┌──────┬────────────────────────┬───────────┬────────────────────┐
│ Rank │ Directory              │      Size │ Bar                │
├──────┼────────────────────────┼───────────┼────────────────────┤
│  1   │ Downloads              │ 15.2 GiB  │ ████████████░░░░░░░│
│  2   │ Documents              │ 8.4 GiB   │ ███████░░░░░░░░░░░░│
│  3   │ AppData                │ 6.1 GiB   │ █████░░░░░░░░░░░░░░│
└──────┴────────────────────────┴───────────┴────────────────────┘
```

---

## 🛡️ Safety First

- **Dry run by default** — cleanup shows what WOULD be deleted, nothing is removed
- **Confirmation required** — live cleanup asks you to type "YES" before deleting
- **Skips recent files** — won't delete files modified in the last hour
- **Handles permission errors** — gracefully skips system-protected files

---

## 🗂️ What Gets Scanned

### Temp & Cache Locations
- System temp folders
- Windows Prefetch
- Browser caches (Chrome, Edge, Firefox, Brave, Opera, Safari)
- Thumbnail caches
- Pip/npm/nuget caches
- Crash dumps & error reports
- Recycle Bin / Trash

### File Types Found
- Large files (>50MB by default, customizable)
- Old files (not accessed in 30+ days)
- Duplicate files (by MD5 hash)

---

## 🎛️ Menu Options

```
[1] Quick Scan (My User Folder)
[2] Full PC Scan (All Drives)
[3] Scan Specific Folder
[4] Preview Cleanup (Dry Run - Safe)
[5] Run Live Cleanup (Deletes Files!)
[6] Export Report to JSON
[7] Exit
```

---

## 🧹 Cleanup Categories

When you run cleanup, it targets:

| Category | What It Cleans |
|----------|---------------|
| Temp Files | System temp, Windows temp, user temp |
| Browser Cache | Chrome, Edge, Firefox, Brave caches |
| Thumbnails | Windows Explorer / Linux thumbnail cache |
| Old Logs | `.log` and `.old` files older than 7 days |
| Recycle Bin | Empties trash |

---

## 📁 Project Structure

```
Storage Report Bot/
├── storage_bot.py          # Main Python script
├── Run_Storage_Bot.bat     # Windows launcher (double-click)
├── storage_report.json     # Exported report (generated)
└── README.md               # This file
```

---

## 🤝 Contributing

Pull requests welcome! Ideas for improvements:

- [ ] Schedule automatic scans (weekly/monthly)
- [ ] Email reports
- [ ] GUI version (Tkinter/PyQt)
- [ ] Cloud storage scanner (Google Drive, Dropbox)
- [ ] More cleanup rules (Windows Update cache, etc.)

---

## 📜 License

MIT License — free to use, modify, and distribute.

---

## 🙏 Credits

Built with:
- [psutil](https://github.com/giampaolo/psutil) — System monitoring
- [humanize](https://github.com/python-humanize/humanize) — Human-readable sizes
- [rich](https://github.com/Textualize/rich) — Terminal formatting