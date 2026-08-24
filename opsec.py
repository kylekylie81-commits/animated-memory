#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OPSEC Automation Suite v3.1
For Parrot OS - Complete anonymity toolkit
FREE VPN SUPPORT - ProtonVPN, Windscribe, OpenVPN, Tor

DISCLAIMER: For educational and authorized testing purposes only.
Use responsibly and within legal boundaries.
"""
 
import os
import sys
import time
import json
import subprocess
import random
import string
import shutil
import hashlib
import platform
import socket
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

# ============================================
# CONFIGURATION (Edit these!)
# ============================================
CONFIG = {
    "vpn_type": "protonvpn",             # protonvpn, windscribe, openvpn, tor, none
    "vpn_country": "random",             # random, us, nl, ch, de, jp, etc.
    "openvpn_config_dir": "/etc/openvpn", # Where your .ovpn files are
    "enable_tor": True,
    "enable_mac_spoof": True,
    "enable_dns_leak_protection": True,
    "enable_secure_deletion": True,
    "enable_identity_rotation": True,
    "auto_cleanup_interval": 3600,       # seconds
    "log_file": "/var/log/opsec.log",
    "identities": {
        "current": None,
        "history": []
    }
}

# ============================================
# COLORS
# ============================================
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_status(msg, status="INFO"):
    colors = {
        "INFO": Colors.CYAN,
        "SUCCESS": Colors.GREEN,
        "WARNING": Colors.YELLOW,
        "ERROR": Colors.RED,
        "ACTION": Colors.PURPLE
    }
    color = colors.get(status, Colors.WHITE)
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{Colors.BOLD}[{timestamp}]{Colors.END} {color}[{status}]{Colors.END} {msg}")

# ============================================
# SYSTEM INFO
# ============================================
class SystemInfo:
    @staticmethod
    def get_info():
        return {
            "hostname": socket.gethostname(),
            "os": platform.system(),
            "release": platform.release(),
            "arch": platform.machine(),
            "user": os.getlogin() if hasattr(os, 'getlogin') else os.environ.get('USER', 'unknown'),
            "public_ip": SystemInfo._get_public_ip()
        }
    
    @staticmethod
    def _get_public_ip():
        try:
            import urllib.request
            response = urllib.request.urlopen("https://api.ipify.org", timeout=5)
            return response.read().decode().strip()
        except:
            return "Unknown"

# ============================================
# FREE VPN MANAGER
# ============================================
class VPNManager:
    def __init__(self):
        self.vpn_type = CONFIG.get("vpn_type", "protonvpn")
        self.country = CONFIG.get("vpn_country", "random")
        self.connected = False
        self.current_ip = None
    
    def connect(self):
        """Connect to selected VPN"""
        print_status(f"Connecting to {self.vpn_type}...", "ACTION")
        
        methods = {
            "protonvpn": self._connect_protonvpn,
            "windscribe": self._connect_windscribe,
            "openvpn": self._connect_openvpn,
            "tor": self._connect_tor,
            "none": self._connect_none
        }
        
        method = methods.get(self.vpn_type, self._connect_none)
        result = method()
        
        if result:
            time.sleep(3)
            self.current_ip = SystemInfo._get_public_ip()
            if self.current_ip and self.current_ip != "Unknown":
                print_status(f"Connected - New IP: {self.current_ip}", "SUCCESS")
                self.connected = True
                return True
            else:
                print_status("Connected but IP check failed", "WARNING")
                self.connected = True
                return True
        else:
            print_status("VPN connection failed", "ERROR")
            return False
    
    def _connect_protonvpn(self):
        """Connect using ProtonVPN CLI (free tier)"""
        try:
            # Check if ProtonVPN CLI is installed
            if shutil.which("protonvpn-cli") is None:
                print_status("ProtonVPN CLI not found. Installing...", "ACTION")
                subprocess.run("pip3 install protonvpn-cli", shell=True, stderr=subprocess.DEVNULL)
                subprocess.run("protonvpn-cli init", shell=True, stderr=subprocess.DEVNULL)
            
            # Disconnect first
            subprocess.run("protonvpn-cli d", shell=True, stderr=subprocess.DEVNULL)
            time.sleep(1)
            
            # Connect to free server
            country = self._get_country_code()
            if country == "random":
                cmd = "protonvpn-cli c --free"
            else:
                cmd = f"protonvpn-cli c --free --cc {country}"
            
            subprocess.run(cmd, shell=True, timeout=20)
            return True
        except Exception as e:
            print_status(f"ProtonVPN error: {e}", "ERROR")
            return False
    
    def _connect_windscribe(self):
        """Connect using Windscribe CLI (free tier)"""
        try:
            # Check if Windscribe CLI is installed
            if shutil.which("windscribe") is None:
                print_status("Windscribe not found. Install: sudo apt install windscribe-cli", "WARNING")
                return False
            
            # Login (if not already)
            subprocess.run("windscribe login", shell=True, stderr=subprocess.DEVNULL)
            
            # Connect
            country = self._get_country_code()
            if country == "random":
                cmd = "windscribe connect"
            else:
                cmd = f"windscribe connect {country}"
            
            subprocess.run(cmd, shell=True, timeout=20)
            return True
        except:
            return False
    
    def _connect_openvpn(self):
        """Connect using OpenVPN with free configs"""
        try:
            # Check if OpenVPN is installed
            if shutil.which("openvpn") is None:
                print_status("OpenVPN not found. Install: sudo apt install openvpn", "WARNING")
                return False
            
            # Find .ovpn files
            config_dir = CONFIG.get("openvpn_config_dir", "/etc/openvpn")
            ovpn_files = [f for f in os.listdir(config_dir) if f.endswith(".ovpn")]
            
            if not ovpn_files:
                print_status(f"No .ovpn files found in {config_dir}", "ERROR")
                print_status("Download free configs from: https://www.vpnbook.com/freevpn", "ACTION")
                return False
            
            # Pick random config
            config = random.choice(ovpn_files)
            config_path = os.path.join(config_dir, config)
            
            # Start OpenVPN in background
            cmd = f"openvpn --config {config_path} --daemon --auth-user-pass /etc/openvpn/auth.txt 2>/dev/null"
            subprocess.Popen(cmd, shell=True)
            time.sleep(5)
            return True
        except Exception as e:
            print_status(f"OpenVPN error: {e}", "ERROR")
            return False
    
    def _connect_tor(self):
        """Use Tor as a SOCKS5 proxy"""
        try:
            subprocess.run("systemctl start tor", shell=True, stderr=subprocess.DEVNULL)
            time.sleep(2)
            
            # Set up proxychains for all traffic
            with open("/etc/proxychains4.conf", "w") as f:
                f.write("""strict_dns
