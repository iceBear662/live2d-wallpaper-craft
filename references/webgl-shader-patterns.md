# WebGL 1.0 Live2D 着色器与动作编排参考手册

## 1. GLSL ES 1.00 强制规范

```glsl
// Vertex Shader 与 Fragment Shader 顶部必须同时声明这两行！
// 缺省 precision highp int 会导致 Chrome ANGLE Metal 共享 uniform int 时链接报错。
precision highp float;
precision highp int;
```

- **单纹理槽绘制**：渲染循环中统一使用 `gl.activeTexture(gl.TEXTURE0)` 逐层绑定当前图层纹理，规避 8 纹理单元上限，100% 兼容任意层数与旧显卡。
- **坐标系约定**：`gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false)`，网格顶点 `aPos ∈ [0,1]×[0,1]` 左上角为 `(0,0)`，输出 NDC 为 `vec4(p.x * 2.0 - 1.0, 1.0 - p.y * 2.0, 0.0, 1.0)`。
- **网格密度**：`72 × 48` 细分网格足以让所有悬臂曲线如丝绸般顺滑，且在 GPU 上单帧耗时 `< 0.5ms`。
- **微超扫描**：所有图层应用 2.5D 视差后统一做 `p = (p - 0.5) * 1.024 + 0.5`（幅度大时用 `1.026`），确保画边永不露黑缝。

---

## 2. 等比刚性旋转与父子运动链（零形变核心）

```glsl
// 必须做宽高比校正！直接旋转 UV 会把 16:9 画面剪成平行四边形！
vec2 rotPivot(vec2 p, vec2 piv, float ang) {
  vec2 d = p - piv;
  d.x *= uAspect; // 16.0 / 9.0
  float c = cos(ang);
  float s = sin(ang);
  vec2 r = vec2(d.x * c - d.y * s, d.x * s + d.y * c);
  r.x /= uAspect;
  return piv + r;
}
```

### 父子层级调用顺序铁律
- **子层做自身局部关节摆动 → 再套父级变换**（例如耳坠先绕耳垂转，再整体套用 `applyHead`；双腿先绕髋关节转，再套用 `applyTorso`；纸张先绕拇指捏持点转，再套用 `applyRaisedArm`）：
  ```glsl
  // 例：L_earring（耳坠 = 头部子节点）
  vec2 earPiv = vec2(0.507, 0.294);
  p = rotPivot(p, earPiv, swingAng); // 1. 局部关节旋转（使用静态原图枢轴！）
  p = applyHead(p, tau);             // 2. 继承完整的 躯干 → 头部 变换！
  ```
- **柔性附件悬臂行波**：先套父级（使其根部牢牢粘在父级身体上），再用原图顶点 `aPos` 到根部的距离计算光滑权重，保证根部位移严格为 `0`：
  ```glsl
  p = applyTorso(p, tau);
  float dRoot = smoothstep(0.02, 0.36, length((aPos - rootPiv) * vec2(uAspect, 1.0)));
  float wave  = sin(tau * 2.0 - aPos.x * 12.0 - 0.9) * 0.68 + sin(tau * 1.0 - aPos.x * 7.5) * 0.32;
  p.y += ampY * wave * pow(dRoot, 1.42);
  ```

---

## 3. 实战首选眨眼方案：`uv_blinks_v2` 完整源码

直接嵌入 `L_head` 的 Fragment Shader，无需任何额外贴图，100% 保留原画厚涂睫毛笔触与高光，且天然严格跟随头部刚性变换：

```glsl
const vec2 IMG_SIZE = vec2(1344.0, 756.0); // 替换为实际原图分辨率

// 非对称拟人眨眼时间曲线：~80ms 利落闭合 + ~55ms 短暂停顿 + ~145ms 柔和睁开
float animeBlink(float p, float c) {
  float d = fract(p - c + 0.5) - 0.5;
  float holdHalf = 0.0026;
  if (abs(d) <= holdHalf) return 1.0;
  if (d < 0.0) {
    float t = clamp(1.0 - (-d - holdHalf) / 0.0072, 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
  } else {
    float t = clamp(1.0 - (d - holdHalf) / 0.0125, 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
  }
}

// 刚性睫毛分段闭合（Piecewise Rigid-Lash UV Remap）
vec2 applyUvBlinkV2(vec2 px, float blinkAmt, vec2 centerPx, vec2 radPx, float ang) {
  if (blinkAmt <= 0.001) return px;
  vec2 d = px - centerPx;
  float ca = cos(-ang), sa = sin(-ang);
  float ex = d.x * ca - d.y * sa;
  float ey = d.x * sa + d.y * ca;
  float nx = ex / radPx.x;
  float ny = ey / radPx.y;

  float hx = clamp(1.0 - max(0.0, abs(nx) - 0.72) / 0.36, 0.0, 1.0);
  hx = hx * hx * (3.0 - 2.0 * hx);
  float vy = clamp((ny - (-1.45)) / 0.30, 0.0, 1.0) * clamp((1.35 - ny) / 0.30, 0.0, 1.0);
  vy = vy * vy * (3.0 - 2.0 * vy);
  float wEnv = hx * vy;
  if (wEnv <= 0.0001) return px;

  float yTop    = -1.35;
  float yLashT0 = -0.68; // 原始上睫毛顶沿
  float yLashB0 = -0.38; // 原始上睫毛底沿
  float yLow0   =  0.78; // 原始下眼睑线
  float yBot    =  1.25;

  float arch   = -0.10 * (1.0 - clamp(nx * nx, 0.0, 1.0));
  float drop   = blinkAmt * (0.92 + arch);
  float rise   = blinkAmt * 0.24;

  float yLashT = yLashT0 + drop;
  float yLashB = yLashB0 + drop;
  float yLow   = max(yLashB + 0.015, yLow0 - rise);

  float nySrc = ny;
  if (ny < yTop) {
    nySrc = ny;
  } else if (ny < yLashT) {
    nySrc = yTop + (ny - yTop) / max(yLashT - yTop, 0.0001) * (yLashT0 - yTop);
  } else if (ny < yLashB) {
    nySrc = yLashT0 + (ny - yLashT); // 上睫毛块刚性平移，不变形不发糊！
  } else if (ny < yLow) {
    nySrc = yLashB0 + (ny - yLashB) / max(yLow - yLashB, 0.0001) * (yLow0 - yLashB0);
  } else if (ny <= yBot) {
    nySrc = yLow0 + (ny - yLow) / max(yBot - yLow, 0.0001) * (yBot - yLow0);
  }

  float dEy = (nySrc - ny) * wEnv * radPx.y;
  return px + vec2(-sin(ang) * dEy, cos(ang) * dEy);
}
```

