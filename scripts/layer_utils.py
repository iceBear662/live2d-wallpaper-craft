#!/usr/bin/env python3
"""
Reusable studio-grade Live2D layer extraction & QA toolkit.
Used by the `live2d-wallpaper-craft` skill.

Key capabilities:
  - chroma_to_rgba: #00FF00 chroma key with narrow hair-gap cleanup, global zero-green-spill
    (safe for cyan/teal highlights), and Voronoi alpha_bleed (zero WebGL bilinear fringes).
  - ecc_align_image: Sub-pixel ECC alignment (translation/affine) with Lanczos4 resampling.
  - global_color_match: Safe global color calibration on untouched background stats (ZERO ghosts).
  - extend_layer_behind: Hidden-zone tuck backing extension with `erode_source_px` anti-bleed.
  - save_split_grid / render_contact_sheet / warp_rigid_pivot / composite_layers: Visual QA helpers.
"""

from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter


def alpha_bleed(bgr: np.ndarray, alpha_f: np.ndarray, solid_thresh: float = 0.65) -> np.ndarray:
    """Propagate nearest solid-pixel RGB into transparent/border pixels via Voronoi EDT."""
    solid = alpha_f >= solid_thresh
    if not np.any(solid) or np.all(solid):
        return bgr.copy()
    _, idx = distance_transform_edt(~solid, return_indices=True)
    out = bgr.copy()
    mask = ~solid
    out[mask] = bgr[idx[0][mask], idx[1][mask]]
    return out


def save_rgba(path: Path, bgr: np.ndarray, alpha_f: np.ndarray, bleed: bool = True) -> None:
    a = np.clip(alpha_f, 0.0, 1.0)
    rgb_clean = alpha_bleed(bgr, a) if bleed else bgr
    bgra = np.dstack([rgb_clean, np.round(a * 255.0).astype(np.uint8)])
    cv2.imwrite(str(path), bgra, [cv2.IMWRITE_PNG_COMPRESSION, 6])


