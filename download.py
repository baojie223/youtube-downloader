import argparse
from importlib.util import find_spec
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit


DEFAULT_DIRECTORY = Path(r"C:\Users\ROG\OneDrive\Videos")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}


def single_video_url(value: str) -> str:
    try:
        url = urlsplit(value.strip())
    except ValueError as error:
        raise ValueError("请输入有效的 YouTube 视频链接。") from error

    path = url.path.strip("/").split("/")
    video_id = ""
    if url.scheme in {"http", "https"}:
        if url.netloc.lower() == "youtu.be" and len(path) == 1:
            video_id = path[0]
        elif url.netloc.lower() in YOUTUBE_HOSTS:
            if path == ["watch"]:
                video_id = parse_qs(url.query).get("v", [""])[0]
            elif len(path) == 2 and path[0] in {"shorts", "live", "embed"}:
                video_id = path[1]

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("请输入单个 YouTube 视频链接，例如 watch、youtu.be 或 Shorts 链接。")
    return f"https://www.youtube.com/watch?v={video_id}"


def ffmpeg_location() -> str | None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        return None


def download_command(
    url: str,
    directory: Path,
    *,
    quality: int | None = None,
    mp4: bool = False,
    fast: bool = True,
    subtitles_only: bool = False,
) -> list[str]:
    filename = "%(title).80s [%(id)s]"
    if quality is not None:
        filename += " [%(resolution)s]"

    command = [
        sys.executable, "-m", "yt_dlp",
        "--ignore-config", "--no-plugin-dirs", "--no-cache-dir",
        "--no-playlist", "--no-overwrites", "--windows-filenames",
        "--paths", str(directory),
        "--output", f"{filename}.%(ext)s",
    ]

    if subtitles_only:
        command.extend([
            "--skip-download", "--write-auto-subs", "--sub-langs", "zh-Hans",
            "--sub-format", "srt/vtt/best",
            # YouTube may return HTTP 429 if translated subtitles are fetched immediately.
            "--sleep-subtitles", "65",
        ])
    else:
        command.extend([
            "--no-simulate", "--progress", "--concurrent-fragments", "4",
            "--print", "before_dl:下载规格 %(resolution)s，%(fps)s fps，%(vcodec)s / %(acodec)s",
            "--print", "after_move:已保存到 %(filepath)s",
        ])

    if fast:
        command.extend(["--extractor-args", "youtube:formats=dashy"])
    if fast and not subtitles_only:
        # Segmented transfers have different resume data from ordinary HTTP downloads.
        command.extend([
            "--abort-on-unavailable-fragments",
            "--paths", f"temp:{directory / '.yt-dlp-fast'}",
        ])

    if shutil.which("node"):
        command.extend(["--js-runtimes", "node"])

    format_order = []
    if quality is not None:
        format_order.append(f"res:{quality}")
    elif fast:
        format_order.append("res")
    if mp4:
        format_order.extend(["vcodec:h264", "acodec:aac"])
    if fast:
        format_order.extend(["fps", "hdr:12", "lang", "proto:dash"])
    if format_order:
        command.extend(["--format-sort", ",".join(format_order)])

    ffmpeg = ffmpeg_location()
    if ffmpeg:
        command.extend(["--ffmpeg-location", ffmpeg])
        if subtitles_only:
            command.extend(["--convert-subs", "srt"])
        elif mp4:
            command.extend(["--merge-output-format", "mp4", "--remux-video", "mp4"])
    elif mp4:
        command.extend(["--format", "b[ext=mp4]"])
    else:
        command.extend(["--format", "b[ext=mp4]/b"])

    return [*command, "--", url]


def main() -> int:
    parser = argparse.ArgumentParser(description="下载单个 YouTube 视频。")
    parser.add_argument("url", nargs="?", help="YouTube 视频链接，省略时可交互粘贴。")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_DIRECTORY, help=f"保存目录，默认是 {DEFAULT_DIRECTORY}。")
    parser.add_argument(
        "-q", "--quality", type=int, choices=(144, 240, 360, 480, 720, 1080, 1440, 2160, 4320),
        help="目标清晰度，例如 720 或 1080。",
    )
    parser.add_argument("--mp4", action="store_true", help="保存为 MP4，并优先选择 H.264 和 AAC 编码。")
    parser.add_argument(
        "--fast", action=argparse.BooleanOptionalAction, default=True,
        help="默认将支持的 YouTube 直连流拆成分片并行下载，可用 --no-fast 按原协议下载。",
    )
    subtitles = parser.add_mutually_exclusive_group()
    subtitles.add_argument("--zh-subs", action="store_true", help="下载视频后，再保存自动简体中文字幕。")
    subtitles.add_argument("--subs-only", action="store_true", help="只保存自动简体中文字幕。")
    args = parser.parse_args()

    try:
        url = single_video_url(args.url if args.url is not None else input("粘贴 YouTube 视频链接："))
        if find_spec("yt_dlp") is None:
            parser.error("请先按 README 安装依赖。")
        if not (shutil.which("node") or shutil.which("deno")):
            parser.error("请安装 Node.js 22+ 或 Deno 2.3+，并将它加入 PATH。")

        directory = args.output.expanduser().resolve()
        directory.mkdir(parents=True, exist_ok=True)
        options = dict(quality=args.quality, mp4=args.mp4, fast=args.fast)
        if not args.subs_only:
            command = download_command(url, directory, **options)
            result = subprocess.run(command, check=False)
            if result.returncode or not args.zh_subs:
                return result.returncode
        command = download_command(url, directory, subtitles_only=True, **options)
        return subprocess.run(command, check=False).returncode
    except EOFError:
        parser.error("请在命令中提供 YouTube 视频链接。")
    except ValueError as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        print("\n下载已取消。", file=sys.stderr)
        return 130
    except OSError as error:
        print(f"下载失败：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