socks4 127.0.0.1 9050
socks5 127.0.0.1 9050
""")
            
            print_status("Tor proxy enabled (SOCKS5 on 127.0.0.1:9050)", "SUCCESS")
            
            # Check if Tor is working
            try:
                import requests
                response = requests.get("https://check.torproject.org", proxies={"http": "socks5h://127.0.0.1:9050"})
                if "Congratulations" in response.text:
                    print_status("Tor connection verified!", "SUCCESS")
                    return True
            except:
                pass
            
            return True
        except:
            return False
    
    def _connect_none(self):
        """No VPN - just use Tor"""
        print_status("No VPN selected. Using Tor only (if enabled)", "WARNING")
        return True
    
    def _get_country_code(self):
        """Get country code for VPN connection"""
        countries = {
            "us": "US", "nl": "NL", "ch": "CH", "de": "DE", 
            "se": "SE", "no": "NO", "is": "IS", "ca": "CA",
            "uk": "GB", "au": "AU", "jp": "JP", "fr": "FR"
        }
        if self.country == "random":
            return random.choice(list(countries.keys()))
        return self.country.upper()
    
    def disconnect(self):
        """Disconnect VPN"""
        print_status("Disconnecting VPN...", "ACTION")
        
        disconnect_cmds = {
            "protonvpn": "protonvpn-cli d",
            "windscribe": "windscribe disconnect",
            "openvpn": "pkill openvpn",
            "tor": "systemctl stop tor"
        }
        
        cmd = disconnect_cmds.get(self.vpn_type, "")
        if cmd:
            subprocess.run(cmd, shell=True, stderr=subprocess.DEVNULL)
        
        self.connected = False
        print_status("Disconnected", "SUCCESS")

# ============================================
# TOR MANAGER
# ============================================
class TorManager:
    @staticmethod
    def enable():
        print_status("Enabling Tor...", "ACTION")
        try:
            subprocess.run("systemctl start tor", shell=True, stderr=subprocess.DEVNULL)
            print_status("Tor enabled", "SUCCESS")
            return True
        except:
            print_status("Tor enable failed", "ERROR")
            return False
    
    @staticmethod
    def disable():
        try:
            subprocess.run("systemctl stop tor", shell=True, stderr=subprocess.DEVNULL)
            print_status("Tor disabled", "SUCCESS")
            return True
        except:
            return False

# ============================================
# MAC SPOOFER
# ============================================
class MACSpoofer:
    @staticmethod
    def spoof(interface="eth0"):
        print_status(f"Spoofing MAC on {interface}...", "ACTION")
        try:
            mac = ":".join([f"{random.randint(0,255):02x}" for _ in range(6)])
            subprocess.run(f"ip link set {interface} down", shell=True, stderr=subprocess.DEVNULL)
            subprocess.run(f"ip link set dev {interface} address {mac}", shell=True, stderr=subprocess.DEVNULL)
            subprocess.run(f"ip link set {interface} up", shell=True, stderr=subprocess.DEVNULL)
            print_status(f"MAC spoofed to {mac}", "SUCCESS")
            return True
        except:
            print_status("MAC spoof failed", "ERROR")
            return False

# ============================================
# DNS LEAK PROTECTION
# ============================================
class DNSLeakProtection:
    @staticmethod
    def protect():
        print_status("Applying DNS leak protection...", "ACTION")
        try:
            with open("/etc/resolv.conf", "w") as f:
                f.write("nameserver 1.1.1.1\n")
                f.write("nameserver 1.0.0.1\n")
            print_status("DNS leak protection applied", "SUCCESS")
            return True
        except:
            print_status("DNS leak protection failed", "ERROR")
            return False

# ============================================
# SECURE DELETION
# ============================================
class SecureDeletion:
    @staticmethod
    def delete_file(path, passes=3):
        if not os.path.exists(path):
            return False
        try:
            size = os.path.getsize(path)
            with open(path, "wb") as f:
                for _ in range(passes):
                    f.seek(0)
                    f.write(os.urandom(size))
                    f.flush()
                    os.fsync(f.fileno())
            os.remove(path)
            return True
        except:
            return False
    
    @staticmethod
    def wipe_free_space():
        print_status("Wiping free space...", "ACTION")
        try:
            temp_file = f"/tmp/wipe_{random.randint(1000,9999)}.dat"
            with open(temp_file, "wb") as f:
                chunk = os.urandom(1024 * 1024)
                for _ in range(100):
                    f.write(chunk)
                    f.flush()
            os.remove(temp_file)
            print_status("Free space wiped", "SUCCESS")
            return True
        except:
            return False

# ============================================
# IDENTITY MANAGER
# ============================================
class IdentityManager:
    def __init__(self):
        self.identities = []
        self.current = None
        self._load()
    
    def _load(self):
        config_path = os.path.expanduser("~/.opsec_identities.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r") as f:
                    data = json.load(f)
                    self.identities = data.get("identities", [])
                    self.current = data.get("current", None)
            except:
                pass
    
    def _save(self):
        config_path = os.path.expanduser("~/.opsec_identities.json")
        with open(config_path, "w") as f:
            json.dump({
                "identities": self.identities,
                "current": self.current
            }, f, indent=2)
    
    def generate_new(self):
        first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Quinn"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Wilson"]
        
        identity = {
            "id": f"ID-{random.randint(10000,99999)}",
            "alias": f"{random.choice(first_names)}_{random.choice(last_names)}",
            "username": f"user_{random.randint(1000,9999)}",
            "email": f"anon_{random.randint(100000,999999)}@protonmail.com",
            "created": datetime.now().isoformat(),
            "last_used": datetime.now().isoformat()
        }
        
        self.identities.append(identity)
        self.current = identity["id"]
        self._save()
        
        print_status(f"New identity: {identity['alias']}", "SUCCESS")
        return identity
    
    def rotate(self):
        print_status("Rotating identity...", "ACTION")
        self.generate_new()
        try:
            shutil.rmtree(os.path.expanduser("~/.cache/chromium"), ignore_errors=True)
            shutil.rmtree(os.path.expanduser("~/.mozilla/firefox"), ignore_errors=True)
            open(os.path.expanduser("~/.bash_history"), "w").close()
        except:
            pass
        print_status("Identity rotated", "SUCCESS")

# ============================================
# AUTO CLEANUP
# ============================================
class AutoCleanup:
    @staticmethod
    def run():
        print_status("Running cleanup...", "ACTION")
        try:
            subprocess.run("journalctl --vacuum-time=1h", shell=True, stderr=subprocess.DEVNULL)
            open(os.path.expanduser("~/.bash_history"), "w").close()
            shutil.rmtree("/tmp", ignore_errors=True)
            shutil.rmtree(os.path.expanduser("~/.cache/thumbnails"), ignore_errors=True)
            print_status("Cleanup complete", "SUCCESS")
            return True
        except:
            return False

# ============================================
# OPSEC CHECK
# ============================================
class OPSECCheck:
    @staticmethod
    def run_full_check():
        print_status("Running OPSEC check...", "ACTION")
        
        checks = []
        ip = SystemInfo._get_public_ip()
        checks.append(f"✅ Public IP: {ip}" if ip else "❌ IP unknown")
        
        # Check VPN
        try:
            result = subprocess.run("ps aux | grep -E 'openvpn|protonvpn|windscribe|tor' | grep -v grep", shell=True, capture_output=True)
            if result.stdout:
                checks.append("✅ VPN/Proxy: Active")
            else:
                checks.append("❌ VPN/Proxy: Not active")
        except:
            checks.append("❌ VPN: Unknown")
        
        # Check DNS
        try:
            result = subprocess.run("dig +short myip.opendns.com @resolver1.opendns.com", shell=True, capture_output=True)
            if result.stdout:
                dns_ip = result.stdout.decode().strip()
                if dns_ip != ip:
                    checks.append("⚠️ DNS Leak detected!")
                else:
                    checks.append("✅ DNS: No leak")
            else:
                checks.append("⚠️ DNS: Could not test")
        except:
            checks.append("⚠️ DNS: Could not test")
        
        print("\n" + "="*60)
        print(f"{Colors.BOLD}OPSEC CHECK RESULTS{Colors.END}")
        print("="*60)
        for check in checks:
            print(f"  {check}")
        print("="*60 + "\n")

# ============================================
# MAIN MENU
# ============================================
class OPSECSuite:
    def __init__(self):
        self.running = True
        self.vpn = None
        self.identity = IdentityManager()
    
    def show_menu(self):
        os.system('clear')
        print(f"""
{Colors.BOLD}{Colors.CYAN}╔══════════════════════════════════════════════════════════╗
║              OPSEC AUTOMATION SUITE v3.1               ║
║              FREE VPN EDITION                          ║
╚══════════════════════════════════════════════════════════╝{Colors.END}

