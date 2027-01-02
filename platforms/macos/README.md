# macOS

Supported on native macOS Intel x64 and Apple Silicon ARM64. Paths resolve to
`~/Library/Application Support`; binaries are looked up in `/opt/homebrew/bin`
and `/usr/local/bin` as well as `PATH`.

CI qualifies both architectures on hosted runners: `macos-15-intel` (expected
`Darwin`/`x86_64`) and `macos-15` (expected `Darwin`/`arm64`). Each job verifies
host OS/architecture, runs the full repository and federation regression suites,
bootstrap dry-run/apply and doctor checks. See `docs/CROSS-PLATFORM-QUALIFICATION.md`.

## Install

```bash
# Prerequisites
xcode-select --install                 # git + compilers
brew install ollama node python@3.12

# Clone and inspect
git clone https://github.com/jayprophit/hive-mind.git ~/hive
cd ~/hive
python3 scripts/doctor.py

# Apply
python3 scripts/bootstrap.py --apply --scaffold-vault

# One model to start
ollama serve &
ollama pull lfm3:1.7b
```

## Paths

| What | Where |
|---|---|
| OpenCode config | `~/.config/opencode/opencode.json` |
| Hermes home | `~/Library/Application Support/hermes` |
| Stack data | `~/Library/Application Support/hive-mind` |
| Vault | `<repo>/obsidian-vault` |

## Notes

- Apple silicon runs CPU inference considerably faster than Intel Macs; a 3B model is
  comfortable at 16 GB unified memory.
- Ghidra and JADX need a JDK 21: `brew install --cask temurin@21`.
- No equivalent of the Windows maintenance script is needed; `doctor.py` covers health.
