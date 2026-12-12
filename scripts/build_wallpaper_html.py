#!/usr/bin/env python3
"""
Reusable WebGL 1.0 Live2D Wallpaper HTML / Wallpaper Engine / Offline Standalone Bundler.
Used by the `live2d-wallpaper-craft` skill.

Features:
  - Auto-reads exact (W, H) and aspect = W / H from L0_bg.png (supports 16:9, 21:9, 9:16, etc.).
  - Strict GLSL ES 1.00 compliance (precision highp float & int in both VS & FS).
  - Built-in `uv_blinks_v2` piecewise rigid-lash blinking in L_head's fragment shader.
  - Single-texture-unit (TEXTURE0) per-layer draw loop (100% compatible with 8-texture WebGL 1.0 GPUs).
  - Emits:
      1. wallpaper/index.html                     (Wallpaper Engine & local HTTP preview)
      2. wallpaper/project.json                   (Wallpaper Engine metadata & user sliders)
      3. wallpaper/preview.jpg                    (thumbnail from master image)
      4. wallpaper/live2d_wallpaper_standalone.html (zero-dependency base64 single-file HTML)

Importable API:
  from build_wallpaper_html import build_wallpaper_bundle, COMMON_VS_HEADER, FX_VS
"""

import base64
import json
import shutil
from pathlib import Path
import cv2

COMMON_VS_HEADER = """
precision highp float;
precision highp int;

attribute vec2 aPos;

uniform int uLayerId;
uniform float uPhase;
uniform vec2 uMouse;
uniform float uAspect;

varying vec2 vUv;
varying float vAlphaMul;

const float TAU = 6.28318530718;

vec2 rotPivot(vec2 p, vec2 piv, float ang) {
  vec2 d = p - piv;
  d.x *= uAspect;
  float c = cos(ang);
  float s = sin(ang);
  vec2 r = vec2(d.x * c - d.y * s, d.x * s + d.y * c);
  r.x /= uAspect;
  return piv + r;
}
"""

LAYER_FS_TEMPLATE = """
precision highp float;
precision highp int;

uniform sampler2D uTex;
uniform int uLayerId;
uniform int uHeadLayerId;
uniform float uPhase;

varying vec2 vUv;
varying float vAlphaMul;

const vec2 IMG_SIZE = vec2(__IMG_W__, __IMG_H__);

// Asymmetric natural anime blink curve (~80ms close, ~55ms hold, ~145ms open)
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

// Piecewise rigid-lash eyelid closure (`uv_blinks_v2`)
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
  float yLashT0 = -0.68;
  float yLashB0 = -0.38;
  float yLow0   =  0.78;
  float yBot    =  1.25;

  float arch = -0.10 * (1.0 - clamp(nx * nx, 0.0, 1.0));
  float drop = blinkAmt * (0.92 + arch);
  float rise = blinkAmt * 0.24;

  float yLashT = yLashT0 + drop;
  float yLashB = yLashB0 + drop;
  float yLow   = max(yLashB + 0.015, yLow0 - rise);

  float nySrc = ny;
  if (ny < yTop) {
    nySrc = ny;
  } else if (ny < yLashT) {
    nySrc = yTop + (ny - yTop) / max(yLashT - yTop, 0.0001) * (yLashT0 - yTop);
  } else if (ny < yLashB) {
    nySrc = yLashT0 + (ny - yLashT);
  } else if (ny < yLow) {
    nySrc = yLashB0 + (ny - yLashB) / max(yLow - yLashB, 0.0001) * (yLow0 - yLashB0);
  } else if (ny <= yBot) {
    nySrc = yLow0 + (ny - yLow) / max(yBot - yLow, 0.0001) * (yBot - yLow0);
  }

  float dEy = (nySrc - ny) * wEnv * radPx.y;
  return px + vec2(-sin(ang) * dEy, cos(ang) * dEy);
}

void main() {
  if (vUv.x < 0.0 || vUv.x > 1.0 || vUv.y < 0.0 || vUv.y > 1.0) discard;
  vec2 sampleUv = vUv;

  if (uLayerId == uHeadLayerId) {
    vec2 px = vUv * IMG_SIZE;
    __BLINK_CALLS__
    sampleUv = clamp(px / IMG_SIZE, vec2(0.0005), vec2(0.9995));
  }

  vec4 col = texture2D(uTex, sampleUv);
  col.a *= vAlphaMul;
  if (col.a < 0.004) discard;
  gl_FragColor = col;
}
"""

