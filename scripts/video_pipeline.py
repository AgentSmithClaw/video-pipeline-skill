#!/usr/bin/env python3
"""
Generic video processing helper for the video-pipeline skill.

The script shells out to public local tools and emits a JSON result. It does not
contain site credentials, API keys, private endpoints, or machine-specific paths.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Iterable


AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".ogg", ".opus", ".webm"}
VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".webm"}


def detect_platform(url: str) -> str:
    lowered = url.lower()
    if "youtube.com" in lowered or "youtu.be" in lowered:
        return "youtube"
    if "bilibili.com" in lowered or "b23.tv" in lowered or re.search(r"\bBV[a-zA-Z0-9]+", url):
        return "bilibili"
    if "douyin.com" in lowered or "v.douyin.com" in lowered:
        return "douyin"
    if "tiktok.com" in lowered:
        return "tiktok"
    return "generic"


def default_workdir() -> Path:
    configured = os.environ.get("VIDEO_PIPELINE_WORKDIR")
    if configured:
        return Path(configured).expanduser()
    return Path(tempfile.gettempdir()) / "video-pipeline"


def default_output_dir() -> Path | None:
    configured = os.environ.get("VIDEO_PIPELINE_OUTPUT_DIR")
    return Path(configured).expanduser() if configured else None


def ensure_tool(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"Required tool not found on PATH: {name}")


def run(
    cmd: list[str],
    *,
    timeout: int = 600,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    if check and proc.returncode != 0:
        stderr = proc.stderr.strip()[-1200:]
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{stderr}")
    return proc


def newest_file(workdir: Path, prefixes: Iterable[str], suffixes: set[str]) -> Path | None:
    matches: list[Path] = []
    for item in workdir.iterdir():
        if not item.is_file():
            continue
        if item.suffix.lower() not in suffixes:
            continue
        if any(item.name.startswith(prefix) for prefix in prefixes):
            matches.append(item)
    if not matches:
        return None
    return max(matches, key=lambda path: path.stat().st_mtime)


def subtitle_files(workdir: Path) -> list[Path]:
    suffixes = {".vtt", ".srt", ".srv1", ".srv2", ".srv3"}
    return sorted(path for path in workdir.iterdir() if path.suffix.lower() in suffixes)


def clean_subtitle_text(raw: str) -> str:
    lines: list[str] = []
    previous = ""
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.upper().startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        if "-->" in stripped:
            continue
        if re.fullmatch(r"\d+", stripped):
            continue
        stripped = re.sub(r"<[^>]+>", "", stripped)
        stripped = html.unescape(stripped).strip()
        if stripped and stripped != previous:
            lines.append(stripped)
            previous = stripped
    return "\n".join(lines)


def yt_dlp_base_args(cookies: str | None) -> list[str]:
    args = ["yt-dlp"]
    if cookies:
        args.extend(["--cookies", cookies])
    return args


def fetch_subtitles(url: str, workdir: Path, languages: str, cookies: str | None) -> dict | None:
    ensure_tool("yt-dlp")
    output_template = str(workdir / "sub.%(ext)s")
    cmd = yt_dlp_base_args(cookies) + [
        "--skip-download",
        "--write-auto-sub",
        "--write-sub",
        "--sub-langs",
        languages,
        "--sub-format",
        "vtt/srt/best",
        "-o",
        output_template,
        url,
    ]
    run(cmd, timeout=180, check=False)

    files = subtitle_files(workdir)
    if not files:
        return None

    selected = files[0]
    raw = selected.read_text(encoding="utf-8", errors="ignore")
    text = clean_subtitle_text(raw)
    if len(text.strip()) < 50:
        return None
    return {
        "mode": "subtitles",
        "file": str(selected),
        "chars": len(text),
        "text": text,
    }


def download_audio(url: str, workdir: Path, cookies: str | None) -> Path:
    ensure_tool("yt-dlp")
    output_template = str(workdir / "audio.%(ext)s")
    cmd = yt_dlp_base_args(cookies) + [
        "-f",
        "bestaudio/best",
        "--extract-audio",
        "--audio-format",
        "mp3",
        "-o",
        output_template,
        url,
    ]
    run(cmd, timeout=900)
    audio = newest_file(workdir, ["audio."], AUDIO_EXTS)
    if audio is None:
        raise RuntimeError("Audio download completed but no audio file was found")
    return audio


def whisper_transcribe(audio_path: Path, model: str, language: str) -> str:
    code = textwrap.dedent(
        """
        import json
        import whisper

        audio_path = __AUDIO_PATH__
        model_name = __MODEL__
        language = __LANGUAGE__
        model = whisper.load_model(model_name)
        kwargs = {} if language in ("", "auto", None) else {"language": language}
        result = model.transcribe(audio_path, **kwargs)
        print(result.get("text", "").strip())
        """
    )
    code = (
        code.replace("__AUDIO_PATH__", repr(str(audio_path)))
        .replace("__MODEL__", repr(model))
        .replace("__LANGUAGE__", repr(language))
    )

    if shutil.which("uv"):
        cmd = ["uv", "run", "--with", "openai-whisper", "python", "-c", code]
    else:
        cmd = [sys.executable, "-c", code]
    proc = run(cmd, timeout=1800)
    return proc.stdout.strip()


def transcribe(
    url: str,
    workdir: Path,
    *,
    model: str,
    language: str,
    subtitle_languages: str,
    cookies: str | None,
) -> dict:
    subtitles = fetch_subtitles(url, workdir, subtitle_languages, cookies)
    if subtitles:
        return subtitles

    audio = download_audio(url, workdir, cookies)
    text = whisper_transcribe(audio, model, language)
    return {
        "mode": "whisper",
        "file": str(audio),
        "chars": len(text),
        "text": text,
    }


def download_video(url: str, workdir: Path, quality: str, cookies: str | None) -> dict:
    ensure_tool("yt-dlp")
    output_template = str(workdir / "video.%(ext)s")
    formats = {
        "best": "bestvideo+bestaudio/best",
        "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
        "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]/best",
        "worst": "worstvideo+worstaudio/worst",
    }
    cmd = yt_dlp_base_args(cookies) + [
        "-f",
        formats.get(quality, formats["best"]),
        "--merge-output-format",
        "mp4",
        "-o",
        output_template,
        url,
    ]
    run(cmd, timeout=1800)
    video = newest_file(workdir, ["video."], VIDEO_EXTS)
    if video is None:
        raise RuntimeError("Video download completed but no video file was found")
    return {"mode": "video", "file": str(video), "size_bytes": video.stat().st_size}


def parse_interval_seconds(fps: str) -> int:
    if "/" in fps:
        numerator, denominator = fps.split("/", 1)
        try:
            value = float(denominator) / float(numerator)
            return max(1, int(round(value)))
        except Exception:
            return 10
    try:
        value = float(fps)
        if value <= 0:
            return 10
        return max(1, int(round(1 / value)))
    except Exception:
        return 10


def probe_video(video_path: Path) -> dict:
    ensure_tool("ffprobe")
    proc = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-show_entries",
            "stream=width,height",
            "-select_streams",
            "v:0",
            "-of",
            "json",
            str(video_path),
        ],
        timeout=60,
        check=False,
    )
    try:
        return json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {}


def video_duration_seconds(video_path: Path) -> float:
    info = probe_video(video_path)
    try:
        return float(info.get("format", {}).get("duration", 0))
    except Exception:
        return 0.0


def extract_frames(
    video_path: Path,
    frame_dir: Path,
    *,
    fps: str,
    scale_height: int,
    seek_sampling: bool,
) -> list[Path]:
    ensure_tool("ffmpeg")
    frame_dir.mkdir(parents=True, exist_ok=True)

    if seek_sampling:
        duration = max(1.0, video_duration_seconds(video_path))
        interval = parse_interval_seconds(fps)
        frames: list[Path] = []
        index = 0
        timestamp = 0
        while timestamp < duration:
            output = frame_dir / f"frame_{index:04d}.jpg"
            run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss",
                    str(timestamp),
                    "-i",
                    str(video_path),
                    "-vf",
                    f"scale=-2:{scale_height}",
                    "-frames:v",
                    "1",
                    "-q:v",
                    "3",
                    str(output),
                ],
                timeout=60,
                check=False,
            )
            if output.exists():
                frames.append(output)
            index += 1
            timestamp += interval
        return frames

    run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vf",
            f"fps={fps},scale=-2:{scale_height}",
            "-q:v",
            "3",
            str(frame_dir / "frame_%04d.jpg"),
        ],
        timeout=900,
    )
    return sorted(frame_dir.glob("frame_*.jpg"))


def copy_to_output(file_path: Path, output_dir: Path | None, platform: str) -> str | None:
    if output_dir is None:
        return None
    target_dir = output_dir / platform
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / file_path.name
    shutil.copy2(file_path, target)
    return str(target)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Download, transcribe, and sample frames from video URLs")
    parser.add_argument("url", help="Video URL")
    parser.add_argument(
        "--mode",
        choices=["text", "subtitles", "audio", "video", "frames", "both", "all"],
        default="text",
        help="Processing mode",
    )
    parser.add_argument("--workdir", type=Path, default=default_workdir(), help="Working directory")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=default_output_dir(),
        help="Optional directory where downloaded video and frames are copied",
    )
    parser.add_argument("--cookies", default=None, help="Optional yt-dlp cookies file path")
    parser.add_argument("--model", default="tiny", help="Whisper model name")
    parser.add_argument("--language", default="auto", help="Whisper language code or auto")
    parser.add_argument(
        "--subtitle-languages",
        default="all",
        help="yt-dlp subtitle language selector, for example: en,zh-Hans,all",
    )
    parser.add_argument("--quality", default="best", help="best, 1080p, 720p, 480p, or worst")
    parser.add_argument("--fps", default="1/10", help="Frame sampling rate, for example 1/30 or 1")
    parser.add_argument("--scale-height", type=int, default=480, help="Output frame height")
    parser.add_argument(
        "--seek-sampling",
        action="store_true",
        help="Sample frames with repeated -ss seeks, useful for large or hard-to-decode videos",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    platform = detect_platform(args.url)
    base_workdir = args.workdir.expanduser()
    base_workdir.mkdir(parents=True, exist_ok=True)
    workdir = Path(tempfile.mkdtemp(prefix=f"{platform}-", dir=str(base_workdir)))

    result: dict = {
        "ok": True,
        "url": args.url,
        "platform": platform,
        "workdir": str(workdir),
    }

    try:
        if args.mode in {"text", "both", "all"}:
            result["transcript"] = transcribe(
                args.url,
                workdir,
                model=args.model,
                language=args.language,
                subtitle_languages=args.subtitle_languages,
                cookies=args.cookies,
            )

        if args.mode == "subtitles":
            result["subtitles"] = fetch_subtitles(
                args.url,
                workdir,
                args.subtitle_languages,
                args.cookies,
            )
            if not result["subtitles"]:
                raise RuntimeError("No usable subtitles were found")

        if args.mode == "audio":
            audio = download_audio(args.url, workdir, args.cookies)
            result["audio"] = {"file": str(audio), "size_bytes": audio.stat().st_size}

        if args.mode in {"video", "both", "all"}:
            result["video"] = download_video(args.url, workdir, args.quality, args.cookies)
            saved_to = copy_to_output(Path(result["video"]["file"]), args.output_dir, platform)
            if saved_to:
                result["video"]["saved_to"] = saved_to

        if args.mode in {"frames", "all"}:
            video_path = newest_file(workdir, ["video."], VIDEO_EXTS)
            if video_path is None:
                video_result = download_video(args.url, workdir, args.quality, args.cookies)
                result.setdefault("video", video_result)
                video_path = Path(video_result["file"])

            frame_dir = workdir / "frames"
            frames = extract_frames(
                video_path,
                frame_dir,
                fps=args.fps,
                scale_height=args.scale_height,
                seek_sampling=args.seek_sampling,
            )
            if args.output_dir:
                output_frame_dir = args.output_dir / platform / "frames"
                output_frame_dir.mkdir(parents=True, exist_ok=True)
                for frame in frames:
                    shutil.copy2(frame, output_frame_dir / frame.name)
                frame_dir_for_result = output_frame_dir
            else:
                frame_dir_for_result = frame_dir
            result["frames"] = {
                "count": len(frames),
                "dir": str(frame_dir_for_result),
                "files": [str(frame_dir_for_result / frame.name) for frame in frames],
            }
    except Exception as exc:
        result["ok"] = False
        result["error"] = str(exc)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