### 眼部参数标定技巧
- 先把脸部做 4× 放大带 `20px` 坐标格检查，量出每只眼的：
  - `centerPx = (cx, cy)`：虹膜与上下眼睑几何中心；
  - `radPx = (rx, ry)`：眼宽半径（通常 `17–29px`）与眼高半径（通常 `12–17px`）；
  - `ang`：眼眶倾斜角（弧度，头部向左倾为负 `-0.30 ~ -0.45`，向右倾为正）。
- 12 秒循环中建议安排 **2 次自然眨眼**（例如 `p = 0.250` 和 `p = 0.735`，把其中一次放在 `0.250` 方便关键帧验收脚本直接抓拍闭合态！）。

---

## 4. 动作幅度黄金标定表（12.0s 循环，实测舒展不僵硬）

> 经验教训：初版往往偏保守（只有以下数值的一半），在 1080p 桌面上看像「几乎没动」。在做好 `18–30px` 藏缝与刚性分离后，直接按以下区间起步观感最鲜活：

| 部位 | 运动方式 | 推荐幅值（12s 周期） | 谐波频率 `k` |
|---|---|---|---|
| 坐姿/落地躯干呼吸 | 支点滚转 + 上半身轻抬 | `±0.011–0.015 rad`（`0.6°–0.9°`），抬升 `0.0044–0.0054`（`~3.5–4.5px`） | `k=2`（6s 呼吸）+ `k=1` |
| 失重/浮空躯干 | 8 字浮游 + 轻滚转 | `bobY ±0.0165`（`~12.5px`），`bobX ±0.0052`，`roll ±0.024 rad` | `k=1` + 轻微 `k=2` |
| 刚性头部 | 等比颈部枢轴旋转 | `±0.040–0.054 rad`（`2.3°–3.1°`），滞后躯干 `0.35–0.95 rad` | `k=1` + 轻微 `k=2` |
| 刚性手臂 / 双腿 | 肩/肘/髋枢轴轻摆 | `±0.052–0.058 rad`（`3.0°–3.3°`），滞后躯干 `0.75–1.35 rad` | `k=1` + 轻微 `k=2` |
| 长发 / 丝带 / 披风 | 根部锚定悬臂行波 | `±0.013–0.026`（`~10–20px` 自由端波幅） | `k=2` + `k=1/3` |
| 猫尾 / 鲸尾 | 根部大弧摆 + 尾部 S 波 | `rot ±0.084–0.098 rad` + `wave ±0.013–0.025` | `k=1` + `k=2` |
| 耳坠 / 兽耳 / 呆毛 | 局部根部刚性微抖/钟摆 | `±0.10–0.15 rad`（`5.7°–8.6°`）；兽耳加每周期 1–2 次高斯包络快抖 | `k=1/2/3` 或周期脉冲 |
| 手持纸 / 窗帘 | 捏持/顶边锚定 + 角端微颤 | `rot ±0.050–0.078 rad` + 自由角 `±0.009–0.012` | `k=2` + `k=3` |
| 2.5D 景深视差 | 全局缓动 + 深度权重 | `camBase ±(0.0042–0.0054, 0.0025–0.0036)`，`depth ∈ [-0.42, +0.90]` | `k=1` |

---

## 5. 氛围特效原则（绝不破坏原画清晰度）

- 使用独立全屏 Pass + 加法混合 `gl.blendFunc(gl.ONE, gl.ONE)`，叠加轻柔光效而非重度滤镜：
  - 日系室内：斜向柔光柱呼吸 + 20–28 颗暖色漂浮尘埃 + 局部指示灯（如 ON-AIR 红灯）脉冲；
  - 奇幻/星空：核心星云轻旋微光（**严禁对附近金属/建筑做 UV 扭曲！**）+ 5 处锚定四角星芒闪烁 + 漂浮星尘；
  - 水景/教室：微光水雾飞沫粒子 + 窗边暖阳束。
- 所有粒子轨迹写成周期闭环 `base + amp * vec2(sin(tau*1.0 + φ), cos(tau*1.0 + ψ))`，确保首尾帧 100% 严丝合缝。
