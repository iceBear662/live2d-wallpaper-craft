# 图层拆分架构与 Nano Banana 3 精细多层剥离手册

## 0. 先定动效，再反推 Nano Banana 3 底板计划（需求 → 拆层映射表）

开工前先核对用户想让画面哪些部位动：**所有存在实质遮挡且需要大幅运动的核心部件，均由 Nano Banana 3 单独剥离并按原画风真绘补全被遮挡结构**；未要求动且无遮挡冲突的部位保持合层刚性，极小无遮挡微件再由本地精确切分。

| 用户提出的动效需求 | 对应 Nano Banana 3 独立底板 / 局部拆法 | 补全与防扭曲要点 |
|---|---|---|
| **眨眼** | 独立 `head_only_chroma`（或轻量档 `char_chroma`） | 片元着色器执行 `uv_blinks_v2` 刚性睫毛分段闭合，**无需额外闭眼贴图** |
| **头部轻摆 / 点头** | `head_only_chroma` + `core_torso_chroma` | Nano Banana 3 在 `core_torso` 真绘补全完整脖颈与领口，头部做 100% 刚性等比枢轴旋转 |
| **发丝微动 / 长发飘逸** | `back_hair_chroma`（独立长后发/发尾飘带）；极致档可再拆左右垂落前发 | AI 真绘补全被头/肩挡住的后发根部与发丝层次，自由端施加幂次悬臂行波 |
| **裙摆飘动 / 摆腿** | `legs_shoes_chroma`（向上真绘补全裙下大腿光影）+ `core_torso_chroma`（或极致档独立 `skirt_chroma`） | 大幅摆腿时露出真实手绘大腿与阴影，双腿/鞋跟保持 100% 刚性不形变 |
| **披风 / 尾巴 / 翅膀** | `cape_chroma` / `tail_chroma` / `wings_chroma`（置于躯干后层） | AI 真绘补全被手臂/躯干/裙摆挡住的布褶、花纹与尾根阴影，彻底告别纯色块涂抹 |
| **手臂挥动 / 手持物晃动** | `arm_chroma`（独立挥动手臂+握持手）+ `held_prop_chroma`（独立完整道具/纸张） | AI 真绘补全被手指捏住的纸角/握柄与袖口接入端；手臂刚性旋转，注意拇指压在纸前 |
| **耳饰 / 兽耳 / 呆毛** | 从 `head_only_chroma` 局部 ROI 切分（或大体积饰品单独出底板） | 先做局部根部刚性钟摆/微抖，再继承完整头部变换 |
| **环境微风 / 前景视差** | `bg_clean`（去人去前景）+ `fg_props_chroma` / `curtain_chroma`（交错复杂时由 AI 单独剥离） | 100% 刚性纯净背景 + 独立前景/环境动件差异化 `depth` 视差权重 |

---

## 1. 三档 Nano Banana 3 精细拆层方案

### 档位一：轻量快速档（5–6 层 · 约 3–4 次 Nano Banana 3 串行）
适用于节省生图配额、快速预览，或仅需轻柔微动/姿态收拢的构图：
1. `raw/bg_clean.jpg`：移除人物与需要独立动的前景遮挡物，干净补全背景；
2. `raw/char_chroma.jpg`：完整人物 `#00FF00` 绿幕；
3. `raw/core_torso_chroma.jpg`：去头/后发/大附件，由 AI 真绘补全脖颈、领口与肩背；
4. *(按动效清单可选)* 1 张独立大动件底板（如完整 `cape_chroma` / `tail_chroma` / `fg_props_chroma`）。
- 其余如简单头部可直接由 `char_chroma - core_torso_chroma` 提取，整人躯干四肢保持刚性合层，避免局部高斯拉扯。

---

### 档位二：精细标准档（推荐 · 8–10 层 · 约 5–7 次 Nano Banana 3 串行）

不再依赖大面积 OpenCV 硬切与纯色涂抹藏缝，每个需要大幅运动的核心遮挡组均由 **Nano Banana 3 直接基于 `char_chroma`（或 `master`）串行剥离并真绘补全**：

