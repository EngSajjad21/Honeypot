#!/bin/bash
# Quick Deployment Script for Advanced Honeypot
# Usage: curl -sSL https://raw.githubusercontent.com/EngSajjad21/honeypot/main/deploy.sh | bash

set -e

echo "========================================="
echo "  Advanced Honeypot v5.0.0 Deployer"
echo "  By EngSajjad21"
echo "========================================="

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}[✗] Python3 not found! Installing...${NC}"
    sudo apt update && sudo apt install -y python3 python3-pip
fi

# Install Python dependencies
echo -e "${BLUE}[ℹ] Installing Python dependencies...${NC}"
pip3 install requests

# Check optional tools
if ! command -v nmap &> /dev/null; then
    echo -e "${YELLOW}[⚠] Nmap not found. Installing...${NC}"
    sudo apt install -y nmap
fi

if ! command -v iptables &> /dev/null; then
    echo -e "${YELLOW}[⚠] iptables not found. Installing...${NC}"
    sudo apt install -y iptables
fi

# Create directories
echo -e "${BLUE}[ℹ] Creating project directories...${NC}"
mkdir -p /etc/honeypot/logs
chmod 755 /etc/honeypot
chmod 755 /etc/honeypot/logs

# Download files from GitHub
echo -e "${BLUE}[ℹ] Downloading project files...${NC}"
REPO="https://raw.githubusercontent.com/EngSajjad21/honeypot/main"

wget -q "$REPO/honeypot.py" -O /etc/honeypot/honeypot.py
wget -q "$REPO/config.json" -O /etc/honeypot/config.json
chmod +x /etc/honeypot/honeypot.py

# Install init.d service
echo -e "${BLUE}[ℹ] Installing OpenWrt service...${NC}"
wget -q "$REPO/honeypot_init.sh" -O /etc/init.d/honeypot
chmod 755 /etc/init.d/honeypot

echo ""
echo -e "${GREEN}✅ Installation Complete!${NC}"
echo ""
echo -e "${BLUE}Next Steps:${NC}"
echo "  1. Edit config:  nano /etc/honeypot/config.json"
echo "  2. Start service: /etc/init.d/honeypot start"
echo "  3. Check logs:   tail -f /etc/honeypot/logs/honeypot_\$(date +%Y%m%d).log"
echo ""
echo -e "${YELLOW}⚠ Don't forget to set your Telegram bot token and chat ID!${NC}"
