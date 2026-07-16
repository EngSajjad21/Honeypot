#!/bin/sh /etc/rc.common
# Advanced Honeypot Service for OpenWrt
# Version 5.0.0 - By EngSajjad21

START=99
STOP=10
USE_PROCD=1

PROG=/etc/honeypot/honeypot.py
CONFIG_FILE=/etc/honeypot/config.json
PIDFILE=/var/run/honeypot.pid

start_service() {
    echo "Starting Advanced Honeypot Service..."
    
    if [ ! -f "$CONFIG_FILE" ]; then
        echo "Error: Config file not found at $CONFIG_FILE"
        return 1
    fi
    
    if ! command -v python3 &> /dev/null; then
        echo "Error: python3 not found"
        return 1
    fi
    
    procd_open_instance
    procd_set_param command python3 "$PROG"
    procd_set_param respawn 3600 5 10
    procd_set_param stdout 1
    procd_set_param stderr 1
    procd_set_param pidfile "$PIDFILE"
    procd_close_instance
    
    echo "Honeypot service started successfully"
}

stop_service() {
    echo "Stopping Honeypot Service..."
    
    if [ -f "$PIDFILE" ]; then
        kill -TERM $(cat "$PIDFILE") 2>/dev/null
        rm -f "$PIDFILE"
    fi
    
    pkill -f "python3.*honeypot.py" 2>/dev/null
    
    echo "Honeypot service stopped"
}

reload_service() {
    echo "Reloading Honeypot Service..."
    stop_service
    sleep 2
    start_service
}
