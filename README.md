<div align="center">

# 🛡️ Advanced Internal Deceptive Honeypot

![Version](https://img.shields.io/badge/version-5.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.6+-green.svg)
![License](https://img.shields.io/badge/license-MIT-red.svg)
![Platform](https://img.shields.io/badge/platform-OpenWrt%20%7C%20Linux-orange.svg)

**A comprehensive internal deception system for home router security monitoring** — featuring 7 fake services, real-time Telegram alerts, automatic Nmap reconnaissance, and iptables-based auto-banning.

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Configuration](#%EF%B8%8F-configuration) • [Contributing](#-contributing)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [Requirements](#-requirements)
- [Installation](#-installation)
  - [Local Installation (Linux)](#local-installation-linux)
  - [OpenWrt Router Installation](#openwrt-router-installation)
  - [Quick Deploy (One Command)](#quick-deploy-one-command)
- [Configuration](#%EF%B8%8F-configuration)
  - [Telegram Bot Setup](#telegram-bot-setup)
  - [Ports Configuration](#ports-configuration)
  - [Security Settings](#security-settings)
- [Usage](#-usage)
- [Project Structure](#-project-structure)
- [How It Works](#-how-it-works)
- [Ban System](#-ban-system)
- [Nmap Integration](#-nmap-integration)
- [Telegram Alerts](#-telegram-alerts)
- [Logging](#-logging)
- [Troubleshooting](#-troubleshooting)
- [Security Considerations](#-security-considerations)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [License](#-license)
- [Disclaimer](#%EF%B8%8F-disclaimer)
- [Author](#-author)

---

## 📖 Overview

The **Advanced Internal Deceptive Honeypot** is a security tool designed to detect and respond to internal network intrusion attempts. It turns a router or Linux host into a deception system that mimics real services, traps attackers, and provides threat intelligence.

### Why This Tool?

| Capability | Description |
|---|---|
| 🎯 **Internal Threat Detection** | Targets lateral movement and internal reconnaissance, not just perimeter attacks |
| 🚨 **Early Warning System** | Instant Telegram notifications the moment your network is probed |
| 🤖 **Automated Response** | Auto-blocks attackers via `iptables` with configurable unban timers |
| 🔍 **Threat Intelligence** | Automatically fingerprints attacker machines with Nmap |
| 📡 **Router-Optimized** | Built for resource-constrained OpenWrt devices |

---

## ✨ Features

### 🔌 Deceptive Services (7 Ports)

| Port | Service | Banner Type | Emulated As |
|---|---|---|---|
| 22/TCP | SSH | Text | OpenSSH 8.9p1 Ubuntu |
| 23/TCP | Telnet | Text | MikroTik RouterOS 7.10.1 |
| 445/TCP | SMB | Binary | SMBv1 Negotiate Protocol |
| 3389/TCP | RDP | Binary | RDP Negotiate Response |
| 3306/TCP | MySQL | Binary | MySQL 8.0.36 Handshake |
| 6379/TCP | Redis | Text | Redis PONG Response |
| 8080/TCP | HTTP-Admin | Text | Apache Admin Panel HTML |

### 🛡️ Core Capabilities

- ✅ **Realistic banners** — text and binary, matching real service fingerprints
- 📱 **Telegram alerts** — instant, HTML-formatted notifications
- 🔍 **Auto Nmap scanning** — OS detection + service enumeration of attackers
- 🚫 **Auto-ban system** — `iptables` blocking with configurable duration
- ⏱️ **Auto-unban** — expiration handled by background timer threads
- 📝 **Comprehensive logging** — daily rotating logs + a dedicated ban log
- 🎨 **Colored console output** for readability
- 🧵 **Multi-threaded** connection handling
- 🔄 **Graceful shutdown** with signal handling
- 📋 **Whitelist support** — by IP and MAC address
- 🔒 **MAC tracking** via ARP table lookups
- 🖥️ **OpenWrt service** — `init.d`/`procd` script for auto-start on boot

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Honeypot Server                       │
├─────────────────────────────────────────────────────────┤
│  ┌────────┐  ┌─────────┐  ┌────────┐  ┌───────────┐    │
│  │Port 22 │  │Port 23  │  │Port 445│  │ Port 3389 │    │
│  │ (SSH)  │  │(Telnet) │  │ (SMB)  │  │  (RDP)    │    │
│  └───┬────┘  └────┬────┘  └───┬────┘  └─────┬─────┘    │
│      │            │           │              │          │
│  ┌───┴────────────┴───────────┴──────────────┴──────┐   │
│  │               Connection Handler                  │   │
│  └───────────────────────┬──────────────────────────┘   │
│                          │                               │
│        ┌─────────────────┼─────────────────┐            │
│        │                 │                 │            │
│   ┌────▼────┐      ┌─────▼──────┐    ┌─────▼─────┐      │
│   │ Logging │      │  Telegram   │    │   Nmap    │      │
│   │ System  │      │   Alerter   │    │  Scanner  │      │
│   └─────────┘      └─────────────┘    └───────────┘      │
│                          │                               │
│                   ┌──────▼──────┐                        │
│                   │ Ban Manager │                        │
│                   └──────┬──────┘                        │
│                          │                               │
│                   ┌──────▼──────┐                        │
│                   │  iptables   │                        │
│                   │    Rules    │                        │
│                   └─────────────┘                        │
└─────────────────────────────────────────────────────────┘
```

---

## 📦 Requirements

### System Requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| Python | 3.6+ | 3.9+ |
| RAM | 64 MB | 128 MB |
| Storage | 10 MB | 50 MB |
| Network | Any | Ethernet/Wi-Fi |
| OS | Linux/OpenWrt | OpenWrt 21.02+ |

### Dependencies

```bash
# Python packages
pip3 install requests

# System tools
sudo apt install nmap iptables          # Debian/Ubuntu
opkg update && opkg install nmap iptables  # OpenWrt
```

| Package | Purpose | Required For |
|---|---|---|
| `requests` | HTTP library | Telegram alerts |
| `nmap` | Network scanner | Auto-reconnaissance |
| `iptables` | Firewall | Auto-ban feature |

---

## 🚀 Installation

### Local Installation (Linux)

```bash
# 1. Clone the repository
git clone https://github.com/EngSajjad21/honeypot.git
cd honeypot

# 2. Install Python dependencies
pip3 install requests

# 3. Install system tools
sudo apt update
sudo apt install -y nmap iptables python3

# 4. Make the script executable
chmod +x honeypot.py

# 5. Edit configuration
nano config.json
# Set your Telegram bot token and chat ID

# 6. Run (requires root for ports < 1024)
sudo python3 honeypot.py
```

### OpenWrt Router Installation

```bash
# 1. SSH into your router
ssh root@192.168.1.1

# 2. Install dependencies
opkg update
opkg install python3 python3-pip nmap iptables

# 3. Install Python packages
pip3 install requests

# 4. Create the project directory
mkdir -p /etc/honeypot/logs
cd /etc/honeypot

# 5. Upload files via SCP (run on your local machine)
scp honeypot.py root@192.168.1.1:/etc/honeypot/
scp config.json root@192.168.1.1:/etc/honeypot/

# 6. Make executable
chmod +x /etc/honeypot/honeypot.py

# 7. Install the init.d service
cat > /etc/init.d/honeypot << 'EOF'
#!/bin/sh /etc/rc.common
START=99
STOP=10
USE_PROCD=1

PROG=/etc/honeypot/honeypot.py
CONFIG_FILE=/etc/honeypot/config.json

start_service() {
    echo "Starting Honeypot..."
    procd_open_instance
    procd_set_param command python3 "$PROG"
    procd_set_param respawn 3600 5 10
    procd_set_param stdout 1
    procd_set_param stderr 1
    procd_close_instance
}

stop_service() {
    echo "Stopping Honeypot..."
    pkill -f "python3.*honeypot.py" 2>/dev/null
}
EOF

chmod 755 /etc/init.d/honeypot

# 8. Enable and start the service
/etc/init.d/honeypot enable
/etc/init.d/honeypot start

# 9. Check status
/etc/init.d/honeypot status
```

### Quick Deploy (One Command)

```bash
# Local Linux testing (review the script before execution)
curl -O https://raw.githubusercontent.com/EngSajjad21/Honeypot/main/deploy.sh
less deploy.sh
bash deploy.sh

# Or manually:
mkdir -p ~/honeypot/logs && cd ~/honeypot
wget https://raw.githubusercontent.com/EngSajjad21/honeypot/main/honeypot.py
wget https://raw.githubusercontent.com/EngSajjad21/honeypot/main/config.json
pip3 install requests
sudo python3 honeypot.py
```

---

## ⚙️ Configuration

### Telegram Bot Setup

1. **Create a bot**
   - Open Telegram and message **@BotFather**
   - Send `/newbot` and follow the prompts
   - Copy the bot token (e.g. `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

2. **Get your chat ID**
   - Send any message to your new bot
   - Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
   - Copy the `chat.id` value

3. **Update `config.json`**

```json
{
    "telegram": {
        "enabled": true,
        "bot_token": "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz",
        "chat_id": "123456789",
        "startup_notification": true,
        "alert_notification": true
    }
}
```

### Ports Configuration

Customize which ports to open in `config.json`:

```json
{
    "honeypot_ports": {
        "22": {
            "name": "SSH",
            "banner_type": "text",
            "banner": "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.4\r\n"
        }
    }
}
```

### Security Settings

```json
{
    "security": {
        "ban_duration_seconds": 3600,
        "whitelist_ip": [
            "127.0.0.1",
            "192.168.1.1",
            "10.0.0.1"
        ],
        "whitelist_mac": [],
        "auto_ban_enabled": true,
        "ban_chains": ["INPUT", "FORWARD"]
    }
}
```

### Nmap Settings

```json
{
    "nmap": {
        "enabled": true,
        "scan_flags": "-O -sV -T4 --max-retries 1 --host-timeout 60s",
        "timeout_seconds": 120,
        "skip_private_ips": true,
        "skip_localhost": true
    }
}
```

---

## 💻 Usage

### Running Locally

```bash
# Basic run (ports above 1024)
python3 honeypot.py

# With sudo (all ports, including 22, 23, 445)
sudo python3 honeypot.py

# Custom config file
python3 honeypot.py /path/to/custom_config.json
```

### Running as a Service

```bash
/etc/init.d/honeypot start      # Start
/etc/init.d/honeypot stop       # Stop
/etc/init.d/honeypot restart    # Restart
/etc/init.d/honeypot status     # Check status
/etc/init.d/honeypot enable     # Auto-start on boot
/etc/init.d/honeypot disable    # Disable auto-start
```

### Testing

**From the local machine:**

```bash
telnet localhost 22                              # SSH banner
curl http://localhost:8080                       # HTTP admin page
echo "PING" | nc localhost 6379                   # Redis PONG
echo "" | nc localhost 445 | xxd | head -5        # SMB (binary)
nmap -p 22,23,445,3389,3306,6379,8080 localhost -sV
```

**From another device on the network:**

```bash
telnet 192.168.1.1 22
curl http://192.168.1.1:8080

# Trigger auto-ban (repeated connections)
for i in {1..5}; do telnet 192.168.1.1 22; done

# Check if banned (from the banned machine)
ping 192.168.1.1
```

**On the router (OpenWrt):**

```bash
/etc/init.d/honeypot status
tail -f /etc/honeypot/logs/honeypot_$(date +%Y%m%d).log
tail -f /etc/honeypot/logs/bans.log
iptables -L INPUT -n --line-numbers | grep honeypot
netstat -tlnp | grep python
```

---

## 📁 Project Structure

```
honeypot/
├── honeypot.py                  # Main honeypot script
├── config.json                  # Configuration file
├── deploy.sh                    # One-command deployment script
├── honeypot_init.sh             # OpenWrt init.d service script
├── logs/                        # Log directory (auto-created)
│   ├── honeypot_YYYYMMDD.log    # Daily activity logs
│   └── bans.log                 # Ban/unban history
├── README.md                    # This file
└── LICENSE                      # MIT License
```

---

## 🔧 How It Works

### 1. Service Deception Flow

```
Attacker connects to a port (e.g. 22)
        ↓
Honeypot accepts the connection
        ↓
Sends a fake service banner
        ↓
Logs IP, MAC, port, timestamp
        ↓
Records any data sent by the attacker
        ↓
Triggers auto-ban (if enabled)
        ↓
Starts an Nmap scan (if enabled)
        ↓
Sends a Telegram alert with full details
```

### 2. Ban Flow

```
Connection detected
        ↓
Check whitelist (IP + MAC)
        ↓ not whitelisted
Check if already banned
        ↓ not banned
Add iptables DROP rules
        ↓
Log to bans.log
        ↓
Schedule auto-unban timer
        ↓
Send Telegram ban notification
        ↓  [after ban_duration_seconds]
Remove iptables rules → log unban → notify
```

### 3. Nmap Scan Flow

```
Connection from IP X.X.X.X
        ↓
Skip if private/localhost (per config)
        ↓ external IP
Run: nmap -O -sV X.X.X.X
        ↓
Parse OS detection + open ports
        ↓
Include results in Telegram alert
```

---

## 🚫 Ban System

### How Banning Works

```bash
# Rules added when an attacker is banned:
iptables -I INPUT   1 -s ATTACKER_IP -j DROP -m comment --comment honeypot-ban-ATTACKER-IP
iptables -I FORWARD 1 -s ATTACKER_IP -j DROP -m comment --comment honeypot-ban-ATTACKER-IP
```

### Whitelist Configuration

```json
{
    "security": {
        "whitelist_ip": [
            "127.0.0.1",
            "192.168.1.1",
            "10.0.0.0/8"
        ],
        "whitelist_mac": [
            "aa:bb:cc:dd:ee:ff"
        ]
    }
}
```

### Ban Duration Examples

| Duration | Seconds | Use Case |
|---|---|---|
| 5 minutes | 300 | Testing |
| 1 hour | 3600 | Default |
| 24 hours | 86400 | Aggressive |
| 7 days | 604800 | Maximum |

### Manual Ban Management

```bash
# Check current bans
iptables -L INPUT -n | grep honeypot

# Manually unban an IP
iptables -D INPUT $(iptables -L INPUT -n --line-numbers | grep ATTACKER_IP | awk '{print $1}')
iptables -D FORWARD $(iptables -L FORWARD -n --line-numbers | grep ATTACKER_IP | awk '{print $1}')

# View ban history
cat /etc/honeypot/logs/bans.log
```

---

## 🔍 Nmap Integration

### Scan Flags

Default: `-O -sV -T4 --max-retries 1 --host-timeout 60s`

| Flag | Description |
|---|---|
| `-O` | OS detection |
| `-sV` | Service/version detection |
| `-T4` | Aggressive timing (faster) |
| `--max-retries 1` | Single retry per probe |
| `--host-timeout 60s` | 60-second timeout |

### Skipping Private IPs

The scanner automatically skips:
- `127.0.0.0/8` (localhost)
- `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` (private ranges)

Configure via:

```json
{
    "nmap": {
        "skip_private_ips": true,
        "skip_localhost": true
    }
}
```

---

## 📱 Telegram Alerts

### Alert Types

| Type | Trigger |
|---|---|
| **Startup** | System info, active services, config summary |
| **Connection Alert** | Attacker details, targeted service, data received |
| **Ban Notification** | IP banned, duration, MAC address |
| **Unban Notification** | Ban lifted automatically |
| **Shutdown** | Total connections handled |

### Sample Alert

```
⛔ INTRUSION ALERT #3 ⛔

📅 Time: 2026-07-16 01:30:15
⚠️ Threat Level: CRITICAL

━━━━━━━━━━━━━━━━━━━━━━
👤 Attacker Information
━━━━━━━━━━━━━━━━━━━━━━
🌐 IP Address: 192.168.1.100
🔌 Source Port: 54321
📱 MAC Address: aa:bb:cc:dd:ee:ff

━━━━━━━━━━━━━━━━━━━━━━
🎯 Target Information
━━━━━━━━━━━━━━━━━━━━━━
🖥️ Service: RDP
🔢 Port: 3389/TCP
📄 Banner Type: BINARY

━━━━━━━━━━━━━━━━━━━━━━
🔍 Nmap Scan Results
━━━━━━━━━━━━━━━━━━━━━━
🔄 Status: Completed ✅
💻 OS Detection: Windows 10 1903
🔓 Open Ports: 135, 445, 3389, 5985

━━━━━━━━━━━━━━━━━━━━━━
🛡️ Defense Action
━━━━━━━━━━━━━━━━━━━━━━
🚫 Ban Status: BANNED (60 min)
```

---

## 📝 Logging

### Log Files

| File | Format | Content |
|---|---|---|
| `honeypot_YYYYMMDD.log` | Daily | All activity, connections, errors |
| `bans.log` | Continuous | Ban/unban events with timestamps |

### Log Format

```
[YYYY-MM-DD HH:MM:SS] [LEVEL] [IP:PORT] Message
```

### Log Levels

| Level | Color | Description |
|---|---|---|
| INFO | 🔵 Blue | General information |
| SUCCESS | 🟢 Green | Successful operations |
| ALERT | 🔴 Red | Connection alerts |
| WARNING | 🟡 Yellow | Warnings |
| ERROR | 🔴 Red | Errors |
| CRITICAL | 🟣 Purple | Critical issues |

### Viewing Logs

```bash
# Real-time monitoring
tail -f /etc/honeypot/logs/honeypot_$(date +%Y%m%d).log

# Ban history
cat /etc/honeypot/logs/bans.log

# Search for a specific IP
grep "192.168.1.100" /etc/honeypot/logs/honeypot_*.log

# Count total connections
grep "ALERT" /etc/honeypot/logs/honeypot_*.log | wc -l
```

---

## 🔧 Troubleshooting

<details>
<summary><strong>Permission denied on ports below 1024</strong></summary>

```bash
sudo python3 honeypot.py
```
</details>

<details>
<summary><strong>No module named 'requests'</strong></summary>

```bash
pip3 install requests
```
</details>

<details>
<summary><strong>nmap: command not found</strong></summary>

```bash
sudo apt install nmap                      # Debian/Ubuntu
opkg update && opkg install nmap           # OpenWrt
```
</details>

<details>
<summary><strong>Telegram messages not received</strong></summary>

- Verify the bot token in `config.json`
- Send `/start` to your bot
- Confirm the chat ID is correct
- Test manually: `curl "https://api.telegram.org/bot<TOKEN>/getUpdates"`
</details>

<details>
<summary><strong>iptables errors</strong></summary>

```bash
which iptables                                    # Confirm it's installed
sudo iptables -L INPUT -n | grep honeypot         # Verify rules were added
tail -f logs/honeypot_$(date +%Y%m%d).log | grep ERROR
```
</details>

<details>
<summary><strong>Service won't start on OpenWrt</strong></summary>

```bash
/etc/init.d/honeypot status
logread | grep honeypot
python3 /etc/honeypot/honeypot.py    # Test manually first
```
</details>

---

## 🔒 Security Considerations

> ⚠️ **Important Warnings**
> - **Legal compliance** — ensure you comply with local laws regarding network monitoring and honeypots.
> - **No production systems** — do not deploy on critical production infrastructure.
> - **Network isolation** — consider a separate VLAN or isolated network segment.
> - **Resource usage** — Nmap scanning can be intensive on low-power routers.
> - **Ban carefully** — configure whitelists properly to avoid blocking legitimate devices.
> - **Log rotation** — monitor disk space usage for log files.
> - **Credentials** — never commit `config.json` with real Telegram tokens to a public repository.

### Best Practices

- ✅ Run with minimal privileges when possible
- ✅ Review and rotate logs regularly
- ✅ Keep Python and dependencies updated
- ✅ Test in an isolated environment first
- ✅ Document your deployment for incident response
- ✅ Configure whitelists before enabling auto-ban
- ✅ Monitor system resources (CPU, RAM, disk)

---

## 🗺 Roadmap

- [ ] Web dashboard for monitoring
- [ ] Database integration (SQLite/MySQL)
- [ ] Multiple Telegram chat support
- [ ] Email alerts
- [ ] GeoIP integration for attacker location
- [ ] Custom banner templates
- [ ] JSON API for external integrations
- [ ] Docker container support
- [ ] Full SMB/RDP protocol emulation
- [ ] Machine learning for attack pattern detection
- [ ] SIEM integration (Splunk, ELK)
- [ ] Mobile app for monitoring

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository
2. Create a feature branch — `git checkout -b feature/amazing-feature`
3. Commit your changes — `git commit -m 'Add amazing feature'`
4. Push to the branch — `git push origin feature/amazing-feature`
5. Open a Pull Request

### Development Setup

```bash
git clone https://github.com/EngSajjad21/honeypot.git
cd honeypot
pip3 install -r requirements.txt
python3 honeypot.py --debug
```

### Code Style

- Follow PEP 8
- Comment complex logic
- Update the README for new features
- Test on both Linux and OpenWrt

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2026 Eng-Sajjad

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## ⚠️ Disclaimer

This tool is intended for **educational and authorized security testing purposes only.**

- Do not use this tool on networks you do not own or have explicit permission to test.
- The authors are not responsible for any misuse or damage caused by this software.
- Ensure compliance with all applicable laws and regulations in your jurisdiction.
- Unauthorized network monitoring may be illegal in some countries.
- Always obtain written permission before deploying on any network.

---

## 👤 Author

**Eng-Sajjad**

- GitHub: [@EngSajjad21](https://github.com/EngSajjad21)

### 🙏 Acknowledgments

- OpenWrt Community
- Python Software Foundation
- Nmap Project
- Telegram Bot API
- All contributors and testers

<div align="center">

**Made with ❤️ for the security community**

⭐ Star this repo if you find it useful!

[Report Bug](https://github.com/EngSajjad21/honeypot/issues) • [Request Feature](https://github.com/EngSajjad21/honeypot/issues)

</div>

---

## 📦 Quick Reference Card

```bash
# ─── Installation ───
git clone https://github.com/EngSajjad21/honeypot.git
cd honeypot && pip3 install requests
sudo apt install nmap iptables -y

# ─── Configuration ───
nano config.json                            # Set Telegram token & chat ID

# ─── Running ───
sudo python3 honeypot.py                    # Full access
python3 honeypot.py                         # High ports only

# ─── Service (OpenWrt) ───
/etc/init.d/honeypot start|stop|restart|enable|disable

# ─── Testing ───
telnet localhost 22
curl http://localhost:8080
echo "PING" | nc localhost 6379
nmap -p 22,23,445,3389,3306,6379,8080 localhost

# ─── Monitoring ───
tail -f logs/honeypot_$(date +%Y%m%d).log
cat logs/bans.log
iptables -L INPUT -n | grep honeypot

# ─── Manual Unban ───
iptables -D INPUT $(iptables -L INPUT -n --line-numbers | grep IP | awk '{print $1}')
```

---

<div align="center">

*Version 5.0.0 | Last Updated: 2026-07-16*

</div>
