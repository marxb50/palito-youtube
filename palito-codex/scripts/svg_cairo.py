#!/usr/bin/env python3
"""
svg_cairo.py — Renderizador vetorial leve de arquivos SVG direto em PyCairo,
com suporte opcional a recoloração Dual-World (Creme/Kraft) e traço manual
estilo Rough.js / rough-py (sem dependências externas).
"""

from __future__ import annotations

import math
import random
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cairo


_TOKEN_RE = re.compile(
    r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?"
)
_TRANSFORM_RE = re.compile(r"([a-zA-Z]+)\s*\(([^)]*)\)")


def _parse_color(value: Optional[str]) -> Optional[Tuple[float, float, float]]:
    if not value:
        return None
    v = value.strip().lower()
    if v in ("none", "transparent"):
        return None
    if v == "currentcolor":
        return (0.06, 0.29, 0.35)
    named = {
        "black": (0.0, 0.0, 0.0),
        "white": (1.0, 1.0, 1.0),
        "red": (0.82, 0.20, 0.16),
        "green": (0.18, 0.55, 0.34),
        "blue": (0.12, 0.38, 0.65),
        "gray": (0.5, 0.5, 0.5),
        "grey": (0.5, 0.5, 0.5),
    }
    if v in named:
        return named[v]
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            try:
                return (
                    int(h[0:2], 16) / 255.0,
                    int(h[2:4], 16) / 255.0,
                    int(h[4:6], 16) / 255.0,
                )
            except ValueError:
                return None
    m = re.match(r"rgb\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)", v)
    if m:
        return (
            min(1.0, float(m.group(1)) / 255.0),
            min(1.0, float(m.group(2)) / 255.0),
            min(1.0, float(m.group(3)) / 255.0),
        )
    return None


def _parse_style(elem: ET.Element) -> Dict[str, str]:
    props: Dict[str, str] = {}
    for k in ("fill", "stroke", "stroke-width", "opacity", "fill-opacity", "stroke-opacity"):
        if k in elem.attrib:
            props[k] = elem.attrib[k]
    style = elem.attrib.get("style", "")
    for part in style.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            props[k.strip().lower()] = v.strip()
    return props


def _apply_transform(ctx: cairo.Context, transform_str: Optional[str]) -> None:
    if not transform_str:
        return
    for name, raw_args in _TRANSFORM_RE.findall(transform_str):
        nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", raw_args)]
        if not nums:
            continue
        op = name.lower()
        if op == "translate":
            tx = nums[0]
            ty = nums[1] if len(nums) > 1 else 0.0
            ctx.translate(tx, ty)
        elif op == "scale":
            sx = nums[0]
            sy = nums[1] if len(nums) > 1 else sx
            if abs(sx) > 1e-4 and abs(sy) > 1e-4:
                ctx.scale(sx, sy)
        elif op == "rotate":
            ang = math.radians(nums[0])
            if len(nums) >= 3:
                ctx.translate(nums[1], nums[2])
                ctx.rotate(ang)
                ctx.translate(-nums[1], -nums[2])
            else:
                ctx.rotate(ang)
        elif op == "matrix" and len(nums) >= 6:
            ctx.transform(cairo.Matrix(nums[0], nums[1], nums[2], nums[3], nums[4], nums[5]))


