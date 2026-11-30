#!/usr/bin/env python3
"""
importar_prop.py — Importa imagens (PNG/JPG geradas no Gemini ou fotos) ou SVGs
(Lucide, Tabler, Excalidraw, OpenMoji) para uso direto na fabrica-palito.

Modos:
  - PNG/JPG -> SVG vetorial (se `vtracer` estiver instalado)
  - PNG/JPG -> PNG limpo com fundo removido + paleta Creme/Kraft opcional (Pillow)
  - SVG -> validação + prévia PNG renderizada via svg_cairo.py
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image


PALETAS_RGB = {
    "creme": [
        (15, 75, 88),     # tinta teal
        (194, 98, 74),    # acento terracotta
        (115, 158, 143),  # salvia
        (216, 178, 92),   # ouro
        (245, 237, 214),  # papel creme
        (252, 249, 240),  # claro
    ],
    "kraft": [
        (61, 43, 36),     # tinta espresso
        (194, 98, 74),    # acento terracotta
        (134, 150, 126),  # salvia quente
        (208, 166, 92),   # ouro kraft
        (199, 181, 156),  # papel kraft
        (242, 234, 220),  # claro
    ],
}


def remover_fundo_borda(img: Image.Image, tolerancia: int = 34) -> Image.Image:
    rgba = img.convert("RGBA")
    px = rgba.load()
    w, h = rgba.size
    # Amostra os 4 cantos para estimar a cor do fundo
    cantos = [px[0, 0][:3], px[w - 1, 0][:3], px[0, h - 1][:3], px[w - 1, h - 1][:3]]
    bg = tuple(sum(c[i] for c in cantos) // 4 for i in range(3))

    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            dist = math.sqrt((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2)
            if dist <= tolerancia:
                px[x, y] = (r, g, b, 0)
    bbox = rgba.getbbox()
    return rgba.crop(bbox) if bbox else rgba


def recolorir_paleta(img: Image.Image, mundo: str) -> Image.Image:
    cores = PALETAS_RGB[mundo]
    rgba = img.convert("RGBA")
    px = rgba.load()
    w, h = rgba.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 20:
                continue
            melhor = min(cores, key=lambda c: (r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2)
            px[x, y] = (melhor[0], melhor[1], melhor[2], a)
    return rgba


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path, help="Arquivo PNG, JPG, WEBP ou SVG")
    parser.add_argument("saida", type=Path, help="Arquivo de saída (.svg ou .png)")
    parser.add_argument("--mundo", choices=["creme", "kraft"], help="Recolore para a paleta do canal")
    parser.add_argument("--sem-fundo", action="store_true", help="Remove fundo sólido baseado nos cantos")
    parser.add_argument("--tolerancia", type=int, default=34, help="Tolerância de cor para --sem-fundo")
    parser.add_argument("--largura", type=int, default=420, help="Largura máxima do PNG exportado")
    parser.add_argument("--preview", type=Path, help="Gera uma prévia PNG se a entrada/saída for SVG")
    parser.add_argument("--rabisco", action="store_true", help="Aplica traço manual na prévia SVG")
    args = parser.parse_args()

    if not args.entrada.is_file():
        parser.error(f"Arquivo não encontrado: {args.entrada}")

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    ext_in = args.entrada.suffix.lower()
    ext_out = args.saida.suffix.lower()

    if ext_in != ".svg" and ext_out == ".svg":
        try:
            import vtracer
        except ImportError:
            parser.error(
                "Para vetorizar PNG/JPG em SVG, instale `vtracer` (github.com/visioncortex/vtracer) "
                "ou exporte em .png com --sem-fundo --mundo creme."
            )
        vtracer.convert_image_to_svg_py(
            str(args.entrada),
            str(args.saida),
            colormode="color",
            hierarchical="stacked",
            mode="spline",
            filter_speckle=4,
            color_precision=6,
        )
        metodo = "vtracer (PNG->SVG)"
    elif ext_in == ".svg" and ext_out == ".svg":
        args.saida.write_text(args.entrada.read_text(encoding="utf-8"), encoding="utf-8")
        metodo = "copia-svg"
    elif ext_in != ".svg" and ext_out == ".png":
        img = Image.open(args.entrada)
        if args.sem_fundo:
            img = remover_fundo_borda(img, tolerancia=args.tolerancia)
        if img.width > args.largura:
            ratio = args.largura / img.width
            img = img.resize((args.largura, max(1, int(img.height * ratio))), Image.Resampling.LANCZOS)
        if args.mundo:
            img = recolorir_paleta(img, args.mundo)
        img.save(args.saida)
        metodo = "pillow-sprite"
    else:
        parser.error("Combinação de formatos não suportada. Use PNG/JPG->PNG, PNG/JPG->SVG ou SVG->SVG.")

    if args.preview and ext_out == ".svg":
        import cairo
        from svg_cairo import desenhar_svg

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 512, 512)
        ctx = cairo.Context(surf)
        ctx.set_source_rgb(*(c / 255.0 for c in PALETAS_RGB[args.mundo or "creme"][4]))
        ctx.paint()
        ctx.translate(256, 440)
        pal_norm = None
        if args.mundo:
            c = PALETAS_RGB[args.mundo]
            pal_norm = {
                "tinta": tuple(v / 255.0 for v in c[0]),
                "acento": tuple(v / 255.0 for v in c[1]),
                "salvia": tuple(v / 255.0 for v in c[2]),
                "claro": tuple(v / 255.0 for v in c[4]),
                "pele": tuple(v / 255.0 for v in c[5]),
            }
        desenhar_svg(
            ctx,
            args.saida,
            largura=320.0,
            paleta=pal_norm,
            recolorir=bool(args.mundo),
            rabisco=args.rabisco,
        )
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        surf.write_to_png(str(args.preview))

    print(json.dumps({"saida": str(args.saida.resolve()), "metodo": metodo}, ensure_ascii=False))


if __name__ == "__main__":
    main()
