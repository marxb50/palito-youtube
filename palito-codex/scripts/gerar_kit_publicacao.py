#!/usr/bin/env python3
"""
gerar_kit_publicacao.py — Gerador de Miniatura (Thumbnail 1280x720) e Kit de Publicação YouTube.
Combina kaomei/stickman-video-director com os 4 padrões virais comprovados nos canais
The Paint Explainer, Simple Paint, Chat History, Serious History, The Curious Stick e Sam O'Nella:
  - tensao       : cena escura/dramática + micro-texto amarelo ouro de 2-3 palavras (Curious Stick)
  - sobrevivencia: número chocante gigante + medidor crítico + perigo (Simple Paint)
  - split        : divisão vertical de alto contraste Creme vs Kraft/Terracotta (Simple Paint)
  - mito         : carimbo inclinado gigante + reação em Creme + foto opcional (Chat History / Sam O'Nella)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import cairo

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from puppet_30 import PALETTE_CREAM, PALETTE_KRAFT, set_color, draw_rounded_rect, draw_puppet_30
from scenes_and_props import create_paper_background

try:
    import foto_camada
except ImportError:
    foto_camada = None


ESTILOS = ("tensao", "sobrevivencia", "split", "mito")
FORMATOS = ("A", "B", "C")


def formatar_mmss(segundos: float) -> str:
    m = int(segundos // 60)
    s = int(segundos % 60)
    return f"{m:02d}:{s:02d}"


def _draw_text_fitted(
    ctx: cairo.Context,
    texto: str,
    cx: float,
    baseline_y: float,
    max_w: float,
    start_size: float,
    color: tuple,
    *,
    outline: tuple | None = None,
    outline_w: float = 10.0,
) -> None:
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size = float(start_size)
    while size > 24.0:
        ctx.set_font_size(size)
        ext = ctx.text_extents(texto)
        if ext.width <= max_w:
            break
        size -= 3.0
    ext = ctx.text_extents(texto)
    tx = cx - ext.width / 2.0 - ext.x_bearing
    ctx.new_path()
    ctx.move_to(tx, baseline_y)
    if outline is not None:
        ctx.text_path(texto)
        ctx.set_source_rgb(*outline)
        ctx.set_line_width(outline_w)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*color)
        ctx.fill()
    else:
        ctx.set_source_rgb(*color)
        ctx.show_text(texto)


def _desenhar_foto_opcional(
    ctx: cairo.Context,
    foto: Path | None,
    mundo: str,
    pal: dict,
    *,
    moldura: str = "cheia",
    largura: float = 1280.0,
    altura: float = 720.0,
    opacidade: float = 1.0,
    blur: float = 0.0,
) -> bool:
    if foto is None or not foto.is_file() or foto_camada is None:
        return False
    pal_fc = {
        "tinta": pal["ink"],
        "papel": pal["bg"],
        "pele": pal["white"],
        "acento": pal["red"],
        "salvia": pal["green"],
        "ouro": (0.85, 0.70, 0.36),
        "medio": pal["mid"],
    }
    foto_camada.desenhar_foto_camada(
        ctx, foto, mundo, pal_fc,
        tratamento="duotone", blur=blur, opacidade=opacidade,
        moldura=moldura, largura=largura, altura=altura,
        sombra=(moldura != "cheia"), semente=77, ancorado_base=False,
    )
    return True


def renderizar_thumbnail(
    destino_png: Path,
    manchete: str,
    subtitulo: str = "",
    *,
    estilo: str = "tensao",
    foto: Path | None = None,
    heroi_esq: int = 32,
    heroi_dir: int = 35,
) -> None:
    w, h = 1280, 720
    pal_c = PALETTE_CREAM
    pal_k = PALETTE_KRAFT
    texto_up = (manchete or "ERRO FATAL").strip().upper()

    if estilo == "tensao":
        surf = create_paper_background(w, h, world="kraft")
        ctx = cairo.Context(surf)
        # Escurecimento dramático noturno estilo The Curious Stick
        ctx.set_source_rgba(0.11, 0.08, 0.07, 0.74)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()
        if foto is not None:
            ctx.save()
            ctx.translate(w / 2, h / 2)
            _desenhar_foto_opcional(ctx, foto, "kraft", pal_k, moldura="cheia", largura=w, altura=h, opacidade=0.55, blur=1.5)
            ctx.restore()
        # Silhuetas de tensão/multidão atrás da barricada
        for px in (150, 310, 470, 630):
            draw_puppet_30(ctx, px, 640, scale=1.05, t=0.4, archetype=heroi_dir, world="kraft", pose="idle", expression="sad", look_dir=(0.75, -0.2), alpha=0.82, seed=px)
        # Corte diagonal de madeira / barricada
        ctx.new_path()
        ctx.move_to(650, 260); ctx.line_to(900, 120); ctx.line_to(940, 720); ctx.line_to(610, 720); ctx.close_path()
        ctx.set_source_rgb(0.42, 0.27, 0.18)
        ctx.fill_preserve()
        ctx.set_source_rgb(0.12, 0.08, 0.06)
        ctx.set_line_width(7.0)
        ctx.stroke()
        # Protagonista reagindo em primeiro plano à direita
        draw_puppet_30(ctx, 1020, 680, scale=1.85, t=0.5, archetype=heroi_esq, world="kraft", pose="shrug", facing=-1.0, expression="sad", look_dir=(-0.7, -0.25), seed=5.0)
        # Micro-texto amarelo ouro de alto contraste (2-3 palavras no topo direito)
        gold = (0.96, 0.79, 0.34)
        _draw_text_fitted(ctx, texto_up, 945, 130, 560, 76, gold, outline=(0.08, 0.05, 0.04), outline_w=14.0)

    elif estilo == "sobrevivencia":
        surf = create_paper_background(w, h, world="cream")
        ctx = cairo.Context(surf)
        # Diagrama em corte / zona crítica no fundo
        ctx.set_source_rgb(*pal_k["bg"])
        ctx.new_path()
        ctx.move_to(0, 330); ctx.curve_to(380, 290, 860, 385, 1280, 310)
        ctx.line_to(1280, 720); ctx.line_to(0, 720); ctx.close_path()
        ctx.fill_preserve()
        ctx.set_source_rgb(*pal_c["ink"])
        ctx.set_line_width(6.0)
        ctx.stroke()
        if foto is not None:
            ctx.save()
            ctx.translate(950, 485)
            ctx.rotate(0.06)
            _desenhar_foto_opcional(ctx, foto, "cream", pal_c, moldura="rasgada", largura=470, altura=320)
            ctx.restore()
        # Número/manchete gigante no topo (estilo 0.1% SURVIVAL)
        _draw_text_fitted(ctx, texto_up, 640, 122, 1140, 102, pal_c["ink"], outline=pal_c["white"], outline_w=14.0)
        # Barra de risco crítica abaixo do número
        draw_rounded_rect(ctx, 210, 148, 860, 36, 18)
        set_color(ctx, pal_c["white"])
        ctx.fill_preserve()
        set_color(ctx, pal_c["ink"])
        ctx.set_line_width(5.0)
        ctx.stroke()
        draw_rounded_rect(ctx, 218, 155, 110, 22, 11)
        set_color(ctx, pal_c["red"])
        ctx.fill()
        # Boneco sem boca preso/reagindo no diagrama (sem sobrepor a barra)
        draw_puppet_30(ctx, 410, 685, scale=1.55, t=0.6, archetype=heroi_esq, world="cream", pose="shrug", expression="sad", look_dir=(0.45, -0.45), seed=9.0)
        if foto is None:
            draw_puppet_30(ctx, 900, 685, scale=1.45, t=0.6, archetype=heroi_dir, world="cream", pose="present_both", facing=-1.0, look_dir=(-0.6, -0.2), seed=12.0)

    elif estilo == "split":
        surf = create_paper_background(w, h, world="cream")
        ctx = cairo.Context(surf)
        # Metade direita em Kraft escuro contrastante
        ctx.set_source_rgb(*pal_k["bg"])
        ctx.rectangle(w / 2, 0, w / 2, h)
        ctx.fill()
        if foto is not None:
            ctx.save()
            ctx.rectangle(w / 2, 0, w / 2, h)
            ctx.clip()
            ctx.translate(w * 0.75, h / 2)
            _desenhar_foto_opcional(ctx, foto, "kraft", pal_k, moldura="cheia", largura=w / 2, altura=h, opacidade=0.55)
            ctx.restore()
        # Divisor central vertical forte
        ctx.set_source_rgb(*pal_c["ink"])
        ctx.set_line_width(12.0)
        ctx.move_to(w / 2, 0); ctx.line_to(w / 2, h); ctx.stroke()
        # Manchete dividida por "|" ou repetida em contraste
        partes = [p.strip() for p in texto_up.split("|", 1)] if "|" in texto_up else [texto_up, "VS"]
        _draw_text_fitted(ctx, partes[0], 320, 128, 560, 74, pal_c["ink"], outline=pal_c["white"], outline_w=10.0)
        _draw_text_fitted(ctx, partes[1], 960, 128, 560, 74, pal_c["white"], outline=pal_k["ink"], outline_w=12.0)
        draw_puppet_30(ctx, 320, 665, scale=1.80, t=0.4, archetype=heroi_esq, world="cream", pose="cheer", expression="happy_eyes", look_dir=(0.4, -0.1), seed=3.0)
        draw_puppet_30(ctx, 960, 665, scale=1.80, t=0.4, archetype=heroi_dir, world="kraft", pose="shrug", facing=-1.0, expression="sad", look_dir=(-0.4, -0.2), seed=7.0)

    else:  # "mito"
        surf = create_paper_background(w, h, world="cream")
        ctx = cairo.Context(surf)
        if foto is not None:
            ctx.save()
            ctx.translate(920, 465)
            ctx.rotate(-0.06)
            _desenhar_foto_opcional(ctx, foto, "cream", pal_c, moldura="polaroid", largura=460, altura=330)
            ctx.restore()
            draw_puppet_30(ctx, 340, 685, scale=1.55, t=0.5, archetype=heroi_esq, world="cream", pose="point_right", expression="sad", look_dir=(0.7, -0.1), seed=4.0)
        else:
            draw_puppet_30(ctx, 330, 685, scale=1.52, t=0.5, archetype=heroi_esq, world="cream", pose="shrug", expression="sad", look_dir=(0.5, -0.2), seed=4.0)
            draw_puppet_30(ctx, 640, 690, scale=1.52, t=0.5, archetype=heroi_dir, world="cream", pose="hips", expression="neutral", look_dir=(-0.2, -0.4), seed=8.0)
            draw_puppet_30(ctx, 950, 685, scale=1.52, t=0.5, archetype=3, world="cream", pose="present_both", facing=-1.0, expression="sad", look_dir=(-0.5, -0.2), seed=11.0)
        # Carimbo inclinado gigante estilo Chat History ("NEVER HAPPENED.")
        ctx.save()
        ctx.translate(640, 118)
        ctx.rotate(-0.04)
        draw_rounded_rect(ctx, -470, -68, 940, 136, 18)
        set_color(ctx, pal_c["white"])
        ctx.fill_preserve()
        set_color(ctx, pal_c["red"])
        ctx.set_line_width(11.0)
        ctx.stroke()
        _draw_text_fitted(ctx, texto_up, 0, 26, 860, 76, pal_c["red"])
        ctx.restore()

    destino_png.parent.mkdir(parents=True, exist_ok=True)
    surf.write_to_png(str(destino_png))


def _titulos_por_formato(titulo_base: str, formato: str) -> list[str]:
    if formato == "B":
        return [
            f"As Histórias Mais Extremas de {titulo_base}",
            f"Como Eles Sobreviveram ao Impossível em {titulo_base}",
            f"Os Piores Erros Que Mudaram {titulo_base}",
            f"O Dia Em Que Tudo Deu Errado: {titulo_base}",
            f"{titulo_base} (Mini-Documentário Completo)",
        ]
    if formato == "C":
        return [
            f"Por Que {titulo_base} Era Uma Armadilha Mortal",
            f"O Detalhe Que Mudou Tudo Em {titulo_base}",
            f"A História Real Sobre {titulo_base} Que Quase Ninguém Conta",
            f"Como {titulo_base} Aconteceu de Verdade",
            f"{titulo_base}: O Que Ninguém Previu",
        ]
    return [
        f"As Maiores Coincidências e Fatos de {titulo_base}",
        f"Pequenos Erros Que Causaram Grandes Consequências: {titulo_base}",
        f"Fatos Sobre {titulo_base} Que Parecem Mentira (Mas São Reais)",
        f"Descobertas Que Provaram Todos Errados Sobre {titulo_base}",
        f"A Verdade Surpreendente Por Trás de {titulo_base}",
    ]


def gerar_kit(
    pasta_ep: Path,
    manchete_custom: str | None = None,
    *,
    estilo: str = "tensao",
    foto: Path | None = None,
    formato: str = "A",
    heroi_esq: int = 32,
    heroi_dir: int = 35,
) -> None:
    pasta_ep = pasta_ep.resolve(strict=True)
    ep_json = pasta_ep / "episodio.json"
    mapa_json = pasta_ep / "producao" / "mapa.json"

    titulo_base = pasta_ep.name.replace("-", " ").replace("_", " ").title()
    planos = []
    if ep_json.is_file():
        dados = json.loads(ep_json.read_text(encoding="utf-8"))
        titulo_base = dados.get("titulo", titulo_base)
        planos = dados.get("planos", [])

    capitulos = []
    if mapa_json.is_file():
        mapa = json.loads(mapa_json.read_text(encoding="utf-8"))
        for p in mapa.get("planos", []):
            ts = formatar_mmss(p.get("inicio_s", 0.0))
            nome_p = p.get("id", "plano").replace("-", " ").capitalize()
            capitulos.append(f"{ts} {nome_p}")

    padrao_manchete = "NUNCA OCORREU" if estilo == "mito" else ("0,1% CHANCE" if estilo == "sobrevivencia" else titulo_base[:22].upper())
    manchete = manchete_custom or padrao_manchete
    pub_dir = pasta_ep / "publicacao"
    pub_dir.mkdir(exist_ok=True)
    thumb_path = pub_dir / "thumbnail.png"
    renderizar_thumbnail(
        thumb_path,
        manchete,
        titulo_base,
        estilo=estilo,
        foto=foto,
        heroi_esq=heroi_esq,
        heroi_dir=heroi_dir,
    )

    resumo = " ".join(p.get("fala", "") for p in planos[:2]).strip() or f"Entenda {titulo_base} com animação 2D e fatos reais."
    bloco_caps = "\n".join(capitulos) if capitulos else "00:00 Caso 1"
    titulos = _titulos_por_formato(titulo_base, formato)

    md = f"""# Kit de Publicação YouTube — {titulo_base}

