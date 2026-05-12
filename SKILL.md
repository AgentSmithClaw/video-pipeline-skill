---
name: video-pipeline
description: Download, transcribe, sample frames from, and summarize online videos using generic local tools such as yt-dlp, ffmpeg, youtube-transcript-api, and Whisper. Use when Codex receives a YouTube, Bilibili, Douyin, TikTok, or other video URL and the user asks to download, transcribe, extract subtitles, analyze visual content, sample frames, or produce a concise content summary.
---

# Video Pipeline

Use this skill to turn a video URL into useful evidence for analysis: subtitles or transcripts, downloaded audio/video, sampled frames, and a final user-facing summary.

## Core Workflow

1. Identify the platform from the URL.
2. Prefer existing captions/subtitles when available.
3. If captions are unavailable or low quality, download audio and transcribe it with Whisper.
4. If the user's question depends on visuals, download video and sample frames with ffmpeg.
5. Summarize from the transcript and/or frame observations with the current LLM.
6. Keep generated media and transcripts in a user-controlled output directory.

## Privacy And Secrets

- Do not hard-code API keys, cookies, account names, private mount paths, or internal endpoints.
- If a site requires credentials, ask the user to provide a cookies file path and pass it with `--cookies`.
- Store outputs in `--output-dir`, `VIDEO_PIPELINE_OUTPUT_DIR`, or a temporary working directory.
- Never commit `.env`, cookies, downloaded private videos, transcripts from private sources, or generated output folders.

## Dependencies

Install only what is needed for the requested task:

```bash
pip install youtube-transcript-api
pip install yt-dlp
```

For downloads and frames, install `yt-dlp`, `ffmpeg`, and `ffprobe` on the system path.

For Whisper fallback transcription, either install `uv` so the script can run:

```bash
uv run --with openai-whisper python -c "import whisper"
```

or install `openai-whisper` into the active Python environment.

## Quick Commands

Fetch a YouTube transcript without downloading video:

```bash
python scripts/fetch_transcript.py "<URL_OR_VIDEO_ID>" --language en --timestamps
```

Run the unified pipeline:

```bash
python scripts/video_pipeline.py "<URL>" --mode text
python scripts/video_pipeline.py "<URL>" --mode video --output-dir ./video-output
python scripts/video_pipeline.py "<URL>" --mode frames --fps 1/10 --output-dir ./video-output
python scripts/video_pipeline.py "<URL>" --mode all --language auto --output-dir ./video-output
```

Useful environment variables:

```bash
VIDEO_PIPELINE_WORKDIR=/tmp/video-pipeline
VIDEO_PIPELINE_OUTPUT_DIR=./video-output
```

## Platform Notes

- YouTube: Try `fetch_transcript.py` first, then `video_pipeline.py --mode text` if transcript access fails.
- Bilibili: Use `yt-dlp`; a cookies file may be needed for some videos.
- Douyin/TikTok: Use `yt-dlp` when supported; a cookies file may be needed.
- Generic URLs: Let `yt-dlp` handle the URL and inspect the JSON result for errors.

## Choosing An Analysis Path

Use text analysis when the video is mostly narration, interviews, lectures, podcasts, or news.

Use frame analysis when the answer depends on the screen: demos, slides, code walkthroughs, visual tutorials, product UI, charts, gameplay, or silent videos.

For long videos, sample sparsely first:

- Lecture or talking head: `--fps 1/30`
- Slides or screen recording: `--fps 1/10`
- Fast visual content: `--fps 1/3`
- Short clips: `--fps 1`

For 4K or HEVC videos, prefer `--seek-sampling` to extract frames at intervals instead of decoding the entire video.

## Summarization Guidance

After gathering transcript text or frame observations, produce a concise summary in the user's requested language. Include:

- Main topic
- Key claims or steps
- Important timestamps if available
- Uncertainties or missing context
- A short answer to the user's actual question

Do not invent details that are not present in the transcript or frames. If captions are auto-generated or machine transcription was used, mention that accuracy may be imperfect.
