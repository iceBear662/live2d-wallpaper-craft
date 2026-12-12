# Live2D 动态壁纸工坊

`live2d-wallpaper-craft` 是一套从单张二次元插画制作分层 WebGL 动态壁纸的 Agent 技能，无需原始 PSD。仓库包含制作流程、分层与着色器参考，以及 Python 辅助脚本。Agent 根据每张插画制作图层和动画页面，再用脚本验收和渲染。

制作流程可交付三种成品。

| 成品 | 文件与用途 |
| --- | --- |
| 视频壁纸 | H.264 MP4，默认 1920×1080、60 fps、12 秒循环 |
| 离线网页 | 内嵌图层的 `live2d_wallpaper_standalone.html`，可用支持 WebGL 的浏览器打开 |
| Wallpaper Engine 网页工程 | `index.html`、`project.json`、`preview.jpg` 和 `layers/`，用于导入 Wallpaper Engine |

## 安装与使用

在 Gemini Antigravity 中使用时，将本仓库放在 `~/.gemini/config/skills/live2d-wallpaper-craft/`，使 [`SKILL.md`](./SKILL.md) 位于技能目录根部。当前仓库需要用有访问权限的 GitHub 账号克隆。

```bash
mkdir -p "$HOME/.gemini/config/skills"
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git \
  "$HOME/.gemini/config/skills/live2d-wallpaper-craft"
```

如果同名技能目录已经存在，可继续使用现有安装。只想查阅流程或独立运行脚本时，将仓库克隆到普通工作目录即可。

上传定稿插画后，让 Agent 使用 `live2d-wallpaper-craft`，并说明想要的动作、拆分档位和交付格式。例如「把这张插画做成 12 秒循环动态壁纸，用 8–10 层，让发尾和窗帘轻摆，保留自然眨眼，交付 MP4 和离线 HTML。」

| 拆分档位 | 图层数 | 适用场景 |
| --- | ---: | --- |
| 轻量 | 5–6 层 | 快速预览，或主体姿态简单、只有少量独立动件 |
| 标准（推荐） | 8–10 层 | 单人插画，需要头、躯干、后发、披风或尾巴分别运动 |
| 精拆 | 11–14 层 | 双人构图，或有复杂前景、多件道具和遮挡关系 |

## 制作流程

1. **准备底板。** 标准档按顺序制作纯净背景 `bg_clean.jpg`、完整人物绿幕 `char_chroma.jpg` 和核心躯干绿幕 `core_body_chroma.jpg`。参考文档提供 Nano Banana 3 提示词。拆图需要可用的图像编辑工具。 [图层拆分与底板模板](./references/layer-architecture.md)
2. **分层和补缝。** 对齐底板、去除绿幕溢色、补齐被遮挡的连接处，再通过图层总览和极限姿态图检查残边、接缝和背景残影。 [Python 分层工具](./scripts/layer_utils.py)
3. **编排 WebGL 动画。** 用刚性变换保留脸部、四肢和硬质道具的形状，让后发、披风或尾巴在固定根部的基础上摆动。参考文档包含 `uv_blinks_v2` 眼部着色器和周期运动写法。 [着色器与动作参考](./references/webgl-shader-patterns.md)
4. **检查关键帧并导出。** 查看眨眼、动作峰值和循环接缝，确认后再编码 MP4，并检查单文件网页。 [渲染与验收脚本](./scripts/render_wallpaper.py)

## 独立运行渲染脚本

以下命令从仓库根目录执行，适用于已经制作好 WebGL 页面的工程。`--wallpaper-dir` 指向含 `index.html` 的目录。页面需支持 `?export=1&w=1920&h=1080`，加载完成后将 `window.__LIVE2D_READY__` 设为 `true`，并提供 `window.setLoopPhase(p)`，其中 `p` 为 `[0, 1)` 内的循环相位。

脚本默认使用 macOS 上的 Google Chrome 和 Homebrew 路径下的 FFmpeg／FFprobe。安装路径有差异时可传入 `--chrome`、`--ffmpeg` 和 `--ffprobe`。下面的 `uv` 命令会为不同模式加载相应的 Python 依赖。

```bash
WALLPAPER_DIR="/absolute/path/to/my-wallpaper/wallpaper"

# 导出四张关键帧，并报告首尾帧差和动作幅度。
uv run --python 3.12 --with playwright --with opencv-python-headless --with numpy \
  python scripts/render_wallpaper.py --wallpaper-dir "$WALLPAPER_DIR" --mode keyframes

# 导出 MP4，并用 ffprobe 读取编码和帧数等信息。
uv run --python 3.12 --with playwright \
  python scripts/render_wallpaper.py --wallpaper-dir "$WALLPAPER_DIR" --mode video \
  --out-mp4 "$WALLPAPER_DIR/../wallpaper_1080p60.mp4"

# 以 file:// 打开同目录下的单文件 HTML，检查就绪状态和浏览器报错。
uv run --python 3.12 --with playwright \
  python scripts/render_wallpaper.py --wallpaper-dir "$WALLPAPER_DIR" --mode verify-standalone
```

`keyframes` 会把截图存到壁纸目录旁的 `debug_keyframes/`，也可用 `--debug-dir` 指定位置。首尾帧差是检查接缝的参考，仍需结合画面确认眨眼与过渡。`video` 模式也会检查单文件 HTML。两个涉及该文件的模式在文件缺失时都会打印跳过提示。

如果要在自己的分层脚本里复用 `chroma_to_rgba`、`ecc_align_image`、`extend_layer_behind` 等函数，请将 `scripts/` 加入 Python 模块搜索路径，并准备 `opencv-python-headless`、`numpy` 和 `scipy`。 [分层工具源码](./scripts/layer_utils.py)
