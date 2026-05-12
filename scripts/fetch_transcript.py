#!/usr/bin/env python3
"""
Fetch a YouTube transcript and emit JSON or plain text.

Examples:
    python fetch_transcript.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    python fetch_transcript.py dQw4w9WgXcQ --language en,es --timestamps
    python fetch_transcript.py dQw4w9WgXcQ --text-only

Dependency:
    pip install youtube-transcript-api
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Iterable


def extract_video_id(url_or_id: str) -> str:
    value = url_or_id.strip()
    patterns = [
        r"(?:v=|youtu\.be/|shorts/|embed/|live/)([a-zA-Z0-9_-]{11})",
        r"^([a-zA-Z0-9_-]{11})$",
    ]
    for pattern in patterns:
        match = re.search(pattern, value)
        if match:
            return match.group(1)
    return value


def format_timestamp(seconds: float) -> str:
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def normalize_languages(value: str | None) -> list[str] | None:
    if not value:
        return None
    languages = [item.strip() for item in value.split(",") if item.strip()]
    return languages or None


def fetch_transcript(video_id: str, languages: Iterable[str] | None = None) -> list[dict]:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        raise RuntimeError(
            "youtube-transcript-api is not installed. Run: pip install youtube-transcript-api"
        )

    requested = list(languages) if languages else None

    # youtube-transcript-api has changed call styles across releases. Try the
    # current object API first, then fall back to older static helpers.
    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id, languages=requested) if requested else api.fetch(video_id)
        return [
            {"text": seg.text, "start": seg.start, "duration": seg.duration}
            for seg in fetched
        ]
    except AttributeError:
        fetched = YouTubeTranscriptApi.get_transcript(video_id, languages=requested)
        return [
            {
                "text": seg.get("text", ""),
                "start": float(seg.get("start", 0)),
                "duration": float(seg.get("duration", 0)),
            }
            for seg in fetched
        ]


def build_payload(video_id: str, segments: list[dict], include_timestamps: bool) -> dict:
    full_text = " ".join(seg["text"].replace("\n", " ").strip() for seg in segments).strip()
    timestamped = "\n".join(
        f"{format_timestamp(seg['start'])} {seg['text'].replace(chr(10), ' ').strip()}"
        for seg in segments
    )
    duration = "0:00"
    if segments:
        last = segments[-1]
        duration = format_timestamp(float(last["start"]) + float(last["duration"]))

    payload = {
        "ok": True,
        "video_id": video_id,
        "segment_count": len(segments),
        "duration": duration,
        "full_text": full_text,
    }
    if include_timestamps:
        payload["timestamped_text"] = timestamped
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch a YouTube transcript as JSON")
    parser.add_argument("url_or_video_id", help="YouTube URL or 11-character video ID")
    parser.add_argument(
        "--language",
        "-l",
        default=None,
        help="Comma-separated language codes, for example: en,es,zh-Hans",
    )
    parser.add_argument(
        "--timestamps",
        "-t",
        action="store_true",
        help="Include timestamped text in JSON output",
    )
    parser.add_argument(
        "--text-only",
        action="store_true",
        help="Print transcript text instead of JSON",
    )
    args = parser.parse_args()

    video_id = extract_video_id(args.url_or_video_id)

    try:
        segments = fetch_transcript(video_id, normalize_languages(args.language))
        payload = build_payload(video_id, segments, args.timestamps)
    except Exception as exc:
        payload = {"ok": False, "video_id": video_id, "error": str(exc)}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1

    if args.text_only:
        text = payload.get("timestamped_text") if args.timestamps else payload["full_text"]
        print(text)
        return 0

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
