# Windows PC (RTX 4050 Laptop, 32 GB RAM)

## Specs

- 32 GB system RAM
- NVIDIA GeForce RTX 4050 Laptop, 6 GB VRAM (~3.7 GB free during the research session)
- Windows with OpenSSH client available

## Role

Daily-driver workstation and control plane:

- Runs the editor, browser, and coding agents that call the Mac's OpenAI-compatible API.
- Controls the Mac over SSH (`ssh macbook`), runs the installation/benchmark commands there, and keeps the API port forwarded locally.
- Optional model host for small auxiliary models, but splitting a model across PC + Mac is not recommended (see below).

## Why the PC is not a prefill helper / model splitter

- **oMLX Prefill Accelerator V2** requires at least a ~10 GB NVIDIA GPU (or a helper Mac) to speed up the main Mac. A 6 GB RTX 4050 Laptop is below the documented threshold.
- **llama.cpp RPC** works in principle, but with a model that already fits on the Mac it was slower (11 -> 6 tok/s in a published test) and is described by its authors as a fragile proof of concept; never expose it on an open network.
- **exo** has no Windows build.
- **Strata** documents multi-GPU on one PC, not across separate machines.
- Extra ~6 GB VRAM does not make Mistral 5 Flash (~197 GB in oMLX) runnable.

## Useful local capabilities

- OpenSSH client (built into Windows) for key generation and SSH config.
- None for evaluation: all tests and benchmarks in this repository run on the Mac, never on the Windows PC. The PC is only the SSH control plane / tunnel client.