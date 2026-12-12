# 图层拆分架构与 Nano Banana 3 反拆手册

## 1. 不同构图的标准 7–10 层方案

### A. 室内坐姿 / 半身构图（典型：8–9 层）
以「放课后广播室少女」为范本：

| Z-Order | 图层名 | 来源 | 运动性质 | 藏缝要求 |
|---|---|---|---|---|
| `L0` | `bg` | 纯对齐 `bg_clean`（窗帘后填顺滑墙色） | 100% 刚性（负深度视差） | 禁止回贴 `master.jpg` |
| `L1` | `bg_soft_prop`（如窗帘） | 从 `bg_clean` 提取 | 顶部锚定迎风飘动 | 背后用周围墙色平滑渐变补齐 |
| `L2` | `back_hair_tails`（发髻飘带） | `char_only`（发尾 ROI） | 继承头部 + 悬臂风动 | 向发髻内侧延伸 `14–18px` |
| `L3` | `held_prop`（手持便签） | `char_only`（纸片 ROI） | 继承躯干 + 指尖枢轴 + 角端微颤 | 向手指捏持处延伸 `10–12px` |
| `L4` | `torso_arms` | `core_body_chroma` | 支点锚定呼吸 + 自由领尖微动（袖章/手指刚性） | 脖颈向上延伸 `18–22px` |
| `L5` | `head` | `char_only ∪ neck_diff`（扣耳饰/发尾） | **100% 刚性**等比颈部枢轴旋转 | 发髻保持完整，扣减发尾时不扣藏缝区 |
| `L6` | `earring`（耳坠） | `neck_diff`（耳垂 ROI） | **100% 刚性**耳垂钟摆（继承头部） | 背后 `torso_arms` 已补全脖颈 |
| `L7` | `mid_prop`（窗台卷纸） | `master - bg_clean`（非人物区） | 内角锚定微风翻卷 | 仅取不与人物重叠区 |
| `L8` | `fg_occluder`（前景麦克风） | `master - bg_clean`（前景 ROI） | **100% 刚性**强反向 2.5D 视差 | 过滤桌面暖色反光杂点 |

### B. 失重浮空 / 全身多附件构图（典型：9–10 层）
以「星穹图书馆猫娘」为范本：

| Z-Order | 图层名 | 来源 | 运动性质 | 藏缝要求 |
|---|---|---|---|---|
| `L0` | `bg` | 纯对齐 `bg_clean` | **100% 刚性**（金属星环/楼梯绝不扭曲！） | 绝不贴回 `master.jpg` |
| `L1` | `back_hair` | `char_only`（除去头/披风/尾巴的上下飘发丝带） | 上发随头 + 下丝带随躯干，悬臂行波 | 向头后与袖后延伸 `20–24px` |
| `L2` | `cape`（披风） | `char_only`（披风精确多边形） | 继承躯干 + 宽幅悬臂鼓风波 | 先腐蚀 `4px` 再向手/袖后延 `28–30px`，防黑手指描边拖色 |
| `L3` | `tail`（猫尾） | `char_only`（尾巴 ROI） | 继承躯干 + 流畅 S 型甩尾 | 先腐蚀 `3px` 再向裙后延 `26–28px` |
| `L4` | `legs_shoes`（双腿/袜/鞋） | 从 `core_body` 沿裙摆下沿切出 | **100% 刚性**髋部枢轴轻摆（零鞋跟形变） | 先腐蚀 `4px` 再向上延 `24–26px` 纯肤色大腿 |
| `L5` | `independent_arm`（外展左臂+五指） | 从 `core_body` 沿外套翻领接缝切出 | **100% 刚性**肩部枢轴轻挥（零五指形变） | 向翻领后延 `16–18px` |
| `L6` | `torso_skirt` | `core_body` 扣除 `L4`/`L5`（外部轮廓用 `dilate 7px` 扣净！） | 失重 8 字浮游 + 轻缓滚转 | 脖颈向上延 `18–20px` |
| `L7` | `head` | `char_only ∪ chin_diff`（扣耳/呆毛） | **100% 刚性**颈部枢轴 + `uv_blinks_v2` 眨眼 | 保留头顶实体支撑耳根 |
| `L8` | `ears_ahoge` | 从 `head` 切出双耳 + 呆毛 | **100% 刚性**各自耳根/发根周期轻抖（继承头） | 根部向头顶延 `9–10px` |

