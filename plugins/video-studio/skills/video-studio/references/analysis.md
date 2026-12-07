# 分析命令

在安装好的 `video-studio/SKILL.md` 所在目录打开 PowerShell，或把 `$skill` 换成该目录的绝对路径。把参考片和输出路径换成这次项目的实际位置。

```powershell
$skill = (Get-Location).Path
$sourceVideo = 'D:\项目\参考.mp4'
$outputDir = 'D:\项目\参考片分析'
$env:PYTHONUTF8 = '1'
if (!(Get-Command ffmpeg -ErrorAction SilentlyContinue) -and (Test-Path 'F:/AutoCutVideo/ffmpeg.exe')) {
    $env:Path = "F:/AutoCutVideo;$env:Path"
}
uv run --python 3.11 "$skill/scripts/video_analyzer.py" analyze $sourceVideo --work-dir $outputDir --detail-review
```

需要 FFmpeg、FFprobe、uv 以及 Python 3.11 或更高版本。uv 首次运行会准备脚本头部声明的依赖。用 `--start` 和 `--end` 指定分析区间（秒），用 `--subtitles` 提供已有 VTT；有 Tesseract 时可加 `--ocr`。检查 `analysis.json`、`timeline.md`、`contact-sheet.jpg`、`frames/` 和 `strips/`。切点是检测候选，需看原画面确认。

复刻任务使用上面的 `--detail-review`。打开 `timeline.md` 里各镜头的局部图链接，结合完整原帧巡查屏幕边缘、主体周围和地面。局部图的位置及运动采样读法见 [逐镜复刻](shot-matching.md)。只需要剪辑摘要时可省略此开关。

### 连续逐帧

```powershell
uv run --python 3.11 "$skill/scripts/export_frames.py" $sourceVideo --first 40 --last 57 --out "$outputDir/frames-40-57"
```

该命令导出第 40 到第 57 帧共 18 张原尺寸 PNG，并把显示时间戳写进 `frames.tsv`。帧从 0 编号，末帧包含在内，输出目录使用新名字。省略两个帧号可导出全片。逐帧任务按帧号顺序打开图片，可分组看相邻帧并放大细节。若用户用秒指定区间，可用下面的命令读取第一路实际视频流每帧的显示时间，枚举输出顺序得到原始帧号，然后选择落在所需时段的帧。首帧 PTS 可能非零；相对片头的秒数要先加首帧时间。

```powershell
ffprobe -v error -select_streams V:0 -show_frames -show_entries frame=best_effort_timestamp_time -of json $sourceVideo
```

### 声音

```powershell
uv run --python 3.11 "$skill/scripts/audio_listener.py" $sourceVideo --work-dir "$outputDir/audio" --start 0 --end 5 --prepare-only
```

这会在本地提取音频片段、频谱和电平。用户明确选择让 Gemini 听该片段时，使用环境变量 `GEMINI_API_KEY` 并去掉 `--prepare-only`。