FX_VS = """
precision highp float;
precision highp int;
attribute vec2 aPos;
varying vec2 vUv;
void main() {
  vUv = aPos;
  gl_Position = vec4(aPos.x * 2.0 - 1.0, 1.0 - aPos.y * 2.0, 0.0, 1.0);
}
"""

DEFAULT_FX_FS = """
precision highp float;
precision highp int;
uniform float uPhase;
uniform vec2 uMouse;
uniform float uAspect;
varying vec2 vUv;
void main() {
  gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);
}
"""

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width,initial-scale=1.0" />
<title>__TITLE__</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='14' fill='%235aa9ff'/></svg>" />
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { width: 100%; height: 100%; overflow: hidden; background: #0a0c12; }
  canvas { display: block; width: 100vw; height: 100vh; object-fit: cover; }
  #hud {
    position: fixed; right: 16px; bottom: 16px; z-index: 10;
    padding: 8px 13px; border-radius: 10px;
    background: rgba(12, 16, 26, 0.56); backdrop-filter: blur(10px);
    color: rgba(235, 242, 255, 0.88); font: 12px/1.4 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    border: 1px solid rgba(255, 255, 255, 0.14);
    transition: opacity 0.25s ease; user-select: none; pointer-events: none;
  }
  #hud.hidden { opacity: 0; }
