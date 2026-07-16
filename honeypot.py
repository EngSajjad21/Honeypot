#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Advanced Internal Deceptive Honeypot - Phase 5 (Final)
Internal deception system for OpenWrt home router
Version: 5.0.0 - Auto-Ban + Service Integration
"""

import socket
import threading
import json
import os
import sys
import signal
import time
import subprocess
import re
from datetime import datetime
from pathlib import Path

# Try to import requests for Telegram (optional dependency)
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    print("[⚠] Warning: 'requests' library not found. Telegram alerts disabled.")
    print("[ℹ] Install with: pip3 install requests")


# ============== Helper Functions ==============
def ip_to_int(ip):
    """Convert IP address to integer for range checking"""
    try:
        parts = ip.split('.')
        return (int(parts[0]) << 24) + (int(parts[1]) << 16) + (int(parts[2]) << 8) + int(parts[3])
    except:
        return 0


# ============== Global Configuration ==============
class HoneypotConfig:
    """Configuration management class"""
    
    def __init__(self, config_file="config.json"):
        """Load configuration from JSON file"""
        self.config_file = config_file
        self.load_config()
        self.adjust_paths()
        self.setup_directories()
        self.process_banners()
        
    def load_config(self):
        """Load JSON configuration file"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print(f"[✓] Configuration loaded: {self.config_file}")
        except FileNotFoundError:
            print(f"[✗] Error: Configuration file not found: {self.config_file}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"[✗] Error: Invalid JSON format: {e}")
            sys.exit(1)
    
    def process_banners(self):
        """Convert string-escaped binary banners to actual bytes"""
        for port, settings in self.config['honeypot_ports'].items():
            if settings.get('banner_type') == 'binary':
                banner_str = settings['banner']
                try:
                    banner_bytes = self._decode_escaped_string(banner_str)
                    settings['banner'] = banner_bytes
                except Exception as e:
                    print(f"[⚠] Warning: Failed to decode binary banner for {settings['name']}: {e}")
                    settings['banner'] = banner_str.encode('latin-1', errors='ignore')
    
    def _decode_escaped_string(self, escaped_str):
        """Convert escaped hex string to actual bytes"""
        escaped_str = escaped_str.replace(' ', '').replace('\n', '')
        
        try:
            return escaped_str.encode('latin-1').decode('unicode_escape').encode('latin-1')
        except:
            pass
        
        try:
            result = bytearray()
            i = 0
            while i < len(escaped_str):
                if escaped_str[i] == '\\' and i + 3 < len(escaped_str) and escaped_str[i+1] == 'x':
                    hex_val = escaped_str[i+2:i+4]
                    result.append(int(hex_val, 16))
                    i += 4
                else:
                    result.append(ord(escaped_str[i]))
                    i += 1
            return bytes(result)
        except:
            pass
        
        return escaped_str.encode('latin-1', errors='ignore')
    
    def adjust_paths(self):
        """Auto-adjust paths based on environment"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        config_in_current = os.path.join(current_dir, "config.json")
        
        if os.path.abspath(self.config_file) == os.path.abspath(config_in_current):
            if not os.access('/etc', os.W_OK):
                print("[ℹ] Detected local execution (no root privileges)")
                print("[ℹ] Adjusting paths for local environment...")
                
                self.config['project']['base_dir'] = current_dir
                self.config['project']['log_dir'] = os.path.join(current_dir, "logs")
                
                print(f"[✓] Base directory: {current_dir}")
                print(f"[✓] Logs directory: {os.path.join(current_dir, 'logs')}")
    
    def setup_directories(self):
        """Create required directories"""
        log_dir = Path(self.config['project']['log_dir'])
        base_dir = Path(self.config['project']['base_dir'])
        
        try:
            base_dir.mkdir(parents=True, exist_ok=True)
            log_dir.mkdir(parents=True, exist_ok=True)
            print(f"[✓] Logs directory ready: {log_dir}")
        except PermissionError:
            print(f"[✗] Error: Insufficient permissions to create directories")
            print(f"[ℹ] Try running as root: sudo python3 honeypot.py")
            sys.exit(1)
        except Exception as e:
            print(f"[✗] Unexpected error creating directories: {e}")
            sys.exit(1)
        
    def get_log_path(self):
        """Get daily log file path"""
        today = datetime.now().strftime("%Y%m%d")
        log_dir = self.config['project']['log_dir']
        return os.path.join(log_dir, f"honeypot_{today}.log")
    
    def get_ban_log_path(self):
        """Get ban log file path"""
        log_dir = self.config['project']['log_dir']
        return os.path.join(log_dir, "bans.log")


# ============== Logging System ==============
class HoneypotLogger:
    """Advanced logging system with colored output"""
    
    def __init__(self, config):
        self.config = config
        self.log_file = config.get_log_path()
        self.ban_log_file = config.get_ban_log_path()
        self.console_output = config.config['logging']['console_output']
        self.file_output = config.config['logging']['file_output']
        
    def log_event(self, level, message, ip_source="N/A", port="N/A"):
        """Log event to console and file"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if ip_source != "N/A" or port != "N/A":
            log_message = f"[{timestamp}] [{level}] [{ip_source}:{port}] {message}"
        else:
            log_message = f"[{timestamp}] [{level}] {message}"
        
        if self.console_output:
            self._print_colored(level, log_message)
        
        if self.file_output:
            self._write_to_file(self.log_file, log_message)
    
    def log_ban(self, action, ip, mac="N/A", duration=None):
        """Log ban/unban events to bans.log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if action == "BAN":
            log_message = f"[{timestamp}] [BAN] IP: {ip} | MAC: {mac} | Duration: {duration}s"
        elif action == "UNBAN":
            log_message = f"[{timestamp}] [UNBAN] IP: {ip} | MAC: {mac} | Ban lifted"
        else:
            log_message = f"[{timestamp}] [{action}] IP: {ip} | MAC: {mac}"
        
        if self.console_output:
            if action == "BAN":
                self._print_colored('ALERT', log_message)
            else:
                self._print_colored('SUCCESS', log_message)
        
        if self.file_output:
            self._write_to_file(self.ban_log_file, log_message)
    
    def _print_colored(self, level, message):
        """Print colored output based on severity level"""
        colors = {
            'INFO': '\033[94m',
            'SUCCESS': '\033[92m',
            'ALERT': '\033[91m',
            'WARNING': '\033[93m',
            'ERROR': '\033[91m',
            'CRITICAL': '\033[95m',
        }
        reset = '\033[0m'
        color = colors.get(level, '')
        print(f"{color}{message}{reset}")
    
    def _write_to_file(self, filepath, message):
        """Write message to log file"""
        try:
            with open(filepath, 'a', encoding='utf-8') as f:
                f.write(message + '\n')
        except Exception as e:
            print(f"[✗] Log write error: {e}")


# ============== IP Ban Manager ==============
class BanManager:
    """Manages IP banning/unbanning using iptables"""
    
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.security_config = config.config['security']
        self.enabled = self.security_config.get('auto_ban_enabled', False)
        self.ban_duration = self.security_config.get('ban_duration_seconds', 3600)
        self.whitelist_ip = set(self.security_config.get('whitelist_ip', []))
        self.whitelist_mac = set(self.security_config.get('whitelist_mac', []))
        self.ban_chains = self.security_config.get('ban_chains', ['INPUT', 'FORWARD'])
        self.iptables_bin = self.security_config.get('iptables_bin', '/usr/sbin/iptables')
        self.banned_ips = {}  # IP -> unban_time mapping
        self.unban_threads = {}  # IP -> timer thread
        self.ban_lock = threading.Lock()
        
        if self.enabled:
            self.check_iptables()
            self.cleanup_existing_rules()
    
    def check_iptables(self):
        """Check if iptables is available"""
        try:
            result = subprocess.run([self.iptables_bin, '--version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                version = result.stdout.strip().split('\n')[0]
                self.logger.log_event('SUCCESS', f"iptables found: {version}")
            else:
                self.logger.log_event('WARNING', "iptables check failed. Auto-ban disabled.")
                self.enabled = False
        except FileNotFoundError:
            self.logger.log_event('WARNING', f"iptables not found at {self.iptables_bin}. Auto-ban disabled.")
            self.enabled = False
        except Exception as e:
            self.logger.log_event('WARNING', f"iptables check error: {e}. Auto-ban disabled.")
            self.enabled = False
    
    def cleanup_existing_rules(self):
        """Remove any existing honeypot ban rules on startup"""
        self.logger.log_event('INFO', "Cleaning up existing honeypot ban rules...")
        
        for chain in self.ban_chains:
            try:
                # List rules and find honeypot bans
                result = subprocess.run(
                    [self.iptables_bin, '-L', chain, '-n', '--line-numbers'],
                    capture_output=True, text=True, timeout=10
                )
                
                if result.returncode == 0:
                    lines = result.stdout.split('\n')[::-1]  # Reverse to delete from bottom
                    for line in lines:
                        if 'honeypot-ban' in line:
                            # Extract rule number
                            match = re.match(r'(\d+)', line.strip())
                            if match:
                                rule_num = match.group(1)
                                subprocess.run(
                                    [self.iptables_bin, '-D', chain, rule_num],
                                    capture_output=True, timeout=5
                                )
            except:
                pass
        
        self.logger.log_event('SUCCESS', "Cleanup complete")
    
    def is_whitelisted(self, ip, mac="Unknown"):
        """Check if IP or MAC is whitelisted"""
        if ip in self.whitelist_ip:
            self.logger.log_event('INFO', f"IP {ip} is whitelisted, skipping ban")
            return True
        
        if mac != "Unknown" and mac in self.whitelist_mac:
            self.logger.log_event('INFO', f"MAC {mac} is whitelisted, skipping ban")
            return True
        
        return False
    
    def is_already_banned(self, ip):
        """Check if IP is already banned"""
        with self.ban_lock:
            if ip in self.banned_ips:
                # Check if ban is still active
                if time.time() < self.banned_ips[ip]:
                    return True
                else:
                    # Ban expired, clean up
                    del self.banned_ips[ip]
                    self.unban_threads.pop(ip, None)
        
        # Also check iptables directly
        try:
            for chain in self.ban_chains:
                result = subprocess.run(
                    [self.iptables_bin, '-L', chain, '-n'],
                    capture_output=True, text=True, timeout=5
                )
                if f'honeypot-ban-{ip.replace(".", "-")}' in result.stdout:
                    return True
        except:
            pass
        
        return False
    
    def ban_ip(self, ip, mac="Unknown"):
        """Ban an IP address using iptables"""
        if not self.enabled:
            return False
        
        if self.is_whitelisted(ip, mac):
            return False
        
        if self.is_already_banned(ip):
            self.logger.log_event('WARNING', f"IP {ip} is already banned")
            return False
        
        success = True
        comment = f"honeypot-ban-{ip.replace('.', '-')}"
        
        # Add ban rules to all configured chains
        for chain in self.ban_chains:
            try:
                cmd = [
                    self.iptables_bin, '-I', chain, '1',
                    '-s', ip,
                    '-j', 'DROP',
                    '-m', 'comment', '--comment', comment
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                
                if result.returncode != 0:
                    self.logger.log_event('ERROR', f"iptables error on {chain}: {result.stderr.strip()}")
                    success = False
                else:
                    self.logger.log_event('SUCCESS', f"Rule added to {chain} chain for {ip}")
                    
            except Exception as e:
                self.logger.log_event('ERROR', f"Failed to add iptables rule ({chain}): {e}")
                success = False
        
        if success:
            # Track ban
            unban_time = time.time() + self.ban_duration
            with self.ban_lock:
                self.banned_ips[ip] = unban_time
            
            # Log ban
            self.logger.log_ban("BAN", ip, mac, self.ban_duration)
            
            # Schedule unban
            unban_thread = threading.Timer(self.ban_duration, self.unban_ip, args=[ip, mac])
            unban_thread.daemon = True
            unban_thread.start()
            
            with self.ban_lock:
                self.unban_threads[ip] = unban_thread
            
            self.logger.log_event('ALERT', 
                f"🚫 BANNED: {ip} (MAC: {mac}) for {self.ban_duration}s ({self.ban_duration//60} minutes)")
            
            return True
        
        return False
    
    def unban_ip(self, ip, mac="Unknown"):
        """Remove ban for an IP address"""
        comment = f"honeypot-ban-{ip.replace('.', '-')}"
        success = True
        
        for chain in self.ban_chains:
            try:
                # Find and delete the rule
                list_cmd = [self.iptables_bin, '-L', chain, '-n', '--line-numbers']
                result = subprocess.run(list_cmd, capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0:
                    for line in result.stdout.split('\n'):
                        if comment in line:
                            match = re.match(r'(\d+)', line.strip())
                            if match:
                                rule_num = match.group(1)
                                del_cmd = [self.iptables_bin, '-D', chain, rule_num]
                                subprocess.run(del_cmd, capture_output=True, timeout=5)
                                self.logger.log_event('SUCCESS', f"Rule removed from {chain} for {ip}")
                                
            except Exception as e:
                self.logger.log_event('ERROR', f"Failed to remove iptables rule ({chain}): {e}")
                success = False
        
        # Clean up tracking
        with self.ban_lock:
            self.banned_ips.pop(ip, None)
            self.unban_threads.pop(ip, None)
        
        if success:
            self.logger.log_ban("UNBAN", ip, mac)
            self.logger.log_event('SUCCESS', f"✅ UNBANNED: {ip} (MAC: {mac}) - Ban lifted automatically")
        
        return success
    
    def force_unban_all(self):
        """Force unban all IPs (for shutdown)"""
        self.logger.log_event('WARNING', "Force unbanning all IPs...")
        
        banned_copy = list(self.banned_ips.keys())
        for ip in banned_copy:
            self.unban_ip(ip)
        
        self.logger.log_event('SUCCESS', f"All {len(banned_copy)} IPs unbanned")


# ============== Nmap Scanner ==============
class NmapScanner:
    """Nmap scanning system for attacker reconnaissance"""
    
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.nmap_config = config.config['nmap']
        self.enabled = self.nmap_config.get('enabled', False)
        self.scan_flags = self.nmap_config.get('scan_flags', '-O -sV -T4')
        self.timeout = self.nmap_config.get('timeout_seconds', 120)
        self.skip_private = self.nmap_config.get('skip_private_ips', True)
        self.skip_localhost = self.nmap_config.get('skip_localhost', True)
        self.active_scans = {}
        self.scan_lock = threading.Lock()
        
        if self.enabled:
            self.check_nmap_installed()
    
    def check_nmap_installed(self):
        """Check if nmap is available on the system"""
        try:
            result = subprocess.run(['which', 'nmap'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                nmap_path = result.stdout.strip()
                self.logger.log_event('SUCCESS', f"Nmap found at: {nmap_path}")
                
                version_result = subprocess.run(['nmap', '--version'], 
                                              capture_output=True, text=True, timeout=5)
                version_line = version_result.stdout.split('\n')[0]
                self.logger.log_event('INFO', f"Nmap version: {version_line}")
            else:
                self.logger.log_event('WARNING', "Nmap not found! Scanning disabled.")
                self.logger.log_event('INFO', "Install with: sudo apt install nmap")
                self.enabled = False
        except Exception as e:
            self.logger.log_event('WARNING', f"Nmap check failed: {e}. Scanning disabled.")
            self.enabled = False
    
    def is_private_ip(self, ip):
        """Check if IP address is private/internal"""
        private_ranges = [
            (ip_to_int('10.0.0.0'), ip_to_int('10.255.255.255')),
            (ip_to_int('172.16.0.0'), ip_to_int('172.31.255.255')),
            (ip_to_int('192.168.0.0'), ip_to_int('192.168.255.255')),
            (ip_to_int('127.0.0.0'), ip_to_int('127.255.255.255')),
        ]
        
        try:
            ip_int = ip_to_int(ip)
            for start, end in private_ranges:
                if start <= ip_int <= end:
                    return True
        except:
            pass
        return False
    
    def should_scan(self, ip):
        """Determine if IP should be scanned"""
        if not self.enabled:
            return False
        
        if ip in self.active_scans:
            self.logger.log_event('INFO', f"Nmap: Already scanning {ip}, skipping duplicate")
            return False
        
        if self.skip_localhost and ip in ['127.0.0.1', '::1', 'localhost', '0:0:0:0:0:0:0:1']:
            self.logger.log_event('INFO', f"Nmap: Skipping localhost ({ip})")
            return False
        
        if self.skip_private and self.is_private_ip(ip):
            self.logger.log_event('INFO', f"Nmap: Skipping private IP ({ip})")
            return False
        
        return True
    
    def scan_target(self, ip, callback=None):
        """Perform nmap scan on target IP"""
        if not self.should_scan(ip):
            if callback:
                callback({
                    'ip': ip,
                    'success': False,
                    'output': '',
                    'os_detection': 'Skipped',
                    'open_ports': [],
                    'scan_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'error': 'Scan skipped (private IP/duplicate)'
                })
            return None
        
        with self.scan_lock:
            self.active_scans[ip] = True
        
        self.logger.log_event('INFO', f"🔍 Starting Nmap scan on {ip}...")
        
        scan_result = {
            'ip': ip,
            'success': False,
            'output': '',
            'os_detection': 'Unknown',
            'open_ports': [],
            'scan_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'error': None
        }
        
        try:
            cmd = ['nmap'] + self.scan_flags.split() + [ip]
            self.logger.log_event('INFO', f"Nmap command: {' '.join(cmd)}")
            
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            scan_result['output'] = process.stdout
            
            if process.returncode == 0 or process.returncode == 1:
                scan_result['success'] = True
                scan_result['os_detection'] = self.parse_os_detection(process.stdout)
                scan_result['open_ports'] = self.parse_open_ports(process.stdout)
                
                self.logger.log_event('SUCCESS', 
                    f"Nmap scan completed for {ip}: {len(scan_result['open_ports'])} ports open, OS: {scan_result['os_detection']}")
            else:
                scan_result['error'] = f"nmap exited with code {process.returncode}"
                self.logger.log_event('ERROR', f"Nmap scan failed for {ip}: {scan_result['error']}")
                
        except subprocess.TimeoutExpired:
            scan_result['error'] = f"Scan timed out after {self.timeout}s"
            self.logger.log_event('WARNING', f"Nmap: Scan timeout for {ip}")
        except FileNotFoundError:
            scan_result['error'] = "nmap binary not found"
            self.logger.log_event('ERROR', "Nmap: Binary not found!")
            self.enabled = False
        except Exception as e:
            scan_result['error'] = str(e)
            self.logger.log_event('ERROR', f"Nmap: Scan error for {ip}: {e}")
        
        finally:
            with self.scan_lock:
                self.active_scans.pop(ip, None)
            
            if callback:
                try:
                    callback(scan_result)
                except Exception as e:
                    self.logger.log_event('ERROR', f"Nmap callback error: {e}")
        
        return scan_result
    
    def parse_os_detection(self, nmap_output):
        """Extract OS detection from nmap output"""
        patterns = [
            r'OS details: (.+)',
            r'Running: (.+)',
            r'OS CPE: (.+)',
            r'Device type: (.+)',
            r'Aggressive OS guesses: (.+?)\(',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, nmap_output)
            if match:
                return match.group(1).strip()
        
        lines = nmap_output.split('\n')
        in_os_section = False
        os_guesses = []
        
        for line in lines:
            if 'OS detection performed' in line or 'OS guesses:' in line:
                in_os_section = True
                continue
            if in_os_section:
                if line.strip() == '' or 'Network Distance' in line:
                    break
                clean_line = line.strip().strip('|-_ ')
                if clean_line and '%' not in clean_line:
                    os_guesses.append(clean_line)
        
        if os_guesses:
            return os_guesses[0]
        
        return 'Not detected'
    
    def parse_open_ports(self, nmap_output):
        """Extract open ports from nmap output"""
        ports = []
        
        for line in nmap_output.split('\n'):
            match = re.match(r'(\d+)/(tcp|udp)\s+open\s+(.+)', line)
            if match:
                port_num = match.group(1)
                protocol = match.group(2)
                service = match.group(3).strip()
                service = re.sub(r'\s+', ' ', service)
                
                ports.append({
                    'port': port_num,
                    'protocol': protocol,
                    'service': service
                })
        
        return ports
    
    def format_scan_results(self, scan_result):
        """Format scan results for Telegram/display"""
        if not scan_result.get('success', False):
            error_msg = scan_result.get('error', 'Unknown error')
            return f"❌ Scan failed: {error_msg}"
        
        output = []
        output.append(f"🎯 <b>Target:</b> <code>{scan_result['ip']}</code>")
        output.append(f"🕐 <b>Scan Time:</b> {scan_result.get('scan_time', 'Unknown')}")
        output.append(f"💻 <b>OS Detection:</b> {scan_result.get('os_detection', 'Unknown')}")
        
        ports = scan_result.get('open_ports', [])
        if ports:
            output.append(f"\n🔓 <b>Open Ports Found ({len(ports)}):</b>")
            for port_info in ports[:15]:
                output.append(f"  • <code>{port_info['port']}/{port_info['protocol']}</code> → {port_info['service']}")
            if len(ports) > 15:
                output.append(f"  ... and {len(ports) - 15} more ports")
        else:
            output.append("\n🔒 <b>Open Ports:</b> None detected (host may be down)")
        
        return "\n".join(output)


# ============== Telegram Alert System ==============
class TelegramAlerter:
    """Telegram notification system for real-time alerts"""
    
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.telegram_config = config.config['telegram']
        self.enabled = self.telegram_config.get('enabled', False)
        self.bot_token = self.telegram_config.get('bot_token', '')
        self.chat_id = self.telegram_config.get('chat_id', '')
        self.max_length = self.telegram_config.get('max_message_length', 3500)
        self.retry_attempts = self.telegram_config.get('retry_attempts', 3)
        self.retry_delay = self.telegram_config.get('retry_delay_seconds', 2)
        
        if self.enabled:
            self.validate_config()
    
    def validate_config(self):
        """Validate Telegram configuration"""
        if not REQUESTS_AVAILABLE:
            self.logger.log_event('WARNING', "Telegram: 'requests' library not installed. Alerts disabled.")
            self.enabled = False
            return
        
        if not self.bot_token or self.bot_token == "YOUR_BOT_TOKEN_HERE":
            self.logger.log_event('WARNING', "Telegram: Bot token not configured. Alerts disabled.")
            self.enabled = False
            return
        
        if not self.chat_id or self.chat_id == "YOUR_CHAT_ID_HERE":
            self.logger.log_event('WARNING', "Telegram: Chat ID not configured. Alerts disabled.")
            self.enabled = False
            return
        
        self.test_connection()
    
    def test_connection(self):
        """Test Telegram API connection"""
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/getMe"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                bot_info = response.json()
                self.logger.log_event('SUCCESS', f"Telegram: Connected to @{bot_info['result'].get('username', 'Unknown')}")
            else:
                self.logger.log_event('ERROR', f"Telegram: Connection failed (HTTP {response.status_code})")
                self.enabled = False
        except Exception as e:
            self.logger.log_event('ERROR', f"Telegram: Connection error - {e}")
            self.enabled = False
    
    def send_message(self, message, parse_mode='HTML'):
        """Send message to Telegram with retry logic"""
        if not self.enabled:
            return False
        
        if len(message) > self.max_length:
            message = message[:self.max_length - 100] + "\n\n... [Message truncated]"
        
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            'chat_id': self.chat_id,
            'text': message,
            'parse_mode': parse_mode,
            'disable_web_page_preview': True
        }
        
        for attempt in range(self.retry_attempts):
            try:
                response = requests.post(url, json=payload, timeout=10)
                
                if response.status_code == 200:
                    return True
                elif response.status_code == 429:
                    retry_after = response.json().get('parameters', {}).get('retry_after', self.retry_delay)
                    self.logger.log_event('WARNING', f"Telegram: Rate limited. Waiting {retry_after}s...")
                    time.sleep(retry_after)
                else:
                    self.logger.log_event('ERROR', f"Telegram: HTTP {response.status_code}")
                    
            except Exception as e:
                if attempt < self.retry_attempts - 1:
                    time.sleep(self.retry_delay)
                else:
                    self.logger.log_event('ERROR', f"Telegram: All attempts failed - {e}")
                    return False
        
        return False
    
    def send_startup_notification(self, ports_config, host_info):
        """Send startup notification"""
        if not self.enabled or not self.telegram_config.get('startup_notification', True):
            return
        
        services_list = ""
        service_icons = {
            'SSH': '🔑', 'Telnet': '📟', 'SMB': '📁',
            'RDP': '🖥️', 'MySQL': '🗄️', 'Redis': '⚡', 'HTTP-Admin': '🌐'
        }
        
        for port, settings in ports_config.items():
            icon = service_icons.get(settings['name'], '🔸')
            services_list += f"{icon} <code>{port}/TCP</code> → {settings['name']}\n"
        
        message = f"""
🚨 <b>Honeypot System Started</b> 🚨

📅 <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🖥️ <b>Host:</b> {host_info.get('hostname', 'Unknown')}
🌐 <b>Local IP:</b> <code>{host_info.get('local_ip', 'Unknown')}</code>
🌍 <b>Public IP:</b> <code>{host_info.get('public_ip', 'Unknown')}</code>
🔍 <b>Nmap Scanning:</b> {'✅ Enabled' if self.config.config['nmap']['enabled'] else '❌ Disabled'}
🛡️ <b>Auto-Ban:</b> {'✅ Enabled' if self.config.config['security']['auto_ban_enabled'] else '❌ Disabled'}

━━━━━━━━━━━━━━━━━━━━━━
📋 <b>Active Services ({len(ports_config)} ports):</b>
{services_list}
━━━━━━━━━━━━━━━━━━━━━━

🟢 <b>Status:</b> Monitoring, Scanning & Auto-Banning Active
⚠️ <b>Mode:</b> Internal Deception + Active Defense

#Honeypot #Security #AutoBan
        """.strip()
        
        self.send_message(message)
    
    def send_alert(self, attack_info):
        """Send connection alert with full details"""
        if not self.enabled or not self.telegram_config.get('alert_notification', True):
            return
        
        timestamp = attack_info.get('timestamp', '')
        ip_source = attack_info.get('ip_source', 'Unknown')
        source_port = attack_info.get('source_port', 'Unknown')
        target_port = attack_info.get('target_port', 'Unknown')
        service_name = attack_info.get('service_name', 'Unknown')
        connection_number = attack_info.get('connection_number', 0)
        banner_type = attack_info.get('banner_type', 'text')
        mac_address = attack_info.get('mac_address', 'N/A')
        data_received = attack_info.get('data_received', 'None')
        scan_results = attack_info.get('scan_results', None)
        scan_status = attack_info.get('scan_status', 'Not started')
        ban_status = attack_info.get('ban_status', 'Not banned')
        
        service_icons = {
            'SSH': '🔑', 'Telnet': '📟', 'SMB': '📁',
            'RDP': '🖥️', 'MySQL': '🗄️', 'Redis': '⚡', 'HTTP-Admin': '🌐'
        }
        icon = service_icons.get(service_name, '🔍')
        
        threat_levels = {
            'SSH': ('HIGH', '🔴'),
            'Telnet': ('MEDIUM', '🟡'),
            'SMB': ('HIGH', '🔴'),
            'RDP': ('CRITICAL', '⛔'),
            'MySQL': ('HIGH', '🔴'),
            'Redis': ('HIGH', '🔴'),
            'HTTP-Admin': ('MEDIUM', '🟡')
        }
        threat_level, threat_icon = threat_levels.get(service_name, ('UNKNOWN', '⚪'))
        
        message = f"""
{threat_icon} <b>INTRUSION ALERT #{connection_number}</b> {threat_icon}

📅 <b>Time:</b> {timestamp}
⚠️ <b>Threat Level:</b> {threat_level}

━━━━━━━━━━━━━━━━━━━━━━
👤 <b>Attacker Information</b>
━━━━━━━━━━━━━━━━━━━━━━
🌐 <b>IP Address:</b> <code>{ip_source}</code>
🔌 <b>Source Port:</b> <code>{source_port}</code>
📱 <b>MAC Address:</b> <code>{mac_address}</code>

━━━━━━━━━━━━━━━━━━━━━━
🎯 <b>Target Information</b>
━━━━━━━━━━━━━━━━━━━━━━
{icon} <b>Service:</b> {service_name}
🔢 <b>Port:</b> <code>{target_port}/TCP</code>
📄 <b>Banner Type:</b> {banner_type.upper()}
        """
        
        if data_received and data_received != 'None':
            message += f"""
━━━━━━━━━━━━━━━━━━━━━━
📥 <b>Attacker Data Received</b>
━━━━━━━━━━━━━━━━━━━━━━
<pre>{data_received[:500]}</pre>
            """
        
        message += f"""
━━━━━━━━━━━━━━━━━━━━━━
🔍 <b>Nmap Scan Results</b>
━━━━━━━━━━━━━━━━━━━━━━
🔄 <b>Status:</b> {scan_status}
        """
        
        if scan_results:
            if isinstance(scan_results, str):
                message += f"\n{scan_results}"
        
        message += f"""
━━━━━━━━━━━━━━━━━━━━━━
🛡️ <b>Defense Action</b>
━━━━━━━━━━━━━━━━━━━━━━
🚫 <b>Ban Status:</b> {ban_status}

#Alert #{service_name} #Threat_{threat_level}
        """
        
        self.send_message(message.strip())
    
    def send_ban_notification(self, ip, mac, duration):
        """Send ban notification"""
        if not self.enabled:
            return
        
        message = f"""
🚫 <b>AUTO-BAN EXECUTED</b> 🚫

📅 <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🌐 <b>IP Address:</b> <code>{ip}</code>
📱 <b>MAC Address:</b> <code>{mac}</code>
⏱️ <b>Duration:</b> {duration//60} minutes ({duration} seconds)

━━━━━━━━━━━━━━━━━━━━━━
🛡️ <b>Action:</b> IP Blocked via iptables
🔄 <b>Auto-Unban:</b> Scheduled

#Ban #Blocked #Security
        """.strip()
        
        self.send_message(message)
    
    def send_unban_notification(self, ip, mac):
        """Send unban notification"""
        if not self.enabled:
            return
        
        message = f"""
✅ <b>AUTO-UNBAN EXECUTED</b> ✅

📅 <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🌐 <b>IP Address:</b> <code>{ip}</code>
📱 <b>MAC Address:</b> <code>{mac}</code>

━━━━━━━━━━━━━━━━━━━━━━
🔄 <b>Status:</b> Ban lifted automatically

#Unban #Security
        """.strip()
        
        self.send_message(message)


# ============== System Information ==============
def get_system_info():
    """Collect system information for notifications"""
    import platform
    
    info = {
        'hostname': platform.node(),
        'local_ip': 'Unknown',
        'public_ip': 'Unknown'
    }
    
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        info['local_ip'] = s.getsockname()[0]
        s.close()
    except:
        try:
            info['local_ip'] = socket.gethostbyname(socket.gethostname())
        except:
            pass
    
    try:
        if REQUESTS_AVAILABLE:
            response = requests.get('https://api.ipify.org?format=json', timeout=5)
            if response.status_code == 200:
                info['public_ip'] = response.json().get('ip', 'Unknown')
    except:
        pass
    
    return info


# ============== Core Honeypot Service ==============
class HoneypotServer:
    """Main Honeypot Server - Complete System"""
    
    def __init__(self, config_file="config.json"):
        """Initialize Honeypot Server"""
        self.config = HoneypotConfig(config_file)
        self.logger = HoneypotLogger(self.config)
        self.ban_manager = BanManager(self.config, self.logger)
        self.telegram = TelegramAlerter(self.config, self.logger)
        self.nmap_scanner = NmapScanner(self.config, self.logger)
        self.active = True
        self.threads = []
        self.sockets = []
        self.connection_count = 0
        self.scan_lock = threading.Lock()
        
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
    def signal_handler(self, signum, frame):
        """Handle system signals for graceful shutdown"""
        print()
        self.logger.log_event('WARNING', f"Received stop signal ({signum}). Shutting down gracefully...")
        self.shutdown()
    
    def get_mac_address(self, ip):
        """Extract MAC address from ARP table"""
        try:
            with open('/proc/net/arp', 'r') as f:
                for line in f.readlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 4 and parts[0] == ip:
                        return parts[3]
        except:
            pass
        return 'Unknown'
    
    def start_nmap_scan(self, ip, attack_info):
        """Start nmap scan in background and update attack info"""
        
        if not self.nmap_scanner.should_scan(ip):
            attack_info['scan_status'] = 'Skipped (private IP/localhost)'
            attack_info['scan_results'] = None
            self.logger.log_event('INFO', f"Nmap scan skipped for {ip} (private IP or localhost)")
            return
        
        def scan_callback(scan_result):
            """Callback when scan completes"""
            with self.scan_lock:
                if scan_result and scan_result.get('success'):
                    formatted_results = self.nmap_scanner.format_scan_results(scan_result)
                    attack_info['scan_results'] = formatted_results
                    attack_info['scan_status'] = 'Completed ✅'
                    
                    self.logger.log_event('SUCCESS', f"Nmap scan completed for {ip}")
                    
                    if self.telegram.enabled:
                        self.telegram.send_alert(attack_info)
                else:
                    error_msg = 'Unknown error'
                    if scan_result and scan_result.get('error'):
                        error_msg = scan_result['error']
                    attack_info['scan_status'] = f"Skipped/Failed ({error_msg})"
                    attack_info['scan_results'] = None
                    self.logger.log_event('INFO', f"Nmap scan not performed for {ip}: {error_msg}")
        
        attack_info['scan_status'] = 'Scanning... 🔄'
        
        scan_thread = threading.Thread(
            target=self.nmap_scanner.scan_target,
            args=(ip, scan_callback),
            daemon=True
        )
        scan_thread.start()
        
        self.logger.log_event('INFO', f"Nmap scan initiated for {ip} (running in background)")
    
    def create_listener(self, port, banner_data, service_name):
        """Create TCP listener on specified port"""
        try:
            port_int = int(port)
            
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.settimeout(1.0)
            
            server_socket.bind(('0.0.0.0', port_int))
            server_socket.listen(5)
            
            self.sockets.append(server_socket)
            
            banner_type = "Binary" if isinstance(banner_data, bytes) else "Text"
            self.logger.log_event('SUCCESS', 
                f"Port {port_int}/TCP opened [{banner_type}] - {service_name}")
            
            thread = threading.Thread(
                target=self.listen_on_port,
                args=(server_socket, port_int, banner_data, service_name),
                daemon=True
            )
            thread.start()
            self.threads.append(thread)
            
        except PermissionError:
            self.logger.log_event('WARNING', 
                f"⚠ Insufficient permissions for port {port} ({service_name}) - root required")
        except Exception as e:
            self.logger.log_event('ERROR', 
                f"Failed to open port {port} ({service_name}): {e}")
    
    def listen_on_port(self, server_socket, port, banner_data, service_name):
        """Listen on specific port and handle connections"""
        while self.active:
            try:
                client_socket, client_address = server_socket.accept()
                
                client_thread = threading.Thread(
                    target=self.handle_connection,
                    args=(client_socket, client_address, port, banner_data, service_name),
                    daemon=True
                )
                client_thread.start()
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.active:
                    self.logger.log_event('ERROR', 
                        f"Error listening on port {port}: {e}")
                break
    
    def handle_connection(self, client_socket, client_address, port, banner_data, service_name):
        """Handle incoming connection from potential attacker"""
        ip_source = client_address[0]
        source_port = client_address[1]
        self.connection_count += 1
        
        mac = self.get_mac_address(ip_source)
        
        attack_info = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'ip_source': ip_source,
            'source_port': source_port,
            'target_port': port,
            'service_name': service_name,
            'connection_number': self.connection_count,
            'banner_type': 'binary' if isinstance(banner_data, bytes) else 'text',
            'mac_address': mac,
            'data_received': 'None',
            'scan_results': None,
            'scan_status': 'Not started',
            'ban_status': 'Not banned'
        }
        
        data_received = None
        
        try:
            self.logger.log_event('ALERT', 
                f"🔍 Connection #{self.connection_count} - {service_name}", 
                ip_source, port)
            self.logger.log_event('INFO', 
                f"Source: {ip_source}:{source_port} → Port {port}/{service_name}")
            
            if mac != 'Unknown':
                self.logger.log_event('INFO', f"MAC Address: {mac}")
            
            # Send banner
            if isinstance(banner_data, bytes):
                client_socket.send(banner_data)
                banner_preview = banner_data[:50].hex()
                self.logger.log_event('SUCCESS', 
                    f"Binary banner sent ({len(banner_data)} bytes) [Hex: {banner_preview}...]")
            else:
                client_socket.send(banner_data.encode('utf-8', errors='ignore'))
                banner_preview = banner_data[:80].replace('\r', '').replace('\n', ' ').strip()
                self.logger.log_event('SUCCESS', 
                    f"Banner sent: \"{banner_preview}...\"")
            
            # Wait for attacker response
            client_socket.settimeout(3.0)
            try:
                data = client_socket.recv(4096)
                if data:
                    if all(32 <= b < 127 or b in [10, 13] for b in data[:100]):
                        data_received = data.decode('ascii', errors='ignore')[:500]
                    else:
                        data_received = data[:100].hex()
                    
                    attack_info['data_received'] = data_received
                    self.logger.log_event('INFO', 
                        f"Received {len(data)} bytes: {data_received[:100]}")
            except socket.timeout:
                self.logger.log_event('INFO', "No data received (timeout)")
            
            # Auto-ban the attacker
            if self.ban_manager.enabled:
                if self.ban_manager.ban_ip(ip_source, mac):
                    attack_info['ban_status'] = f'🚫 BANNED ({self.ban_manager.ban_duration//60} min)'
                    
                    # Send ban notification
                    if self.telegram.enabled:
                        self.telegram.send_ban_notification(
                            ip_source, mac, self.ban_manager.ban_duration
                        )
                else:
                    attack_info['ban_status'] = 'Skipped (whitelisted/already banned)'
            
            # Start Nmap scan in background
            if self.nmap_scanner.enabled:
                self.logger.log_event('INFO', f"Initiating Nmap scan check for {ip_source}...")
                self.start_nmap_scan(ip_source, attack_info)
            
            # Send initial Telegram alert
            if self.telegram.enabled:
                alert_thread = threading.Thread(
                    target=self.telegram.send_alert,
                    args=(attack_info,),
                    daemon=True
                )
                alert_thread.start()
            
        except Exception as e:
            self.logger.log_event('ERROR', 
                f"Error handling connection from {ip_source}: {e}")
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    def start(self):
        """Start Honeypot Server"""
        self.print_banner()
        
        ports_config = self.config.config['honeypot_ports']
        
        self.logger.log_event('INFO', "=" * 60)
        self.logger.log_event('INFO', "Initializing Honeypot Services...")
        self.logger.log_event('INFO', f"Total ports to open: {len(ports_config)}")
        
        if self.telegram.enabled:
            self.logger.log_event('SUCCESS', "Telegram alerts: ENABLED")
        else:
            self.logger.log_event('WARNING', "Telegram alerts: DISABLED")
        
        if self.nmap_scanner.enabled:
            self.logger.log_event('SUCCESS', "Nmap scanning: ENABLED")
        else:
            self.logger.log_event('WARNING', "Nmap scanning: DISABLED")
        
        if self.ban_manager.enabled:
            self.logger.log_event('SUCCESS', 
                f"Auto-ban: ENABLED (duration: {self.ban_manager.ban_duration}s)")
        else:
            self.logger.log_event('WARNING', "Auto-ban: DISABLED")
        
        self.logger.log_event('INFO', "=" * 60)
        
        for port, settings in ports_config.items():
            banner = settings['banner']
            service_name = settings['name']
            self.create_listener(port, banner, service_name)
        
        self.logger.log_event('INFO', "=" * 60)
        
        if len(self.sockets) == 0:
            self.logger.log_event('CRITICAL', "❌ No ports opened! Check permissions.")
            self.logger.log_event('INFO', "Try: sudo python3 honeypot.py")
            self.shutdown()
            return
        
        opened_ports = [f"{s.getsockname()[1]}" for s in self.sockets]
        self.logger.log_event('SUCCESS', 
            f"✅ System Active: {len(self.sockets)}/{len(ports_config)} ports opened")
        self.logger.log_event('INFO', f"Listening on ports: {', '.join(opened_ports)}")
        self.logger.log_event('INFO', "Press Ctrl+C to stop | Waiting for connections...")
        self.logger.log_event('INFO', "=" * 60)
        
        if self.telegram.enabled:
            host_info = get_system_info()
            self.telegram.send_startup_notification(ports_config, host_info)
        
        try:
            while self.active:
                threading.Event().wait(1)
        except KeyboardInterrupt:
            self.shutdown()
    
    def shutdown(self):
        """Graceful shutdown of all resources"""
        self.logger.log_event('WARNING', "=" * 60)
        self.logger.log_event('WARNING', "Shutting down Honeypot System...")
        self.logger.log_event('INFO', f"Total connections handled: {self.connection_count}")
        self.active = False
        
        # Force unban all IPs
        if self.ban_manager.enabled:
            self.ban_manager.force_unban_all()
        
        if self.telegram.enabled and self.connection_count > 0:
            shutdown_msg = f"""
🛑 <b>Honeypot System Stopped</b>

📅 <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
📊 <b>Total Connections:</b> {self.connection_count}

#Honeypot #Shutdown
            """
            self.telegram.send_message(shutdown_msg.strip())
        
        for sock in self.sockets:
            try:
                sock.close()
            except:
                pass
        
        self.logger.log_event('SUCCESS', "✅ System shutdown complete")
        self.logger.log_event('INFO', "=" * 60)
        sys.exit(0)
    
    def print_banner(self):
        """Display program banner"""
        banner = """
╔══════════════════════════════════════════════════════════╗
║     Advanced Internal Deceptive Honeypot v5.0.0         ║
║     Complete Security Suite                              ║
║     7 Services | Alerts | Nmap | Auto-Ban               ║
╚══════════════════════════════════════════════════════════╝
        """
        print('\033[96m' + banner + '\033[0m')
        
        ports_config = self.config.config['honeypot_ports']
        
        print("📋 Configuration Summary:")
        print(f"   • Project Directory: {self.config.config['project']['base_dir']}")
        print(f"   • Logs Directory: {self.config.config['project']['log_dir']}")
        print(f"   • Telegram Alerts: {'✅ Enabled' if self.telegram.enabled else '❌ Disabled'}")
        print(f"   • Auto Ban: {'✅ Enabled' if self.ban_manager.enabled else '❌ Disabled'} ({self.ban_manager.ban_duration}s)")
        print(f"   • Nmap Scanning: {'✅ Enabled' if self.nmap_scanner.enabled else '❌ Disabled'}")
        print()
        print("🎯 Deceptive Services:")
        
        service_icons = {
            'SSH': '🔑', 'Telnet': '📟', 'SMB': '📁',
            'RDP': '🖥️', 'MySQL': '🗄️', 'Redis': '⚡', 'HTTP-Admin': '🌐'
        }
        
        for port, settings in ports_config.items():
            icon = service_icons.get(settings['name'], '🔸')
            banner_type = settings.get('banner_type', 'text')
            type_icon = '📄' if banner_type == 'text' else '🔢'
            print(f"   {icon} Port {port}/TCP → {settings['name']:12s} {type_icon} {banner_type.upper()}")
        
        print()


# ============== Entry Point ==============
def main():
    """Main function"""
    config_file = "config.json"
    if not os.path.exists(config_file):
        config_file = "/etc/honeypot/config.json"
    
    if not os.path.exists(config_file):
        print("[✗] Error: config.json not found!")
        print("Ensure config.json exists in current directory or /etc/honeypot/")
        sys.exit(1)
    
    honeypot = HoneypotServer(config_file)
    honeypot.start()


if __name__ == "__main__":
    main()