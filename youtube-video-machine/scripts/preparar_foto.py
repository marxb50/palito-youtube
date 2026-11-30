#!/usr/bin/env python3
"""
preparar_foto.py — CLI offline opcional para fatiar uma fotografia única em camadas
2.5D (`bg.jpg` + `fg.png` + `preview.png`) prontas para `camadas_foto` na fabrica-palito.

Backends suportados:
  - IA local (se instalados em venv dedicado): `rembg`, `Depth-Anything-V2` (transformers/torch)
    e `simple-lama-inpainting` para preencher o fundo sem fantasmas.
  - `--fallback-pillow` (zero dependências extras): recorte heurístico rápido por
    luminância/bordas/contraste de fundo + preenchimento suave de BG + prévia Cairo.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageChops, ImageFilter, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def _carregar_rgb_normalizado(caminho: Path, largura_max: int) -> Image.Image:
    with Image.open(caminho) as raw:
        img = ImageOps.exif_transpose(raw)
        img.load()
    rgb = img.convert("RGB")
    if largura_max > 0 and rgb.width > largura_max:
        h_alvo = max(1, int(round(rgb.height * (largura_max / float(rgb.width)))))
        rgb = rgb.resize((largura_max, h_alvo), Image.Resampling.LANCZOS)
    return rgb


def _tentar_mascara_rembg(rgb: Image.Image) -> Optional[Image.Image]:
    try:
        from rembg import remove  # type: ignore
    except ImportError:
        return None
    recortada = remove(rgb)
    if not isinstance(recortada, Image.Image):
        return None
    rgba = recortada.convert("RGBA")
    return rgba.getchannel("A")


def _tentar_mascara_depth_anything(rgb: Image.Image, percentil_fg: float = 0.30) -> Optional[Image.Image]:
    try:
        from transformers import pipeline  # type: ignore
    except ImportError:
        return None
    try:
        est = pipeline(
            task="depth-estimation",
            model="depth-anything/Depth-Anything-V2-Small-hf",
        )
        res = est(rgb)
        depth_img = res["depth"].convert("L").resize(rgb.size, Image.Resampling.BILINEAR)
    except Exception:
        return None

    hist = depth_img.histogram()
    total = sum(hist)
    alvo = int(total * (1.0 - max(0.05, min(0.85, percentil_fg))))
    acum = 0
    limiar = 160
    for valor, contagem in enumerate(hist):
        acum += contagem
        if acum >= alvo:
            limiar = valor
            break
    mascara = depth_img.point(lambda v: 255 if v >= limiar else 0)
    return mascara.filter(ImageFilter.GaussianBlur(radius=1.8))


def _mascara_fallback_pillow(
    rgb: Image.Image,
    limiar: int = 44,
    regiao: str = "centro",
) -> Image.Image:
    """
    Segmentação heurística zero-dependência em Pillow usando contraste com o fundo
    superior/cantos + energia de bordas + viés espacial suave.
    """
    w, h = rgb.size
    work_w = min(240, w)
    work_h = max(1, int(round(h * (work_w / float(w)))))
    pequena = rgb.resize((work_w, work_h), Image.Resampling.BILINEAR)

    # Estima cor dominante de fundo a partir do terço superior / cantos
    px = pequena.load()
    amostras = []
    for x in range(0, work_w, max(1, work_w // 24)):
        amostras.append(px[x, 0])
        amostras.append(px[x, min(work_h - 1, max(1, work_h // 10))])
    for y in range(0, work_h // 2, max(1, work_h // 16)):
        amostras.append(px[0, y])
        amostras.append(px[work_w - 1, y])

    bg_r = sum(c[0] for c in amostras) / max(1, len(amostras))
    bg_g = sum(c[1] for c in amostras) / max(1, len(amostras))
    bg_b = sum(c[2] for c in amostras) / max(1, len(amostras))

    bordas = ImageOps.grayscale(pequena).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(radius=2.0))
    b_px = bordas.load()

    mask_small = Image.new("L", (work_w, work_h), 0)
    m_px = mask_small.load()

    for y in range(work_h):
        ny = y / float(max(1, work_h - 1))
        for x in range(work_w):
            nx = x / float(max(1, work_w - 1))
            r, g, b = px[x, y]
            dist = math.sqrt((r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2) * 0.58
            energia_borda = b_px[x, y] * 0.55

            if regiao == "base":
                prior = 1.25 if ny > 0.42 else (0.35 + ny)
            elif regiao == "bordas":
                lateral = abs(nx - 0.5) * 2.0
                prior = 0.55 + 0.85 * lateral + 0.25 * ny
            else:  # centro
                dx = (nx - 0.5) * 1.45
                dy = (ny - 0.58) * 1.35
                prior = max(0.35, 1.35 - math.sqrt(dx * dx + dy * dy))

            score = (dist + energia_borda) * prior
            m_px[x, y] = 255 if score >= limiar else 0

    # Fechamento morfológico suave para remover ruído isolado
    mask_small = mask_small.filter(ImageFilter.MaxFilter(5))
    mask_small = mask_small.filter(ImageFilter.MinFilter(5))
    mask_small = mask_small.filter(ImageFilter.GaussianBlur(radius=1.5))

    mask = mask_small.resize((w, h), Image.Resampling.BILINEAR)
    # Reforça contraste da borda mantendo anti-aliasing suave
    mask = mask.point(lambda v: 0 if v < 48 else (255 if v > 208 else int((v - 48) * 255 / 160)))
    return mask.filter(ImageFilter.GaussianBlur(radius=1.2))


def _inpaint_fundo(rgb: Image.Image, mascara: Image.Image, usar_ia: bool) -> Tuple[Image.Image, str]:
    if usar_ia:
        try:
            from simple_lama_inpainting import SimpleLama  # type: ignore

            lama = SimpleLama()
            mascara_dil = mascara.filter(ImageFilter.MaxFilter(11)).point(lambda v: 255 if v > 30 else 0)
            res = lama(rgb, mascara_dil)
            if isinstance(res, Image.Image):
                return res.convert("RGB").resize(rgb.size, Image.Resampling.LANCZOS), "simple-lama-inpainting"
        except Exception:
            pass

    # Fallback zero-dependência: dilata a máscara e preenche o buraco com difusão suave
    mascara_dil = mascara.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(radius=6.0))
    desfocado = rgb.filter(ImageFilter.GaussianBlur(radius=24.0))
    bg = Image.composite(desfocado, rgb, mascara_dil)
    return bg, "pillow-blur-fill"


def _gerar_preview(bg_path: Path, fg_path: Path, preview_path: Path, mundo: str, tratamento: str) -> None:
    import cairo
    from foto_camada import desenhar_foto_camada, desenhar_vinheta

    paletas = {
        "creme": {
            "tinta": (0.075, 0.325, 0.357),
            "papel": (0.961, 0.929, 0.839),
            "pele": (1.000, 0.980, 0.914),
            "sombra": (0.137, 0.282, 0.294),
            "ouro": (0.910, 0.722, 0.345),
        },
        "kraft": {
            "tinta": (0.290, 0.224, 0.184),
            "papel": (0.780, 0.710, 0.612),
            "pele": (0.965, 0.902, 0.812),
            "sombra": (0.349, 0.267, 0.227),
            "ouro": (0.851, 0.675, 0.384),
        },
    }
    pal = paletas[mundo]

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 540)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*pal["papel"])
    ctx.paint()

    # BG com leve blur e deslocamento sutil
    ctx.save()
    ctx.translate(480.0 - 6.0, 270.0)
    desenhar_foto_camada(
        ctx,
        bg_path,
        mundo,
        pal,
        tratamento=tratamento,
        blur=2.6,
        opacidade=0.92,
        moldura="cheia",
        largura=960.0,
        altura=540.0,
        ancorado_base=False,
    )
    ctx.restore()

    desenhar_vinheta(ctx, pal, intensidade=0.25, largura=960.0, altura=540.0)

    # FG deslocado no sentido oposto para evidenciar separação de paralaxe 2.5D
    ctx.save()
    ctx.translate(480.0 + 12.0, 270.0)
    desenhar_foto_camada(
        ctx,
        fg_path,
        mundo,
        pal,
        tratamento=tratamento,
        blur=0.0,
        opacidade=1.0,
        moldura="recorte",
        largura=960.0,
        altura=540.0,
        sombra=True,
        ancorado_base=False,
    )
    ctx.restore()

    preview_path.parent.mkdir(parents=True, exist_ok=True)
    surf.write_to_png(str(preview_path))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepara uma foto real em camadas bg.jpg + fg.png para cenários 2.5D na fabrica-palito."
    )
    parser.add_argument("foto", type=Path, help="Foto de entrada (.jpg, .jpeg, .png, .webp)")
    parser.add_argument("saida_dir", type=Path, help="Pasta de saída para bg.jpg, fg.png e preview.png")
    parser.add_argument("--fallback-pillow", action="store_true", help="Força recorte rápido zero-dependência via Pillow")
    parser.add_argument("--largura", type=int, default=1920, help="Largura máxima de exportação (padrão: 1920)")
    parser.add_argument("--limiar", type=int, default=44, help="Limiar heurístico (0-255) no modo --fallback-pillow")
    parser.add_argument(
        "--regiao",
        choices=("centro", "base", "bordas"),
        default="centro",
        help="Viés espacial do primeiro plano no modo --fallback-pillow",
    )
    parser.add_argument("--mundo", choices=("creme", "kraft"), default="kraft", help="Paleta da prévia")
    parser.add_argument(
        "--tratamento",
        choices=("duotone", "desaturado", "jornal", "natural"),
        default="duotone",
        help="Tratamento cromático da prévia",
    )
    parser.add_argument("--sem-preview", action="store_true", help="Não gera preview.png")
    args = parser.parse_args()

    if not args.foto.is_file():
        parser.error(f"Foto não encontrada: {args.foto}")

    args.saida_dir.mkdir(parents=True, exist_ok=True)
    rgb = _carregar_rgb_normalizado(args.foto, args.largura)

    mascara: Optional[Image.Image] = None
    metodo_fg = "fallback-pillow"
    usar_ia = not args.fallback_pillow

    if usar_ia:
        mascara = _tentar_mascara_rembg(rgb)
        if mascara is not None:
            metodo_fg = "rembg"
        else:
            mascara = _tentar_mascara_depth_anything(rgb)
            if mascara is not None:
                metodo_fg = "depth-anything-v2"

    if mascara is None:
        if usar_ia:
            print(
                "[aviso] rembg/Depth-Anything-V2 não encontrados neste Python; "
                "usando fallback Pillow zero-dependência. Para IA local, instale em um venv: "
                "pip install rembg simple-lama-inpainting transformers torch",
                file=sys.stderr,
            )
        mascara = _mascara_fallback_pillow(rgb, limiar=args.limiar, regiao=args.regiao)
        metodo_fg = "fallback-pillow"

    fg_rgba = rgb.convert("RGBA")
    fg_rgba.putalpha(mascara)
    bg_rgb, metodo_bg = _inpaint_fundo(rgb, mascara, usar_ia=usar_ia)

    bg_path = args.saida_dir / "bg.jpg"
    fg_path = args.saida_dir / "fg.png"
    bg_rgb.save(bg_path, format="JPEG", quality=92, optimize=True)
    fg_rgba.save(fg_path, format="PNG", optimize=True)

    preview_path: Optional[Path] = None
    if not args.sem_preview:
        preview_path = args.saida_dir / "preview.png"
        _gerar_preview(bg_path, fg_path, preview_path, args.mundo, args.tratamento)

    resultado = {
        "bg": str(bg_path.resolve()),
        "fg": str(fg_path.resolve()),
        "preview": str(preview_path.resolve()) if preview_path else None,
        "dimensoes": list(rgb.size),
        "metodo_fg": metodo_fg,
        "metodo_bg": metodo_bg,
        "camadas_foto_exemplo": {
            "tratamento": args.tratamento,
            "papel_multiply": 0.45,
            "vinheta": 0.25,
            "sombra_chao": {"modo": "foto", "intensidade": 0.52, "luz_x": 0.35},
            "fundo": {"arquivo": f"{args.saida_dir.name}/bg.jpg", "paralaxe": 0.3, "blur": 2.8, "opacidade": 0.92},
            "frente": {"arquivo": f"{args.saida_dir.name}/fg.png", "paralaxe": 1.5, "blur": 0.8, "opacidade": 1.0},
        },
    }
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