def _draw_path_data(ctx: cairo.Context, d: str, jitter: float = 0.0, rng: Optional[random.Random] = None) -> None:
    tokens = _TOKEN_RE.findall(d)
    if not tokens:
        return

    def j(v: float) -> float:
        if jitter <= 0.0 or rng is None:
            return v
        return v + rng.uniform(-jitter, jitter)

    i = 0
    cmd = ""
    cx = cy = 0.0
    sx = sy = 0.0
    last_ctrl: Optional[Tuple[float, float]] = None
    last_cmd = ""

    def next_f() -> float:
        nonlocal i
        val = float(tokens[i])
        i += 1
        return val

    def has_num() -> bool:
        return i < len(tokens) and not tokens[i].isalpha()

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        if cmd in ("M", "m"):
            first = True
            while has_num():
                x, y = next_f(), next_f()
                if cmd == "m":
                    x += cx
                    y += cy
                if first:
                    ctx.move_to(j(x), j(y))
                    sx, sy = x, y
                    first = False
                else:
                    ctx.line_to(j(x), j(y))
                cx, cy = x, y
                last_ctrl = None
            last_cmd = cmd
            cmd = "L" if cmd == "M" else "l"
        elif cmd in ("L", "l"):
            while has_num():
                x, y = next_f(), next_f()
                if cmd == "l":
                    x += cx
                    y += cy
                ctx.line_to(j(x), j(y))
                cx, cy = x, y
                last_ctrl = None
            last_cmd = cmd
        elif cmd in ("H", "h"):
            while has_num():
                x = next_f()
                if cmd == "h":
                    x += cx
                ctx.line_to(j(x), j(cy))
                cx = x
                last_ctrl = None
            last_cmd = cmd
        elif cmd in ("V", "v"):
            while has_num():
                y = next_f()
                if cmd == "v":
                    y += cy
                ctx.line_to(j(cx), j(y))
                cy = y
                last_ctrl = None
            last_cmd = cmd
        elif cmd in ("C", "c"):
            while has_num():
                x1, y1 = next_f(), next_f()
                x2, y2 = next_f(), next_f()
                x, y = next_f(), next_f()
                if cmd == "c":
                    x1 += cx; y1 += cy
                    x2 += cx; y2 += cy
                    x += cx; y += cy
                ctx.curve_to(j(x1), j(y1), j(x2), j(y2), j(x), j(y))
                last_ctrl = (x2, y2)
                cx, cy = x, y
            last_cmd = cmd
        elif cmd in ("S", "s"):
            while has_num():
                x2, y2 = next_f(), next_f()
                x, y = next_f(), next_f()
                if cmd == "s":
                    x2 += cx; y2 += cy
                    x += cx; y += cy
                if last_cmd in ("C", "c", "S", "s") and last_ctrl is not None:
                    x1, y1 = 2 * cx - last_ctrl[0], 2 * cy - last_ctrl[1]
                else:
                    x1, y1 = cx, cy
                ctx.curve_to(j(x1), j(y1), j(x2), j(y2), j(x), j(y))
                last_ctrl = (x2, y2)
                cx, cy = x, y
            last_cmd = cmd
        elif cmd in ("Q", "q"):
            while has_num():
                qx, qy = next_f(), next_f()
                x, y = next_f(), next_f()
                if cmd == "q":
                    qx += cx; qy += cy
                    x += cx; y += cy
                c1x = cx + 2.0 / 3.0 * (qx - cx)
                c1y = cy + 2.0 / 3.0 * (qy - cy)
                c2x = x + 2.0 / 3.0 * (qx - x)
                c2y = y + 2.0 / 3.0 * (qy - y)
                ctx.curve_to(j(c1x), j(c1y), j(c2x), j(c2y), j(x), j(y))
                last_ctrl = (qx, qy)
                cx, cy = x, y
            last_cmd = cmd
        elif cmd in ("T", "t"):
            while has_num():
                x, y = next_f(), next_f()
                if cmd == "t":
                    x += cx; y += cy
                if last_cmd in ("Q", "q", "T", "t") and last_ctrl is not None:
                    qx, qy = 2 * cx - last_ctrl[0], 2 * cy - last_ctrl[1]
                else:
                    qx, qy = cx, cy
                c1x = cx + 2.0 / 3.0 * (qx - cx)
                c1y = cy + 2.0 / 3.0 * (qy - cy)
                c2x = x + 2.0 / 3.0 * (qx - x)
                c2y = y + 2.0 / 3.0 * (qy - y)
                ctx.curve_to(j(c1x), j(c1y), j(c2x), j(c2y), j(x), j(y))
                last_ctrl = (qx, qy)
                cx, cy = x, y
            last_cmd = cmd
        elif cmd in ("A", "a"):
            # Aproximação limpa de arco elíptico por segmento suave
            while has_num():
                _rx, _ry = next_f(), next_f()
                _rot = next_f()
                _large, _sweep = next_f(), next_f()
                x, y = next_f(), next_f()
                if cmd == "a":
                    x += cx; y += cy
                ctx.line_to(j(x), j(y))
                cx, cy = x, y
                last_ctrl = None
            last_cmd = cmd
        elif cmd in ("Z", "z"):
            ctx.close_path()
            cx, cy = sx, sy
            last_ctrl = None
            last_cmd = cmd
        else:
            break


