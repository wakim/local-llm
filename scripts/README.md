# Helper scripts

Scripts used against the Mac endpoint (`http://127.0.0.1:8000` through the SSH tunnel) and for SSH plumbing:

| Script | Purpose |
| --- | --- |
| `bench_ttft.py` | Send streaming chat completions and record TTFT, prompt/generation tokens, tok/s and peak memory to CSV |
| `prewarm.py` | Send a minimal request with the same system prompt/tools prefix after a server restart to warm the prefix cache |
| `find-mac.ps1` | Rediscover the Mac on the LAN after a DHCP change and fix the SSH alias `HostName` |

Rules: no secrets/keys in scripts or results; accept base URL/model as parameters; never commit real LAN IPs.