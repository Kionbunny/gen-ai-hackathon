# VPN Issues — Resolution Guide

## Category: vpn_issue

### Issue: Cannot connect to VPN

**Symptoms:** VPN client shows "Connection failed", "Authentication error", or timeout

**Resolution Steps:**

**Step 1 — Check basic connectivity:**
1. Verify the user has an internet connection (can they browse external sites?)
2. Check if the VPN gateway is up: ping vpn.company.com
3. Ask user which VPN client they are using (Cisco AnyConnect / GlobalProtect / Pulse)

**Step 2 — Common fixes:**
1. Restart the VPN client completely (not just disconnect)
2. Flush DNS: `ipconfig /flushdns` (Windows) or `sudo dscacheutil -flushcache` (Mac)
3. Clear VPN client cache and saved credentials
4. Try connecting to alternate VPN gateway: vpn2.company.com

**Step 3 — Reinstall VPN client:**
1. Uninstall Cisco AnyConnect from Control Panel
2. Download fresh installer from: https://it.company.com/downloads/vpn
3. Install and connect to vpn.company.com

**Common Error Codes:**
- Error 433: Credential failure → reset AD password
- Error 442: No split tunneling → change VPN profile to "full-tunnel"  
- Error 619: Port blocked → check firewall, use port 443 fallback

**Automated Check:** Use `check_vpn_connectivity` tool to verify gateway status

---

### Issue: VPN connected but cannot access internal resources

**Resolution Steps:**
1. Confirm VPN shows "Connected" status
2. Try accessing by IP instead of hostname (DNS issue?)
3. Run: `nslookup internal-server.company.local`
4. If DNS fails: set DNS manually to 10.0.0.1 (internal DNS server)
5. Check if user has the correct VPN group policy assigned
