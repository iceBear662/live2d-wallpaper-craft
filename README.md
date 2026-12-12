# live2d-wallpaper-craft

> **把单张静图做成零残影、零扭曲、1080p60 无缝循环 Live2D 动态壁纸的 AI Agent Skill**  
> **Nano Banana 3 三底板零 PSD 反拆 × 本地零绿边藏缝 × WebGL 1.0 刚柔分治运动链 × `uv_blinks_v2` 眨眼**

把一张成品二次元/插画静图交给配备本 Skill 的 AI Agent，无需原始 PSD、无需手动 Photoshop 抠图补画，即可全自动完成**分级拆层 → 藏缝与压测 → WebGL 实时动画引擎 → 1080p60 无缝循环视频与 Wallpaper Engine 工程交付**。

---

## 核心亮点

- **Nano Banana 3 三底板零 PSD 反拆**：仅需串行调用 **3 次 Nano Banana 3**（纯净背景 `bg_clean` + 完整绿幕人物 `char_chroma` + 去头/发/披风/尾/道具并自动补全脖颈衣领裙摆的 `core_body_chroma`），本地做差与区域提取即可稳定拆出 **8–10 个独立 RGBA 图层**，彻底告别手工补画。
- **零背景人物残影**：`L0_bg` 严格使用亚像素对齐的纯净 `bg_clean`，绝不在人物边缘回贴原图，黑板、窗框、墙面、建筑线条 100% 干净。
- **零橡胶扭曲（刚柔分治）**：背景建筑、金属星环、面部五官、双手五指、双腿鞋跟、服装文字保持 **100% 刚性**（UV 旋转做宽高比校正），仅对独立柔性附件（后发、披风、尾巴、窗帘、纸张自由角）施加根部锚定悬臂波。
- **原画级 `uv_blinks_v2` 眨眼**：在独立刚性头部层的片元着色器中执行分段刚性睫毛闭合，让原画厚涂上睫毛顺滑下移闭合，不生硬、无淡入重影、完整保留画师笔触。
- **一次产出三种成品**：
  1. **`1920×1080 @ 60fps` 无缝循环 MP4**（12.000s 整数谐波闭环，H.264 `yuv420p` CRF 15）；
  2. **单文件离线 WebGL HTML**（双击直接运行，支持鼠标 2.5D 视差、`Space` 暂停、`H` 隐藏提示）；
  3. **Wallpaper Engine 网页壁纸工程**（含 `index.html`、`project.json`、`preview.jpg` 与速度/视差/特效滑块）。

---

## 为什么核心依赖 Nano Banana 3？

单张静图做 Live2D 最大的痛点不是写动画，而是**「遮挡区域补全」与「高一致性分层」**。本 Skill 将 **Nano Banana 3** 作为推荐的图像编辑底座（也兼容其他具备像素级对齐能力的指令编辑模型），精准解决三个关键环节：

1. **亚像素空间锁定**：在移除人物或局部配件时几乎不偏移构图与透视（实测 ECC 对齐残差通常 `< 0.2px`），让多张底板可以直接做像素级布尔差集；
2. **纯净绿幕与零渐变抠图**：能够稳定输出纯平 `#00FF00` 绿幕底板，配合内置的窄发缝去溢色与 Voronoi `alpha_bleed`，彻底消灭绿边与暗边；
3. **跨层解剖结构补全**：第三张 `core_body_chroma` 能自动去掉头部、披风、尾巴和手持道具，并按原画风自然补出被挡住的**脖颈、领口、肩袖和裙摆**——这是让人物大幅摆动依然「绝不露缝」的关键。

> ⚠️ 调用铁律：**严格串行调用**（一次一张，避免并发触发 429 限流），无需在本地额外下载数百 MB 的传统分割/修复权重。

---

## 整体工作流

```mermaid
flowchart LR
    A["定稿静图<br/>master.jpg"] --> B["询问拆分档位<br/>5-6 / 8-10(推荐) / 11-14 层"]
    B --> C["Nano Banana 3 串行反拆<br/>bg_clean · char_chroma · core_body"]
    C --> D["Python 精拆与藏缝<br/>ECC对齐 · 去绿边 · 14-30px藏缝 · 姿态压测"]
    D --> E["WebGL 1.0 引擎<br/>刚柔父子链 · uv_blinks_v2 · 12s 整数谐波"]
    E --> F["关键帧 QA & 渲染交付<br/>MP4 + 离线 HTML + Wallpaper Engine"]
```

---

## 开工前拆分档位（Agent 会先询问确认）

拿到原图后，若你未在提示词中指定层数，Agent 会先给出推荐档位并说明针对当前画面建议拆出的关键部件：

| 档位 | 图层数 | Nano Banana 3 调用数 | 拆分内容 | 适用场景 |
|---|---:|---:|---|---|
| **精细标准档（推荐）** | **8–10 层** | 3 次串行 | 纯净背景 + 前/背景动件 + 独立头/躯干/四肢 + 独立长发/披风/尾巴/道具/耳饰兽耳 | **95% 单人插画首选**：零残影、零扭曲、效果与配额最平衡 |
| **轻量快速档** | **5–6 层** | 2 次串行 | 纯净背景 + 人物主体 + 1–2 个分离大附件或前景遮挡物 | 节省生图配额、快速预览、或主体姿态简单 |
| **极致精拆档** | **11–14 层** | 4–5 次串行 | 在标准档上继续细拆独立双臂、多缕前发、复杂前景遮挡与多层道具 | 主视觉精修、双人构图或复杂前景分层 |