| 序号 | Nano Banana 3 底板（存 `raw/`） | 输入基准 | 是否喂三视图 | 产出最终图层（经 ECC 对齐 & 零绿边抠图） |
|---:|---|---|---|---|
| 1 | `bg_clean.jpg` | `master.jpg` | ❌ 不喂 | `L0_bg.png`（100% 刚性纯净背景，绝不回贴原图） |
| 2 | `char_chroma.jpg` | `master.jpg` | ❌ 不喂 | 唯一空间对齐锚点 & 局部微件提取源 |
| 3 | `head_only_chroma.jpg` | `char_chroma.jpg` | ❌ 一般不喂 | `L_head.png`（完整头+脸+前发），另可从局部微拆小耳坠/兽耳/呆毛 |
| 4 | `core_torso_chroma.jpg` | `char_chroma.jpg` | ✅ 强烈推荐 | `L_torso.png`（AI 真绘补全完整脖颈、领口、胸口、肩袖与裙摆） |
| 5 | `legs_shoes_chroma.jpg` 或 `arm_prop_chroma.jpg`（按动效 1–2 张） | `char_chroma.jpg` | ✅ 推荐 | `L_legs_shoes.png`（AI 真绘裙下大腿段）/ `L_arm.png` / `L_held_prop.png`（AI 补全被指遮挡的纸角/握柄） |
| 6 | `back_appendages_chroma.jpg`（按动效 1–2 张） | `char_chroma.jpg` | ✅ 强烈推荐 | `L_back_hair.png`、`L_cape.png`、`L_tail.png`（AI 真绘被躯干遮挡的根部发丝/披风内衬/尾根；互不重叠的可同出一张再本地零误差切开省配额） |
| 7 | `fg_props_chroma.jpg` *(可选，若前景/窗帘交错复杂)* | `master.jpg` | ❌ 不喂 | `L_curtain.png` / `L_fg_occluder.png`（强反向 2.5D 视差） |

> **关键细节（手握纸张/道具）**：如果 `arm` 与 `held_prop` 存在手指压在纸前的真实握持遮挡，分别让 Nano Banana 3 产出「完整道具 `held_prop_chroma`（补全被拇指挡住的一角）」和「保持原握持手势的 `arm_chroma`」，渲染时将 `L_held_prop` 置于 `L_arm` 之后，拇指便会自然压在挥动的纸张前面！

---

### 档位三：极致精拆档（11–14 层 · 约 8–12 次 Nano Banana 3 串行 · 支持断点续拆）
适用于主视觉精修、强动态表现、双人构图或前景/服饰层次极其丰富的场景：
- 在标准档基础上，将原本可合并的部件进一步拆为**各自专属的 Nano Banana 3 真绘补全底板**：
  - 独立 `back_hair_chroma`、独立 `cape_chroma`、独立 `tail_or_wings_chroma`（彻底解耦长发压披风、披风压尾巴的多重遮挡）；
  - 独立 `left_arm_chroma` + 独立 `right_arm_chroma` + 独立 `skirt_chroma` + 独立 `legs_shoes_chroma`；
  - 独立 `front_hair_locks_chroma`（左右垂落长颊发单独飘动，不带动脸部与衣领）；
  - 2–3 层不同景深的独立前景飘浮物（碎晶、试卷、花瓣、栏杆），或双人构图的前/后角色全套独立分层。
- **配额与断点纪律**：8–12 次串行调用接近单个 5 小时配额窗口上限（实测约 10–14 次）。每成功生成 1 张底板必须**立即落盘到 `raw/`**；如中途遇 429 限流立即暂停告知用户，待配额恢复后从缺失的那张底板无缝继续。

---

## 2. Nano Banana 3 精细多层剥离提示词模板（严格串行 · 单源锚定！）

> **单源锚定原则**：除 `bg_clean` 和 `fg_props` 以 `master` 为输入外，其余人物精细部件底板**全部直接以 `char_chroma.jpg` 作为 Image 1 输入**，杜绝多轮套娃退化。请按实际画面替换方括号内描述。

### 底板 1：`bg_clean.jpg`（输入：`master`）
> Edit this exact image into a 100% clean empty background plate for Live2D animation. Completely remove the character, all of their hair, ribbons, cape, tail, held props, [and foreground/environmental moving props such as microphones, curtains, floating papers], and naturally inpaint the exact background behind them ([background elements: chalkboard, desks, windows, bookshelves, walls, floor, etc.], lighting, and perspective) in the identical illustration style. Do NOT shift, crop, zoom, or change any remaining background objects, colors, or lighting. Preserve exact original aspect ratio and pixel alignment.

### 底板 2：`char_chroma.jpg`（输入：`master`）
> Edit this exact image into a Live2D character cutout on a flat solid pure `#00FF00` bright green chroma-key background. Keep ONLY the complete character — including their full head, hair, ribbons, outfit, hands, legs/shoes, cape, tail, and held props — in 100% identical pixel position, scale, pose, face, colors, and brushwork. Replace the entire background with uniform flat `#00FF00` green with zero shadows, zero gradient, and crisp clean edges. Do NOT shift, resize, or alter any character detail.

