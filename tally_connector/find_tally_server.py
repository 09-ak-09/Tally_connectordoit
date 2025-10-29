#!/usr/bin/env python
"""Find Tally server on your network"""

import socket
import asyncio
import httpx
from typing import List, Dict, Any
import subprocess
import platform
import ipaddress


def get_local_ip():
    """Get your local IP address"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return "127.0.0.1"


def get_network_range():
    """Get the network range to scan"""
    local_ip = get_local_ip()
    # Convert to network range (e.g., 192.168.1.0/24)
    ip_parts = local_ip.split('.')
    network = f"{ip_parts[0]}.{ip_parts[1]}.{ip_parts[2]}.0/24"
    return network, local_ip


async def check_tally_port(ip: str, port: int = 9000, timeout: int = 2) -> Dict[str, Any]:
    """Check if Tally is running on given IP and port"""
    try:
        # Try to connect to Tally XML server
        url = f"http://{ip}:{port}"
        async with httpx.AsyncClient(timeout=timeout) as client:
            # Send a simple Tally XML request
            xml_payload = """<?xml version="1.0" encoding="utf-8"?>
            <ENVELOPE>
                <HEADER>
                    <VERSION>1</VERSION>
                    <TALLYREQUEST>Export</TALLYREQUEST>
                    <TYPE>Data</TYPE>
                    <ID>Test</ID>
                </HEADER>
                <BODY>
                    <DESC>
                        <STATICVARIABLES>
                            <SVEXPORTFORMAT>ASCII (Comma Delimited)</SVEXPORTFORMAT>
                        </STATICVARIABLES>
                    </DESC>
                </BODY>
            </ENVELOPE>"""
            
            response = await client.post(
                url,
                content=xml_payload.encode('utf-16le'),
                headers={
                    'Content-Type': 'text/xml;charset=utf-16',
                    'Content-Length': str(len(xml_payload.encode('utf-16le')))
                }
            )
            
            if response.status_code == 200:
                return {
                    "ip": ip,
                    "port": port,
                    "status": "Tally Found",
                    "url": url,
                    "success": True
                }
    except httpx.ConnectError:
        pass  # Port closed or not Tally
    except httpx.TimeoutException:
        pass  # Timeout
    except Exception:
        pass  # Other errors
    
    return {"ip": ip, "port": port, "status": "Not Found", "success": False}


async def scan_network_for_tally(network_range: str = None, common_ports: List[int] = None) -> List[Dict[str, Any]]:
    """Scan network for Tally servers"""
    if common_ports is None:
        common_ports = [9000, 9001, 9002, 9999, 5000]  # Common Tally ports
    
    if network_range is None:
        network_range, _ = get_network_range()
    
    print(f"🔍 Scanning network: {network_range}")
    print(f"📡 Checking ports: {common_ports}")
    print("⏳ This may take a minute...\n")
    
    # Generate IP addresses to scan
    network = ipaddress.ip_network(network_range, strict=False)
    ips_to_scan = [str(ip) for ip in network.hosts()][:254]  # Limit to 254 IPs
    
    # Scan all IPs and ports
    tasks = []
    for ip in ips_to_scan:
        for port in common_ports:
            tasks.append(check_tally_port(ip, port))
    
    # Run scans in parallel with progress
    results = []
    batch_size = 50
    for i in range(0, len(tasks), batch_size):
        batch = tasks[i:i+batch_size]
        batch_results = await asyncio.gather(*batch)
        results.extend(batch_results)
        print(f"  Scanned {min(i+batch_size, len(tasks))}/{len(tasks)} combinations...")
    
    # Filter successful results
    tally_servers = [r for r in results if r["success"]]
    return tally_servers


def ping_host(ip: str) -> bool:
    """Check if host is reachable"""
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    command = ['ping', param, '1', ip]
    try:
        output = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
        return output.returncode == 0
    except:
        return False


async def quick_scan_common_ips():
    """Quick scan of common server IPs"""
    print("\n🚀 Quick scan of common server locations...")
    
    network, local_ip = get_network_range()
    base_network = '.'.join(local_ip.split('.')[:-1])
    
    # Common server IPs (often .1, .100, .200, .254, or specific ranges)
    common_ips = [
        f"{base_network}.1",    # Router/Gateway (sometimes servers)
        f"{base_network}.100",  # Common server IP
        f"{base_network}.200",  # Common server IP
        f"{base_network}.254",  # Sometimes servers
    ]
    
    # Add range from .2 to .20 (often static IPs for servers)
    for i in range(2, 21):
        common_ips.append(f"{base_network}.{i}")
    
    # Common Tally ports
    ports = [9000, 9001, 9002, 9999]
    
    results = []
    for ip in common_ips:
        if ping_host(ip):
            print(f"  ✓ {ip} is online, checking for Tally...")
            for port in ports:
                result = await check_tally_port(ip, port, timeout=3)
                if result["success"]:
                    results.append(result)
                    print(f"  🎯 FOUND TALLY at {ip}:{port}")
    
    return results


async def main():
    """Main function to find Tally server"""
    print("="*60)
    print("TALLY SERVER NETWORK SCANNER")
    print("="*60)
    
    network, local_ip = get_network_range()
    print(f"📍 Your IP Address: {local_ip}")
    print(f"🌐 Network Range: {network}")
    
    # Try quick scan first
    tally_servers = await quick_scan_common_ips()
    
    if not tally_servers:
        print("\n❌ Quick scan didn't find Tally. Trying full network scan...")
        print("This will take longer but scan all devices.\n")
        
        # Ask for user input
        print("Press Enter to scan full network or Ctrl+C to cancel...")
        try:
            input()
            tally_servers = await scan_network_for_tally(network)
        except KeyboardInterrupt:
            print("\nScan cancelled.")
            return
    
    print("\n" + "="*60)
    print("SCAN RESULTS")
    print("="*60)
    
    if tally_servers:
        print(f"\n✅ Found {len(tally_servers)} Tally server(s):\n")
        for idx, server in enumerate(tally_servers, 1):
            print(f"{idx}. Tally Server at: {server['ip']}:{server['port']}")
            print(f"   URL: {server['url']}")
            print(f"   Status: {server['status']}")
            print()
        
        print("\n📝 To use this Tally server, update your config.yaml:")
        print("```yaml")
        print("tally:")
        print(f"  host: {tally_servers[0]['ip']}")
        print(f"  port: {tally_servers[0]['port']}")
        print("```")
    else:
        print("\n❌ No Tally servers found on the network.")
        print("\nPossible reasons:")
        print("1. Tally is not running on any network computer")
        print("2. Tally XML Server is not enabled")
        print("3. Firewall is blocking port 9000/9001")
        print("4. Tally is on a different network segment")
        
        print("\n💡 Ask the person using Tally to:")
        print("1. Open Tally Prime")
        print("2. Press F1 → Settings → Connectivity")
        print("3. Set 'TallyPrime is acting as' to 'Both'")
        print("4. Note the Port number (usually 9000)")
        print("5. Share their computer's IP address")
        print("\n To find IP on Windows: Run 'ipconfig' in Command Prompt")
        print(" To find IP on Mac/Linux: Run 'ifconfig' or 'ip addr' in Terminal")


if __name__ == "__main__":
    asyncio.run(main())