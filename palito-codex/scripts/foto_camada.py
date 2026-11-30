#!/usr/bin/env python3
"""
foto_camada.py — Motor zero-dependência (Python 3.12 + Pillow 10.2 + PyCairo 1.25, sem NumPy)
para integrar fotografias reais em cenários híbridos 2.5D com personagens palito
nos mundos Creme e Kraft da fabrica-palito.
"""

from __future__ import annotations

import math
import random
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional, Tuple

import cairo
from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

TRATAMENTOS = ("duotone", "desaturado", "jornal", "natural")
MOLDURAS = ("cheia", "rasgada", "polaroid", "recorte")
EXTENSOES_FOTO = (".jpg", ".jpeg", ".png", ".webp")

_DUOTONE_MUNDOS: Dict[str, Tuple[str, str, str]] = {
    "creme": ("#0F4B58", "#53848E", "#F5EDD6"),
    "kraft": ("#3D2B24", "#866356", "#E6D9C3"),
}

_PAPEL_RGB: Dict[str, Tuple[int, int, int]] = {
    "creme": (245, 237, 214),  # #F5EDD6
    "kraft": (199, 181, 156),  # #C7B59C
}

_PELE_RGB: Dict[str, Tuple[int, int, int]] = {
    "creme": (255, 250, 233),  # #FFFAE9
    "kraft": (246, 230, 207),  # #F6E6CF
}

_LUT_BLACK_LIFT_14 = [int(round(36 + v * (255 - 36) / 255.0)) for v in range(256)] * 3

_FMT_RGB24_RAW = "BGRX" if sys.byteorder == "little" else "XRGB"
_FMT_ARGB32_RAW = "BGRA" if sys.byteorder == "little" else "ARGB"


def _normalizar_mundo(mundo: str) -> str:
    m = (mundo or "creme").strip().lower()
    return "kraft" if m == "kraft" else "creme"


def _normalizar_tratamento(tratamento: str) -> str:
    t = (tratamento or "duotone").strip().lower()
    if t not in TRATAMENTOS:
        raise ValueError(f"Tratamento inválido: {tratamento!r}. Use um de {TRATAMENTOS}.")
    return t


def _normalizar_moldura(moldura: str) -> str:
    m = (moldura or "cheia").strip().lower()
    if m not in MOLDURAS:
        raise ValueError(f"Moldura inválida: {moldura!r}. Use uma de {MOLDURAS}.")
    return m


@lru_cache(maxsize=4)
def _tile_grao_jornal(semente: int = 1945, tamanho: int = 128) -> Image.Image:
    """Gera um ladrilho determinístico de granulação fina de jornal (sem NumPy)."""
    rng = random.Random(semente)
    dados = bytearray(tamanho * tamanho)
    for idx in range(tamanho * tamanho):
        # Distribuição triangular centrada em 128 para textura sutil de papel impresso
        v = int(rng.triangular(86, 170, 128))
        dados[idx] = max(0, min(255, v))
    tile = Image.frombytes("L", (tamanho, tamanho), bytes(dados))
    return tile.filter(ImageFilter.GaussianBlur(radius=0.35))


def _aplicar_grao_jornal(rgb: Image.Image, semente: int = 1945) -> Image.Image:
    tile = _tile_grao_jornal(semente)
    tw, th = tile.size
    w, h = rgb.size
    camada = Image.new("L", (w, h), 128)
    for y in range(0, h, th):
        for x in range(0, w, tw):
            camada.paste(tile, (x, y))
    grao_rgb = Image.merge("RGB", (camada, camada, camada))
    soft = ImageChops.soft_light(rgb, grao_rgb)
    return Image.blend(rgb, soft, 0.58)


