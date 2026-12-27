> [LEGACY / ARCHIVED — DO NOT USE FOR NEW EPISODES; see 04_brain/STYLE.md v4.1]

# Elite Ball Knowledge — Workspace Setup State (Phase 1)

## 1. Workspace & IDE Paths
- **Workspace Path**: `c:\elite-ball-projects`
- **Global `.gemini` Path**: `C:\Users\Asus\.gemini` (1.38 MB; `antigravity\` and `config\` exist, no user global rules/skills folders present)
- **Workspace Rules Dir**: `c:\elite-ball-projects\.agents\rules\` — **CONFIRMED** (Phase 2 active)
- **Workspace Skills Dir**: `c:\elite-ball-projects\.agents\skills\` — **CONFIRMED** (131 flattened skills including `my-edit-style`)
- **Global Config Dir**: `C:\Users\Asus\.gemini\config\` (0 user rules/skills)

## 2. Verified System Binaries & Environment
| Tool | Status | Version | Resolved Full Path | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `git` | Installed | `2.56.1.windows.2` | `C:\Program Files\Git\cmd\git.exe` | Not in default PATH; `core.longpaths` unset (passed `-c core.longpaths=true` per call) |
| `node` | Installed | `v26.15.1` | `C:\Program Files\nodejs\node.exe` | Not in default PATH |
| `npm` | Installed | `11.21.3` | `C:\Program Files\nodejs\npm.cmd` | Not in default PATH |
| `npx` | Installed | `11.21.3` | `C:\Program Files\nodejs\npx.cmd` | Not in default PATH |
| `py` | Installed | `No installed Python found!` | `C:\Users\Asus\AppData\Local\Programs\Python\Launcher\py.exe` | Launcher found, did not resolve 3.12 in sandboxed env |
| `python.exe` (3.12) | Installed | `Python 3.12.10` | `C:\Users\Asus\AppData\Local\Programs\Python\Python312\python.exe` | Used to create `.venv` |
| `ffmpeg.exe` | Installed | `9.1-full_build` | `C:\Users\Asus\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe` | Verified at WinGet path |
| `ffprobe.exe` | Installed | `9.1-full_build` | `C:\Users\Asus\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffprobe.exe` | Verified at WinGet path |

### FFmpeg Codecs & Filters
- `libx264`: Supported (`True`)
- `libass` (`ass` / `subtitles` filters): Supported (`True` / `True`)
- `loudnorm`: Supported (`True`)
- `silenceremove`: Supported (`True`)
- `volumedetect`: Supported (`True`)

### Fonts
- `Segoe UI Black`: Installed (`Segoe UI Black (TrueType)` -> `seguibl.ttf`, `Segoe UI Black Italic (TrueType)` -> `seguibli.ttf`)

## 3. Python Virtual Environment & Cache
- **`.venv` Path**: `c:\elite-ball-projects\.venv`
- **`.venv` Python**: `c:\elite-ball-projects\.venv\Scripts\python.exe` (`Python 3.12.10`)
- **Installed Packages**: `pysubs2==1.9.1`, `Pillow==13.0.0` (installed via `--no-cache-dir`)
- **`.venv` Disk Size**: `27.41 MB`
- **`.cache` Path**: `c:\elite-ball-projects\.cache` (temporary clones cleaned; `tmp_repos` removed)

## 4. Skills Inventory (130 Installed, 0 Duplicates, 0 Nested `.git`)
- **Target Directory**: `c:\elite-ball-projects\.agents\skills\` (`9.07 MB` total)

### Installed by Source Repo
| Source Repo | Group | Count | Notes |
| :--- | :--- | :--- | :--- |
| `DietrichGebert/ponytail` | Core hygiene | 7 | `ponytail`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`, `ponytail-review`, `ponytail-task-to-pr` |
| `vercel-labs/skills` | Discovery | 1 | `find-skills` (`skills/find-skills` only) |
| `Ootto-AI/claude-content-skills` | `content` | 55 | All `skills/*` flattened |
| `sergebulaev/tiktok-skills` | `content` | 8 | `tt-audience-insights`, `tt-caption-writer`, `tt-content-planner`, `tt-hook-scripter`, `tt-humanizer`, `tt-profile-optimizer`, `tt-repurposer`, `tt-trend-mapper` |
| `google-deepmind/science-skills` | `content` | 40 | `SKILL.md` & lightweight docs only (`skills/*`) |
| `heygen-com/hyperframes` | `edit-video` | 2 | `hyperframes-cli`, `media-use` only |
| `social-media-skills/video-editing-skill` | `edit-video` | 1 | `video-editing-skill` |
| `Sprite-Fusion/spritefusion-skills` | `edit-video` | 9 | All 9 `spritefusion-*` skills |
| `willibrandon/pixel-plugin` | `edit-video` | 4 | `pixel-art-animator`, `pixel-art-creator`, `pixel-art-exporter`, `pixel-art-professional` |
| `juneyaooo/rea-video` | `edit-video` | 1 | `rea-video` (`skills/rea-video` only) |
| `mattpocock/skills` | Planning/Review | 2 | `grill-me`, `grilling` (`skills/productivity/*`) |

### Skipped / Restricted
- `poseljacob/agentic-video-editor`: **Skipped** — No `SKILL.md` found in repository (`105` files checked via `ls-tree`).
- `heygen-com/hyperframes` (`skills/slideshow`): **Skipped / Restricted** — Explicitly restricted per channel policy.
- `heygen-com/hyperframes` (`hyperframes-recipes`): **Not Found** — No `hyperframes-recipes` skill directory exists in `HEAD`.
- Duplicate/wrapper skill trees (`.openclaw/skills/*` in `ponytail`, `.codex-marketplace/*` and root `SKILL.md` in `tiktok-skills`, `.claude/skills/*` and `.agents/skills/*` in `hyperframes`): **Skipped** to maintain zero duplicate IDs.

## 5. Hard Denylist Confirmation
- `Superpowers`, `Graphify`, `OmniRoute`: Not installed / not cloned.
- Heavy local Whisper/ASR or multi-GB TTS/PyTorch checkpoints: Not installed.
- Full `remotion-dev/remotion` monorepo: Not cloned.
- `npx hyperframes` / Chromium / Playwright downloads: Not executed.

## 6. Phase 2 — Auto-Loaded Rules, Brand DNA & Schemas (Completed)
- `c:\elite-ball-projects\AGENTS.md`: Workspace agent rules (always loaded).
- `c:\elite-ball-projects\GEMINI.md`: Workspace entry rules (always loaded).
- `c:\elite-ball-projects\.agents\rules\elite-ball-dna.md`: Core DNA rule with `trigger: always_on` frontmatter.
- `C:\Users\Asus\.gemini\GEMINI.md`: Global fallback rules (created because file was missing).
- `c:\elite-ball-projects\.agents\skills\my-edit-style\SKILL.md`: Elite Ball Knowledge visual/palette/Y-band/5-act spec.
- `c:\elite-ball-projects\schemas\script.schema.json`: JSON Schema (Draft 2020-12) for desktop HyperFrames/Python and iPad Pro M5 Remotion export.
- `c:\elite-ball-projects\schemas\script.example.json`: 2-scene example manifest covering all 4 highlight roles (`gold`, `cyan`, `green`, `red`).

## 7. Phase 3 — Zero-Bloat Audio & Python SFX Pipeline (Completed)
- `c:\elite-ball-projects\tools\audio\tts_cli.py`: Offline voiceover normalizer via FFmpeg (`silenceremove` >= 2.5s only, `loudnorm` -> `44100 Hz` stereo `pcm_s16le` WAV, LUFS parser, JSON manifest export, pluggable no-auto-download TTS adapter interface).
- `c:\elite-ball-projects\tools\audio\sfx_gen.py`: Pure-stdlib deterministic SFX synthesizer (`pop`, `whoosh`, `click`, `success`, `alert`, `tick`, 44.1 kHz stereo WAV, peak `<= 0.85`).
- `py_compile` passed on both scripts via `.venv\Scripts\python.exe`.

## 8. Phase 4 — Kinetic Subtitle Engine (Completed)
- `c:\elite-ball-projects\tools\subs\sub_gen.py`: `pysubs2` ASS subtitle generator (`1080x1920`, `Segoe UI Black`, `MarginV=380`, `MarginL=MarginR=140`, strict `#RRGGBB` -> `&HAABBGGRR` / `&HBBGGRR&` conversion, single-pass non-overlapping highlight matcher, monotonic timestamps, safe pop animation, optional `--export-json`, and relative `ass=<filename>` FFmpeg burn helper with `--verbose-font-check`).
- `py_compile` passed via `.venv\Scripts\python.exe`.

## 9. Phase 5 — Cleanup, Git Backup, Critique & Smoke Tests (Completed)
- `c:\elite-ball-projects\safe_cleanup.ps1`: Pure ASCII dry-run-by-default cleanup script restricted to `.cache\` and `tests\tmp\` with reparse-point guards.
- `c:\elite-ball-projects\.gitignore`: Excludes `.cache/`, `renders/`, `tests/tmp/`, `.venv/`, media outputs, secrets, and OS/Python artifacts.
- `c:\elite-ball-projects\CRITIQUE.md`: Pre-export QA checklist.
- Local Git repo initialized (`core.longpaths=true`, 0 nested `.git` in `.agents\skills\`).
- **Smoke Tests 1–10**: All 10 PASS (`fontselect` confirmed `SegoeUIBlack`, `pop.wav` max `-1.40 dBFS`, `voice_norm.wav` `-16.0 LUFS`, `270x480` -> `1080x1920` NEAREST, `final_5s.mp4` `1080x1920 yuv420p`, `safe_cleanup.ps1` dry-run `12` files / `1.1372 MB`).
- **Disk Usage**: `HOME\.gemini` = `13.27 MB`; `c:\elite-ball-projects` = `37.75 MB` (`.venv` `27.41 MB`, `.agents\skills` `9.07 MB`, `tests\tmp` `1.14 MB`, `tools` `0.08 MB`, `schemas` `0.01 MB`, `.agents\rules` `<0.01 MB`, `.cache` `0.00 MB`).
