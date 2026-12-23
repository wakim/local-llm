# Helper scripts (planned)

Scripts to be added after SSH access and installation are working:

| Script | Purpose |
| --- | --- |
| `ttft-bench.ps1` / `.py` | Send streaming requests to `http://127.0.0.1:8000` through the SSH tunnel and record TTFT, prompt/generation tokens, tok/s to CSV |
| `prewarm.ps1` | Send a minimal request with the same system prompt/tools prefix after server restart to warm the prefix cache |
| `toolcall-check.ps1` | Validate structured `tool_calls` against the OpenAI tools schema |
| `setup-mac-ssh.md` or bootstrap script | Document/automate the Mac-side setup checks (brew, splash, disk, pmset) |

Rules: no secrets/keys in scripts or results; accept base URL/model as parameters; never commit real LAN IPs.