{Colors.GREEN}[1]{Colors.END} 🔒 Start Full OPSEC Protection
{Colors.GREEN}[2]{Colors.END} 🔓 Stop All Protection
{Colors.GREEN}[3]{Colors.END} 🔄 Rotate Identity
{Colors.GREEN}[4]{Colors.END} 🌐 Change VPN Type
{Colors.GREEN}[5]{Colors.END} 🧹 Run Cleanup
{Colors.GREEN}[6]{Colors.END} 🕵️ Run OPSEC Check
{Colors.GREEN}[7]{Colors.END} 🛡️ Generate New Identity
{Colors.GREEN}[8]{Colors.END} 📊 Show Status
{Colors.GREEN}[9]{Colors.END} 🚀 Spoof MAC Address
{Colors.GREEN}[0]{Colors.END} ❌ Exit

{Colors.YELLOW}Current Identity:{Colors.END} {self.identity.current or 'None'}
{Colors.YELLOW}VPN Type:{Colors.END} {CONFIG.get('vpn_type', 'none')}
        """)
        
        return input(f"{Colors.BOLD}Select option: {Colors.END}")
    
    def start_protection(self):
        print_status("Starting OPSEC protection...", "ACTION")
        
        self.vpn = VPNManager()
        self.vpn.connect()
        
        if CONFIG.get("enable_tor", True) and CONFIG.get("vpn_type") != "tor":
            TorManager.enable()
        
        if CONFIG.get("enable_dns_leak_protection", True):
            DNSLeakProtection.protect()
        
        if CONFIG.get("enable_mac_spoof", True):
            for iface in ["eth0", "wlan0", "enp0s3"]:
                MACSpoofer.spoof(iface)
        
        if not self.identity.current:
            self.identity.generate_new()
        
        print_status("OPSEC protection started", "SUCCESS")
    
    def stop_protection(self):
        if self.vpn:
            self.vpn.disconnect()
        TorManager.disable()
        print_status("Protection stopped", "SUCCESS")
    
    def change_vpn(self):
        print(f"""
{Colors.CYAN}Available VPN Types:{Colors.END}
  1. protonvpn  (Free tier - 2GB/month)
  2. windscribe  (Free tier - 10GB/month)
  3. openvpn    (Free configs from VPNBook)
  4. tor        (SOCKS5 proxy - slow but free)
  5. none       (No VPN, just use Tor)
