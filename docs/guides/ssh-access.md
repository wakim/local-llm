# SSH access: control the Mac from the Windows PC

Goal: use the Windows PC as the main workstation, control the Mac over SSH, and consume the Mac's OpenAI-compatible API through an SSH tunnel — without exposing ports to the LAN or internet.

Placeholders used in this public doc: `<MAC_USER>` (macOS account), `<MAC_IP>` (LAN IP, e.g. from Wi-Fi settings), `macbook` (SSH alias). Never publish your real IP or keys.

## 1. One-time setup on the Mac

1. **System Settings > General > Sharing > Remote Login** -> enable it, and allow only your user (`<MAC_USER>`).
2. The window shows the command/address, e.g. `ssh <MAC_USER>@<MAC_IP>`. If you prefer Bonjour, `ssh <MAC_USER>@<hostname>.local` also works on the same LAN.
3. Keep the Mac on AC power, High Power mode on, and prevent sleep:

   ~~~bash
   sudo pmset -c sleep 0
   ~~~

   (A screen lock is fine; Remote Login stays available.)

## 2. Setup on the Windows PC (OpenSSH is built in)

1. Test password login (asks the macOS password once):

   ~~~powershell
   ssh <MAC_USER>@<MAC_IP>
   ~~~

2. Generate a dedicated ed25519 key. For unattended agent use, leave the passphrase empty (the key stays only on this PC) or use `ssh-agent`:

   ~~~powershell
   ssh-keygen -t ed25519 -C "wakim-pc-local-llm"
   ~~~

3. Authorize the public key on the Mac (asks the Mac password once):

   ~~~powershell
   Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub | ssh <MAC_USER>@<MAC_IP> "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
   ~~~

4. Create `C:\Users\<you>\.ssh\config`:

   ~~~sshconfig
   Host macbook
       HostName <MAC_IP>
       User <MAC_USER>
       IdentityFile ~/.ssh/id_ed25519
       ServerAliveInterval 30
       ServerAliveCountMax 3
   ~~~

5. Test key login and gather the system facts:

   ~~~powershell
   ssh macbook "sw_vers; uname -m; sysctl -n machdep.cpu.brand_string; df -h /; command -v brew && brew --version"
   ~~~

## 3. Day-to-day usage

- **Run commands on the Mac:** `ssh macbook "splash --version"` or interactive `ssh macbook`.
- **Copy files:** `scp localfile macbook:~/path/` and `scp macbook:~/path/file .`.
- **Forward the API port (recommended):** keep Splash/oMLX bound to `127.0.0.1:8000` on the Mac and run on the PC:

  ~~~powershell
  ssh -N -L 8000:127.0.0.1:8000 macbook
  ~~~

  Then on the PC, `http://127.0.0.1:8000` (OpenAI-compatible API) reaches the Mac. Coding agents/OpenCode on the PC use `baseURL = http://127.0.0.1:8000/v1`.
- **Run long jobs with tmux or nohup** on the Mac so an SSH drop doesn't kill the server. `splash serve` prints `Ready`; keep the terminal/session open. oMLX can also run as a background service (`omlx start`).

### When the Mac's IP changes

The LAN address is DHCP-assigned, so `HostName` can go stale. Two defenses:

- Use the Bonjour name as `HostName` (e.g. `My-Mac.local`): it follows the Mac across IP changes on the same LAN.
- Or run the rediscovery script, which scans the subnet for port 22, checks each candidate with the `User`/`IdentityFile` already in your alias block, and rewrites `HostName` (keeping a `config.bak` backup):

  ~~~powershell
  ./scripts/find-mac.ps1                              # try the alias first, then scan
  ./scripts/find-mac.ps1 -SkipMdns                    # scan right away
  ./scripts/find-mac.ps1 -Subnet 192.168.1 -TimeoutMs 1500
  ~~~

  It stores nothing of its own (no addresses, users or keys), so it is safe to share.

## 4. How the OpenCode agent on the PC uses this

Once `macbook` is in `~/.ssh/config`, the agent can run commands directly through the PC shell, for example:

~~~powershell
ssh macbook "sw_vers"
ssh macbook "brew install incoai/tap/splash"
~~~

The agent never sees or types your macOS password; it uses the key. Destructive commands, downloads, and system settings changes should be confirmed first.

## 5. Outside the home network (optional)

- Install **Tailscale** on both PC and Mac (free personal plan).
- Use the Mac's MagicDNS name (e.g. `macbook.<tailnet>.ts.net`) as `HostName` in `~/.ssh/config`, or the Tailscale IP.
- Never port-forward port 22 or 8000 on the router. Tailscale keeps the traffic inside the tailnet.

## 6. Security and revocation

- The private key stays only on this PC, never in the repo or cloud notes.
- To revoke access: remove the line from `~/.ssh/authorized_keys` on the Mac, or turn off Remote Login.
- Keep macOS updated and use a screen lock; Remote Login is only for your user.