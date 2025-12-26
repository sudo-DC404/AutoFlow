# AutoFlow Installation Guide

## Quick Install

### 1. Download
```bash
# Clone the repository
git clone https://github.com/sudo-DC404/AutoFlow.git
cd AutoFlow

# Or download directly
wget https://raw.githubusercontent.com/sudo-DC404/AutoFlow/master/autoflow.py
```

### 2. Install Dependencies
```bash
# Standard installation
pip install textual watchdog apscheduler requests pyperclip

# For Kali Linux or externally-managed Python
pip install --break-system-packages textual watchdog apscheduler requests pyperclip
```

### 3. Make Executable
```bash
chmod +x autoflow.py
```

### 4. Run
```bash
python3 autoflow.py
# or
./autoflow.py
```

## System Requirements

- **Python**: 3.8 or higher
- **OS**: Linux, macOS (Windows with WSL)
- **RAM**: 50MB+
- **Disk**: <1MB for app, grows with automation logs

## Dependencies Explained

| Package | Purpose | Required |
|---------|---------|----------|
| **textual** | Beautiful TUI interface | Yes |
| **watchdog** | File system monitoring | Yes |
| **apscheduler** | Cron-like scheduling | Yes |
| **requests** | HTTP requests | Yes |
| **pyperclip** | Clipboard operations | Optional |

## Optional: System-wide Installation

```bash
# Copy to /usr/local/bin
sudo cp autoflow.py /usr/local/bin/autoflow
sudo chmod +x /usr/local/bin/autoflow

# Now run from anywhere
autoflow
```

## Optional: Desktop Entry (Linux)

Create `~/.local/share/applications/autoflow.desktop`:

```desktop
[Desktop Entry]
Name=AutoFlow
Comment=Personal Automation Engine
Exec=/usr/local/bin/autoflow
Icon=utilities-terminal
Type=Application
Categories=Utility;
Terminal=true
```

## Verify Installation

```bash
python3 autoflow.py --help
# Should start AutoFlow
```

## First Steps

1. **Press `T`** - Browse templates
2. **Press `C`** - Create your first automation
3. **Press `H`** - View help and variable reference
4. **Press `S`** - Check statistics

## Troubleshooting

### "Module not found" error
```bash
# Reinstall dependencies
pip install --break-system-packages textual watchdog apscheduler requests pyperclip
```

### Permission denied
```bash
chmod +x autoflow.py
```

### notify-send not found (for notifications)
```bash
# Debian/Ubuntu/Kali
sudo apt install libnotify-bin

# Fedora
sudo dnf install libnotify

# Arch
sudo pacman -S libnotify
```

## Uninstall

```bash
# Remove application
rm autoflow.py

# Remove data
rm -rf ~/.autoflow/

# Remove system-wide installation
sudo rm /usr/local/bin/autoflow
```

## Upgrade

```bash
# Pull latest version
git pull

# Or download latest
wget -O autoflow.py https://raw.githubusercontent.com/sudo-DC404/AutoFlow/master/autoflow.py
```

## Getting Help

- **Built-in Help**: Press `H` in AutoFlow
- **Documentation**: [README.md](README.md)
- **Issues**: [GitHub Issues](https://github.com/sudo-DC404/AutoFlow/issues)

---

**Enjoy automating!** 🚀