### C. 场景交互 / 大道具 + 地面遮挡构图（典型：9 层）
以「教室海浪鲸鱼女仆」为范本：

- **手握纸张的遮挡秘诀**：如果 `core_body_chroma` 为了去掉纸张而把手改成了张开的五指，**绝不要直接用张开的手**！应当把 `char_chroma` 里真正握纸的小臂+手腕+拇指单独切为 `L_raised_arm`，把纸切为 `L_held_paper`（置于手臂层之后，向拇指后延伸 `16px` 纯纸色），这样拇指会像真手一样压在挥动的纸张前面！
- **地面/水花压边层（`L_fg_water_rim`）**：如果角色下半身接触地面水花、草丛或散落纸张，从 `L0_bg` 在角色裙摆底边处提取一条羽化 `20–30px` 的薄前景压边层盖在最顶层，让角色自然「嵌」进场景中，呼吸上下动时绝不露出硬切底边。

---

## 2. Nano Banana 3 三底板提示词模板（严格串行调用！）

> 以下模板以常见二次元角色构图为例；实际使用时请按具体画面的角色特征、前景物体和原图比例（如 `16:9` / `21:9` / `9:16`）替换括号内描述。

### 底板 1：`bg_clean.jpg`（纯净背景）
> Edit this exact image into a 100% clean empty background plate for Live2D animation. Completely remove the character, all of their hair, ribbons, cape, tail, held props, [and foreground occluders to separate], and naturally inpaint the exact background behind them ([background elements: chalkboard, desks, windows, bookshelves, floor, etc.], lighting, and perspective) in the identical illustration style. Do NOT shift, crop, zoom, or change any remaining background objects, colors, or lighting. Preserve exact original aspect ratio and pixel alignment.

### 底板 2：`char_chroma.jpg`（完整人物绿幕）
> Edit this exact image into a Live2D character cutout on a flat solid pure `#00FF00` bright green chroma-key background. Keep ONLY the complete character — including their full head, hair, ribbons, outfit, hands, legs/shoes, cape, tail, and held props — in 100% identical pixel position, scale, pose, face, colors, and brushwork. Replace the entire background with uniform flat `#00FF00` green with zero shadows, zero gradient, and crisp clean edges. Do NOT shift, resize, or alter any character detail.

### 底板 3：`core_body_chroma.jpg`（核心躯干绿幕 — 分拆灵魂！）
> Edit this chroma-key character image into a Live2D core torso-and-limbs layer on the exact same flat solid `#00FF00` bright green background. Keep their torso, outfit, collar, sleeves, arms/hands, skirt/pants, and legs/shoes in 100% pixel-aligned position. Cleanly REMOVE: (1) their entire head, face, hair, headdress/ears, and earrings — cleanly inpainting their natural neck and collar underneath; (2) all long back hair, floating ribbons, cape, and tail — cleanly completing the occluded shoulders, sleeves, and hem underneath; (3) any held paper/prop. Keep every kept body part pixel-identical on flat `#00FF00` green.

---

## 2.5 可选增强：角色三视图 / 设定图辅助补全（主从隔离协议）

当用户额外提供现成的**角色三视图、官方设定集或立绘参考图**（尤其适用于重度遮挡的复杂领口/胸饰/铠甲/披风/纹样，或容易误判肢体/服饰归属的透视构图）时，严格按以下规则接入：