def _aplicar_tratamento(rgb: Image.Image, mundo: str, tratamento: str, semente_grao: int) -> Image.Image:
    if tratamento == "duotone":
        preto, medio, branco = _DUOTONE_MUNDOS[mundo]
        cinza = ImageOps.grayscale(rgb)
        cinza = ImageOps.autocontrast(cinza, cutoff=2)
        return ImageOps.colorize(cinza, black=preto, white=branco, mid=medio)

    if tratamento == "jornal":
        preto, medio, branco = _DUOTONE_MUNDOS[mundo]
        cinza = ImageOps.grayscale(rgb)
        cinza = ImageOps.autocontrast(cinza, cutoff=3)
        cinza = ImageEnhance.Contrast(cinza).enhance(1.08)
        base = ImageOps.colorize(cinza, black=preto, white=branco, mid=medio)
        return _aplicar_grao_jornal(base, semente=semente_grao)

    if tratamento == "desaturado":
        out = ImageEnhance.Color(rgb).enhance(0.28)
        out = ImageEnhance.Contrast(out).enhance(0.90)
        out = out.point(_LUT_BLACK_LIFT_14)
        papel_img = Image.new("RGB", out.size, _PAPEL_RGB[mundo])
        return Image.blend(out, papel_img, 0.25)

    # natural
    out = ImageEnhance.Color(rgb).enhance(0.78)
    return ImageEnhance.Contrast(out).enhance(0.95)


def _pil_para_cairo(
    rgb: Image.Image,
    alpha: Optional[Image.Image],
) -> Tuple[cairo.ImageSurface, bytearray]:
    w, h = rgb.size
    if alpha is None:
        buf = bytearray(rgb.convert("RGB").tobytes("raw", _FMT_RGB24_RAW))
        stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_RGB24, w)
        surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_RGB24, w, h, stride)
        return surf, buf

    r, g, b = rgb.convert("RGB").split()
    a = alpha.convert("L")
    r_pm = ImageChops.multiply(r, a)
    g_pm = ImageChops.multiply(g, a)
    b_pm = ImageChops.multiply(b, a)
    pm = Image.merge("RGBA", (r_pm, g_pm, b_pm, a))
    buf = bytearray(pm.tobytes("raw", _FMT_ARGB32_RAW))
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, w, h, stride)
    return surf, buf


@lru_cache(maxsize=32)
def _carregar_foto_cache(
    caminho_str: str,
    mtime: float,
    mundo: str,
    tratamento: str,
    blur_r: float,
    largura_alvo: int,
    borda_recorte: bool,
) -> Tuple[cairo.ImageSurface, bytearray]:
    """
    Carrega, trata e converte uma foto para cairo.ImageSurface.
    Retorna a tupla (surface, bytearray) para manter o buffer vivo no cache e evitar GC.
    """
    _ = mtime  # Participa da chave do cache para invalidar quando o arquivo mudar
    with Image.open(caminho_str) as raw:
        img = ImageOps.exif_transpose(raw)
        img.load()

    if largura_alvo > 0 and img.width > largura_alvo:
        altura_alvo = max(1, int(round(img.height * (largura_alvo / float(img.width)))))
        img = img.resize((largura_alvo, altura_alvo), Image.Resampling.LANCZOS)

    has_alpha_band = (
        img.mode in ("RGBA", "LA")
        or (img.mode == "P" and "transparency" in img.info)
    )
    alpha: Optional[Image.Image] = None
    if has_alpha_band:
        rgba = img.convert("RGBA")
        cand_a = rgba.getchannel("A")
        min_a, _max_a = cand_a.getextrema()
        rgb = rgba.convert("RGB")
        if min_a < 255:
            alpha = cand_a
    else:
        rgb = img.convert("RGB")

    # Semente determinística ligada ao mundo/tratamento para granulação jornal estável
    semente_grao = 1945 if mundo == "kraft" else 2025
    rgb = _aplicar_tratamento(rgb, mundo, tratamento, semente_grao)

    if blur_r > 0.0:
        filtro_blur = ImageFilter.GaussianBlur(radius=blur_r)
        rgb = rgb.filter(filtro_blur)
        if alpha is not None and not borda_recorte:
            alpha = alpha.filter(filtro_blur)
    elif alpha is not None and not borda_recorte:
        # Micro-suavização anti-recorte duro em recortes PNG sem moldura branca
        alpha = alpha.filter(ImageFilter.GaussianBlur(radius=0.6))

    if borda_recorte:
        pele = _PELE_RGB[mundo]
        pad = 8
        w, h = rgb.size
        w_pad, h_pad = w + 2 * pad, h + 2 * pad

        rgb_pad = Image.new("RGB", (w_pad, h_pad), pele)
        rgb_pad.paste(rgb, (pad, pad))

        if alpha is None:
            alpha_orig = Image.new("L", (w, h), 255)
        else:
            alpha_orig = alpha

        alpha_pad = Image.new("L", (w_pad, h_pad), 0)
        alpha_pad.paste(alpha_orig, (pad, pad))

        dilatada = alpha_pad.filter(ImageFilter.MaxFilter(9))
        dilatada_suave = dilatada.filter(ImageFilter.GaussianBlur(radius=0.7))
        alpha_interna = alpha_pad.filter(ImageFilter.GaussianBlur(radius=0.45))

        papel_base = Image.new("RGBA", (w_pad, h_pad), (*pele, 255))
        papel_base.putalpha(dilatada_suave)

        foto_rgba = rgb_pad.convert("RGBA")
        foto_rgba.putalpha(alpha_interna)

        comp = Image.alpha_composite(papel_base, foto_rgba)
        rgb = comp.convert("RGB")
        alpha = comp.getchannel("A")

    return _pil_para_cairo(rgb, alpha)


