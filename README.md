# YouTube 视频下载工具

一次下载一个视频，支持普通视频、短链接和 Shorts。工具使用 yt-dlp 下载，有 FFmpeg 时可合并分开的音视频轨。保存格式由可用的视频源决定。

请用于符合 YouTube 条款且获得下载授权的学习素材。 [YouTube 服务条款](https://www.youtube.com/t/terms#using_the_service)

## 安装

使用 Python 3.10+，并将 Node.js 22+ 或 Deno 2.3+ 加入 `PATH`。Python 依赖包含 yt-dlp 的 EJS 组件和 Windows 可用的 FFmpeg。 [yt-dlp 的 EJS 安装说明](https://github.com/yt-dlp/yt-dlp/wiki/EJS)

在 PowerShell 中执行以下命令。

```powershell
cd C:\Code\tools\youtube-downloader
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 使用

运行后粘贴视频链接并回车。下载完成时会显示完整文件路径，默认保存在 `C:\Users\ROG\OneDrive\Videos`。

```powershell
.\.venv\Scripts\python.exe .\download.py
```

也可以把链接和保存目录直接传给脚本。将 `VIDEO_ID` 替换成链接里的实际视频 ID，并保留链接外的引号。

```powershell
.\.venv\Scripts\python.exe .\download.py 'https://www.youtube.com/watch?v=VIDEO_ID' -o 'C:\Code\学习视频'
```

## 清晰度、格式和速度

```powershell
.\.venv\Scripts\python.exe .\download.py -q 1080 --mp4
```

- `-q 1080` 优先选择 1080p。缺少目标档时优先选较低档，只有更高档时选其中最低的一档。下载前会显示实际分辨率、帧率和编码。指定清晰度时，文件名会包含实际分辨率，方便保存多个版本。
- `--mp4` 输出 MP4，在目标清晰度优先的前提下优先选 H.264 和 AAC，并用 FFmpeg 合并或封装。默认由可用的视频源决定文件格式，WebM 是正常的输出格式。
- 工具默认把支持的 YouTube 直连流切成分片，同时下载 4 个分片。提速幅度取决于视频源和网络，遇到分片下载错误时可加 `--no-fast` 按原协议重试。

遇到 YouTube 提取错误时，可以先更新依赖，再按原命令重试。

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade -r requirements.txt
```

## 自动中文字幕

下载视频并保存 YouTube 提供的自动简体中文字幕。

```powershell
.\.venv\Scripts\python.exe .\download.py --zh-subs
```

已有视频时，可以只下载字幕。此前指定过 `-q`、`--mp4` 或 `-o` 时，可沿用这些参数，使文件名和目录与视频匹配。

```powershell
.\.venv\Scripts\python.exe .\download.py --subs-only
```

字幕以独立的 `.zh-Hans.srt` 文件保存在视频目录。字幕请求等待约 65 秒，以降低 YouTube 对自动翻译请求返回 429 的概率。字幕是否可用取决于 YouTube 提供的字幕轨。 [yt-dlp 维护者说明](https://github.com/yt-dlp/yt-dlp/issues/13831#issuecomment-3712613129)
