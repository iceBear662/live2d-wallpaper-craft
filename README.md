# live2d-wallpaper-craft

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-6D28D9?style=flat-square)](./SKILL.md)
[![WebGL 1.0](https://img.shields.io/badge/WebGL-1.0-1D4ED8?style=flat-square)](./references/webgl-shader-patterns.md)
[![MP4 · 60 fps](https://img.shields.io/badge/MP4-60_fps-0F766E?style=flat-square)](./scripts/render_wallpaper.py)
[![Wallpaper Engine](https://img.shields.io/badge/Wallpaper_Engine-9A3412?style=flat-square)](#核心亮点)
[![Antigravity](https://img.shields.io/badge/Antigravity-4338CA?style=flat-square)](#安装方法)
[![Nano Banana 3](https://img.shields.io/badge/Nano_Banana_3-854D0E?style=flat-square)](#为什么核心依赖-nano-banana-3)
[![MIT License](https://img.shields.io/badge/License-MIT-374151?style=flat-square)](./LICENSE)

> **把单张静图做成零残影、零扭曲、60fps 无缝循环 Live2D 动态壁纸的 AI Agent Skill**  
> **Nano Banana 3 精细多层剥离与真绘补全 × 本地零绿边对齐校色 × WebGL 1.0 刚柔分治运动链 × `uv_blinks_v2` 眨眼**

把一张成品二次元/插画静图（PNG / JPG / WEBP，可选附带角色三视图）交给配备本 Skill 的 AI Agent，无需原始 PSD、无需手动 Photoshop 抠图补画，只需说出你想让画面怎么动（如发丝微动、眨眼、裙摆飘动等），即可全自动完成**按动效需求反推拆层 → Nano Banana 3 逐层精细剥离与真绘补全 → 人工验收闸门 → WebGL 实时动画引擎 → 多档分辨率 60fps 无缝循环视频与 Wallpaper Engine 工程交付**。

---

## 效果演示（单张静图全自动制作实例）

以下全部素材均由单张《放课后广播室》定稿静图经本 Skill 自动生成（**9 层精细标准档 · 12.000s 数学无缝循环 · 首尾帧差 `0.447`**）：

### 1. 成品动态循环预览（压缩 GIF 预览，实际输出为 1080p / 2K / 4K @ 60fps）

![Live2D 12s seamless loop demo](./assets/demo/demo_loop.gif)

> 观察细节：前景麦克风与窗外背景形成 2.5D 视差 + ON-AIR 红灯呼吸；「放送部」袖章文字与双手五指 100% 刚性无扭曲；头部刚性轻摆、珊瑚耳坠钟摆、发髻飘带与窗帘/便签/窗台卷纸迎风轻拂；原画厚涂睫毛自然眨眼。

### 2. Nano Banana 3 剥离与真绘补全底板示例（基础 3 底板示意）

Nano Banana 3 按动效需求串行剥离并真绘补全各关键图层（下为轻量 3 底板核心示意：**纯净零残影背景**、**完整 `#00FF00` 绿幕人物**与**自动真绘补全脖颈/领口的核心躯干**；精细标准档与极致档会继续用 Nano Banana 3 单独剥离并真绘补全头部、双腿/手臂、长后发、披风、尾巴、手持道具与前景物）：

![Nano Banana 3 three-plate decomposition](./assets/demo/demo_3plates.jpg)

### 3. 9 层独立 RGBA 验收总览（Step 2.5 人工验收视图）

所有分离并补全后的图层都会经过可见区亚像素对齐、全局去绿溢色与 Voronoi `alpha_bleed`，并拼成棋盘格总览图交由用户验收（下为上述广播室实例的 9 层验收视图；当前版本流程下各独立部件的遮挡区均优先由 Nano Banana 3 真绘补全）：

![9-layer checkerboard contact sheet](./assets/demo/demo_layers_sheet.jpg)

### 4. `uv_blinks_v2` 刚性睫毛眨眼细节（0% → 50% → 100%）

直接运行在独立刚性头部层的片元着色器中，完整保留原画厚涂睫毛笔触与高光，无淡入重影：

![uv_blinks_v2 close-up comparison](./assets/demo/demo_blink_v2.jpg)

---

## 核心亮点

- **按动效需求反推拆层 + 人工验收闸门**：开头先明确你想让哪些部位怎么动（未说明时 Agent 会先提问并给出推荐方案），只拆真正需要动的部件与遮挡区；拆层补全后强制停下交由你肉眼验收，确认无误再进入动画编写与视频渲染。
- **Nano Banana 3 精细多层剥离与真绘补全**：不再只靠本地几何硬切与色块涂抹，**背景、独立头部、核心躯干、双腿/手臂、长后发、披风、尾巴、手持道具与复杂前景**均由 Nano Banana 3 单源锚定串行剥离，并按原画风真绘补全被遮挡的脖颈、领口、大腿、布褶与纸角（大幅运动露出真实笔触与阴影）。
- **零背景人物残影**：`L0_bg` 严格使用亚像素对齐的纯净 `bg_clean`，绝不在人物边缘回贴原图，黑板、窗框、墙面、建筑线条 100% 干净。
- **零橡胶扭曲（刚柔分治）**：背景建筑、金属星环、面部五官、双手五指、双腿鞋跟、服装文字保持 **100% 刚性**（UV 旋转做宽高比校正），仅对独立柔性附件（后发、披风、尾巴、窗帘、纸张自由角）施加根部锚定悬臂波。
- **原画级 `uv_blinks_v2` 眨眼**：在独立刚性头部层的片元着色器中执行分段刚性睫毛闭合，让原画厚涂上睫毛顺滑下移闭合，不生硬、无淡入重影、完整保留画师笔触。
- **一次产出三种成品**：
  1. **多档分辨率 `60fps` 无缝循环 MP4**（1080p / 2K / 4K 可选，12.000s 整数谐波闭环，H.264 `yuv420p` CRF 15）；
  2. **单文件离线 WebGL HTML**（双击直接运行，支持鼠标 2.5D 视差、`Space` 暂停、`H` 隐藏提示）；
  3. **Wallpaper Engine 网页壁纸工程**（含 `index.html`、`project.json`、`preview.jpg` 与速度/视差/特效滑块）。

---

## 为什么核心依赖 Nano Banana 3？

单张静图做 Live2D 最大的痛点不是写动画，而是**「精细分层」与「大面积遮挡区真绘补全」**。本 Skill 将 **Nano Banana 3** 作为推荐的图像编辑底座（也兼容其他具备像素级对齐能力的指令编辑模型），精准承担核心拆层与补画：

1. **亚像素空间锁定（单源锚定）**：所有人物子部件底板均直接以 `char_chroma` 为唯一空间输入源（不做多轮套娃退化），实测可见区 ECC 对齐残差通常 `< 0.2px`，再经全局色温锚定拉齐到原图；
2. **纯净绿幕与零渐变抠图**：稳定输出纯平 `#00FF00` 绿幕底板，配合内置的窄发缝去溢色与 Voronoi `alpha_bleed`，彻底消灭绿边与暗边；
3. **全链路真绘遮挡补全**：不仅补全背景与脖颈/领口，还能分别把**裙下大腿、手后纸角、躯干后的披风布褶与长发根部、袖口肩部接入端**按原画光影真画出来——大幅运动时绝不露缝、绝不出现纯色拉伸糊边。

> ⚠️ 调用铁律：**严格串行调用 + 逐张落盘**（一次一张避免并发触发 429 限流，每出一张立刻落盘到 `raw/` 支持配额断点续拆），无需在本地额外下载数百 MB 的传统分割/修复权重。

---

## 整体工作流

```mermaid
flowchart LR
    A["定稿静图<br/>（可选附角色三视图）"] --> B["一次性确认三项配置<br/>想动的部位/效果 + 图层档位 + 分辨率"]
    B --> C["Nano Banana 3 逐层串行剥离与真绘补全<br/>背景·人物·头·躯干·四肢·后发/披风/尾·道具"]
    C --> D["Python 对齐抠图与校验<br/>可见区ECC · 色温锚定 · 去绿边 · 静止还原与压测"]
    D --> G{"用户肉眼验收闸门<br/>查背景残影 · 真绘补全完整 · 参考一致"}
    G -- "指出问题 → 局部返工重检" --> C
    G -- "确认无误" --> E["WebGL 1.0 引擎<br/>build_wallpaper_html · uv_blinks_v2 · 12s 谐波"]
    E --> F["关键帧 QA & 渲染交付<br/>1080p/2K/4K MP4 + 离线 HTML + WE"]
```

> **为什么专门加入「拆层补全人工验收闸门」？**  
> 动态壁纸 90% 的瑕疵（背景残留人物轮廓、衣服遮挡处漏补/画错、与角色三视图不一致、极限摆动露缝）都源于拆层补全阶段。Agent 会在完成拆层后**强制停下来把纯净背景、全图层总览、静止还原对比图与极限姿态压测图交给你检查**；发现任何瑕疵当场针对单张底板返工再复核，确认 100% 无误后再进入动画编写与高耗时视频渲染，避免白跑返工。

---

## 开工前确认：动效偏好 · 拆分档位 · 输出分辨率

拿到原图后，你可以直接描述想让画面怎么动；对于你尚未指定的项目，Agent 会在**同一轮**一次性给出推荐选项向你确认，再根据最终动效清单决定 Nano Banana 3 拆层计划与渲染参数：

### 1. 想让画面怎么动（动效偏好）

- **自由描述优先**：可直接指定具体动件，例如「发丝微动、自然眨眼、裙摆与飘带轻摆、前景麦克风有景深视差、其余保持静止」——Agent 会严格按你的动效清单决定只拆哪些图层、哪些部位合层保刚性；
- **未指定时的推荐档位**：
  - **全套自然生动（推荐）**：呼吸起伏 + 头部轻摆 + 眨眼 + 发丝/裙摆/披风/尾巴微动 + 柔和 2.5D 景深与氛围粒子；
  - **轻柔微动（极简省配额）**：仅呼吸 + 眨眼 + 局部发丝/衣角微风 + 轻柔光影；
  - **强动态表现**：更舒展的头部/四肢/披风/长发/尾巴律动 + 显著前景视差。

### 2. 图层拆分档位

| 档位 | 图层数 | Nano Banana 3 串行底板 | 分离与补全方式 | 适用场景 |
|---|---:|---:|---|---|
| **精细标准档（推荐）** | **8–10 层** | **5–7 次串行** | 背景 + 完整人物 + 独立头 + 真绘躯干 + 按动效增拆独立双腿/手臂/长发/披风/尾巴/道具/前景（全由 AI 真绘补全遮挡区） | **绝大多数单人插画首选**：大幅摆动露出真实手绘线条与阴影、零残影零扭曲 |
| **轻量快速档** | **5–6 层** | **3–4 次串行** | 纯净背景 + 完整人物 + 真绘躯干（+ 可选 1 个核心大附件/前景独立底板） | 节省生图配额、快速预览、或仅需轻柔微动 |
| **极致精拆档** | **11–14 层** | **8–12 次串行**（断点续拆） | 几乎每个可动部件（双臂、双腿、裙摆、前后发、披风、尾巴、多前景或双人）均为专属 AI 真绘补全底板 | 主视觉精修、强动态表现、双人构图或复杂前景分层 |

> **经验与配额边界**：`≤3 层` 整人平面形变极易拉歪五官、手指与鞋跟；无原稿 PSD 时强行碎切 `>15 层` 反而容易出现拼接缝与对位漂移。单次 5 小时配额窗口通常支持约 10–14 次实际出图，本 Skill 采用逐张落盘机制，极致精拆档如遇限流可随时断点续拆。动效→拆层映射与全套提示词均已收录在 [references/layer-architecture.md](./references/layer-architecture.md)。

### 3. 输出分辨率档位（自动匹配原图横屏 / 带鱼屏 / 竖屏比例）

| 分辨率档位 | 典型输出（`16:9` / `9:16`） | 适用场景 |
|---|---|---|
| **1080p 标准高清（推荐）** | `1920×1080` / `1080×1920`（60fps MP4） | 速度最快、体积约 12–18 MB，最匹配大多数静图原片清晰度 |
| **2K / 1440p 高清** | `2560×1440` / `1440×2560`（60fps MP4） | 适合 2K 桌面高分屏 |
| **4K 超清** | `3840×2160` / `2160×3840`（60fps MP4） | 适合 4K 屏或原生超清大图（注：若原图远低于 4K，直接用 WebGL HTML / Wallpaper Engine 实时渲染通常更轻快） |
| **仅 WebGL HTML + Wallpaper Engine** | 实时自适应任意屏幕分辨率（最高 2× DPR） | 免视频编码等待，直接双击浏览器或导入 Wallpaper Engine |

### 4. 可选加成：角色三视图 / 设定图辅助补全

如果你手上恰好有**角色三视图、官方设定图或 OC 设定表**，可以直接和主图一起发给 Agent：
- **仅在补全遮挡区阶段接入**（`core_torso_chroma`、`back_appendages_chroma`、`legs_shoes_chroma` 等需要补画遮挡部位的底板），绝不喂给 `bg_clean`、`char_chroma` 或 `head_only_chroma` 避免破坏原图一致性；
- 采用**主从隔离协议**：锁死主图为唯一像素位置、姿势、透视与光影基准，三视图仅用来还原被遮挡区域的衣领、纹样、饰品结构与肢体归属（彻底防披风/腿部/复杂饰品补画出错）。

---

## 安装方法

将本仓库放入你使用的 AI Agent 的 `skills/` 目录即可（三个位置按需选一个）：

```bash
# 示例 1：Antigravity（全局生效）
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git ~/.gemini/config/skills/live2d-wallpaper-craft

# 示例 2：任意项目工作区生效（Antigravity / 通用 Agent Skills 约定）
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git .agents/skills/live2d-wallpaper-craft

# 示例 3：Claude Code（全局生效）
git clone https://github.com/iceBear662/live2d-wallpaper-craft.git ~/.claude/skills/live2d-wallpaper-craft
```

### 运行环境要求

- **图像编辑能力**：推荐使用 **Nano Banana 3**（Antigravity 内置 `image-generator` 开箱即用；其他 Agent 可接入 Nano Banana 3 / Gemini 图像编辑 API 或等效高对齐指令编辑工具）。
- **Python 与依赖**：推荐安装 [uv](https://docs.astral.sh/uv/)（命令自动按需拉取 `opencv-python-headless`、`numpy`、`scipy`、`playwright`，无需手动配置虚拟环境）。
- **无头渲染与封装**：
  - **Chrome / Chromium**：优先自动探测本机 Chrome / Edge / Chromium；若未安装本机浏览器（常见于无桌面 Linux），首次运行前执行一次即可安装 Playwright 内置 Chromium：
    ```bash
    uv run --python 3.12 --with playwright playwright install chromium
    ```
  - **FFmpeg / FFprobe**：用于封装高清 60fps MP4（macOS `brew install ffmpeg` / Ubuntu `sudo apt install ffmpeg` / Windows `winget install Gyan.FFmpeg`）。

---

## 使用示例

安装完成后，在对话中贴出你想做动态壁纸的静图（支持 PNG / JPG / WEBP），直接说：

- 「把这张图做成 Live2D 动态循环壁纸」（Agent 会先询问你想让哪些部位动、拆分档位与分辨率）
- 「把这张图做成 Live2D 动态壁纸，我希望发丝微动、自然眨眼、裙摆和飘带轻摆，背景窗帘微风拂动」
- 「按 8-10 层精细档、2K 分辨率，把这张插画做成 MP4 + Wallpaper Engine 动态壁纸」
- 「第一张是主图，第二张是角色三视图（用来参考领口和披风纹样），帮我做成 1080p60 Live2D 壁纸」
- 「这张壁纸人物有点扭曲、背景里还有人物轮廓残留，帮我重新精细拆层修复」

---

## 目录结构

```text
live2d-wallpaper-craft/
├── LICENSE                            # MIT 开源许可
├── README.md                          # 项目说明与效果演示（本文档）
├── SKILL.md                           # Agent 核心执行规范、人工验收闸门与避坑铁律
├── assets/
│   └── demo/
│       ├── demo_loop.gif              # 12s 无缝循环动态成品预览（广播室实例）
│       ├── demo_3plates.jpg           # Nano Banana 3 基础三底板剥离与补全对比图
│       ├── demo_layers_sheet.jpg      # 9 层独立 RGBA 棋盘格验收总览
│       └── demo_blink_v2.jpg          # uv_blinks_v2 眨眼过渡放大对比
├── references/
│   ├── layer-architecture.md          # 三档拆层配方、Nano Banana 3 提示词模板与三视图主从隔离规范
│   └── webgl-shader-patterns.md       # WebGL 1.0 模板、等比刚性旋转、uv_blinks_v2 源码与黄金幅度表
└── scripts/
    ├── layer_utils.py                 # 抠图去绿边、Voronoi alpha_bleed、ECC 对齐、静止还原校验与姿态压测库
    ├── build_wallpaper_html.py        # WebGL HTML / Wallpaper Engine project.json / base64 离线 HTML 打包器
    └── render_wallpaper.py            # 跨平台 Playwright + FFmpeg 关键帧 QA、MP4 渲染与自动抽帧终检 CLI
```

---

## 附带脚本独立调用

### 1. `scripts/render_wallpaper.py`（跨平台支持 macOS / Linux / Windows）

任何暴露了 `window.__LIVE2D_READY__` 与 `window.setLoopPhase(p)` 的 WebGL 壁纸工程都可直接调用：

```bash
# 将这里改为包含 index.html 的壁纸目录
WALLPAPER_DIR="./my-wallpaper/wallpaper"

# Step A：渲染关键帧并自动计算首尾帧无缝误差（loop_diff < 1.0 为合格）
uv run --python 3.12 --with playwright --with opencv-python-headless --with numpy \
  python3 scripts/render_wallpaper.py \
  --wallpaper-dir "$WALLPAPER_DIR" \
  --mode keyframes

# Step B：渲染 1920x1080 @ 60fps 12 秒无缝循环 MP4（自动 ffprobe + 抽解码验证帧 + 离线 HTML 校验）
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

> 支持自定义 `--width`、`--height`（如 `2560×1440`、`3840×2160`、`2560×1080` 带鱼屏或 `1080×1920` 竖屏）、`--fps`、`--duration`、`--crf`、`--chrome`、`--ffmpeg`。

### 2. `scripts/build_wallpaper_html.py`

在壁纸工程脚本中导入 `build_wallpaper_bundle(...)`，自动从 `L0_bg.png` 读取原图宽高 `(W, H)` 与 `uAspect`，将自定义 `layer_vs` / `blink_calls` / `fx_fs` 打包为完整的 `index.html`、`project.json`、`preview.jpg` 与单文件 base64 离线 `live2d_wallpaper_standalone.html`。

### 3. `scripts/layer_utils.py`

可在任意拆层脚本中直接导入复用：
- `chroma_to_rgba(bgr)`：含窄发缝清理、全局去绿溢色（不伤青蓝高光）与 Voronoi `alpha_bleed`；
- `ecc_align_image(src, ref, mask)`：亚像素 ECC 对齐；
- `global_color_match(src, ref, mask)`：远景安全全局校色（绝不产生背景残影）；
- `extend_layer_behind(bgr, alpha, tuck_mask, radius_px, erode_source_px=3)`：先腐蚀防拖色再延展藏缝；
- `save_split_grid` / `save_zoom_grid` / `render_contact_sheet` / `check_rest_composite_diff` / `warp_rigid_pivot` / `composite_layers`：100px 全局坐标格、20px 局部放大格、棋盘格全层总览、静止原位还原热力图与极限姿态压力测试工具。

---

> 说明：本项目目前仍处于持续完善阶段，在部分场景与细节表现上依然存在不足，欢迎体验与反馈。