def carregar_foto(
    caminho: Path,
    mundo: str,
    tratamento: str = "duotone",
    blur: float = 0.0,
    largura_alvo: int = 1152,
    borda_recorte: bool = False,
) -> cairo.ImageSurface:
    """
    Carrega uma foto via Pillow, aplica tratamento cromático Dual-World,
    blur opcional e contorno de recorte de papel, retornando uma cairo.ImageSurface cacheada.
    """
    p = Path(caminho).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Arquivo de foto não encontrado: {p}")

    mundo_norm = _normalizar_mundo(mundo)
    trat_norm = _normalizar_tratamento(tratamento)
    blur_r = round(max(0.0, float(blur)), 2)
    larg_i = max(16, int(largura_alvo))
    mtime = p.stat().st_mtime

    surf, _buf = _carregar_foto_cache(
        str(p),
        mtime,
        mundo_norm,
        trat_norm,
        blur_r,
        larg_i,
        bool(borda_recorte),
    )
    return surf


def _cor_paleta(
    paleta: Optional[dict],
    chave: str,
    mundo: str,
) -> Tuple[float, float, float]:
    if paleta and chave in paleta:
        c = paleta[chave]
        return (float(c[0]), float(c[1]), float(c[2]))
    padroes = {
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
    return padroes[_normalizar_mundo(mundo)].get(chave, (0.1, 0.1, 0.1))


def _caminho_rasgado(
    ctx: cairo.Context,
    x: float,
    y: float,
    w: float,
    h: float,
    semente: int,
    amplitude: float,
) -> None:
    rng = random.Random(semente)
    passo = max(5.5, min(w, h) / 26.0)
    nx = max(6, int(round(w / passo)))
    ny = max(6, int(round(h / passo)))

    def jitter(t: float, fase: float) -> float:
        onda = math.sin(t * math.pi * 5.0 + fase) * 0.45
        ruido = rng.uniform(-1.0, 1.0)
        return (onda + ruido * 0.75) * amplitude

    pts = []
    # Topo (esquerda -> direita)
    fase_t = rng.uniform(0.0, math.tau)
    for i in range(nx):
        t = i / float(nx)
        pts.append((x + t * w, y + jitter(t, fase_t)))
    # Direita (topo -> base)
    fase_r = rng.uniform(0.0, math.tau)
    for i in range(ny):
        t = i / float(ny)
        pts.append((x + w + jitter(t, fase_r), y + t * h))
    # Base (direita -> esquerda)
    fase_b = rng.uniform(0.0, math.tau)
    for i in range(nx):
        t = i / float(nx)
        pts.append((x + (1.0 - t) * w, y + h + jitter(t, fase_b)))
    # Esquerda (base -> topo)
    fase_l = rng.uniform(0.0, math.tau)
    for i in range(ny):
        t = i / float(ny)
        pts.append((x + jitter(t, fase_l), y + (1.0 - t) * h))

    ctx.new_path()
    ctx.move_to(pts[0][0], pts[0][1])
    for px, py in pts[1:]:
        ctx.line_to(px, py)
    ctx.close_path()


def _caminho_retangulo_arredondado(
    ctx: cairo.Context,
    x: float,
    y: float,
    w: float,
    h: float,
    raio: float,
) -> None:
    r = max(0.0, min(raio, w * 0.5, h * 0.5))
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    ctx.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    ctx.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3.0 * math.pi / 2.0)
    ctx.close_path()