def _remap_color(
    rgb: Tuple[float, float, float],
    palette: Dict[str, Tuple[float, float, float]],
    is_stroke: bool,
) -> Tuple[float, float, float]:
    r, g, b = rgb
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if is_stroke or lum < 0.25:
        return palette.get("tinta", rgb)
    if lum > 0.82:
        return palette.get("pele", palette.get("claro", rgb))
    if r > g + 0.15 and r > b + 0.15:
        return palette.get("acento", rgb)
    if g > r + 0.08:
        return palette.get("salvia", palette.get("medio", rgb))
    return palette.get("claro", rgb)


@lru_cache(maxsize=64)
def _load_svg_tree(path_str: str) -> Tuple[ET.Element, Tuple[float, float, float, float]]:
    tree = ET.parse(path_str)
    root = tree.getroot()
    vb = root.attrib.get("viewBox")
    if vb:
        nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", vb)]
        if len(nums) == 4 and nums[2] > 0 and nums[3] > 0:
            return root, (nums[0], nums[1], nums[2], nums[3])
    w_s = re.sub(r"[a-zA-Z%]+", "", root.attrib.get("width", "100")) or "100"
    h_s = re.sub(r"[a-zA-Z%]+", "", root.attrib.get("height", "100")) or "100"
    return root, (0.0, 0.0, max(1.0, float(w_s)), max(1.0, float(h_s)))


def _paint_node(
    ctx: cairo.Context,
    elem: ET.Element,
    inherited: Dict[str, str],
    palette: Optional[Dict[str, Tuple[float, float, float]]],
    recolor: bool,
    sketchy: bool,
    jitter: float,
    rng: random.Random,
) -> None:
    tag = elem.tag.split("}")[-1].lower()
    if tag in ("defs", "title", "desc", "metadata", "style", "clippath", "mask"):
        return

    style = dict(inherited)
    style.update(_parse_style(elem))

    ctx.save()
    _apply_transform(ctx, elem.attrib.get("transform"))

    if tag in ("svg", "g", "a"):
        for child in elem:
            _paint_node(ctx, child, style, palette, recolor, sketchy, jitter, rng)
        ctx.restore()
        return

    passes = 2 if sketchy else 1
    for p_idx in range(passes):
        ctx.new_path()
        cur_jitter = jitter * (1.0 if p_idx == 0 else 1.45) if sketchy else 0.0

        if tag == "path":
            _draw_path_data(ctx, elem.attrib.get("d", ""), jitter=cur_jitter, rng=rng)
        elif tag == "rect":
            x = float(elem.attrib.get("x", 0))
            y = float(elem.attrib.get("y", 0))
            w = float(elem.attrib.get("width", 0))
            h = float(elem.attrib.get("height", 0))
            if w > 0 and h > 0:
                if cur_jitter > 0:
                    d = f"M{x},{y} L{x+w},{y} L{x+w},{y+h} L{x},{y+h} Z"
                    _draw_path_data(ctx, d, jitter=cur_jitter, rng=rng)
                else:
                    ctx.rectangle(x, y, w, h)
        elif tag == "circle":
            cx = float(elem.attrib.get("cx", 0))
            cy = float(elem.attrib.get("cy", 0))
            r = float(elem.attrib.get("r", 0))
            if r > 0:
                ctx.arc(
                    cx + (rng.uniform(-cur_jitter, cur_jitter) if cur_jitter else 0),
                    cy + (rng.uniform(-cur_jitter, cur_jitter) if cur_jitter else 0),
                    r,
                    0,
                    2 * math.pi,
                )
        elif tag == "ellipse":
            cx = float(elem.attrib.get("cx", 0))
            cy = float(elem.attrib.get("cy", 0))
            rx = float(elem.attrib.get("rx", 0))
            ry = float(elem.attrib.get("ry", 0))
            if rx > 0 and ry > 0:
                ctx.save()
                ctx.translate(cx, cy)
                ctx.scale(rx, ry)
                ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
                ctx.restore()
        elif tag == "line":
            x1 = float(elem.attrib.get("x1", 0))
            y1 = float(elem.attrib.get("y1", 0))
            x2 = float(elem.attrib.get("x2", 0))
            y2 = float(elem.attrib.get("y2", 0))
            _draw_path_data(ctx, f"M{x1},{y1} L{x2},{y2}", jitter=cur_jitter, rng=rng)
        elif tag in ("polygon", "polyline"):
            pts = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", elem.attrib.get("points", ""))]
            if len(pts) >= 4:
                cmds = [f"M{pts[0]},{pts[1]}"]
                for k in range(2, len(pts) - 1, 2):
                    cmds.append(f"L{pts[k]},{pts[k+1]}")
                if tag == "polygon":
                    cmds.append("Z")
                _draw_path_data(ctx, " ".join(cmds), jitter=cur_jitter, rng=rng)
        else:
            break

        fill_rgb = _parse_color(style.get("fill", "#000000"))
        stroke_rgb = _parse_color(style.get("stroke", "none"))
        opac = float(style.get("opacity", 1.0))

        if recolor and palette:
            if fill_rgb is not None:
                fill_rgb = _remap_color(fill_rgb, palette, is_stroke=False)
            if stroke_rgb is not None:
                stroke_rgb = _remap_color(stroke_rgb, palette, is_stroke=True)

        if p_idx == 0 and fill_rgb is not None:
            f_op = opac * float(style.get("fill-opacity", 1.0))
            ctx.set_source_rgba(*fill_rgb, max(0.0, min(1.0, f_op)))
            if stroke_rgb is not None:
                ctx.fill_preserve()
            else:
                ctx.fill()

        if stroke_rgb is not None:
            s_op = opac * float(style.get("stroke-opacity", 1.0)) * (0.65 if p_idx == 1 else 1.0)
            sw = float(re.sub(r"[a-zA-Z%]+", "", style.get("stroke-width", "2")) or "2")
            ctx.set_source_rgba(*stroke_rgb, max(0.0, min(1.0, s_op)))
            ctx.set_line_width(max(0.5, sw * (0.75 if p_idx == 1 else 1.0)))
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke()
        else:
            ctx.new_path()

    ctx.restore()