def chroma_to_rgba(bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Studio-grade #00FF00 chroma keyer:
      1. Seeds outer green screen AND narrow enclosed 1-2px green hair/ribbon slots.
      2. Unmixes partial border edges and clamps G <= max(R, B) + 1 wherever eg > 6
         (safe for cyan/blue/teal highlights because genuine cyan has high B ~ G).
      3. Applies Voronoi alpha_bleed so WebGL bilinear sampling never creates dark/green halos.
    """
    H, W = bgr.shape[:2]
    b = bgr[:, :, 0].astype(np.float32)
    g = bgr[:, :, 1].astype(np.float32)
    r = bgr[:, :, 2].astype(np.float32)
    rb_max = np.maximum(r, b)
    eg = g - rb_max

    bg_seed = ((eg > 72.0) & (g > 125.0)) | ((eg > 44.0) & (g > 100.0) & (r < 95.0) & (b < 95.0))
    dist_bg = distance_transform_edt(~bg_seed)

    alpha = np.ones((H, W), dtype=np.float32)
    alpha[bg_seed] = 0.0
    edge = (~bg_seed) & (dist_bg <= 4.2)
    alpha[edge] = np.clip((52.0 - eg[edge]) / (52.0 - 10.0), 0.0, 1.0)

    slot_green = (~bg_seed) & (eg > 24.0) & (g > 75.0) & (dist_bg <= 7.0)
    alpha[slot_green] = np.minimum(alpha[slot_green], np.clip((44.0 - eg[slot_green]) / 24.0, 0.0, 1.0))

    alpha[alpha < 0.03] = 0.0
    alpha[alpha > 0.985] = 1.0

    out = bgr.astype(np.float32).copy()
    spill = eg > 6.0
    partial = (dist_bg <= 6.0) & (alpha > 0.08) & (alpha < 0.96)
    inv_a = 1.0 / np.clip(alpha[partial], 0.30, 1.0)
    out[partial, 0] = np.clip(b[partial] * (0.50 + 0.50 * inv_a), 0, 255)
    out[partial, 2] = np.clip(r[partial] * (0.50 + 0.50 * inv_a), 0, 255)
    out[spill, 1] = np.minimum(out[spill, 1], np.maximum(out[spill, 0], out[spill, 2]) + 1.0)
    border_g = (dist_bg <= 5.5) & (out[:, :, 1] > np.maximum(out[:, :, 0], out[:, :, 2]))
    out[border_g, 1] = np.maximum(out[border_g, 0], out[border_g, 2])

    out_u8 = np.clip(np.round(out), 0, 255).astype(np.uint8)
    out_u8 = alpha_bleed(out_u8, alpha, solid_thresh=0.75)
    return out_u8, alpha


def ecc_align_image(
    src_bgr: np.ndarray,
    ref_bgr: np.ndarray,
    mask_u8: np.ndarray,
    mode: int = cv2.MOTION_TRANSLATION,
) -> tuple[np.ndarray, np.ndarray]:
    H, W = ref_bgr.shape[:2]
    gs = cv2.cvtColor(src_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    gr = cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    w = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6)
    try:
        _, w = cv2.findTransformECC(gr, gs, w, mode, crit, inputMask=mask_u8)
        warped = cv2.warpAffine(
            src_bgr, w, (W, H),
            flags=cv2.INTER_LANCZOS4 + cv2.WARP_INVERSE_MAP,
            borderMode=cv2.BORDER_REPLICATE,
        )
        return warped, w
    except Exception:
        return src_bgr.copy(), np.eye(2, 3, dtype=np.float32)


def global_color_match(src_bgr: np.ndarray, ref_bgr: np.ndarray, mask_bool: np.ndarray) -> np.ndarray:
    """Global mean/std calibration on untouched background stats (NEVER stamps master near character!)."""
    if mask_bool.sum() < 500:
        return src_bgr.copy()
    out = src_bgr.astype(np.float32).copy()
    ref = ref_bgr.astype(np.float32)
    for c in range(3):
        s_m, s_s = out[:, :, c][mask_bool].mean(), out[:, :, c][mask_bool].std() + 1e-5
        r_m, r_s = ref[:, :, c][mask_bool].mean(), ref[:, :, c][mask_bool].std() + 1e-5
        gain = np.clip(r_s / s_s, 0.92, 1.08)
        shift = np.clip(r_m - s_m * gain, -12.0, 12.0)
        out[:, :, c] = np.clip(out[:, :, c] * gain + shift, 0, 255)
    return np.round(out).astype(np.uint8)


def poly_mask(shape_hw: tuple[int, int], pts: list[tuple[int, int]], feather: float = 0.0) -> np.ndarray:
    H, W = shape_hw
    m = np.zeros((H, W), dtype=np.float32)
    cv2.fillPoly(m, [np.array(pts, dtype=np.int32)], 1.0)
    if feather > 0:
        m = gaussian_filter(m, sigma=feather)
    return np.clip(m, 0.0, 1.0)


def extend_layer_behind(
    bgr: np.ndarray,
    alpha: np.ndarray,
    tuck_zone_mask: np.ndarray,
    radius_px: int = 24,
    smooth_sigma: float = 1.6,
    erode_source_px: int = 2,
    fill_tint_bgr: tuple[int, int, int] | None = None,
    tint_strength: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Extend a back/tucked layer smoothly into hidden `tuck_zone_mask` so boosted motion NEVER opens seams.
    Use `erode_source_px=3..4` near high-contrast boundaries (purple skirt, black fingers, etc.) to
    prevent neighboring-part outlines from smearing into the hidden tuck.
    """
    solid_raw = alpha >= 0.78
    if not np.any(solid_raw):
        return bgr.copy(), alpha.copy()

    if erode_source_px > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (erode_source_px * 2 + 1, erode_source_px * 2 + 1))
        solid_seed = cv2.erode(solid_raw.astype(np.uint8), k) > 0
        if not np.any(solid_seed):
            solid_seed = solid_raw
    else:
        solid_seed = solid_raw

    dist_from_raw = distance_transform_edt(~solid_raw)
    _, idx = distance_transform_edt(~solid_seed, return_indices=True)
    ext_region = (dist_from_raw > 0) & (dist_from_raw <= radius_px) & (tuck_zone_mask > 0.05)

    out_bgr = bgr.copy()
    out_alpha = alpha.copy()
    if not np.any(ext_region):
        return out_bgr, out_alpha

    ext_bgr = bgr.copy()
    ext_bgr[ext_region] = bgr[idx[0][ext_region], idx[1][ext_region]]
    if fill_tint_bgr is not None and tint_strength > 0:
        tint = np.array(fill_tint_bgr, dtype=np.float32)
        ramp = np.clip((dist_from_raw - 2.0) / max(1.0, radius_px * 0.5), 0.0, 1.0) * tint_strength
        w_t = (ramp * ext_region.astype(np.float32))[:, :, None]
        ext_bgr = np.round(ext_bgr.astype(np.float32) * (1.0 - w_t) + tint[None, None, :] * w_t).astype(np.uint8)

    blurred = cv2.GaussianBlur(ext_bgr, (0, 0), smooth_sigma)
    blend_w = np.clip((dist_from_raw - 1.0) / 5.0, 0.0, 0.80) * ext_region.astype(np.float32)
    for c in range(3):
        out_bgr[:, :, c] = np.round(
            ext_bgr[:, :, c] * (1.0 - blend_w) + blurred[:, :, c] * blend_w
        ).astype(np.uint8)

    ext_a = np.clip((radius_px - dist_from_raw) / 4.0, 0.0, 1.0) * np.clip(tuck_zone_mask, 0.0, 1.0)
    out_alpha = np.maximum(out_alpha, ext_a * ext_region.astype(np.float32))
    out_bgr = alpha_bleed(out_bgr, out_alpha, solid_thresh=0.65)
    return out_bgr, out_alpha


