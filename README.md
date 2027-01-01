# Hive Mind

> **Shared component of Genesis, Aetherius-OS and Aetherius One — Agent Communication Bridge:** hive-mind is being merged into [`Genesis-Model`](https://github.com/jayprophit/Genesis-Model) as the **agent communication bridge**, and the same bridge is shared/integrated into **Aetherius-OS** and **Aetherius One**, so AI agents can talk across 5+ communication languages/protocols (ATSM, MCP, A2A, FIPA-ACL/KQML, AgentSpeak/Jason, and **Gobble** once the owner supplies its grammar). See [Agent Communication Bridge](https://github.com/jayprophit/Genesis-Model/blob/main/docs/AGENT-COMMUNICATION-BRIDGE.md) and the [starred repo absorption map](https://github.com/jayprophit/Aetherius-OS/blob/master/docs/STARRED-REPO-ABSORPTION-MAP.md). The old repository is retired only after all three integrations are verified.


> **AI assistance disclosure:** This project was built with the assistance of AI coding assistants under the direction and review of Jonathan Powell. AI tools are not authors or copyright holders. See [AI_ASSISTANCE.md](AI_ASSISTANCE.md) and [LICENSE](LICENSE) for details.


**A local-first AI development and reverse-engineering suite that runs on any desktop OS.**

Windows 10/11 · macOS · Linux · WSL — one configuration, one vault, one command.

[![Status](https://img.shields.io/badge/status-working-brightgreen)](#verified-status)
[![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-blue)](#platform-support)
[![License](https://img.shields.io/badge/license-AGPL--3.0-or-later-blue)](#)
[![verify-repo](https://github.com/jayprophit/hive-mind/actions/workflows/build.yml/badge.svg)](https://github.com/jayprophit/hive-mind/actions/workflows/build.yml)

---

## What this is

A reproducible setup for a **local AI team** that does real work on a normal laptop:
it codes, reviews, researches, drives the desktop, reverse-engineers binaries, and
keeps a written record of every turn in an Obsidian vault.

Nothing here needs a cloud API key. Everything degrades gracefully: run one model on
8 GB of RAM, or ten on 32 GB.

**This repo is configuration, not a running system.** It installs *into* a machine.
Runtime state (databases, locks, logs, session history) is deliberately excluded, so
the same checkout works on your Windows 11 laptop, your Windows 10 desktop, a Mac and
a Linux box without carrying stale state between them.

---

## Platform support

| Platform | Status | Notes |
|---|---|---|
| **Windows 11** | Verified working | Reference build. i3-1005G1, 8 GB, Intel UHD. |
| **Windows 10** | Supported | Same scripts. `scripts/doctor.py` handles PowerShell 5.1. |
| **WSL2 (Ubuntu)** | Supported | Best option for the reverse-engineering toolchain. |
| **macOS** (Intel / Apple silicon) | Supported | Paths resolve to `~/Library/Application Support`. |
| **Linux** (Debian/Ubuntu/Fedora) | Supported | XDG paths. `apt`/`dnf` hints in `core/stack.yaml`. |

The installers are written but only the Windows desktop path has been exercised end
to end by hand. CI proves the bootstrap + doctor smoke path on Ubuntu and Windows
(`.github/workflows/build.yml`, cross-OS smoke job). macOS hosted runners are
capacity-limited, so the macOS smoke job is opt-in via manual workflow_dispatch
(`macos=true`); treat macOS as *expected to work, not yet proven in CI* — run
`scripts/doctor.py` and open an issue with its output if something is off.

---

## Quick start

```bash
git clone https://github.com/jayprophit/hive-mind.git
cd hive-mind
python scripts/doctor.py          # what does this machine already have?
python scripts/bootstrap.py       # dry run: show what would change
python scripts/bootstrap.py --apply --scaffold-vault
```

Then pull one small model and start:

```bash
ollama pull lfm3:1.7b             # 1.1 GB, tool calling, fast on CPU
ollama serve
```

Windows users get a one-file maintenance script as well:

```powershell
# In an *Administrator* PowerShell
powershell -ExecutionPolicy Bypass -File .\tools\repair-windows-admin.ps1
```

---

## How it is organised

```
core/
  stack.yaml            Single source of truth: components, ports, models, roles.
                        Nothing OS-specific lives here.
scripts/
  doctor.py             Cross-platform health check. No dependencies.
  bootstrap.py          Cross-platform installer and config writer.
platforms/              Per-OS notes and shims.
  windows/  macos/  linux/
opencode/
  agents/*.md           22 agent prompts, portable markdown.
hermes/
  profiles/             Role configs. State files are git-ignored.
obsidian-vault/         The second brain. Exactly one vault.
grafana/provisioning/   Datasources + work-matrix dashboard.
docker/                 Optional heavy services (OpenProject, Chatwoot, LiveKit).
docs/                   Architecture, integrations, install notes.
tools/                  Windows maintenance and installer scripts.
```

---

## Full-stack app (local)

A runnable stdlib-only full-stack slice: Python HTTP API + read-only SQLite
knowledge base + responsive browser dashboard. No Node build, no cloud keys.

```bash
python scripts/hive_server.py                # http://127.0.0.1:8787
```

API: `/api/health`, `/api/stack`, `/api/knowledge/stats`, `/api/knowledge/search?q=...`,
`/api/federation`, `/api/benchmark`. Tests: `tests/test_app.py`.
See [`docs/FULL-STACK-APP.md`](docs/FULL-STACK-APP.md) for the layer map, endpoints
and security boundaries.

---

## Inspiration atlas

Cross-domain signals for improving and future-proofing Hive Mind — **57 entries
across 17 domains** (film, TV, books, comics, games, anime, animation, art,
history, patents, science, technology, theories/frameworks, conspiracy studies,
research, development, futures), each with an explicit epistemic label and
source reference:

- Data: [`data/inspiration-atlas.json`](data/inspiration-atlas.json) (`hive.atlas/v1`)
- Docs: [`docs/INSPIRATION-ATLAS.md`](docs/INSPIRATION-ATLAS.md), [`docs/FUTURE-PROOFING.md`](docs/FUTURE-PROOFING.md)
- API: `/api/atlas`, `/api/atlas/stats`, `/api/atlas/search?q=&domain=&status=`
- Dashboard: the **Inspiration atlas** card in the full-stack app

Contested/debunked claims are kept only as labelled epistemic-hygiene case
studies and are never presented as fact.

---

## Collective intelligence & research

Coordination and collective-intelligence mechanisms live in `hive_app/`:

- **Research workflow** (`hive_app/research.py`): 10-stage pipeline from atlas
  signal to traceable unverified proposal → experiment plan → verification → learning.
  API: `/api/research`, `/api/export`; docs: [`docs/RESEARCH-WORKFLOW.md`](docs/RESEARCH-WORKFLOW.md).
- **Collective intelligence** (`hive_app/collective.py`): agent registry/roles/teams,
  task board (dependencies/priority/workload), collective reasoning (critique,
  contradiction detection, weighted consensus with preserved disagreement),
  versioned collective memory, deterministic reasoning benchmark.
  API: `/api/collective`; docs: [`docs/COLLECTIVE-INTELLIGENCE.md`](docs/COLLECTIVE-INTELLIGENCE.md).
- **Governance** (`hive_app/governance.py`): capability grants, approval gates,
  budgets, revocable trust, audit trail and untrusted-content rules. API: `/api/governance`.
- **Agent-Bridge federation** (`hive_app/bridge_integration.py`): permanent Hive
  Mind service identity + Agent-Bridge HTTP workspace adapter (`agent-bridge.v1`);
  Agent-Bridge remains execution authority. API: `/api/bridge`.
- `/api/v1/...` aliases are supported for future schema transitions.

Coordination does not duplicate Agent-Bridge execution, Agent-Bridge Comm
communication or Genesis native model architecture.

---

### The one rule that makes this portable

> **Config lives in the repo. State lives on the machine.**

`state.db`, `*.lock`, `logs/`, `cache/`, `sessions/`, `*.db-wal` are all git-ignored.
If you ever see a lock file in a commit, that is a bug — it will be inherited by the
next machine and wedge it.

---

## The stack

| Layer | Component | Port | Role |
|---|---|---|---|
| Models | **Ollama** | 11434 | Local LLM runtime |
| Supervisor | **Hermes** | CLI | Routes work, delegates to roles |
| Coding | **OpenCode** | CLI | Subagents, structured edits, MCP |
| Investigation | **Craft Anything** | stdio/MCP | How does this software actually work |
| Desktop control | **OpenClaw** | 18789 | Files, Office, browser, screen |
| Dashboards | **Grafana** | 3000 | Work matrix over the vault |
| Knowledge | **Obsidian** | vault | The second brain |
| Optional | **Docker** | 2375 | Heavy services, start only when needed |

### Reverse-engineering toolchain

`Craft Anything` (MCP) · `Ghidra` · `JADX` · `Rizin` · `mitmproxy` · `Frida`
· `tshark` · `GDB` · `objdump` · `ffmpeg` · `yt-dlp`

On Windows, the ELF/GDB/packet tools are best run inside **WSL2** rather than
natively. `scripts/doctor.py` reports which are present.

---

## Research and reporting toolkit

Four dependency-free scripts turn "find something out" into a document you can
hand to someone. They exist because hosted search billed per query and stopped
working when the balance ran out, while a script that scrapes Google or Bing
gets a bot challenge instead of results.

| Script | Does | Needs |
|---|---|---|
| `scripts/research.py` | Search, fetch pages as readable text | nothing |
| `scripts/office.py` | Write `.xlsx` `.docx` `.pptx` `.csv` | `pip install openpyxl python-docx python-pptx` |
| `scripts/viz.py` | Charts (SVG/HTML) and Mermaid diagrams | nothing |
| `scripts/doctor.py` | Health check | nothing |

```bash
python -m pip install --user openpyxl python-docx python-pptx

python scripts/research.py "ideapad 3 15iil05 memory upgrade"
python scripts/research.py --url https://download.lenovo.com/consumer/mobiles/emcn60ww.txt
python scripts/research.py --hn "opencode mcp server"

python scripts/viz.py --from samples/ram-options.json --chart bar \
    --x Module --y Price_GBP -o ram.svg --title "RAM options" --html

python scripts/office.py --from samples/ram-options.json --to xlsx ram.xlsx
python scripts/office.py --from samples/ram-options.json --to docx ram.docx
python scripts/office.py --from samples/ram-options.json --to pptx ram.pptx
```

### One file, every office suite

`.docx`, `.xlsx` and `.pptx` are ZIP-based Open XML. Microsoft Office, Google
Workspace, LibreOffice, OnlyOffice and WPS all read them, and Google Drive
converts them on upload. For a native Google file, upload the Microsoft one and
let Drive convert, or hand over the `.csv` for Sheets.

Charts are SVG — vector, so they stay sharp at any zoom, and they open in a
browser, Word, PowerPoint, LibreOffice and Google Slides. Diagrams are Mermaid
source, rendered by GitHub, GitLab, Obsidian, VS Code and the OpenCode Review
pane, so they stay editable as text instead of becoming a picture.

### Why not use a search API

A key works and is the right answer if you have one — Brave (2,000/month free)
and Tavily (1,000/month) both have free tiers. Without one, this toolkit uses
endpoints that answer plain HTTP: Marginalia, Hacker News (Algolia), Wikipedia,
and direct page fetch. Verified on 2026-11-19: Google required JavaScript,
Bing returned unrelated results, DuckDuckGo served a bot challenge, and no
public SearXNG instance answered. The browser reaches all of them, because a
real browser passes the checks a script cannot.

---

## Second brain

One vault. **Exactly one.**

```
obsidian-vault/
  Daily/            one note per day, one row per agent turn
  Work/             PROJECT_MATRIX.md — the master tracker
  Projects/         one note per project
  Templates/        Daily.md, Project.md
  Dashboards/       saved queries, Grafana links
```

Every agent turn writes **one row**, keyed by `requestId`. Replaying the same request
updates the row instead of appending a duplicate. That single constraint is what keeps
the vault readable after a thousand turns.

### About `graphify` and `demobase`

These are listed in `core/stack.yaml` as **optional index layers, disabled by default**:

- `graphify` — a graph export of wikilinks (Obsidian already draws this natively).
- `demobase` — a sample/vector store for demos.

Neither ships with this template and neither exists on the reference machine. If you
want a semantic layer over the vault, pick **one** and point it at `obsidian-vault/`.
Do not let two tools both write an index into the same vault.

For an index that **does** ship and works offline today, use `data/knowledge.db`
(SQLite + FTS5). It is built from the vault, docs and build facts — no graph engine,
no extra service — and is regenerated by `scripts/build_index.py`.

---

## Knowledge base (pull this first)

`data/` is a self-contained, offline index of the repo plus the verified build
facts. It is committed, so a fresh clone on the desktop has it immediately.

| File | Use |
|---|---|
| `data/build-facts.json` | machine, toolchain, MCP, projects, lessons, pending work |
| `data/knowledge.db` | SQLite + FTS5; any language or DB browser can read it |
| `data/index.json` | structured dump for diffs and non-SQL tools |
| `scripts/build_index.py` | rebuild both after editing docs |
| `scripts/query.py` | search and read from the terminal |

```bash
python scripts/query.py --stats
python scripts/query.py --search "bios ram"
python scripts/query.py --facts machine
python scripts/query.py --facts pending
python scripts/query.py --doc docs/MCP-WIRING.md
```

On the desktop, the same commands work after `git clone`; nothing needs a
network connection or an API key. See `data/README.md` for the schema.

Prioritised next steps and the outstanding asks are in
[`docs/RECOMMENDATIONS.md`](docs/RECOMMENDATIONS.md) and queryable with
`python scripts/query.py --facts recommendations`.

Deep research into Claude Code's skills/subagents/hooks/workflows/agent-teams,
plus the free reverse-engineered ecosystems (Grok Bot, Manus, Codex, Hermes,
OpenClaw) and general REA practice, is in
[`docs/CLAUDE-CODE-DEEP-DIVE.md`](docs/CLAUDE-CODE-DEEP-DIVE.md).

---

## REA loop

```
Plan → Design → Build → Check → Research → Recheck → Build → Fix → Amend
  → Compare → Feedback → Fine-tune → Plan → Build → Discovery → Test
  → Compare → Gather data → Weakness/Gaps → Improve → Next version
```

Each pass ends with a written row in `Daily/` and `Work/PROJECT_MATRIX.md`.
The vault is the memory; the loop is the thing that keeps it honest.

---

## Moving to a Windows 10 desktop

1. **Install prerequisites** on the desktop: Git, Python 3.10+, Node LTS, Ollama.
   ```powershell
   winget install --id Git.Git -e
   winget install --id OpenJS.NodeJS.LTS -e
   winget install --id Ollama.Ollama -e
   ```
2. **Clone, don't copy.** Copying a working tree brings stale locks with it.
   ```powershell
   git clone https://github.com/jayprophit/hive-mind.git C:\hive
   cd C:\hive
   ```
3. **Check the machine before changing it.**
   ```powershell
   python scripts\doctor.py
   ```
4. **Apply config.**
   ```powershell
   python scripts\bootstrap.py --apply --scaffold-vault
   ```
5. **Pull one model only** until you know the RAM headroom.
   ```powershell
   ollama pull lfm3:1.7b
   ```
6. **Run the maintenance script** once, elevated, to clear caches and check drivers.
7. **Merge your notes.** Copy only `.md` files from the old vault — never `.obsidian/`
   workspace state, which is per-machine.
8. **Wire Craft Anything to every agent, then prove it works.**
   ```powershell
   .\tools\wire-craft-anything.ps1 -Agent opencode,hermes
   .\tools\agent-preflight.ps1 -StartProvider
   ```
   Do this before the first build. It catches a stopped Ollama, a missing MCP entry,
   or a model that returns empty content — the three causes of a silent 15-minute run.
   Details: `docs/MCP-WIRING.md`.

Windows 10 differences that matter:

- PowerShell 5.1 is the default shell. `scripts/doctor.py` and `bootstrap.py` avoid
  PowerShell-only syntax, so they behave the same there.
- `winget` may need the App Installer update from the Store before it works.
- Windows 10 has no `SetConsoleMode` VT by default in older builds; `doctor.py`
  falls back to plain text automatically.

---

## Troubleshooting

### "The agent stops mid-prompt and never finishes"

Check the provider balance, not the MCP server. In the reference build this was
`AI.Error: Insufficient balance` from the hosted provider — the local stack was fine.
Run `python scripts/doctor.py`; if every local check passes, the failure is upstream.
Point the agent at a local model to confirm:

```bash
opencode --model ollama/lfm3:1.7b
```

### A `rea` MCP server closes immediately

Corrupted `npx` cache — the module graph is incomplete. Symptom:

```
ERR_MODULE_NOT_FOUND: Cannot find module '@jridgewell/trace-mapping'
```

Fix:

```bash
rm -rf ~/AppData/Local/npm-cache/_npx/*   # Windows
rm -rf ~/.npm/_npx/*                      # macOS / Linux
npx -y rea-agents@6.7.0 --version         # verify, then restart Hermes
```

`rea` also needs `REA_PWNTOOLS_PYTHON` set to a Python with `pwntools` installed.

### `pip` fails with `No module named 'pip._vendor...'`

A corrupted pip install. Repair in place:

```bash
python -m ensurepip --upgrade
python -m pip install --user pwntools
```

### Craft Anything says "not installed" but it is

GUI installers do not add themselves to `PATH`. `doctor.py` and `bootstrap.py` probe
the conventional install roots (`C:\Program Files\Craft Anything`,
`/Applications/Craft Anything.app/Contents/MacOS`, `~/.local/bin`) before giving up.

### Hermes: `Failed to load plugin 'obsidian-memory': No __init__.py`

v3 of that plugin is dashboard-only. The loader expects an importable package.
Add a one-line `__init__.py` in the plugin directory, or disable the plugin — the
dashboard mounts from `dashboard/api.py` regardless.

### Craft Anything or Hermes sits for 15 minutes with no output

That is a dead run, not slow work. It has three usual causes, in this order:

1. **The model provider is down.** Hermes' `provider: custom` points at
   `http://127.0.0.1:11434/v1`; if Ollama was stopped to save RAM, every call
   times out three times and Hermes exits `2`.
2. **The model cannot act.** A model with no chat template (e.g. `bonsai-2:4b`,
   `TEMPLATE {{ .Prompt }}`) burns hidden tokens and returns empty content.
   Measured here: 57.7 s and ~200 tokens to answer "OK".
3. **Two runs collide.** Craft Anything retries every ~90 s; a manual
   `hermes -z ...` at the same time produces `Gateway disconnected`.

Run the preflight before the build, and only one builder at a time:

```powershell
.\tools\agent-preflight.ps1 -StartProvider
```

It tests the MCP handshake (38 tools), the OpenCode and Hermes entries, the
provider, and a real model reply. Full diagnosis: `docs/MCP-WIRING.md`.

---

## Verified status

Measured on the reference machine (Windows 11 26200, i3-1005G1, 8 GB, WD SN550 250 GB):

| Check | Result |
|---|---|
| `scripts/doctor.py` | 20 pass, 6 warn, 0 fail |
| `tools/agent-preflight.ps1` | 7/7 PASS (MCP, OpenCode, Hermes, provider, model) |
| Craft Anything MCP handshake | OK — `craft-anything 0.6.0`, **38 tools** over stdio |
| Hermes MCP test | Connected in 3.9 s, 38 tools |
| Hermes model | `stepfun/step-3.7-flash:free` via Nous (free), tool calls OK, 9k prompt in 2.6 s |
| OpenCode model | `opencode/hy4-flash-free` (free), "OK" in 2.7 s |
| Craft Anything builder | OpenCode, free model; build progressing |
| `rea-agents@6.7.0` MCP handshake | OK — `rea 6.7.0` |
| Ollama | 0.40.16, 3 models, listening on :11434 |
| Grafana | responding on :3000 |
| SSD | WD Blue SN550, healthy |
| BIOS | `EMCN60WW` (2024-12-04), updated from `EMCN42WW` |
| `data/knowledge.db` | 107 documents, 388 chunks, 123 facts |

Known warnings on that machine, all expected: 7.7 GB usable RAM, ~21 GB free disk,
Docker daemon stopped, `opencode` CLI not on `PATH`, three Obsidian vault copies.

---

## Build benchmark

Automated, stdlib-only build benchmark and 10-area readiness scorecard:

```bash
python scripts/benchmark_build.py            # writes docs/BENCHMARK-REPORT.md
python scripts/benchmark_build.py --check    # fails on any regression
python -m unittest discover -s tests -p 'test_*.py' -v
python -m unittest discover -s federation/tests -p 'test_*.py' -v
```

Latest measured report: [`docs/BENCHMARK-REPORT.md`](docs/BENCHMARK-REPORT.md).
CI runs the same tests and benchmark on Ubuntu and Windows; macOS smoke is opt-in.

---

## Requirements

| | Minimum | Recommended |
|---|---|---|
| RAM | 8 GB | 16 GB |
| Disk | 20 GB free | 60 GB free |
| CPU | 2 cores, AVX2 | 4 cores |
| GPU | none (CPU inference) | 6 GB+ VRAM |

At 8 GB, run **one** model at a time (1.5B–4B parameters). Close browsers before
starting an agent session. This is the single biggest performance factor, larger than
any driver update.

---

## Cloud resource federation and usage register

Owner directive: track what is used, where, why, and with what evidence across all current and future projects. Hive Mind is the proposed shared coordinator (HM-CLOUD-001–008); preserve local-first operation and provider portability.

**Status as of 2027-01-01:** GitHub hosted CI is verified; other cloud integrations below are candidates unless explicitly evidenced. No new cloud provisioning is implied.

| Provider / resource | Where | Why | Status / evidence |
| --- | --- | --- | --- |
| GitHub Actions | Hive Mind | Native OS, browser, emulator and firmware qualification | Verified: [platform run](https://github.com/jayprophit/hive-mind/actions/runs/53139939028), [graph CI](https://github.com/jayprophit/hive-mind/actions/runs/53140090658); PRs remain unmerged |
| GitHub Codespaces | Portfolio engineering | Interactive development and temporary tooling | Jubilant Fishstick reported in use; current capacity not independently checked |
| [Supabase](https://supabase.com/pricing) | Hive Mind, Agent-Bridge-Comm, application backends | PostgreSQL, auth, realtime, storage | Candidate |
| [Cloudflare](https://developers.cloudflare.com/) | Shared APIs and web applications | Edge hosting, storage, queues | Candidate |
| [Vercel](https://vercel.com/pricing), Netlify, Render, Koyeb, Deno Deploy | Aetherius ONE, MAT, application frontends | Deployment previews and hosting | Candidates; check commercial-use terms |
| Neon, Turso, Upstash, Firebase, Appwrite, MongoDB Atlas, Convex | Shared backend and application data | Portable database, cache and authentication options | Candidates |
| Oracle Cloud, Google Cloud, AWS, Azure, IBM Cloud | Hive Mind, Ergynth, Genesis Model | Compute, workers, scientific workloads | Candidates; billing and capacity gates |
| Hugging Face, Kaggle, Colab, OpenRouter, Groq, Cerebras, GitHub Models, Workers AI | Genesis, Genesis Model, Ergynth, Hive Mind | Model inference, datasets, experiments | Candidates for this federation; permitted workloads only |
| GitLab CI, CircleCI, Travis CI, Codemagic, BrowserStack, Sauce Labs, StackBlitz, CodeSandbox | Shared qualification and development | Additional OS, browser, mobile and development environments | Candidates; eligibility and quota checks |
| IPFS, Nostr, libp2p, Syncthing, Tailscale, Headscale, BOINC | Shared federation and 3D+ Blockchain | Distributed communication, storage and compute | Candidates |
| Golem, Akash, Filecoin, Storj, Arweave | Decentralised resource federation | Marketplace compute and storage | Candidates; disabled if expenditure required |

### Project allocation (proposed)

| Project | Intended resource use |
| --- | --- |
| Agent-Bridge / Agent-Bridge-Comm | Authenticated workers and durable communication |
| Hive Mind / Ergynth | Resource scheduling, qualification and engineering workers |
| Aetherius ONE / Aetherius OS | Application hosting, inference and synchronisation |
| Genesis / Genesis Model | Private AI backend, datasets, training and inference |
| MAT | Scientific data and search |
| Financial AI System / AI Supply Chain | Data processing, APIs and dashboards |
| Passive Incomes | Catalogues, storefronts and delivery on commercially permitted plans |
| 3D+ Blockchain | Distributed test nodes and network simulations |

### Maintenance and acceptance

Maintain one canonical provider/resource registry linked from this README and from each consuming repository. For each resource record a permanent ID, provider, consuming repository/component, purpose, alternatives, owner, region, plan, verified quota and expiry, commercial-use eligibility, billing exposure, data classification, credential reference (never a secret), lifecycle status, last verification date, commit/run evidence and blockers. Update the register whenever a resource is proposed, connected, changed, qualified, suspended or retired. Preserve historical records and feed the semantic knowledge graph.

Statuses: candidate, approved, configured, connected, tested, independently accepted, suspended, retired. Do not label a candidate as deployed or a hosted test as physical-device qualification.

HM-CLOUD-001 provider research; 002 portable adapters; 003 quota and cost protection; 004 shared backend; 005 compute and qualification; 006 full-stack management; 007 decentralised federation; 008 portfolio rollout. These are proposed work packages, not completed features.

Enforce £0 additional expenditure, fail closed on unknown cost or quota, verify current official terms before activation, and obtain owner authorisation for accounts, credentials and consequential provisioning. Never bypass quotas or publish secrets/private data to public networks. Preserve independent acceptance and licensing gates. Vercel Hobby commercial-use restrictions and all other provider terms must be checked before deployment.

---

## Related repos

Part of the same build:

- [`jayprophit/Aetherius-OS`](https://github.com/jayprophit/Aetherius-OS) — AI operating system shell
- [`jayprophit/Aetherius_One`](https://github.com/jayprophit/Aetherius_One) — engineering harness and orchestration environment
- [`jayprophit/Genesis`](https://github.com/jayprophit/Genesis) — native intelligence core (absorbs the agent communication bridge)
- [`jayprophit/Agent-Bridge`](https://github.com/jayprophit/Agent-Bridge) — unified agent/tool runtime
- [`jayprophit/craft-anything`](https://github.com/jayprophit/craft-anything) — investigation engine (fork)

---

## Contributing

The most useful contribution is a `doctor.py` run from a platform not in the verified
table. Paste the output in an issue.

---

**Local-first. One vault. Any OS.**

## Licence

First-party code and documentation in this repository are licensed under the
GNU Affero General Public License, version 3 or any later version
(`AGPL-3.0-or-later`). See [LICENSE](LICENSE). Third-party components and
dependencies remain under their own licences. The Aetherius estate multi-licence
model is described in [Aetherius-OS LICENSING.md](https://github.com/jayprophit/Aetherius-OS/blob/master/LICENSING.md).