</style>
</head>
<body>
<canvas id="glcanvas"></canvas>
<div id="hud">__TITLE__ · __LAYER_COUNT__-Layer Live2D · [Space] 暂停 · [H] 隐藏提示</div>
<script>
(() => {
  const params = new URLSearchParams(location.search);
  const EXPORT_MODE = params.get("export") === "1";
  const EXPORT_W = parseInt(params.get("w") || "__DEFAULT_W__", 10);
  const EXPORT_H = parseInt(params.get("h") || "__DEFAULT_H__", 10);
  const LOOP_SECONDS = __LOOP_SECONDS__;
  const ASPECT = __ASPECT__;
  const HEAD_LAYER_ID = __HEAD_ID__;

  const hud = document.getElementById("hud");
  if (EXPORT_MODE) hud.classList.add("hidden");

  const canvas = document.getElementById("glcanvas");
  const gl = canvas.getContext("webgl", {
    alpha: false,
    antialias: true,
    premultipliedAlpha: false,
    preserveDrawingBuffer: EXPORT_MODE,
  });
  if (!gl) {
    document.body.innerHTML = "<h2 style='color:#fff;padding:24px'>WebGL unavailable</h2>";
    return;
  }

  const LAYER_SOURCES = __LAYER_SOURCES_JSON__;
  const LAYER_VS = __LAYER_VS_JSON__;
  const LAYER_FS = __LAYER_FS_JSON__;
  const FX_VS    = __FX_VS_JSON__;
  const FX_FS    = __FX_FS_JSON__;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      throw new Error("Shader compile error:\n" + gl.getShaderInfoLog(sh));
    }
    return sh;
  }

  function makeProgram(vsSrc, fsSrc) {
    const p = gl.createProgram();
    gl.attachShader(p, compile(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      throw new Error("Program link error:\n" + gl.getProgramInfoLog(p));
    }
    return p;
  }

  const layerProg = makeProgram(LAYER_VS, LAYER_FS);
  const fxProg    = makeProgram(FX_VS, FX_FS);

  function buildGrid(nx, ny) {
    const verts = [], idx = [];
    for (let j = 0; j <= ny; j++) {
      const v = j / ny;
      for (let i = 0; i <= nx; i++) verts.push(i / nx, v);
    }
    const stride = nx + 1;
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const a = j * stride + i, b = a + 1, c = a + stride, d = c + 1;
        idx.push(a, b, c, b, d, c);
      }
    }
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW);
    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
    return { vb, ib, count: idx.length };
  }

  const mesh = buildGrid(72, 48);
  const quad = buildGrid(1, 1);

  const locL = {
    aPos:         gl.getAttribLocation(layerProg, "aPos"),
    uTex:         gl.getUniformLocation(layerProg, "uTex"),
    uLayerId:     gl.getUniformLocation(layerProg, "uLayerId"),
    uHeadLayerId: gl.getUniformLocation(layerProg, "uHeadLayerId"),
    uPhase:       gl.getUniformLocation(layerProg, "uPhase"),
    uMouse:       gl.getUniformLocation(layerProg, "uMouse"),
    uAspect:      gl.getUniformLocation(layerProg, "uAspect"),
  };
  const locF = {
    aPos:    gl.getAttribLocation(fxProg, "aPos"),
    uPhase:  gl.getUniformLocation(fxProg, "uPhase"),
    uMouse:  gl.getUniformLocation(fxProg, "uMouse"),
    uAspect: gl.getUniformLocation(fxProg, "uAspect"),
  };

  function loadTexture(src) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        const tex = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
        resolve(tex);
      };
      img.onerror = () => reject(new Error("Failed to load texture: " + src.slice(0, 64)));
      img.src = src;
    });
  }

  let textures = [];
  let paused = false;
  let speedMul = 1.0;
  let parallaxMul = 1.0;
  let fxEnabled = true;
  let targetMouse = [0, 0];
  let smoothMouse = [0, 0];
  let phase = 0.0;
  let lastTs = performance.now();

  function resize() {
    if (EXPORT_MODE) {
      canvas.width = EXPORT_W;
      canvas.height = EXPORT_H;
      canvas.style.width = EXPORT_W + "px";
      canvas.style.height = EXPORT_H + "px";
      gl.viewport(0, 0, EXPORT_W, EXPORT_H);
      return;
    }
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const cw = Math.max(1, Math.round(window.innerWidth * dpr));
    const ch = Math.max(1, Math.round(window.innerHeight * dpr));
    let vw = cw, vh = ch;
    if (cw / ch > ASPECT) vh = Math.round(cw / ASPECT);
    else vw = Math.round(ch * ASPECT);
    canvas.width = cw;
    canvas.height = ch;
    gl.viewport(Math.round((cw - vw) * 0.5), Math.round((ch - vh) * 0.5), vw, vh);
  }

  window.addEventListener("resize", resize);
  if (!EXPORT_MODE) {
    window.addEventListener("pointermove", (e) => {
      targetMouse[0] = ((e.clientX / window.innerWidth) * 2 - 1) * parallaxMul;
      targetMouse[1] = ((e.clientY / window.innerHeight) * 2 - 1) * parallaxMul;
    });
    window.addEventListener("pointerleave", () => { targetMouse = [0, 0]; });
    window.addEventListener("keydown", (e) => {
      if (e.code === "Space") { paused = !paused; e.preventDefault(); }
      if (e.key === "h" || e.key === "H") hud.classList.toggle("hidden");
    });
    window.wallpaperPropertyListener = {
      applyUserProperties(props) {
        if (props.speed)    speedMul    = Number(props.speed.value);
        if (props.parallax) parallaxMul = Number(props.parallax.value);
        if (props.effects)  fxEnabled   = Boolean(props.effects.value);
        if (props.showhud)  hud.classList.toggle("hidden", !props.showhud.value);
      },
    };
  }

  function renderFrame(p) {
    gl.clearColor(0.03, 0.04, 0.06, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

    gl.useProgram(layerProg);
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.vb);
    gl.enableVertexAttribArray(locL.aPos);
    gl.vertexAttribPointer(locL.aPos, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, mesh.ib);

    gl.uniform1f(locL.uPhase, p);
    gl.uniform2f(locL.uMouse, smoothMouse[0], smoothMouse[1]);
    gl.uniform1f(locL.uAspect, ASPECT);
    gl.uniform1i(locL.uHeadLayerId, HEAD_LAYER_ID);
    gl.uniform1i(locL.uTex, 0);
    gl.activeTexture(gl.TEXTURE0);

    for (let i = 0; i < textures.length; i++) {
      gl.uniform1i(locL.uLayerId, i);
      gl.bindTexture(gl.TEXTURE_2D, textures[i]);
      gl.drawElements(gl.TRIANGLES, mesh.count, gl.UNSIGNED_SHORT, 0);
    }

    if (fxEnabled) {
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.useProgram(fxProg);
      gl.bindBuffer(gl.ARRAY_BUFFER, quad.vb);
      gl.enableVertexAttribArray(locF.aPos);
      gl.vertexAttribPointer(locF.aPos, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, quad.ib);
      gl.uniform1f(locF.uPhase, p);
      gl.uniform2f(locF.uMouse, smoothMouse[0], smoothMouse[1]);
      gl.uniform1f(locF.uAspect, ASPECT);
      gl.drawElements(gl.TRIANGLES, quad.count, gl.UNSIGNED_SHORT, 0);
    }
    gl.flush();
  }

  window.setLoopPhase = (p) => {
    phase = ((p % 1.0) + 1.0) % 1.0;
    smoothMouse = [0, 0];
    renderFrame(phase);
  };

  function tick(ts) {
    const dt = Math.min(0.05, (ts - lastTs) / 1000.0);
    lastTs = ts;
    if (!paused) phase = (phase + (dt * speedMul) / LOOP_SECONDS) % 1.0;
    smoothMouse[0] += (targetMouse[0] - smoothMouse[0]) * 0.08;
    smoothMouse[1] += (targetMouse[1] - smoothMouse[1]) * 0.08;
    renderFrame(phase);
    requestAnimationFrame(tick);
  }

  Promise.all(LAYER_SOURCES.map(loadTexture)).then((texList) => {
    textures = texList;
    resize();
    renderFrame(0.0);
    window.__LIVE2D_READY__ = true;
    if (!EXPORT_MODE) {
      lastTs = performance.now();
      requestAnimationFrame(tick);
      setTimeout(() => hud.classList.add("hidden"), 5500);
    }
  }).catch((err) => {
    console.error(err);
    document.body.innerHTML = "<pre style='color:#f88;padding:24px'>" + err.message + "</pre>";
  });
})();
</script>
</body>
</html>
"""


def build_wallpaper_bundle(
    layers_dir: Path,
    wallpaper_dir: Path,
    layer_filenames: list[str],
    layer_vs: str,
    head_layer_id: int = -1,
    blink_calls: str = "",
    fx_fs: str = DEFAULT_FX_FS,
    title: str = "Live2D Wallpaper",
    we_title: str | None = None,
    we_desc: str = "Seamless 12s Live2D WebGL loop wallpaper.",
    preview_src: Path | None = None,
    loop_seconds: float = 12.0,
    default_export_size: tuple[int, int] | None = None,
) -> Path:
    """
    Build Wallpaper Engine project (`index.html`, `project.json`, `preview.jpg`, `layers/`)
    AND self-contained single-file `live2d_wallpaper_standalone.html`.
    Automatically detects (W, H) and aspect ratio from the first layer (`L0_bg.png`).
    """
    layers_dir = Path(layers_dir)
    wp_dir = Path(wallpaper_dir)
    wp_layers = wp_dir / "layers"
    wp_layers.mkdir(parents=True, exist_ok=True)

    for old in wp_layers.glob("*.png"):
        old.unlink()

    first_img = cv2.imread(str(layers_dir / layer_filenames[0]))
    if first_img is None:
        raise FileNotFoundError(f"Cannot read first layer: {layers_dir / layer_filenames[0]}")
    img_h, img_w = first_img.shape[:2]
    aspect = img_w / float(img_h)

    if default_export_size is None:
        # Match standard 1080p short-edge even dimensions matching source aspect
        if aspect >= 1.0:
            def_h = 1080
            def_w = int(round(def_h * aspect / 2.0) * 2)
        else:
            def_w = 1080
            def_h = int(round(def_w / aspect / 2.0) * 2)
    else:
        def_w, def_h = default_export_size

    rel_sources: list[str] = []
    inline_sources: list[str] = []
    for fname in layer_filenames:
        src_p = layers_dir / fname
        if not src_p.exists():
            raise FileNotFoundError(f"Missing layer: {src_p}")
        shutil.copy2(src_p, wp_layers / fname)
        rel_sources.append(f"layers/{fname}")
        b64 = base64.b64encode(src_p.read_bytes()).decode("ascii")
        inline_sources.append(f"data:image/png;base64,{b64}")

    layer_fs = (
        LAYER_FS_TEMPLATE
        .replace("__IMG_W__", f"{img_w:.1f}")
        .replace("__IMG_H__", f"{img_h:.1f}")
        .replace("__BLINK_CALLS__", blink_calls)
    )

    def render_html(sources: list[str]) -> str:
        return (
            HTML_TEMPLATE
            .replace("__TITLE__", title)
            .replace("__LAYER_COUNT__", str(len(layer_filenames)))
            .replace("__DEFAULT_W__", str(def_w))
            .replace("__DEFAULT_H__", str(def_h))
            .replace("__LOOP_SECONDS__", f"{loop_seconds:.1f}")
            .replace("__ASPECT__", f"{aspect:.8f}")
            .replace("__HEAD_ID__", str(head_layer_id))
            .replace("__LAYER_SOURCES_JSON__", json.dumps(sources))
            .replace("__LAYER_VS_JSON__", json.dumps(layer_vs))
            .replace("__LAYER_FS_JSON__", json.dumps(layer_fs))
            .replace("__FX_VS_JSON__", json.dumps(FX_VS))
            .replace("__FX_FS_JSON__", json.dumps(fx_fs))
        )

    (wp_dir / "index.html").write_text(render_html(rel_sources), encoding="utf-8")

    # Save JPEG preview for Wallpaper Engine
    if preview_src is not None and Path(preview_src).exists():
        prev_img = cv2.imread(str(preview_src))
        cv2.imwrite(str(wp_dir / "preview.jpg"), prev_img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    else:
        cv2.imwrite(str(wp_dir / "preview.jpg"), first_img, [cv2.IMWRITE_JPEG_QUALITY, 92])

    project = {
        "title": we_title or f"{title} ({len(layer_filenames)}-Layer Live2D)",
        "description": we_desc,
        "file": "index.html",
        "preview": "preview.jpg",
        "type": "web",
        "general": {
            "properties": {
                "speed":    {"order": 1, "text": "Animation Speed", "type": "slider", "value": 1.0, "min": 0.25, "max": 2.0, "step": 0.05},
                "parallax": {"order": 2, "text": "Mouse Parallax",  "type": "slider", "value": 1.0, "min": 0.0,  "max": 2.0, "step": 0.1},
                "effects":  {"order": 3, "text": "Atmosphere FX",   "type": "bool",   "value": True},
                "showhud":  {"order": 4, "text": "Show Info Badge", "type": "bool",   "value": False},
            }
        },
    }
    (wp_dir / "project.json").write_text(json.dumps(project, indent=2, ensure_ascii=False), encoding="utf-8")

    standalone_p = wp_dir / "live2d_wallpaper_standalone.html"
    standalone_p.write_text(render_html(inline_sources), encoding="utf-8")
    mb = standalone_p.stat().st_size / (1024 * 1024)
    print(f"[build] {wp_dir.name}: {len(layer_filenames)} layers ({img_w}x{img_h}, aspect={aspect:.4f}), standalone={mb:.2f} MB")
    return standalone_p
