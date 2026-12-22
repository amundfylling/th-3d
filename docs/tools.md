# Tooling and environment

Inspected 2026-09-30 in the Claude Code cloud container (iteration 03).

| Tool | Finding |
| --- | --- |
| OS / CPU | Linux x86_64, 4 cores, ~15 GB RAM, no display (`DISPLAY` unset) |
| GPU | None detected (`nvidia-smi` absent) |
| Node.js | v22.22.2 at `/opt/node22/bin/node`; runs `.ts` natively (type stripping, no flag, no warning) |
| npm | 10.9.7 - chosen package manager |
| Other package managers | pnpm 10.33.0, yarn 1.22.22, bun 1.3.11 present; not used |
| TypeScript | 7.0.2 (project devDependency, exact pin); `@types/node` 22.20.4 |
| jpeg-js | 0.4.4 (devDependency, BSD-3-Clause). Pure-JS JPEG decoder for reading reference photos in TypeScript (iteration 05). Decodes the 5636 px overhead in about 11 s; pixel values match Pillow within ±1 |
| Python | 3.11.15. PyMuPDF 1.28.2, Pillow 12.3.0, NumPy 2.4.6 were pip-installed in iterations 01-02 for PDF/image work; they are not project dependencies and are not preinstalled |
| Blender | **Not installed** (`blender` not on PATH) |
| Headless browser | Chromium 141.0.7390.37 at `/opt/pw-browsers/chromium-1194/chrome-linux/chrome`; global Playwright 1.56.1. Verified: `chrome --headless=new --no-sandbox --disable-gpu --screenshot` renders the smoke SVG |
| Network | npm registry reachable. STIGA, OTTO and ITHF hosts blocked by environment policy (see `docs/state.md`) |

## Which Python runs a script (2026-11-11)

Every `npm run` script that starts Python goes through `node scripts/py.ts <script.py> [args]`. It picks, first match:

1. `$PYTHON`
2. `$NM26_PY` (the rebuild runner's older variable, still honoured)
3. `/root/venvs/blender/bin/python` if it exists: the pinned venv (docs/blender.md; bpy, NumPy 1.26, OpenCV 4.10).
   Committed outputs were made with it, so in a container that has it nothing changes.
4. `python3`

`node scripts/py.ts --which` prints the choice. `scripts/pipeline/nm26_rebuild.py` follows the same order for its steps
(its last fallback is the Python that runs the runner; the `rebuild:nm26*` scripts start the runner itself through the launcher, since it imports NumPy). The tests use `$PYTHON`, else `python3`, and never pick the venv
by themselves (`testPython` in the same file), so `npm test` does not depend on whether the venv is installed.

The launcher changes only the interpreter. A script that needs `bpy` or `torch` still needs a Python that has them and
fails with Python's own `ModuleNotFoundError` otherwise. Outputs can differ between library versions (for example
OpenCV 5 against the pinned 4.10), so regenerate committed outputs with the pinned venv.

`tests/py-launcher.test.ts` checks the order, the exit code and arguments, the message for a missing interpreter, that
`package.json` names no interpreter path, and that the runner agrees.

## Decisions

- One root `package.json`, npm, committed `package-lock.json`.
- No script runner (tsx/ts-node): Node 22.18+ executes erasable TypeScript directly. `tsc` only typechecks (`noEmit`).
- Not installed yet by design: Remotion, React/Three, bundlers, test frameworks, databases.
- Committed review artifacts: small SVGs in `validation/`. Ignored: `node_modules/`, caches, `validation/renders/`, `out/`.

## Rendering an SVG to PNG for review

```sh
/opt/pw-browsers/chromium-1194/chrome-linux/chrome --headless=new --no-sandbox --disable-gpu \
  --window-size=480,480 --screenshot=/path/to/out.png "file://$PWD/validation/03-smoke.svg"
```

The container is ephemeral: pip-installed Python packages and `node_modules/` must be reinstalled
in a fresh session (`npm ci`; `pip install pymupdf pillow numpy` if PDF/image work is needed).

## Remotion (iteration 19)

- remotion 4.0.531 with React 19.2.0, three 0.186.1 and @react-three/fiber 9.4.0 (exact pins).
- Browser for renders: chosen by `scripts/video/render-env.ts` (`--browser`, `REMOTION_BROWSER_EXECUTABLE`, Remotion's own
  download, or a Playwright chrome-headless-shell found by search; docs/video-workflow.md). In the cloud container that is
  the headless shell under `/opt/pw-browsers` with `--gl=swangle`, except for `scripts/video.ts`, whose `--gl auto` draws the 3D
  scene with Mesa's llvmpipe in the full Chromium there (`chromeMode: "chrome-for-testing"`) once `npm run video:setup` has
  installed Mesa's EGL (more than 3x faster per picture; docs/video-workflow.md section 9). A new container needs that command once.
- The remotion.dev docs host is blocked by the network policy; the API was read from the installed packages.

## Player-figure pipeline (figure molds, 2026-09-30)

- Same venv as Blender (`/root/venvs/blender`), additionally: pillow-heif 1.8.0 (HEIC decoding),
  imageio-ffmpeg 0.6.0 (bundled ffmpeg 7.0.2 for the HLG video frames), scipy 1.14.1 (fits). Installed with
  `numpy==1.26.4` pinned so bpy keeps working:
  `/root/venvs/blender/bin/pip install pillow-heif==1.8.0 imageio-ffmpeg "scipy>=1.13,<1.15" numpy==1.26.4`.
- Order: `players:frames` -> `players:preview` -> `players:fit` -> (optional `fit-figure-shape.py`) ->
  `players:overhead` -> `blender:figures` -> `players:define` -> `assembly:poses` -> `blender:assembly` ->
  `blender:materials` -> `blender:appearance` -> `remotion:stills` -> `review:20`. See docs/players.md.