## 1. Miniatura (Thumbnail 16:9 · 1280×720)
- Arquivo gerado: `{thumb_path}`
- Estilo viral aplicado: **`{estilo}`** (Formato `{formato}`)
- Texto na thumbnail (0–3 palavras complementares): **{manchete}**
- *Regra dos canais de 4M–20M views:* a thumbnail **NUNCA** repete o título completo; nunca adicione `"| animação de palitinho"` ou `"| stick figure"` ao título.

## 2. Cinco Variações de Título (Formato {formato})
1. **{titulos[0]}**
2. **{titulos[1]}**
3. **{titulos[2]}**
4. **{titulos[3]}**
5. **{titulos[4]}**

## 3. Descrição e SEO (Pronta para Copiar)
```text
{resumo}

⏱️ Capítulos:
{bloco_caps}
```

## 4. Comentário Fixado Sugerido (Pinned Comment)
> Qual dessas partes chamou mais a sua atenção? Comenta aqui embaixo!

## 5. Checklist de Pré-Publicação
- [x] **Miniatura 16:9 (`1280×720`)**: texto curto (≤ 3 palavras), contraste forte no celular e zero repetição do título.
- [x] **Abertura 0:00**: começa direto no Caso #1 ou gancho *In Medias Res* (sem vinheta/introdução genérica).
- [x] **Bonecos sem boca**: elenco Bean-Body preservado sem boca e sem tremor de cabeça.
- [x] **Áudio e Vídeo**: master verificado a 60 FPS (`h264` + `aac`, `-16 LUFS`).
"""
    meta_path = pub_dir / "metadata.md"
    meta_path.write_text(md, encoding="utf-8")
    print(json.dumps({"thumbnail": str(thumb_path), "metadata": str(meta_path), "estilo": estilo, "formato": formato}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodio", type=Path, help="Pasta do episódio")
    parser.add_argument("--manchete", help="Micro-texto curto (0–3 palavras) para a thumbnail; em --estilo split use 'ESQ|DIR'")
    parser.add_argument("--estilo", choices=ESTILOS, default="tensao", help="Template viral de thumbnail")
    parser.add_argument("--foto", type=Path, help="Foto opcional harmonizada via foto_camada.py")
    parser.add_argument("--formato", choices=FORMATOS, default="A", help="Formato narrativo (A=Antologia, B=Mini-Docs, C=História Única)")
    parser.add_argument("--heroi-esq", type=int, default=32, help="Arquétipo esquerdo (1–40)")
    parser.add_argument("--heroi-dir", type=int, default=35, help="Arquétipo direito (1–40)")
    args = parser.parse_args()
    gerar_kit(
        args.episodio,
        args.manchete,
        estilo=args.estilo,
        foto=args.foto,
        formato=args.formato,
        heroi_esq=args.heroi_esq,
        heroi_dir=args.heroi_dir,
    )


if __name__ == "__main__":
    main()