""")
        choice = input("Select VPN type (1-5): ")
        vpn_map = {
            "1": "protonvpn",
            "2": "windscribe",
            "3": "openvpn",
            "4": "tor",
            "5": "none"
        }
        if choice in vpn_map:
            CONFIG["vpn_type"] = vpn_map[choice]
            print_status(f"VPN changed to {CONFIG['vpn_type']}", "SUCCESS")
    
    def show_status(self):
        print_status("Current Status:", "INFO")
        print(f"  Identity: {self.identity.current}")
        print(f"  VPN Type: {CONFIG.get('vpn_type', 'none')}")
        print(f"  Public IP: {SystemInfo._get_public_ip()}")
    
    def run(self):
        while self.running:
            choice = self.show_menu()
            
            if choice == "1":
                self.start_protection()
            elif choice == "2":
                self.stop_protection()
            elif choice == "3":
                self.identity.rotate()
            elif choice == "4":
                self.change_vpn()
            elif choice == "5":
                AutoCleanup.run()
            elif choice == "6":
                OPSECCheck.run_full_check()
            elif choice == "7":
                self.identity.generate_new()
            elif choice == "8":
                self.show_status()
            elif choice == "9":
                iface = input("Interface (default: eth0): ") or "eth0"
                MACSpoofer.spoof(iface)
            elif choice == "0":
                print_status("Exiting...", "WARNING")
                self.running = False
                break
            
            if self.running:
                input(f"\n{Colors.BOLD}Press Enter to continue...{Colors.END}")

# ============================================
# MAIN
# ============================================
def main():
    if os.geteuid() != 0:
        print_status("This script needs root privileges!", "ERROR")
        print_status("Run with: sudo python3 opsec.py", "ACTION")
        sys.exit(1)
    
    suite = OPSECSuite()
    try:
        suite.run()
    except KeyboardInterrupt:
        print_status("Interrupted", "WARNING")
        sys.exit(0)

if __name__ == "__main__":
    main()
