# Video Pipeline Skill

<div align="center">

[![Runtime](https://img.shields.io/badge/runtime-Python%203.10%2B-4eaa25.svg)](#)
[![Stack](https://img.shields.io/badge/stack-Codex%20Skill%20%2B%20yt--dlp%20%2B%20ffmpeg-0b6cff.svg)](#)
[![Type](https://img.shields.io/badge/type-Video%20Workflow%20Skill-2ea44f.svg)](#)

**Turn online video URLs into transcripts, downloaded media, sampled frames, and concise summaries through a reusable Codex Skill.**

Built for YouTube, Bilibili, Douyin, TikTok, and any source supported by `yt-dlp`, with privacy-first defaults and no hard-coded private paths or API keys.

</div>

---

## Project Overview

`video-pipeline` is a generic Codex Skill for video understanding workflows.

It helps an agent handle the common path from a video URL to useful evidence:

- identify the source platform
- prefer existing captions or subtitles
- fall back to Whisper transcription when captions are missing
- download video or audio through `yt-dlp`
- sample frames with `ffmpeg` for visual analysis
- summarize the transcript or frame observations for the user

The repository is designed as a portable public skill. It avoids machine-specific paths, private NAS mounts, internal endpoints, committed cookies, and API keys. Every output location is provided by CLI flags, environment variables, or a temporary working directory.

---

## Features

- **Transcript-first workflow** - use YouTube captions or `yt-dlp` subtitles before running slower audio transcription.
- **Whisper fallback** - transcribe downloaded audio with `openai-whisper`, either through `uv` or the active Python environment.
- **Video download helper** - save video in configurable quality presets such as `best`, `1080p`, `720p`, and `480p`.
- **Frame sampling** - extract frames at a chosen rate for slide decks, tutorials, code walkthroughs, gameplay, product demos, and silent videos.
- **Large-video mode** - use seek-based frame sampling for 4K, HEVC, or hard-to-decode files.
- **Cookie-aware downloads** - pass a local cookies file with `--cookies` when a platform requires authenticated access.
- **JSON output** - scripts emit structured JSON so Codex or other tools can consume the result.
- **Privacy-first defaults** - no secrets, private paths, or generated media are committed.

---

## Use Cases

- Summarize a YouTube lecture, podcast, interview, or news video.
- Extract subtitles from a video without downloading the full media file.
- Download a video or audio track for local processing.
- Sample frames from a visual tutorial, slide presentation, UI demo, chart walkthrough, or gameplay clip.
- Build a repeatable agent workflow for video evidence collection and analysis.
- Package a reusable video-processing capability for another Codex workspace.

---

## Repository Structure

```text
video-pipeline-skill/
|- README.md
|- SKILL.md
|- agents/
|  |- openai.yaml
|- scripts/
|  |- fetch_transcript.py
|  |- video_pipeline.py
```

---

## Tech Stack

| Module | Technology |
| --- | --- |
| Skill format | Codex Skill + Markdown |
| Runtime | Python 3.10+ |
| Captions | `youtube-transcript-api`, `yt-dlp` subtitles |
| Downloads | `yt-dlp` |
| Audio transcription | `openai-whisper` |
| Frame extraction | `ffmpeg`, `ffprobe` |
| Output format | JSON |

---

## Current Implementation

- [x] Portable `SKILL.md` with a generic video-analysis workflow
- [x] YouTube transcript helper
- [x] Unified video pipeline CLI
- [x] Caption-first text extraction
- [x] Whisper fallback transcription
- [x] Audio and video download modes
- [x] Frame extraction mode
- [x] Optional cookies file support
- [x] Environment-variable and CLI-based output configuration
- [x] Secret-free public repository packaging

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/AgentSmithClaw/video-pipeline-skill.git
cd video-pipeline-skill
```

### 2. Install dependencies

Install the Python dependencies you need:

```bash
pip install youtube-transcript-api yt-dlp
```

Install system tools for media download and frame extraction:

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt-get update
sudo apt-get install -y ffmpeg

# Windows
winget install Gyan.FFmpeg
```

For Whisper fallback transcription, install either `uv`:

```bash
pip install uv
```

or install Whisper directly:

```bash
pip install openai-whisper
```

### 3. Install as a Codex Skill

Copy the repository folder into your Codex skills directory.

```bash
# Windows PowerShell example
Copy-Item -Recurse . "$env:USERPROFILE\.codex\skills\video-pipeline"

# macOS / Linux example
cp -R . "$HOME/.codex/skills/video-pipeline"
```

Restart Codex or refresh skills after copying.

---

## Usage

Fetch a YouTube transcript without downloading video:

```bash
python scripts/fetch_transcript.py "<URL_OR_VIDEO_ID>" --language en --timestamps
```

Run text extraction with subtitle-first fallback logic:

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode text
```

Download video to a chosen output folder:

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode video --quality 720p --output-dir ./video-output
```

Sample frames for visual analysis:

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode frames --fps 1/10 --output-dir ./video-output
```

Run the full pipeline:

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode all --language auto --output-dir ./video-output
```

Use cookies when a site requires authenticated access:

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode text --cookies ./cookies.txt
```

Use environment variables for repeatable output locations:

```bash
export VIDEO_PIPELINE_WORKDIR=/tmp/video-pipeline
export VIDEO_PIPELINE_OUTPUT_DIR=./video-output
```

---

## Script Reference

### `scripts/fetch_transcript.py`

Fetches YouTube transcripts through `youtube-transcript-api`.

```bash
python scripts/fetch_transcript.py "<URL_OR_VIDEO_ID>" [--language en,zh-Hans] [--timestamps] [--text-only]
```

### `scripts/video_pipeline.py`

Unified entry point for captions, Whisper transcription, downloads, and frame extraction.

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" \
  --mode text|subtitles|audio|video|frames|both|all \
  --workdir ./tmp \
  --output-dir ./video-output \
  --cookies ./cookies.txt \
  --language auto \
  --quality best \
  --fps 1/10
```

---

## Privacy And Safety

- Do not commit `.env`, cookies files, downloaded private videos, transcripts from private sources, or generated output folders.
- Use `--cookies` only with a local cookies file that you control.
- Use `--output-dir` or `VIDEO_PIPELINE_OUTPUT_DIR` for generated files.
- Review generated transcripts before relying on them; auto-captions and Whisper output may contain mistakes.
- Respect platform terms and copyright restrictions when downloading media.

---

## Status

This is a usable first public version of the skill. It is intentionally small: the core workflow lives in `SKILL.md`, while repeatable operations live in `scripts/`.

Future improvements can add richer frame-analysis adapters, transcript chunking helpers, and optional report templates without changing the current privacy-first packaging.

---

<div align="center">

Made for repeatable video download, transcription, frame sampling, and agent-ready summarization.

</div>
