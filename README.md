# Video Pipeline Skill

<div align="center">

[![Runtime](https://img.shields.io/badge/runtime-Python%203.10%2B-4eaa25.svg)](#)
[![Stack](https://img.shields.io/badge/stack-Codex%20Skill%20%2B%20yt--dlp%20%2B%20ffmpeg-0b6cff.svg)](#)
[![Type](https://img.shields.io/badge/type-Video%20Workflow%20Skill-2ea44f.svg)](#)

**把在线视频链接处理成字幕、转写文本、下载媒体、抽帧素材和可交付摘要的通用 Codex Skill。**

面向 YouTube、Bilibili、抖音、TikTok，以及任何 `yt-dlp` 支持的视频来源。默认不绑定私有路径、不内置 API Key、不提交 cookies，适合作为公开可复用的 skill 仓库。

</div>

---

## 项目简介

`video-pipeline` 是一个用于视频理解流程的通用 Codex Skill。

它把一个视频 URL 到可分析材料的常见链路固化下来：

- 识别视频平台
- 优先获取已有字幕或自动字幕
- 字幕不可用时，下载音频并使用 Whisper 转写
- 按需通过 `yt-dlp` 下载音频或视频
- 使用 `ffmpeg` 抽帧，给视觉分析提供素材
- 基于转写文本或画面观察结果生成用户可读摘要

这个仓库按公开发布标准整理，不包含机器专属路径、私有 NAS 挂载点、内部接口、已提交 cookies 或 API Key。所有输出目录都通过 CLI 参数、环境变量或临时工作目录控制。

---

## 功能特性

- **字幕优先** - 先尝试 YouTube 字幕或 `yt-dlp` 字幕，再进入较慢的音频转写流程。
- **Whisper 兜底转写** - 字幕缺失时，下载音频并用 `openai-whisper` 生成文本。
- **视频下载入口** - 支持 `best`、`1080p`、`720p`、`480p` 等质量预设。
- **抽帧分析素材** - 可按指定帧率提取画面，用于课件、教程、代码演示、产品 UI、图表、游戏录屏和无声视频。
- **大视频抽帧模式** - 对 4K、HEVC 或难解码视频，可使用 seek-based 抽帧减少全量解码压力。
- **cookies 文件支持** - 当平台需要登录态时，可通过 `--cookies` 传入本地 cookies 文件。
- **结构化输出** - 脚本输出 JSON，方便 Codex 或其他自动化工具继续处理。
- **脱敏发布** - 仓库不提交密钥、私有路径、下载产物或用户数据。

---

## 适用场景

- 总结 YouTube 课程、访谈、播客、新闻或长视频。
- 不下载完整视频，只提取字幕或自动字幕。
- 下载音频或视频用于本地处理。
- 从视觉教程、幻灯片、UI 演示、图表讲解、代码 walkthrough 或游戏片段中抽取关键帧。
- 为 Agent 构建可重复的视频证据收集和分析流程。
- 把视频处理能力打包成可迁移到其他 Codex 工作区的 skill。

---

## 目录结构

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

## 技术栈

| 模块 | 技术 |
| --- | --- |
| Skill 结构 | Codex Skill + Markdown |
| 运行时 | Python 3.10+ |
| 字幕获取 | `youtube-transcript-api`、`yt-dlp` subtitles |
| 媒体下载 | `yt-dlp` |
| 音频转写 | `openai-whisper` |
| 抽帧处理 | `ffmpeg`、`ffprobe` |
| 输出格式 | JSON |

---

## 当前已实现

- [x] 通用、可迁移的 `SKILL.md`
- [x] YouTube 字幕获取脚本
- [x] 统一视频处理 CLI
- [x] 字幕优先的文本提取流程
- [x] Whisper 兜底转写
- [x] 音频下载模式
- [x] 视频下载模式
- [x] 抽帧模式
- [x] 可选 cookies 文件支持
- [x] 基于 CLI 参数和环境变量的输出配置
- [x] 面向公开仓库的脱敏打包

---

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/AgentSmithClaw/video-pipeline-skill.git
cd video-pipeline-skill
```

### 2. 安装依赖

安装基础 Python 依赖：

```bash
pip install youtube-transcript-api yt-dlp
```

安装媒体下载和抽帧需要的系统工具：

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt-get update
sudo apt-get install -y ffmpeg

# Windows
winget install Gyan.FFmpeg
```

Whisper 兜底转写可以通过 `uv` 临时运行：

```bash
pip install uv
```

也可以直接安装到当前 Python 环境：

```bash
pip install openai-whisper
```

### 3. 安装为 Codex Skill

把仓库目录复制到 Codex skills 目录：

```bash
# Windows PowerShell 示例
Copy-Item -Recurse . "$env:USERPROFILE\.codex\skills\video-pipeline"

# macOS / Linux 示例
cp -R . "$HOME/.codex/skills/video-pipeline"
```

复制后重启 Codex，或刷新 skills。

---

## 使用示例

只获取 YouTube 字幕，不下载视频：

```bash
python scripts/fetch_transcript.py "<URL_OR_VIDEO_ID>" --language en --timestamps
```

执行字幕优先的文本提取流程：

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode text
```

下载视频到指定输出目录：

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode video --quality 720p --output-dir ./video-output
```

为视觉分析抽帧：

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode frames --fps 1/10 --output-dir ./video-output
```

运行完整流程：

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode all --language auto --output-dir ./video-output
```

当平台需要登录态时，传入本地 cookies 文件：

```bash
python scripts/video_pipeline.py "<VIDEO_URL>" --mode text --cookies ./cookies.txt
```

用环境变量固定工作目录和输出目录：

```bash
export VIDEO_PIPELINE_WORKDIR=/tmp/video-pipeline
export VIDEO_PIPELINE_OUTPUT_DIR=./video-output
```

---

## 脚本说明

### `scripts/fetch_transcript.py`

通过 `youtube-transcript-api` 获取 YouTube 字幕。

```bash
python scripts/fetch_transcript.py "<URL_OR_VIDEO_ID>" [--language en,zh-Hans] [--timestamps] [--text-only]
```

### `scripts/video_pipeline.py`

统一入口，负责字幕获取、Whisper 转写、音频下载、视频下载和抽帧。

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

## 隐私与安全

- 不要提交 `.env`、cookies 文件、私有视频下载产物、私有来源转写文本或生成输出目录。
- `--cookies` 只应指向你本机可控的 cookies 文件。
- 通过 `--output-dir` 或 `VIDEO_PIPELINE_OUTPUT_DIR` 管理生成文件位置。
- 自动字幕和 Whisper 转写都可能有误，重要内容需要人工复核。
- 下载媒体前，请遵守对应平台条款和版权限制。

---

## 项目状态

当前版本已经可以作为公开可用的第一版 skill 仓库使用。仓库刻意保持小而清晰：核心工作流放在 `SKILL.md`，可重复执行的操作放在 `scripts/`。

后续可以继续补充更强的帧分析适配器、长转写分块处理、摘要报告模板和更多平台示例，但不改变当前的脱敏和可迁移设计。

---

<div align="center">

Made for repeatable video download, transcription, frame sampling, and agent-ready summarization.

</div>