### 底板 3：`head_only_chroma.jpg`（输入：`char_chroma`）
> Edit this chroma-key character image into a Live2D isolated HEAD layer on the exact same flat solid `#00FF00` bright green background. Keep ONLY the character's head, face, eyes, bangs, cheek/front hair locks, crown hair/bun, headdress/ears, and [earrings if kept on head] in 100% identical pixel position, scale, expression, colors, and brushwork. Cleanly REMOVE the neck below the jawline, entire torso, collar, shoulders, arms, hands, outfit, long trailing back hair behind the shoulders, cape, tail, and held props — replacing all removed areas with uniform flat `#00FF00` green. Preserve crisp delicate hair tips over `#00FF00` with zero green shadows.

### 底板 4：`core_torso_chroma.jpg`（输入：`char_chroma`，可选叠加 `Image 2 = 三视图`）
> Edit this chroma-key character image into a Live2D CORE TORSO layer on the exact same flat solid `#00FF00` bright green background. Keep the torso, outfit bodice, collar, [attached sleeves/arms if not separated], and [skirt/waist if not separated] in 100% pixel-aligned position. Cleanly REMOVE: (1) the entire head, face, bangs, cheek hair, headdress/ears, and earrings — naturally painting and extending the occluded slender neck and complete collar/neckline underneath in the identical anime shading and lighting; (2) all long back hair, floating ribbons, cape, and tail — naturally completing the occluded shoulders, sleeves, and skirt/hem edges underneath; (3) [any separately extracted limbs or held props, cleanly completing the occluded jacket lapel/waist/skirt hem behind them]. Keep every unoccluded pixel 100% identical to the input on flat `#00FF00` green.

### 底板 5A：`legs_shoes_chroma.jpg`（独立双腿与鞋 · 输入：`char_chroma`，可选叠加 `Image 2 = 三视图`）
> Edit this chroma-key character image into a Live2D isolated LEGS & SHOES layer on the exact same flat solid `#00FF00` bright green background. Keep ONLY both legs, socks/stockings, leg accessories, and shoes in 100% pixel-aligned position, colors, and brushwork. Cleanly REMOVE the entire head, hair, torso, arms, cape, tail, and skirt — and naturally paint/extend the upper thighs upward by a short hidden overlap beneath where the skirt hem was, matching the exact anime skin shading and lighting so the legs can swing beneath the skirt with zero seams. Replace all removed areas with uniform flat `#00FF00` green.

### 底板 5B：`arm_chroma.jpg`（独立挥动手臂 · 输入：`char_chroma`）
> Edit this chroma-key character image into a Live2D isolated [LEFT/RIGHT] ARM & HAND layer on the exact same flat solid `#00FF00` bright green background. Keep ONLY the [left/right] sleeve, forearm, wrist, and exact hand/fingers pose in 100% pixel-aligned position and brushwork. Cleanly REMOVE the head, torso, other arm, skirt, legs, hair, cape, tail, and held props — gently completing the shoulder/sleeve attachment end so it tucks cleanly behind the jacket/collar seam. Replace all removed areas with uniform flat `#00FF00` green.

### 底板 6：`back_appendages_chroma.jpg`（独立后发 / 披风 / 尾巴 / 翅膀 · 输入：`char_chroma`，可选叠加 `Image 2 = 三视图`）
> Edit this chroma-key character image into a Live2D isolated [BACK HAIR & RIBBONS / BILLOWING CAPE / TAIL / WINGS] layer on the exact same flat solid `#00FF00` bright green background. Keep ONLY the [specified back appendage(s)] in 100% pixel-aligned position, colors, gold trims, and brushwork. Cleanly REMOVE the head, face, torso, arms, hands, skirt, legs, and other unrelated parts — and naturally paint/complete the occluded root section and inner fabric/hair/fur folds that were hidden behind the [head / shoulders / extended arm / skirt] in the exact same lighting and shading, so the appendage can billow and sway freely with real hand-painted continuity and zero gaps. Replace everything else with uniform flat `#00FF00` green.