def _pintar_surface_cover(
    ctx: cairo.Context,
    surf: cairo.ImageSurface,
    x: float,
    y: float,
    w: float,
    h: float,
    opacidade: float,
) -> None:
    sw = max(1, surf.get_width())
    sh = max(1, surf.get_height())
    escala = max(w / float(sw), h / float(sh))
    dw = sw * escala
    dh = sh * escala
    ox = x + (w - dw) * 0.5
    oy = y + (h - dh) * 0.5

    ctx.save()
    ctx.translate(ox, oy)
    ctx.scale(escala, escala)
    ctx.set_source_surface(surf, 0.0, 0.0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    if opacidade >= 0.999:
        ctx.paint()
    else:
        ctx.paint_with_alpha(opacidade)
    ctx.restore()


def _desenhar_fita_adesiva(
    ctx: cairo.Context,
    cx: float,
    cy: float,
    largura_fita: float,
    altura_fita: float,
    cor_ouro: Tuple[float, float, float],
    cor_pele: Tuple[float, float, float],
    opacidade: float,
    semente: int,
) -> None:
    rng = random.Random(semente + 777)
    ang = rng.uniform(-0.14, 0.14)
    cor_fita = (
        cor_ouro[0] * 0.45 + cor_pele[0] * 0.55,
        cor_ouro[1] * 0.45 + cor_pele[1] * 0.55,
        cor_ouro[2] * 0.45 + cor_pele[2] * 0.55,
    )
    hw = largura_fita * 0.5
    hh = altura_fita * 0.5

    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(ang)
    ctx.new_path()
    # Borda esquerda levemente picotada
    ctx.move_to(-hw + rng.uniform(-1.5, 1.5), -hh)
    ctx.line_to(hw + rng.uniform(-1.5, 1.5), -hh)
    for k in range(1, 5):
        ty = -hh + (k / 5.0) * altura_fita
        ctx.line_to(hw + rng.uniform(-1.8, 1.2), ty)
    ctx.line_to(hw + rng.uniform(-1.5, 1.5), hh)
    ctx.line_to(-hw + rng.uniform(-1.5, 1.5), hh)
    for k in range(4, 0, -1):
        ty = -hh + (k / 5.0) * altura_fita
        ctx.line_to(-hw + rng.uniform(-1.2, 1.8), ty)
    ctx.close_path()

    ctx.set_source_rgba(*cor_fita, 0.48 * opacidade)
    ctx.fill_preserve()
    ctx.set_source_rgba(cor_ouro[0] * 0.65, cor_ouro[1] * 0.65, cor_ouro[2] * 0.65, 0.25 * opacidade)
    ctx.set_line_width(0.8)
    ctx.stroke()
    ctx.restore()


def _calcular_largura_alvo(largura: float, moldura: str, ancorado_base: bool) -> int:
    if moldura == "cheia" and not ancorado_base:
        alvo = int(round(largura * 1.2))
        return max(256, min(1920, max(1152, alvo)))
    alvo = int(round(largura * 2.0))
    # Quantiza em múltiplos de 64 para maximizar reaproveitamento do lru_cache
    alvo_q = ((alvo + 63) // 64) * 64
    return max(256, min(1152, alvo_q))


def desenhar_foto_camada(
    ctx: cairo.Context,
    caminho: Path,
    mundo: str,
    paleta: dict,
    *,
    tratamento: str = "duotone",
    blur: float = 0.0,
    opacidade: float = 1.0,
    moldura: str = "cheia",
    largura: float = 960.0,
    altura: float = 540.0,
    rotulo: str = "",
    sombra: bool = False,
    semente: int = 42,
    ancorado_base: bool = False,
) -> None:
    """
    Desenha uma foto tratada em PyCairo com moldura editorial ('cheia', 'rasgada',
    'polaroid', 'recorte').

    - ancorado_base=False: centraliza em (0, 0) preenchendo (largura, altura).
    - ancorado_base=True: ancora base-centro em (0, 0) crescendo para -Y com largura alvo.
    """
    op = max(0.0, min(1.0, float(opacidade)))
    if op <= 0.001:
        return

    mundo_norm = _normalizar_mundo(mundo)
    trat_norm = _normalizar_tratamento(tratamento)
    mold_norm = _normalizar_moldura(moldura)

    largura_alvo = _calcular_largura_alvo(largura, mold_norm, ancorado_base)
    surf = carregar_foto(
        Path(caminho),
        mundo_norm,
        tratamento=trat_norm,
        blur=blur,
        largura_alvo=largura_alvo,
        borda_recorte=(mold_norm == "recorte"),
    )

    sw = max(1.0, float(surf.get_width()))
    sh = max(1.0, float(surf.get_height()))
    aspecto = sh / sw

    pele = _cor_paleta(paleta, "pele", mundo_norm)
    tinta = _cor_paleta(paleta, "tinta", mundo_norm)
    cor_sombra = _cor_paleta(paleta, "sombra", mundo_norm)
    ouro = _cor_paleta(paleta, "ouro", mundo_norm)

    if mold_norm == "cheia":
        if ancorado_base:
            dw = float(largura)
            dh = dw * aspecto
            x0 = -dw * 0.5
            y0 = -dh
        else:
            # Overscan 1.14x para absorver pan/zoom da paralaxe sem bordas vazias
            dw = float(largura) * 1.14
            dh = float(altura) * 1.14
            x0 = -dw * 0.5
            y0 = -dh * 0.5

        ctx.save()
        if sombra:
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_MULTIPLY)
            ctx.set_source_rgba(*cor_sombra, 0.24 * op)
            ctx.rectangle(x0 + 5.0, y0 + 7.0, dw, dh)
            ctx.fill()
            ctx.restore()
        ctx.rectangle(x0, y0, dw, dh)
        ctx.clip()
        _pintar_surface_cover(ctx, surf, x0, y0, dw, dh, op)
        ctx.restore()
        return

    if mold_norm == "recorte":
        if ancorado_base:
            dw = float(largura)
            dh = dw * aspecto
            x0 = -dw * 0.5
            y0 = -dh
        else:
            escala_fit = min(float(largura) / sw, float(altura) / sh)
            dw = sw * escala_fit
            dh = sh * escala_fit
            x0 = -dw * 0.5
            y0 = -dh * 0.5

        sx = dw / sw
        sy = dh / sh

        ctx.save()
        # Sombra projetada usando o canal alfa exato da superfície recortada
        s_alpha = (0.28 if sombra else 0.16) * op
        if s_alpha > 0.005:
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_MULTIPLY)
            for off_x, off_y, peso in ((4.5, 6.5, 0.65), (7.5, 10.0, 0.35)):
                ctx.save()
                ctx.translate(x0 + off_x, y0 + off_y)
                ctx.scale(sx, sy)
                ctx.set_source_rgba(*cor_sombra, s_alpha * peso)
                ctx.mask_surface(surf, 0.0, 0.0)
                ctx.restore()
            ctx.restore()

        ctx.translate(x0, y0)
        ctx.scale(sx, sy)
        ctx.set_source_surface(surf, 0.0, 0.0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        if op >= 0.999:
            ctx.paint()
        else:
            ctx.paint_with_alpha(op)
        ctx.restore()
        return

    if mold_norm == "rasgada":
        if ancorado_base:
            margem = max(4.0, float(largura) * 0.024)
            pw = max(16.0, float(largura) - 2.0 * margem)
            ph = pw * aspecto
            ow = pw + 2.0 * margem
            oh = ph + 2.0 * margem
            ox0 = -ow * 0.5
            oy0 = -oh
        else:
            escala_fit = min(float(largura) / sw, float(altura) / sh)
            ow = sw * escala_fit
            oh = sh * escala_fit
            margem = max(4.0, min(ow, oh) * 0.026)
            pw = max(16.0, ow - 2.0 * margem)
            ph = max(16.0, oh - 2.0 * margem)
            ox0 = -ow * 0.5
            oy0 = -oh * 0.5

        px0 = ox0 + margem
        py0 = oy0 + margem
        amp = max(2.2, min(ow, oh) * 0.015)

        ctx.save()
        # 1. Sombra em OPERATOR_MULTIPLY sob o papel rasgado
        s_alpha = (0.30 if sombra else 0.18) * op
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ctx.translate(4.5, 6.5)
        _caminho_rasgado(ctx, ox0, oy0, ow, oh, semente, amp)
        ctx.set_source_rgba(*cor_sombra, s_alpha)
        ctx.fill()
        ctx.restore()

        # 2. Margem de papel rasgado na cor pele
        _caminho_rasgado(ctx, ox0, oy0, ow, oh, semente, amp)
        ctx.set_source_rgba(*pele, op)
        ctx.fill_preserve()
        ctx.set_source_rgba(*tinta, 0.22 * op)
        ctx.set_line_width(0.9)
        ctx.stroke()

        # 3. Foto recortada internamente com serrilhado orgânico
        ctx.save()
        _caminho_rasgado(ctx, px0, py0, pw, ph, semente + 101, amp * 0.65)
        ctx.clip()
        _pintar_surface_cover(ctx, surf, px0, py0, pw, ph, op)
        ctx.restore()

        ctx.restore()
        return

    # mold_norm == "polaroid"
    if ancorado_base:
        cw = float(largura)
        borda = max(7.0, cw * 0.048)
        base_inf = max(24.0, cw * (0.165 if rotulo else 0.135))
        pw = max(16.0, cw - 2.0 * borda)
        ph = pw * aspecto
        ch = borda + ph + base_inf
        cx0 = -cw * 0.5
        cy0 = -ch
    else:
        fator_borda = 0.048
        fator_base = 0.165 if rotulo else 0.135
        # Ajusta o cartão inteiro dentro de (largura, altura) preservando proporção da foto
        # ch = cw * (fator_borda + (1 - 2*fator_borda)*aspecto + fator_base)
        razao_card = fator_borda + (1.0 - 2.0 * fator_borda) * aspecto + fator_base
        cw = min(float(largura), float(altura) / max(0.2, razao_card))
        borda = max(7.0, cw * fator_borda)
        base_inf = max(24.0, cw * fator_base)
        pw = max(16.0, cw - 2.0 * borda)
        ph = pw * aspecto
        ch = borda + ph + base_inf
        cx0 = -cw * 0.5
        cy0 = -ch * 0.5

    px0 = cx0 + borda
    py0 = cy0 + borda

    ctx.save()
    # 1. Sombra suave em 2 passes em OPERATOR_MULTIPLY
    s_alpha = (0.30 if sombra else 0.18) * op
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    for off_x, off_y, peso in ((4.5, 6.5, 0.65), (8.0, 11.0, 0.35)):
        _caminho_retangulo_arredondado(ctx, cx0 + off_x, cy0 + off_y, cw, ch, 2.5)
        ctx.set_source_rgba(*cor_sombra, s_alpha * peso)
        ctx.fill()
    ctx.restore()

    # 2. Cartão Polaroid em papel 'pele'
    _caminho_retangulo_arredondado(ctx, cx0, cy0, cw, ch, 2.5)
    ctx.set_source_rgba(*pele, op)
    ctx.fill_preserve()
    ctx.set_source_rgba(*tinta, 0.24 * op)
    ctx.set_line_width(1.0)
    ctx.stroke()

    # 3. Fotografia interna
    ctx.save()
    ctx.rectangle(px0, py0, pw, ph)
    ctx.clip()
    _pintar_surface_cover(ctx, surf, px0, py0, pw, ph, op)
    ctx.restore()

    ctx.rectangle(px0, py0, pw, ph)
    ctx.set_source_rgba(*tinta, 0.25 * op)
    ctx.set_line_width(0.85)
    ctx.stroke()

    # 4. Rótulo manuscrito/editorial na base larga
    if rotulo:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        tam = max(9.5, min(19.0, base_inf * 0.42))
        ctx.set_font_size(tam)
        ext = ctx.text_extents(rotulo)
        if ext.width > pw * 0.94 and ext.width > 0:
            tam = max(7.5, tam * ((pw * 0.94) / ext.width))
            ctx.set_font_size(tam)
            ext = ctx.text_extents(rotulo)
        tx = (cx0 + cw * 0.5) - (ext.width * 0.5 + ext.x_bearing)
        ty = (py0 + ph + base_inf * 0.54) - (ext.height * 0.5 + ext.y_bearing)
        ctx.move_to(tx, ty)
        ctx.set_source_rgba(*tinta, 0.88 * op)
        ctx.show_text(rotulo)
        ctx.restore()

    # 5. Fita adesiva sutil no topo
    _desenhar_fita_adesiva(
        ctx,
        cx=cx0 + cw * 0.5,
        cy=cy0 + 1.5,
        largura_fita=max(36.0, cw * 0.24),
        altura_fita=max(11.0, borda * 1.15),
        cor_ouro=ouro,
        cor_pele=pele,
        opacidade=op,
        semente=semente,
    )
    ctx.restore()


def desenhar_vinheta(
    ctx: cairo.Context,
    paleta: dict,
    intensidade: float = 0.25,
    largura: float = 960.0,
    altura: float = 540.0,
) -> None:
    """Desenha uma vinheta radial em OPERATOR_MULTIPLY com paleta['tinta']."""
    val = max(0.0, min(1.0, float(intensidade)))
    if val <= 0.001:
        return

    tinta = _cor_paleta(paleta, "tinta", "creme")
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_MULTIPLY)

    grad = cairo.RadialGradient(0.0, 0.0, 0.45, 0.0, 0.0, 1.42)
    grad.add_color_stop_rgba(0.0, *tinta, 0.0)
    grad.add_color_stop_rgba(0.65, *tinta, val * 0.35)
    grad.add_color_stop_rgba(1.0, *tinta, val)

    mat = cairo.Matrix()
    mat.scale(2.0 / max(1.0, float(largura)), 2.0 / max(1.0, float(altura)))
    mat.translate(-float(largura) * 0.5, -float(altura) * 0.5)
    grad.set_matrix(mat)

    ctx.set_source(grad)
    ctx.rectangle(0.0, 0.0, float(largura), float(altura))
    ctx.fill()
    ctx.restore()