| 底板 / 步骤 | 是否传入三视图 | 理由 |
|---|---|---|
| `bg_clean.jpg` | ❌ 不传入 | 仅补场景背景，传入人物三视图纯属干扰 |
| `char_chroma.jpg` | ❌ **不建议传入** | 原图人物本身完整，传入三视图易诱发模型把原画局部“改回三视图”而破坏像素一致性 |
| `core_body_chroma.jpg` | ✅ **强烈推荐传入** | 精准指导被遮挡脖颈、领口、胸饰、肩袖、花纹与裙摆的解剖级补全 |
| 独立后层补画（如完整披风/翅膀/后背饰品） | ✅ **推荐传入** | 利用三视图背面/侧面视角准确补全被躯干挡住的纹样与剪裁 |

> 注：若用户没有现成三视图，普通单张静图**不建议**额外让 AI 现画一张三视图再反拆（多花配额且易引入二次脑补偏差）。

### 主从隔离版 `core_body_chroma.jpg` 提示词模板（输入：`Image 1 = char_chroma.jpg`，`Image 2 = 角色三视图/设定图`）
> **STRICT MASTER-SLAVE ROLE LOCK**:
> - **Image 1 (`char_chroma`) is the ONLY spatial, pose, perspective, lighting, shading, and brushwork master.** Keep 100% exact pixel alignment, camera angle, lighting direction, color temperature, and rendering style of Image 1.
> - **Image 2 (character turnaround / reference sheet) is DESIGN-ONLY REFERENCE** for reconstructing occluded outfit details (collar shape, chest ornaments, patterns, trims, sleeve/hem structure). **NEVER copy Image 2's standing pose, orthographic angle, or flat unshaded lighting.**
>
> Edit Image 1 into a Live2D core torso-and-limbs layer on the exact same flat solid `#00FF00` bright green background. Cleanly REMOVE: (1) head, face, hair, headdress/ears, earrings — inpainting the exact occluded neck and collar design guided by Image 2, shaded seamlessly in Image 1's lighting; (2) all long back hair, floating ribbons, cape, and tail — completing the occluded shoulders, sleeves, and hem guided by Image 2; (3) any held props. Keep every unoccluded pixel of the kept body parts 100% identical to Image 1.

---

## 3. 避免四大拆层事故的检查公式（兼作提交给用户的验收清单）

在进入 WebGL 动画编写前，必须将 `L0_bg.png`、全图层棋盘格拼图（Contact Sheet）与极限姿态压测图（Stress-Test Pose）交由用户核对以下 5 项，有任一项不通过即返工重审，直至用户确认无误：

1. **背景鬼影检查**：检查 `L0_bg.png`，把视线扫过原人物及道具轮廓所在的黑板/墙面/楼梯/水面，必须完全找不到任何描边、灰影、透视错位或色彩接缝。
2. **补全完整性与参考一致性检查**：检查 `core_body_chroma` 与拆分后的每个人物部件层，确认被遮挡的脖颈、领口、肩袖、裙摆、手指、披风内衬补画完整无缺块；若提供了三视图/设定图，重点核对纹样、饰品与服饰归属是否一致且光影自然。
3. **1px 残边检查**：用 `core_body` 拆分出 `legs` 或 `arm` 后，父层扣减公式必须分段：
   - **接缝带内**（如裙摆下沿 10px 窄带）：按颜色/精确边界切分，保留上层完整覆盖边缘；
   - **接缝带外**（如鞋子周围、手指周围）：对子层掩膜执行 **`cv2.dilate(..., 7×7)`** 后再从父层扣减，彻底消灭 1px 残影！
4. **藏缝拖色与极限摆动检查**：调用 `extend_layer_behind` 时，遇到邻接高对比边缘（如黑手贴浅紫披风、紫裙贴肤色大腿、粉拇指贴白试卷），务必设 `erode_source_px=3..4` 并可叠加轻微目标纯色 `fill_tint_bgr`；并在极限姿态压测图中确认大幅摆动后 0 露缝、0 绿边。
5. **坐标网格先测后切**：写拆层多边形前，先输出一张带 `100px` 网格的 `char_only(红) vs shared(绿)` 叠加图 + `20px` 网格的 3–4× 局部放大图，绝不盲猜像素坐标。
