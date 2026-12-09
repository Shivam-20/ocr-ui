# OCR UI: image to text with local Ollama vision models

A small, private web app that turns images (screenshots, photos, scans) into plain
text, using a **vision model running on your own machine** through
[Ollama](https://ollama.com). Nothing is uploaded anywhere. The image goes from your
browser to a local Python server and then to Ollama on `localhost`.

![Screenshot](docs/screenshot.png)

- No dependencies: one Python file (standard library only) plus one HTML file
- Drag and drop, click to browse, or paste (`⌘V` / `Ctrl+V`) images, several at once
- Text appears as the model generates it, and each result can be edited and copied
- Model picker that shows only installed models that can read images
- Benchmark suite (`bench/`) for scoring any model on special characters, code, math and accents

---

## Contents

1. [How it works](#how-it-works)
2. [System requirements](#system-requirements)
3. [Install](#install)
4. [Run](#run)
5. [Using the UI](#using-the-ui)
6. [Choosing a model](#choosing-a-model)
7. [Benchmark](#benchmark)
8. [Configuration](#configuration)
9. [HTTP API](#http-api)
10. [Using the same models in VS Code](#using-the-same-models-in-vs-code)
11. [Troubleshooting](#troubleshooting)
12. [Security and privacy](#security-and-privacy)
13. [Project layout](#project-layout)

---

## How it works

```
Browser (index.html)
   │  POST /ocr  {model, prompt, image(base64)}
   ▼
server.py  (127.0.0.1:8790, Python stdlib)
   │  POST /api/chat  {stream:true, think:false, temperature:0, images:[…]}
   ▼
Ollama  (127.0.0.1:11434)  →  vision model (e.g. ministral-3:3b)
   │  NDJSON stream of tokens
   ▼
server.py relays the stream  →  browser shows the text as it arrives
```

- `GET /models` asks Ollama for installed models (`/api/tags`) and keeps only the
  ones whose `capabilities` include `vision` (`/api/show`).
- Requests are sent with `temperature: 0`, so the same image gives the same output.
- `think: false` turns off "reasoning" output on thinking models such as Qwen3-VL.
  If a model rejects the flag, the server retries without it.
- The server is only a thin relay. It also serves the page from the same origin,
  so you don't have to change Ollama's CORS settings (`OLLAMA_ORIGINS`).

---

## System requirements

### Software

| Component | Required | Notes |
|---|---|---|
| **OS** | macOS 12+, Linux (x86_64 / arm64), Windows 10/11 | Anything Ollama supports |
| **Ollama** | A recent version (tested on **0.40.21**) | Must support the `capabilities` field in `/api/show` and the `think` flag. Older releases (before ~0.9) may not list models or may fail on `think` |
| **Python** | **3.8+** (tested on 3.9.6 and newer) | Standard library only; no `pip install` |
| **Browser** | Any current Chrome, Edge, Firefox or Safari | Needs `fetch` streaming and the Clipboard API. Copy needs `localhost` or HTTPS |
| **Benchmark only** | [Pillow](https://pypi.org/project/pillow/) | Only to *regenerate* the test images (`bench/gen.py`). The committed PNGs work without it |

### Hardware

Vision models run in RAM (Apple Silicon unified memory) or VRAM (NVIDIA/AMD GPU).
A GPU is optional: Ollama falls back to CPU, which works but is much slower.

| Tier | RAM / VRAM | Disk | Suitable models | Expected speed* |
|---|---|---|---|---|
| **Minimum** | 8 GB RAM, CPU only | 5 GB free | `ministral-3:3b`, `qwen3-vl:2b`, `bonsai-2:2b` | 10 to 60 s per image |
| **Recommended** | 16 GB RAM, Apple Silicon (M1+) or a GPU with 6 GB+ VRAM | 10 GB free | `ministral-3:3b`, `qwen3-vl:2b`, `gemma4:e2b` | 1 to 5 s per image |
| **Comfortable** | 24 GB+ RAM / 12 GB+ VRAM | 20 GB+ free | Also `ministral-3:8b`, `qwen3-vl:8b`, `gemma4:e4b` | 2 to 8 s per image |

\*Rough guidance. Real numbers depend on image size, how much text it holds, and the hardware.

#### Measured on the reference machine

Apple **M5 Pro**, 24 GB unified memory, macOS 27.2, Ollama 0.40.21, 100% GPU:

| Model | Disk size | Loaded size (`ollama ps`) | Cold start (first image) | Warm (later images) |
|---|---|---|---|---|
| `ministral-3:3b` | 3.0 GB | ~0.9 GB | ~3.2 s | **~0.5 to 2 s** |
| `qwen3-vl:2b` | 1.9 GB | ~2.2 GB | ~7 s | ~5 to 20 s (depends on output length) |

Notes:

- The first request after loading is slower ("cold start"). Ollama keeps a model in
  memory for 5 minutes by default (`OLLAMA_KEEP_ALIVE`).
- Each loaded model takes its own memory. Switching models in the UI loads the
  other one too, until the first one times out.
- Larger images use more memory and take longer. Very large photos (> 4000 px)
  can be shrunk first for speed with little loss of accuracy on normal text.

### Network

- **Only needed to download models** (`ollama pull`). After that, everything runs offline.
- Ports: Ollama `11434`, this UI `8790`. Both are bound to `127.0.0.1` by default.

---

## Install

### 1. Install Ollama

- **macOS:** `brew install ollama`, or download the app from <https://ollama.com/download>
- **Linux:** `curl -fsSL https://ollama.com/install.sh | sh`
- **Windows:** download the installer from <https://ollama.com/download>

Start it (the desktop app starts it for you):

```bash
ollama serve          # leave running, or use the desktop app / system service
ollama --version      # check
```

### 2. Pull at least one vision model

```bash
ollama pull ministral-3:3b    # recommended default (3.0 GB)
# optional alternatives
ollama pull qwen3-vl:2b       # 1.9 GB, can show its reasoning (turned off here)
```

Check that it can read images:

```bash
ollama show ministral-3:3b | grep -A4 -i capabilities   # should list "vision"
```

### 3. Get this project

```bash
git clone git@github.com:Shivam-20/ocr-ui.git
cd ocr-ui
```

There's nothing else to install.

---

## Run

```bash
python3 server.py
```

This opens <http://localhost:8790> in your browser. Options:

| Flag | Default | Meaning |
|---|---|---|
| `--port N` | `8790` | Port for the UI |
| `--host ADDR` | `127.0.0.1` | Address to listen on. `0.0.0.0` makes it reachable from your LAN (see [Security](#security-and-privacy)) |
| `--no-browser` | off | Don't open a browser tab |

Run it in the background:

```bash
nohup python3 server.py --no-browser > /tmp/ocr-ui.log 2>&1 &
pkill -f ocr-ui/server.py      # stop
```

Optional shell alias (`~/.zshrc` or `~/.bashrc`):

```bash
alias ocr='python3 ~/Dev/Projects/ocr-ui/server.py'
```

---

## Using the UI

| Action | How |
|---|---|
| Add images | Drop them on the dashed box, click it to browse, or **paste** (`⌘V` / `Ctrl+V`), e.g. straight after taking a screenshot |
| Extraction | Starts automatically for each new image. Text appears as it's generated |
| Edit result | The text box can be edited. Copy uses whatever is in the box |
| Per image | **Copy**, **Re-run** (e.g. after changing model or prompt), **Stop**, **Remove** |
| All images | **Extract all** (runs them one after another), **Copy all** (adds `### filename` headings when there's more than one), **Clear** |
| Zoom | Click a thumbnail. Click again or press `Esc` to close |
| Change model | Dropdown in the header. Applies to the next run; use **Re-run** to compare |
| Change prompt | Expand **Prompt**. Saved in your browser (`localStorage`) |

Default prompt:

> Extract all text from this image exactly, preserving every special character,
> symbol, punctuation mark, and line break. Output only the text, with no commentary
> and no code fences.

Useful prompt variations:

- *Tables:* "Extract the table as GitHub Markdown. Output only the table."
- *Code:* "Transcribe the code exactly, keeping indentation. Output only the code."
- *Translation:* "Extract the text, then give an English translation below it."
- *Structured:* "Return the invoice number, date, and total as JSON."

The model and prompt are remembered per browser. Results are **not** saved, so
reloading the page clears them.

---

## Choosing a model

Any Ollama model with the `vision` capability shows up in the dropdown. Tested models:

| Model | Size | Strengths | Weaknesses |
|---|---|---|---|
| **`ministral-3:3b`** (default) | 3.0 GB | Fast, follows "output only the text" well, strong on accents, currency and small print | Sometimes misreads confusable symbols (`%`↔`&`, `−`↔`–`) and dense math |
| `qwen3-vl:2b` | 1.9 GB | Small, good general OCR | Slower; may drop or double characters such as `\|` and `\` |

Other small vision models in the Ollama library worth trying: `gemma4:e2b` (4.6 GB),
`lfm3-omni:2b` (2.0 GB), `bonsai-2:2b`/`:4b` (0.9/1.6 GB), and bigger versions
(`ministral-3:8b`, `qwen3-vl:8b`) if you have the memory.

> **Important:** small models are very good but not perfect. **Always double-check
> passwords, API keys, code and regex.** A single wrong character there breaks things
> without any warning.

---

## Benchmark

`bench/` has 7 generated images with known text, scored with a character-level
similarity ratio (`difflib.SequenceMatcher`):

| Image | Content |
|---|---|
| `01_symbols` | € ✓ © ™ ® § ¶ • … ° ± − ≈ |
| `02_code` | Python with type hints, `!=`, `&&`, f-strings, a regex |
| `03_accents` | Café, naïve, Zürich, São Paulo, Kraków, ¥ £ |
| `04_password` | `P@$$w0rd!#%&*`, backticks, quotes, `C:\Users\…` |
| `05_small` | 14 px invoice text |
| `06_math` | superscripts/subscripts, ∑ √ π ∈ ∩ ⇒ ∉ ∅ |
| `07_rotated_blur` | `03_accents` rotated 3° and blurred |

Run:

```bash
python3 bench/run.py ministral-3:3b
python3 bench/run.py qwen3-vl:2b

# regenerate images (needs Pillow; fonts are macOS paths, edit gen.py elsewhere)
uv run --with pillow python bench/gen.py      # or: pip install pillow && python3 bench/gen.py
```

Result for `ministral-3:3b` on the reference machine: **98.3% average**
(100% on accents, small text and the rotated/blurred image; 95.6% to 98% on
symbols, code, passwords and math). The score slightly overstates the errors,
because the model turns double spaces into single ones and that counts as a miss.

---

## Configuration

| Setting | Where | Default | Purpose |
|---|---|---|---|
| `OCR_OLLAMA_URL` | env var | `http://127.0.0.1:11434` | Where the server finds Ollama (e.g. Ollama on another machine) |
| `--port` / `--host` | CLI flags | `8790` / `127.0.0.1` | Where the UI listens |
| `OLLAMA_KEEP_ALIVE` | Ollama env | `5m` | How long a model stays loaded (e.g. `30m`, `-1` for always) |
| `OLLAMA_MAX_LOADED_MODELS` | Ollama env | auto | Limit models loaded at once |
| Generation options | `server.py` → `payload` | `temperature: 0`, `think: false` | Change if you want different sampling |

Example: use Ollama running on another computer:

```bash
OCR_OLLAMA_URL=http://192.168.1.50:11434 python3 server.py
```

---

## HTTP API

The local server exposes three endpoints, which you can script against:

### `GET /models`

```json
{"models": [{"name": "ministral-3:3b", "size": 2953840808,
             "capabilities": ["completion", "vision", "tools"]}]}
```

### `POST /ocr`

Request body:

```json
{"model": "ministral-3:3b", "prompt": "Extract all text…", "image": "<base64 PNG/JPEG, no data: prefix>"}
```

The response is Ollama's NDJSON chat stream. Join the `message.content` fields:

```bash
B=$(base64 -i shot.png)        # Linux: base64 -w0 shot.png
curl -sN localhost:8790/ocr -H 'Content-Type: application/json' \
  -d "{\"model\":\"ministral-3:3b\",\"prompt\":\"Extract all text. Output only the text.\",\"image\":\"$B\"}" \
  | python3 -c 'import sys,json; print("".join(json.loads(l).get("message",{}).get("content","") for l in sys.stdin if l.strip()))'
```

### `GET /`

Serves `index.html`.

Without the UI, you can also call Ollama directly:

```bash
ollama run ministral-3:3b "Extract all text exactly. Output only the text. /path/to/image.png"
```

---

## Using the same models in VS Code

- **GitHub Copilot Chat:** model picker → *Manage Models* → *Ollama* → select
  `ministral-3:3b`. **Agent mode needs a model with the `tools` capability.**
  `ministral-3:3b` and `qwen3-vl:2b` have it; `qwen2.5vl` does **not**, and fails with
  `does not support tools`.
- **Continue extension:** add to `~/.continue/config.yaml`:

  ```yaml
  models:
    - name: Ministral 3B (Ollama)
      provider: ollama
      model: ministral-3:3b
      apiBase: http://localhost:11434
      roles: [chat, edit]
      capabilities: [image_input, tool_use]
  ```

- **Copilot MCP config:** `~/.copilot/mcp-config.json` must use the top-level key
  `"mcpServers"` (not `"servers"`). Otherwise you get `mcpServers: Required`.

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Red banner "Ollama not reachable" | Ollama isn't running. Start the app or run `ollama serve`. Check with `curl localhost:11434/api/tags` |
| Dropdown says "No vision models installed" | Run `ollama pull ministral-3:3b`. Text-only models are hidden on purpose |
| `Address already in use` | Another process is using 8790. Use `--port 8791`, or `lsof -i :8790` to find it |
| First image is slow | Cold start while the model loads. Later images are fast. Raise `OLLAMA_KEEP_ALIVE` to keep it loaded |
| Very slow / fans spinning | Running on CPU, or the model doesn't fit in VRAM. Check the `PROCESSOR` column in `ollama ps`, and use a smaller model |
| Output has "Thinking…" or `<think>` | A thinking model is ignoring `think:false`. Pick another model, or update Ollama |
| Output wrapped in ```` ``` ```` | The UI strips outer code fences automatically. If it doesn't, adjust the prompt |
| Model makes up text that isn't there | Common with tiny models on blank or blurry images. Use a bigger model or a sharper crop |
| Wrong characters in passwords/code | Known limit of small models. Re-run with a bigger model and check by hand |
| Copy button does nothing | Clipboard API needs `localhost` or HTTPS. Opening via a LAN IP over HTTP blocks it, so select the text and copy by hand |
| `does not support tools` (VS Code) | Copilot Agent mode needs a tools-capable model. See [VS Code](#using-the-same-models-in-vs-code) |
| `ollama pull` stalls or is interrupted | Run the same command again; it resumes. Partial downloads live in `~/.ollama/models/blobs` |

---

## Security and privacy

- Everything stays on your machine. Images are sent only to `127.0.0.1:11434`
  (or `OCR_OLLAMA_URL`). There is no telemetry and nothing is stored on disk.
- The server listens on **`127.0.0.1` only** by default. `--host 0.0.0.0` exposes it to
  your network **with no authentication**: anyone who can reach the port can use
  your models. Only do this on trusted networks.
- The model and prompt are kept in the browser's `localStorage`. Images and results
  are only kept in memory until you reload the page.
- Be careful with screenshots that contain secrets. They stay local, but text you
  copy goes to your clipboard.

---

## Project layout

```
ocr-ui/
├── server.py        # stdlib HTTP server: serves UI, lists vision models, relays /ocr to Ollama
├── index.html       # single-file UI (HTML + CSS + JS, light/dark)
├── bench/
│   ├── gen.py       # generates test images + truth.json (needs Pillow)
│   ├── run.py       # scores a model: python3 bench/run.py <model>
│   ├── truth.json   # expected text per image
│   └── *.png        # 7 test images
└── docs/
    └── screenshot.png
```
