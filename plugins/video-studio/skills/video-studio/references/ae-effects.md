# 在 AE 里重建镜头和转场

先把转场前后的画面分别做成独立、可编辑的 A/B 合成。找到画面里能持续追踪的轮廓，观察它们的共同位移、相对位移、倍率和露出顺序。先在关闭所有光效的状态下匹配主动作。把用户点名的插件放到它真正要驱动的图层上；全画面冲击可作用于包含 A/B 的外层预合成，只有角色受击时则局限到角色。

## 以一次冲击转场为例

1. 在参考与小样上各标出启动、最快、交接、清晰落版的时刻。用相机或父级的稀疏贝塞尔键做持续的推近、收拢或旋转。以「牌阵收拢 → 卡背逼近 → 白闪 → 十牌显现」为例，先在无闪光时让出镜与入镜的构图、中心和方向接得上。换一种转场，就重新读它的动作。
2. 确认有短促不规则位移时，给合适的预合成加一次 Shake。在可辨认的角点估计抖幅占画幅的比例，数相同时间内改向几次。先固定种子和频率，用振幅的几个时间贝塞尔键做「零 → 峰值 → 衰减至零」，再按参考调整 X/Y 比例及有证据的旋转或推拉。让持续的主运动穿过峰值。若只要单次有方向的冲撞，可在父级做有方向的位移和回弹。
3. 按画面分别补辅助效果。轮廓沿一个方向拉长可调 Directional Blur 的方向和长度；沿共同中心放射时调 Radial Blur 的中心与强度。闪白用 Exposure 或白色层的不透明度曲线。高光向暗部扩散时再加 Glow。让各自的峰值落在实测帧，调亮过程中仍应能在参考可读的时刻辨出轮廓。只有边角露空才加适量预留画幅或边缘延展，逐角检查镜像重复。
4. 同一随机种子做三段原速对照：主动作、加 Shake、再加辅助效果。数起势到峰值的帧、峰值左右的改向和清晰落稳帧；取固定标志点估计抖动残差时先扣除推近或旋转造成的位移。检查交接处的中心漂移、重复拖影、露边和末端余震。在前后各留几帧观看，最后回读实际驱动属性两侧的速度和影响范围。

## 按已安装的控件操作

在本机用 `ae_catalog` 查询，按返回的 matchName 加到一个隔离副本，或读取已有实例。用 `ae_layer_detail(includeDefaults=true)` 获取参数路径，`ae_set_property` 设常量，`ae_add_keyframes` / `ae_edit_keyframes` 在具体参数上拉曲线。每次变更后看同一实际帧；参数不熟或本机版本不同时，以本机属性树及对应版本厂商手册为依据。在只有自定义编辑器能完成的操作上，使用该插件界面，并回到合成检查实际输出。

例如，在自建测试合成中，先确认 S_Shake 的标量 Amplitude 路径，再按下例调用 `ae_add_keyframes` 试做一次冲击。层名、属性名、帧号、峰值和手柄都要替换成当前镜头的实测值；已有动画用 `ae_edit_keyframes` 就地修订。加键后用同一路径回读三把键，并比较峰值、前后清晰帧和原速短片。

```json
{
  "comp": "转场小样",
  "layer": "前后镜头预合成",
  "path": ["Effects", "S_Shake", "Amplitude"],
  "keys": [
    {"time": "4f",  "value": 0,   "interp": "bezier", "ease": {"out": 32, "outSpeed": 0}},
    {"time": "9f",  "value": 0.6, "interp": "bezier", "ease": {"in": 40, "out": 48, "inSpeed": 0, "outSpeed": 0}},
    {"time": "18f", "value": 0,   "interp": "bezier", "ease": {"in": 68, "inSpeed": 0}}
  ]
}
```

| 可见变化 | 首先调什么 | 画面判据 |
| --- | --- | --- |
| Sapphire S_Shake 的镜头冲击 | Amplitude 控总幅度，Frequency 控变化速度，X/Y/Z/Tilt Rand Amp 分别调水平、垂直、推拉、滚转的随机分量。固定 Seed 调曲线。需要拖影时再开 Motion Blur 调 Mo Blur Length，按边缘情况选 Wrap。 | 背景和前景若一起震，检查固定点的共同偏移；有旋转时边缘位移通常大于中心。预设的默认轴幅也会参与画面。 [Boris FX S_Shake](https://borisfx.com/documentation/sapphire/ae/shake/) |
| BCC+ Camera Shake | 先调 Amplitude、Speed，再分开调整 X/Y 位移、Scale、Rotate 中需要的分量。观察边缘后决定 Edge Mode。插件内运动模糊可调快门角度和采样，出现双影时检查是否已有第二层拖影。 | 切换同一时刻的旁路与开启画面，量出峰值偏移，检查衰减后是否回到基础构图。不同品牌的幅度单位各自标定。 [Boris FX BCC+ Camera Shake](https://borisfx.com/documentation/continuum/bcc-camera-shake/) |
| 标题内部有流动纹理，边缘仍清晰 | S_TextureFlux 先用 Frequency 定纹理尺度，Octaves 定细节层次，Morph Speed 定变化快慢。以文字 alpha 限制纹理，字外发光与字下投影另设范围。 | 在字腔与相邻背景设对照区，原速复查看纹理是否游出字形。 [Boris FX S_TextureFlux](https://borisfx.com/documentation/sapphire/ae/textureflux/) |
| 局部亮芯及宽软光晕 | 按需隔离发光区域，在 AE Glow、S_Glow 或 BCC Fast Film Glow 中先用阈值选中该亮的像素，再调半径和强度。原始亮芯与扩散可分层。 | 调阈值时看面部、暗底等保护区，调半径时看邻近物体受光边界。 [Boris FX BCC Fast Film Glow](https://borisfx.com/documentation/continuum/bcc-fast-film-glow/) |
| 有方向的拖尾、玻璃折射、局部起伏 | 选 AE Directional Blur / Radial Blur 匹配拖影形状；流动位移用 Displacement Map 配合独立控制图，校准通道、中性灰、最大位移和坐标。需要跟踪时让控制图跟随相应表面。 | 单独预览控制图和实景合成。玻璃外的背景应稳定，内部线条的偏移应随水滴或纹理变化。 [Adobe 模糊与锐化](https://helpx.adobe.com/after-effects/using/blur-sharpen-effects.html) · [Adobe 扭曲效果](https://helpx.adobe.com/after-effects/using/distort-effects.html) |

遇到其他外置插件时，沿用「查本机具体效果 → 找输入和作用范围 → 放大一个参数看影响 → 回调到参考强度 → 原速和局部验收」。对照时记录哪些是真实测得的变化。参考片使用过哪款插件，只有源工程等直接证据才能确认。