> **经验边界**：`≤3 层` 整人平面形变极易拉歪五官、手指与鞋跟；无原稿 PSD 时强行碎切 `>15 层` 反而容易出现拼接缝与对位漂移。

---

## 安装方法

将本仓库（或文件夹）放入你使用的 AI Agent 的 `skills/` 目录即可：

```bash
# 示例 1：Antigravity（全局生效）
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git ~/.gemini/config/skills/live2d-wallpaper-craft

# 示例 2：任意项目工作区生效（Antigravity / 通用 Agent Skills 约定）
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git .agents/skills/live2d-wallpaper-craft

# 示例 3：Claude Code（全局生效）
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git ~/.claude/skills/live2d-wallpaper-craft
```

克隆私有仓库时，请使用有仓库访问权限的 GitHub 账号。三个安装位置按需选一个。

### 运行环境要求

- **图像编辑能力**：推荐使用 **Nano Banana 3**（Antigravity 内置 `image-generator` 开箱即用；其他 Agent 可接入 Nano Banana 3 / Gemini 图像编辑 API 或等效高对齐指令编辑工具）。
- **Python 与依赖**：推荐安装 [uv](https://docs.astral.sh/uv/)（命令自动按需拉取 `opencv-python-headless`、`numpy`、`scipy`、`playwright`，无需手动配置虚拟环境）。
- **无头渲染与封装**：
  - **Chrome / Chromium**：优先自动探测本机 Chrome，未安装时自动回退至 Playwright 内置 Chromium；
  - **FFmpeg / FFprobe**：用于封装无损质感 `1080p60` MP4（macOS `brew install ffmpeg` / Ubuntu `apt install ffmpeg` / Windows `winget install Gyan.FFmpeg`）。

---

## 使用示例

安装完成后，在对话中贴出你想做动态壁纸的静图，直接说：

- 「把这张图做成 Live2D 动态循环壁纸」
- 「按 8-10 层精细档，把这张插画做成 1080p60 MP4 + Wallpaper Engine 动态壁纸」
- 「这张壁纸人物有点扭曲、背景里还有人物轮廓残留，帮我重新精细拆层修复」

---

## 目录结构

```text
live2d-wallpaper-craft/
├── README.md                          # 项目说明（本文档）
├── SKILL.md                           # Agent 核心执行规范与避坑铁律
├── references/
│   ├── layer-architecture.md          # 各类构图拆层配方、Nano Banana 3 三底板提示词模板、防残影/残边检查
│   └── webgl-shader-patterns.md       # WebGL 1.0 模板、等比刚性旋转、uv_blinks_v2 源码与黄金幅度表
└── scripts/
    ├── layer_utils.py                 # 抠图去绿边、Voronoi alpha_bleed、ECC 对齐、藏缝延伸与姿态压测库
    └── render_wallpaper.py            # 跨平台 Playwright + FFmpeg 关键帧验收与 1080p60 MP4 渲染 CLI
```

---

## 附带脚本独立调用

### 1. `scripts/render_wallpaper.py`（跨平台支持 macOS / Linux / Windows）

任何暴露了 `window.__LIVE2D_READY__` 与 `window.setLoopPhase(p)` 的 WebGL 壁纸工程都可直接调用：

```bash
# 将这里改为包含 index.html 的壁纸目录。
WALLPAPER_DIR="./my-wallpaper/wallpaper"

# Step A：渲染关键帧并自动计算首尾帧无缝误差（loop_diff < 1.0 为合格）
uv run --python 3.12 --with playwright --with opencv-python-headless --with numpy \
  python3 scripts/render_wallpaper.py \
  --wallpaper-dir "$WALLPAPER_DIR" \
  --mode keyframes

# Step B：渲染 1920x1080 @ 60fps 12 秒无缝循环 MP4（含 ffprobe 与离线 HTML 0 报错校验）
uv run --python 3.12 --with playwright --with opencv-python-headless --with numpy \
  python3 scripts/render_wallpaper.py \
  --wallpaper-dir "$WALLPAPER_DIR" \
  --mode video \
  --out-mp4 "$WALLPAPER_DIR/../live2d_1080p60.mp4"

# Step C：单独校验双击离线 HTML
uv run --python 3.12 --with playwright \
  python3 scripts/render_wallpaper.py \
  --wallpaper-dir "$WALLPAPER_DIR" \
  --mode verify-standalone
```

> 支持自定义 `--width`、`--height`（如 `2560×1080` 带鱼屏或 `1080×1920` 竖屏）、`--fps`、`--duration`、`--crf`、`--chrome`、`--ffmpeg`。

### 2. `scripts/layer_utils.py`

可在任意拆层脚本中直接导入复用：
- `chroma_to_rgba(bgr)`：含窄发缝清理、全局去绿溢色（不伤青蓝高光）与 Voronoi `alpha_bleed`；
- `ecc_align_image(src, ref, mask)`：亚像素 ECC 对齐；
- `global_color_match(src, ref, mask)`：远景安全全局校色（绝不产生背景残影）；
- `extend_layer_behind(bgr, alpha, tuck_mask, radius_px, erode_source_px=3)`：先腐蚀防拖色再延展藏缝；
- `save_split_grid` / `render_contact_sheet` / `warp_rigid_pivot` / `composite_layers`：坐标网格、棋盘格全层总览与极限姿态压力测试工具。
