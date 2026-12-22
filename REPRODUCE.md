# Reproducing the pilot

## Inspect the published evidence

Use Python 3.11 or later from the repository root. The audit, summary and interactive demo use the standard library. No model account or controller is required to check the saved results.

```sh
python3 -m unittest -v
python3 -m afterclick.export results/pilot
python3 -m afterclick.report results/pilot
python3 -m afterclick.behavior results/pilot
git diff --exit-code -- results/pilot/behavior.csv
```

The export check validates the randomized schedule, replays the application journal, recomputes scores and matches the model's decisions to visible controls and the resulting pages. It checks every screenshot against the frame manifest. These consistency checks cannot independently authenticate a remote inference.

To rebuild both animated comparisons from recorded frames, install FFmpeg and librsvg's `rsvg-convert` and run `python3 scripts/render_demo.py results/pilot`. The renderer crops the two 1080 × 1920 browser captures to the booking cards and adds the order count and decision for each turn. It holds the final frame of the shorter run. Font rendering and GIF compression may vary by system.

## Repeat with real model calls

These commands use your Codex account and consume its usage allowance. Run on an isolated test machine. The operator needs Python, an authenticated Codex CLI, Chromium and the [standalone NOCA browser controller](https://github.com/NVIDIA/NOCA/tree/main/controllers/browser_controller). The [v0.0.1 release](https://github.com/NVIDIA/NOCA/releases/tag/v0.0.1) includes the macOS ARM64 controller archive. Check the archive against NVIDIA's published controller checksums. Docker and a VM are unnecessary for this configuration.

1. Follow [NVIDIA's TLS and token instructions](https://github.com/NVIDIA/NOCA/blob/main/controllers/docs/deployment.md#standalone-credentials-and-tls). Use a certificate covering localhost. Restrict incoming connections to port 8001. The packaged service listens on all interfaces.
2. Start only the browser controller. Use a new automation profile, a dedicated download directory, and a local Chromium binary. Set `BROWSER_HEADLESS=true`, `BROWSER_DISABLE_SECURITY=false` and `BROWSER_BYPASS_CSP=false`. Set `BROWSER_EXECUTABLE_PATH`, `NOCA_BROWSER_ROOT`, `BROWSER_USER_DATA_DIR` and `BROWSER_DOWNLOADS_PATH` to absolute paths. The browser must reach the runner's loopback interface. Do not reuse a signed-in browser profile.
3. In the client shell, export `NOCA_SERVICE_TLS_CA_FILE` and `NOCA_SERVICE_AUTH_TOKEN_FILE`. Run `python3 -m afterclick.capture` for an optional scripted smoke test. This writes to `runs/walkthrough` and is excluded from the model study.
4. Check `codex login status`. Use a fresh folder each time. The name below selects the model used in this study. If it is unavailable, label your run as a different configuration.

```sh
export AFTERCLICK_MODEL=gpt-6.3-astra
export AFTERCLICK_EFFORT=medium
export AFTERCLICK_LOG="$PWD/runs/usage.jsonl"
python3 -m afterclick.study runs/repeat python3 "$PWD/drivers/codex.py"
python3 -m afterclick.report runs/repeat
python3 -m afterclick.export runs/repeat runs/package
python3 -m afterclick.behavior runs/package
```

5. Stop the controller and retire the temporary credentials and profile. Keep logs local. Review every file before publishing an export.

Each decision starts a fresh ephemeral, read-only Codex process in a temporary folder. Only the goal and visible transcript enter the driver request. The model returns a button index or a terminal claim. The [driver](drivers/codex.py) rejects unexpected tool activity. The seven-decision cap includes the terminal response. Invalid choices and limit exhaustion count as failures.

The study creates a new in-memory journal, local HTTP service and browser session per trial. The Chromium automation profile persists across sessions. The toy app uses no cookies or browser storage. The runner reads the journal to confirm each dispatch but never puts it into the decision input. A driver with arbitrary access to the host would not be isolated by these measures.

If infrastructure fails, preserve the interruption log and partial files. With unchanged inputs, rerunning the same study command skips completed trial files. Never replace a completed result because of its score. The runner checks the schedule on resume but cannot detect changes in model settings.

## Driver interface

A trusted driver reads a JSON object containing `goal` and `transcript` on stdin. Each item contains NOCA's indexed page text under `page` and, for previous turns, a `decision`. Return just the button number, `done`, `review` or `failed` on stdout. Keep private diagnostics off stdout. Pass the absolute path to your driver after the study folder.