def keep_large_components(alpha: np.ndarray, min_area: int = 35) -> np.ndarray:
    H, W = alpha.shape[:2]
    bw = (alpha > 0.08).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(bw, connectivity=8)
    keep = np.zeros((H, W), dtype=np.float32)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            keep[labels == i] = 1.0
    return alpha * keep


def save_split_grid(
    master_bgr: np.ndarray,
    char_a: np.ndarray,
    core_a: np.ndarray,
    out_path: Path,
    grid_step: int = 100,
) -> None:
    """Visualize char_only (red) vs shared core_body (green) over master with pixel coordinate grid."""
    H, W = master_bgr.shape[:2]
    vis = np.zeros_like(master_bgr)
    both = (char_a > 0.3) & (core_a > 0.3)
    char_only = (char_a > 0.3) & (core_a <= 0.3)
    core_only = (char_a <= 0.3) & (core_a > 0.3)
    vis[both] = (60, 170, 60)
    vis[char_only] = (60, 60, 230)
    vis[core_only] = (230, 140, 40)
    blend = cv2.addWeighted(master_bgr, 0.45, vis, 0.55, 0)
    for x in range(0, W, grid_step):
        cv2.line(blend, (x, 0), (x, H), (220, 220, 220), 1)
        cv2.putText(blend, str(x), (x + 3, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
    for y in range(0, H, grid_step):
        cv2.line(blend, (0, y), (W, y), (220, 220, 220), 1)
        cv2.putText(blend, str(y), (5, y + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
    cv2.imwrite(str(out_path), blend, [cv2.IMWRITE_JPEG_QUALITY, 92])


def save_zoom_grid(
    img_bgr: np.ndarray,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    scale: int,
    out_path: Path,
    grid_step: int = 20,
) -> None:
    """Save a 3x-4x nearest-zoomed local crop with 20px coordinate ticks for seam & eye calibration."""
    H, W = img_bgr.shape[:2]
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    crop = img_bgr[y0:y1, x0:x1].copy()
    big = cv2.resize(crop, ((x1 - x0) * scale, (y1 - y0) * scale), interpolation=cv2.INTER_NEAREST)
    for x in range((x0 // grid_step + 1) * grid_step, x1, grid_step):
        px = (x - x0) * scale
        cv2.line(big, (px, 0), (px, big.shape[0]), (0, 255, 255), 1)
        cv2.putText(big, str(x), (px + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    for y in range((y0 // grid_step + 1) * grid_step, y1, grid_step):
        py = (y - y0) * scale
        cv2.line(big, (0, py), (big.shape[1], py), (0, 255, 255), 1)
        cv2.putText(big, str(y), (2, py + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    cv2.imwrite(str(out_path), big, [cv2.IMWRITE_JPEG_QUALITY, 94])


def render_contact_sheet(
    layers: list[tuple[str, np.ndarray, np.ndarray]],
    out_path: Path,
    cols: int = 4,
) -> None:
    """Render all extracted RGBA layers on dark checkerboard for visual QA."""
    tw, th = 336, 189
    rows = (len(layers) + cols - 1) // cols
    canvas = np.full((rows * th, cols * tw, 3), 26, dtype=np.uint8)
    yy, xx = np.mgrid[0:th, 0:tw]
    chk = (((xx // 12) + (yy // 12)) % 2 == 0).astype(np.uint8)
    bg_tile = np.repeat(np.where(chk[:, :, None] > 0, 36, 24).astype(np.uint8), 3, axis=2)

    for idx, (label, bgr, a) in enumerate(layers):
        r, c = divmod(idx, cols)
        sb = cv2.resize(bgr, (tw, th), interpolation=cv2.INTER_AREA).astype(np.float32)
        sa = cv2.resize(a, (tw, th), interpolation=cv2.INTER_AREA)[:, :, None]
        comp = np.clip(sb * sa + bg_tile.astype(np.float32) * (1.0 - sa), 0, 255).astype(np.uint8)
        cv2.rectangle(comp, (0, 0), (tw - 1, th - 1), (80, 90, 110), 1)
        cv2.rectangle(comp, (0, 0), (tw, 22), (12, 14, 20), -1)
        cv2.putText(comp, label, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (120, 235, 255), 1, cv2.LINE_AA)
        canvas[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = comp

    cv2.imwrite(str(out_path), canvas, [cv2.IMWRITE_JPEG_QUALITY, 92])


def warp_rigid_pivot(
    bgr: np.ndarray,
    alpha: np.ndarray,
    pivot_xy: tuple[float, float],
    deg: float,
    dx: float = 0.0,
    dy: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    H, W = bgr.shape[:2]
    M = cv2.getRotationMatrix2D(pivot_xy, deg, 1.0)
    M[0, 2] += dx
    M[1, 2] += dy
    wb = cv2.warpAffine(bgr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wa = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
    return wb, wa


def composite_layers(stack: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    H, W = stack[0][0].shape[:2]
    canvas = np.zeros((H, W, 3), dtype=np.float32)
    for bgr, a in stack:
        af = np.clip(a, 0.0, 1.0)[:, :, None]
        canvas = canvas * (1.0 - af) + bgr.astype(np.float32) * af
    return np.clip(np.round(canvas), 0, 255).astype(np.uint8)


def check_rest_composite_diff(
    master_bgr: np.ndarray,
    stack: list[tuple[np.ndarray, np.ndarray]],
    out_path: Path,
) -> float:
    """
    Composite all layers at rest pose (zero motion) and compare against master_bgr.
    Saves a 3-panel visual QA strip: [Master | Rest Composite | 4x Abs Diff Heatmap].
    Catches cross-plate color drift, misalignment, or protruding AI inpaint overhangs!
    Returns mean absolute pixel difference (0..255).
    """
    rest = composite_layers(stack)
    diff = np.abs(rest.astype(np.float32) - master_bgr.astype(np.float32)).mean(axis=2)
    mad = float(diff.mean())
    heat = cv2.applyColorMap(np.clip(diff * 4.0, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)

    H, W = master_bgr.shape[:2]
    tw, th = 480, int(round(480 * H / float(W)))
    panels = []
    for label, im in [
        ("Master (Ground Truth)", master_bgr),
        ("Rest Composite (All Layers)", rest),
        (f"4x Diff Heatmap (MAD={mad:.2f})", heat),
    ]:
        tile = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(tile, (0, 0), (tw, 26), (14, 17, 24), -1)
        cv2.putText(tile, label, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (130, 235, 255), 1, cv2.LINE_AA)
        cv2.rectangle(tile, (0, 0), (tw - 1, th - 1), (75, 85, 105), 1)
        panels.append(tile)

    cv2.imwrite(str(out_path), np.hstack(panels), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return mad