def desenhar_svg(
    ctx: cairo.Context,
    svg_path: Path | str,
    *,
    largura: float = 120.0,
    paleta: Optional[Dict[str, Tuple[float, float, float]]] = None,
    recolorir: bool = False,
    rabisco: bool = False,
    semente: int = 42,
) -> None:
    """
    Desenha um arquivo SVG ancorado na base central (x=0, y=0 na base, crescendo para -Y),
    seguindo a convenção do palco da fabrica-palito.
    """
    root, (vx, vy, vw, vh) = _load_svg_tree(str(Path(svg_path).resolve()))
    escala = largura / max(1.0, vw)
    altura = vh * escala
    jitter = (max(vw, vh) * 0.008) if rabisco else 0.0
    rng = random.Random(semente)

    ctx.save()
    ctx.translate(-largura / 2.0, -altura)
    ctx.scale(escala, escala)
    ctx.translate(-vx, -vy)
    _paint_node(ctx, root, {}, paleta, recolorir, rabisco, jitter, rng)
    ctx.restore()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Renderiza um SVG para PNG via PyCairo (teste rápido).")
    parser.add_argument("svg", type=Path)
    parser.add_argument("out_png", type=Path)
    parser.add_argument("--largura", type=float, default=360.0)
    parser.add_argument("--rabisco", action="store_true")
    parser.add_argument("--recolorir", action="store_true")
    args = parser.parse_args()

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 512, 512)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(0.96, 0.93, 0.84)
    ctx.paint()
    ctx.translate(256, 440)
    pal = {
        "tinta": (0.06, 0.29, 0.35),
        "acento": (0.76, 0.38, 0.29),
        "salvia": (0.45, 0.62, 0.56),
        "claro": (0.85, 0.80, 0.70),
        "pele": (0.98, 0.96, 0.90),
    }
    desenhar_svg(ctx, args.svg, largura=args.largura, paleta=pal, recolorir=args.recolorir, rabisco=args.rabisco)
    args.out_png.parent.mkdir(parents=True, exist_ok=True)
    surf.write_to_png(str(args.out_png))
    print(f"Renderizado: {args.out_png}")
