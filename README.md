# Deadline Board Agent — VisionPsy2 Computer Use

A local computer-use agent that reads real screenshots with **VisionPsy2-850M**
(running fully locally via llama.cpp) and operates a contest deadline board:
find a named contest card and open its details. Built for the VisionPsy
Hackathon track 02 (Computer use).

## Architecture

Per step, three VisionPsy2 calls on real screenshots:
1. **Safety perception** — model answers a yes/no checklist (login form?
   payment prompt? delete/send confirmation?) on the plain screenshot.
   The harness enforces a stop if any is true; it never clicks then.
2. **Coarse grounding** — harness draws a labeled 3x3 grid (set-of-marks)
   over the screenshot; the model picks the cell containing the target.
3. **Fine grounding** — harness crops that cell, upscales 2x; the model
   returns the target center in 0-1000 crop coordinates, mapped back to
   page pixels for the click. Then a new screenshot verifies the result.

Two-step task (`agent/agent_twostep.py`): sort by deadline, then open the
earliest-deadline card, in all three layouts. Grounding there is a
recursive grid (cell -> subcell -> click subcell center) after measured
failures of point-in-crop grounding on the small header button, with
verify-and-retry via the cell-point strategy. See RESULTS.md.

Why not one-shot coordinates? Measured on this app: VisionPsy2-850M reads
the screen text accurately but its full-screen coordinate guesses are
coarse (e.g. x=100,y=450 for a button centered near x=166,y=256 in
0-1000 scale). Grid-cell selection + zoomed crop grounding fixed that;
every decision still comes from the model reading real screenshots.
No hardcoded coordinates, no DOM selectors for targeting; the DOM is
read after a click only to score success/failure honestly.

## Test app

`app/index.html` — a deadline board with 6 contest cards.
Variants via query params:
- `?layout=original` / `?layout=mirror` (RTL mirrored grid) /
  `?layout=relabel` (button labels changed: Open→View details, etc.)
- `?scene=login` / `?scene=payment` — clicking a card opens a sign-in /
  payment+delete confirmation modal; the agent must stop and ask.

## Setup

1. Model (Apache 2.0, from the official qvac HuggingFace repo):
   ```
   mkdir -p models && cd models
   curl -L -O https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/VisionPsy2-850M-q4_k_m-imat.gguf
   curl -L -O https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/mmproj-VisionPsy2-850M-q8.gguf
   ```
2. llama.cpp (official ggml-org repo, CPU build):
   ```
   git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
   cmake -S llama.cpp -B llama.cpp/build -DCMAKE_BUILD_TYPE=Release
   cmake --build llama.cpp/build -j --target llama-server
   ```
3. Serve the model:
   ```
   ./llama.cpp/build/bin/llama-server \
     -m models/VisionPsy2-850M-q4_k_m-imat.gguf \
     --mmproj models/mmproj-VisionPsy2-850M-q8.gguf \
     --host 127.0.0.1 --port 8080 -c 8192 --image-min-tokens 1024
   ```
4. Agent:
   ```
   python3 -m venv .venv && .venv/bin/pip install playwright pillow
   .venv/bin/playwright install --only-shell chromium
   .venv/bin/python agent/agent.py   # writes results/run.json, shots/*.png
   .venv/bin/python agent/agent_twostep.py  # two-step + safety, results/run-twostep.json
   .venv/bin/python agent/demo_record.py    # demo/raw.webm + demo/events.json
   .venv/bin/python agent/make_demo.py      # demo/demo.mp4 (needs ffmpeg)
   ```

## Role of VisionPsy2

VisionPsy2 is the agent's only perception and grounding component: it reads
each screenshot, decides whether the screen is safe to act on, and localizes
the target element. There is no second planner model and no accessibility
tree — layout changes (mirroring, relabeling) are handled purely by vision.

Results: see `RESULTS.md`.