### 底板 7：`held_prop_chroma.jpg` 或 `fg_props_chroma.jpg`（独立手持道具或前景遮挡物 · 输入：`char_chroma` 或 `master`）
> Edit this image into a Live2D isolated [HELD PAPER / PROP / SHEER CURTAIN / FOREGROUND MICROPHONES] layer on a flat solid pure `#00FF00` bright green background. Keep ONLY the [specified prop(s)] in 100% pixel-aligned position, perspective, details, and brushwork. Cleanly REMOVE the character, hands/fingers, and entire background — naturally painting/completing the small corner/grip area that was occluded behind the character's fingers/thumb in the identical paper/prop texture and lighting. Replace everything else with uniform flat `#00FF00` green.

---

## 2.5 可选增强：角色三视图 / 设定图辅助补全（主从隔离协议）

当用户额外提供现成的**角色三视图、官方设定集或立绘参考图**时，严格按以下阶段接入：

| 底板 / 步骤 | 是否传入三视图 | 理由 |
|---|---|---|
| `bg_clean.jpg` / `fg_props_chroma.jpg` | ❌ 不传入 | 纯环境/前景道具，人物三视图纯属干扰 |
| `char_chroma.jpg` / `head_only_chroma.jpg` | ❌ **不建议传入** | 原图主体与面部本身完整，传入三视图易诱发局部细节被“改回三视图”而破坏原画一致性 |
| `core_torso_chroma.jpg` | ✅ **强烈推荐传入** | 精准还原被遮挡脖颈、领口、胸饰、肩袖与花纹 |
| `back_appendages_chroma` / `legs_shoes_chroma` | ✅ **强烈推荐传入** | 利用三视图背面/侧面视角精准补画被躯干或裙摆挡住的披风纹样、发尾层次、尾根与服饰内衬 |

### 主从隔离前置指令（附加到上述 4 / 5 / 6 任意模板顶部，输入：`Image 1 = char_chroma.jpg`，`Image 2 = 角色三视图`）
> **STRICT MASTER-SLAVE ROLE LOCK**:
> - **Image 1 (`char_chroma`) is the ONLY spatial, pose, perspective, lighting, shading, and brushwork master.** Keep 100% exact pixel alignment, camera angle, lighting direction, color temperature, and rendering style of Image 1.
> - **Image 2 (character turnaround / reference sheet) is DESIGN-ONLY REFERENCE** for reconstructing occluded outfit/hair/accessory details (collar shape, chest ornaments, back cape patterns, trims, skirt/sleeve/leg design). **NEVER copy Image 2's standing pose, orthographic angle, or flat unshaded lighting.**

---

## 3. 五项拆层质检公式（兼作 Step 2.5 人工验收清单）

在进入 WebGL 动画编写前，必须将 `L0_bg.png`、全图层棋盘格拼图（Contact Sheet）、静止还原对比图（`check_rest_composite_diff`）与极限姿态压测图（Stress-Test Pose）交由用户核对以下 5 项，有任一项不通过即返工重审，直至用户确认无误：

1. **背景鬼影检查**：检查 `L0_bg.png`，把视线扫过原人物及道具轮廓所在的黑板/墙面/楼梯/水面，必须完全找不到任何描边、灰影、透视错位或色彩接缝。
2. **多底板真绘补全完整性与参考一致性检查**：逐层检查 Nano Banana 3 生成的独立头部、躯干、双腿/手臂、后发、披风、尾巴、手持道具，确认被遮挡的脖颈、领口、肩袖、大腿、披风褶皱、纸角均按原画风自然补全；若提供了三视图/设定图，核对纹样、饰品与服饰归属是否一致且融入原图光影。
3. **静止原位还原与防超界露馅检查**：检查 `check_rest_composite_diff` 输出的静止叠合图与差异热力图——多张 Nano Banana 3 底板做完可见区 ECC 对齐和色温锚定后，在静止零位必须 100% 还原 `master.jpg`；若某张补全底板的隐藏补画不小心画超了前层边缘而在静止原位冒头，必须及时修剪该超界边缘！
4. **极限姿态压测与 1px 残边检查**：检查极限姿态压测图，确认大幅旋转/摆动后 0 裂缝、0 绿边、露出自然手绘补全；对极小微件（耳坠/兽耳/呆毛）用本地掩膜扣减父层时，接缝外自由轮廓务必用 `cv2.dilate(..., 7×7)` 扣净防 1px 残影。
5. **坐标网格先测后切**：凡涉及局部微件切分或 `uv_blinks_v2` 眼部标定，先用 `save_split_grid`（`100px`）+ `save_zoom_grid`（`20px` 3–4× 放大）精量像素坐标，绝不盲猜。
