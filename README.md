# 视频制作台 · Video Studio for Codex

在 Codex 选中「视频制作台」并附上一段参考片，插件会先拆镜头，判断每个元素怎么做。可用 AE 绘制的元素优先做成可编辑的形状和文字层，其他画面或声音先用已有素材，缺什么才上网找。完成贝塞尔运动曲线、渲染和验片后交付 MP4。也可以指定只拆片、只找素材或只搭工程。

## 安装

在带有插件功能的 Codex CLI 中运行以下命令，从 GitHub 安装 `0.1.7` 版。

```powershell
codex plugin marketplace add 2836828409-ship-it/video-studio-plugin --ref v0.1.7
codex plugin add video-studio@local-video-tools
```

安装后新开 Codex 对话，选中「视频制作台」并附上参考视频。从本地开发副本安装时，在仓库根目录将第一条命令换成 `codex plugin marketplace add .`。

**运行条件**　拆片使用 uv、Python 3.11+ 和 PATH 中的 FFmpeg、FFprobe。找素材使用当前 Codex 的网页搜索或浏览器。要搭建工程或渲染，请另外安装 After Effects、Node.js 18+ 和 After Effects MCP Bridge。在 AE 的「窗口 → 扩展 → AE MCP Bridge」打开面板，看到 `Listening on 127.0.0.1:7788` 后即可连接。使用 Sapphire 或 BCC 的镜头还需要在 AE 中安装相应效果。

Windows 启动器可在 `%LOCALAPPDATA%\CodexTools\aftereffects-mcp-bridge` 查找已有的服务端。使用其他安装位置时，将环境变量 `AE_MCP_ENTRY` 设为与面板配套的 `mcp/ae-mcp.js` 的绝对路径，再重启 Codex。AE 服务也支持用 `FFMPEG` 指定可执行文件。[AE Bridge 安装说明](https://github.com/solomondivyananth/aftereffects-mcp#install)

## 试用

> 按我附的参考片直接出成片。技能冷却环和数字在 AE 里做，战斗画面先用我给的录屏，缺的素材再找。镜头运动用少量关键帧拉贝塞尔曲线，最后交付 MP4 和 AE 工程。

也可以只说「只查 S03 的素材，给我三个能打开的作品页」或「按现有镜头表去 AE 搭粗剪」。搜索结果含作品原页、作者和使用条件。制作时素材存到项目目录；移动工程时把素材一起带走。

说「按参考片复刻」时，插件逐镜检查画幅中的主体、机位、视差、运镜速度和各层效果，自主决定哪些底片已具备、哪些用 AE 原生制作、哪些要联网找叠层。拆片器为各镜头输出原像素局部图和可用的画面运动分段估计，成片按相应时刻复查。[逐镜复刻与细节验收](plugins/video-studio/skills/video-studio/references/shot-matching.md)

毛玻璃、高光、厚度或复杂运镜影响观感时，插件先选一个能看清差别的短镜头做小样。参考片和小样按同一个动作事件对齐，原尺寸画面检查材质，原速并排视频检查视差、遮挡和落稳，再将修好的做法用于整片。[制作与对照方法](plugins/video-studio/skills/video-studio/references/material-and-space.md)

## 插件如何连接三部分

复刻时把参考片单独用作对照，以独立制作的前后镜头重建转场。冲击镜头按画面决定 Shake 的幅度曲线、频率与轴向，再匹配拖影、闪光和入镜时机。返修沿用已确认的版本。只交 AEP 时核对工程与依赖，只渲染验收所需的小段。[AE 实作](plugins/video-studio/skills/video-studio/references/ae-effects.md) · [叠层检索与并排试合成](plugins/video-studio/skills/video-studio/references/overlay-sourcing.md)

指定了某个效果插件时，视频制作台会查工程里实际可用的控件，在短小样上调参并回读。对于低反差、局部或随运动变化的效果，可用原像素对照图并排看参考、调前和调后，同时检查效果是否溢到相邻区域。[效果调参与局部验收](plugins/video-studio/skills/video-studio/references/effect-tuning.md)

| 组件 | 本插件中的位置 | 输出如何用于下一步 |
| --- | --- | --- |
| 参考片分析 | `plugins/video-studio/skills/video-studio/scripts/` | 原分析器生成时间线、切点与代表帧；连续帧导出器保留原始帧号和 PTS |
| 制作判断与选材 | 同一 skill 的 `SKILL.md`，按需调用宿主网页工具 | 记录每个镜头的原生图层与所需素材，仅为缺口检索 |
| After Effects | `plugins/video-studio/.mcp.json` 和 `mcp/launch-ae.cjs` | 制作形状和文字、合成素材、调整运动曲线、渲染和保存 |
| 本地安装入口 | `.agents/plugins/marketplace.json` | 指向 `plugins/video-studio/.codex-plugin/plugin.json` |

修改工作流时编辑市场目录中的源文件，然后在插件管理界面重新安装或用 CLI 移除再安装该插件，新开聊天加载更新。原始分析脚本和两份剪辑参考来自本机已有的 `analyze-video-editing` skill。插件复用用户安装的 AE Bridge 服务端与面板。[Codex 插件打包说明](https://developers.openai.com/plugins/build/plugins)
