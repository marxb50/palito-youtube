#!/usr/bin/env python3
"""
compor_video_misto.py — Compositor 1080p 60 FPS para misturar vídeos reais ou
vídeos gerados por IA (.mp4/.mov/.webm) + textura de papel + color grading +
personagem palito Bean-Body sem boca em PyCairo ARGB32 (zero chroma-key).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import cairo

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from puppet_30 import PALETTE_CREAM, PALETTE_KRAFT, draw_puppet_30, draw_rounded_rect, set_color

W, H = 1920, 1080
FPS = 60

MODOS = ("cheio", "janela", "split")
TRATAMENTOS = ("desaturado", "duotone", "cinema", "natural")
POSICOES = ("canto_dir", "canto_esq", "centro")


def _duracao_video(video_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        text=True,
    ).strip()
    return max(0.5, float(out))


def _tem_audio(media_path: Path) -> bool:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=index",
            "-of",
            "csv=p=0",
            str(media_path),
        ],
        text=True,
    ).strip()
    return bool(out)


def _gerar_textura_papel_png(dest: Path, mundo: str) -> None:
    """Gera textura base clara (1920x1080) com fibras suaves para blend multiply no FFmpeg."""
    pal = PALETTE_CREAM if mundo == "creme" else PALETTE_KRAFT
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if mundo == "creme":
        ctx.set_source_rgb(0.975, 0.960, 0.920)
    else:
        ctx.set_source_rgb(0.895, 0.855, 0.795)
    ctx.paint()

    # Vinheta sutil nas bordas
    pat = cairo.RadialGradient(W * 0.5, H * 0.5, H * 0.25, W * 0.5, H * 0.5, W * 0.72)
    pat.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.0)
    pat.add_color_stop_rgba(1.0, pal["ink"][0], pal["ink"][1], pal["ink"][2], 0.22)
    ctx.set_source(pat)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    rng = random.Random(42 if mundo == "creme" else 84)
    for _ in range(1100):
        x = rng.uniform(0, W)
        y = rng.uniform(0, H)
        length = rng.uniform(3, 15)
        ang = rng.uniform(0, math.pi)
        ctx.set_source_rgba(pal["ink"][0], pal["ink"][1], pal["ink"][2], rng.uniform(0.03, 0.08))
        ctx.set_line_width(rng.uniform(0.8, 1.8))
        ctx.new_path()
        ctx.move_to(x, y)
        ctx.line_to(x + math.cos(ang) * length, y + math.sin(ang) * length)
        ctx.stroke()

    surf.write_to_png(str(dest))


def _filtro_cor(tratamento: str, mundo: str) -> str:
    if tratamento == "natural":
        return "eq=contrast=1.02:saturation=0.95"
    if tratamento == "cinema":
        if mundo == "creme":
            return "eq=contrast=1.08:saturation=0.72:brightness=0.02,colorbalance=rs=-0.04:bs=0.05,noise=alls=4:allf=t"
        return "eq=contrast=1.08:saturation=0.72:brightness=0.01,colorbalance=rs=0.06:gs=0.02:bs=-0.06,noise=alls=4:allf=t"
    if tratamento == "duotone":
        if mundo == "creme":
            return (
                "format=gray,eq=contrast=1.12:brightness=0.04,"
                "format=rgb24,colorbalance=rs=-0.16:gs=0.05:bs=0.14:rm=-0.12:gm=0.04:bm=0.10"
            )
        return (
            "format=gray,eq=contrast=1.12:brightness=0.03,"
            "format=rgb24,colorbalance=rs=0.16:gs=0.05:bs=-0.14:rm=0.12:gm=0.03:bm=-0.12"
        )
    # "desaturado" (padrão)
    if mundo == "creme":
        return "eq=contrast=1.04:saturation=0.45:brightness=0.03,colorbalance=rs=-0.05:bs=0.06,noise=alls=3:allf=t"
    return "eq=contrast=1.04:saturation=0.45:brightness=0.02,colorbalance=rs=0.07:gs=0.02:bs=-0.07,noise=alls=3:allf=t"


def _draw_text(
    ctx: cairo.Context,
    texto: str,
    x: float,
    y: float,
    size: float,
    color: tuple,
    *,
    bold: bool = True,
    align: str = "center",
) -> None:
    ctx.save()
    ctx.select_font_face(
        "DejaVu Sans",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    ctx.set_font_size(size)
    ext = ctx.text_extents(texto)
    if align == "center":
        tx = x - ext.width / 2.0 - ext.x_bearing
    elif align == "right":
        tx = x - ext.width - ext.x_bearing
    else:
        tx = x
    ctx.set_source_rgb(*color)
    ctx.move_to(tx, y)
    ctx.show_text(texto)
    ctx.restore()


def _desenhar_fundo_papel_com_recorte(
    ctx: cairo.Context,
    pal: dict,
    rx: float,
    ry: float,
    rw: float,
    rh: float,
) -> None:
    """Pinta papel sólido, desenha sombra da moldura e abre janela transparente via OPERATOR_CLEAR."""
    # Papel completo opaco
    ctx.set_operator(cairo.OPERATOR_SOURCE)
    ctx.set_source_rgb(*pal["bg"])
    ctx.rectangle(0, 0, W, H)
    ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)

    # Sombra projetada da janela editorial
    ctx.save()
    draw_rounded_rect(ctx, rx + 14, ry + 16, rw, rh, 14)
    ctx.set_source_rgba(pal["ink"][0], pal["ink"][1], pal["ink"][2], 0.24)
    ctx.fill()
    ctx.restore()

    # Moldura clara em volta da janela
    draw_rounded_rect(ctx, rx - 14, ry - 14, rw + 28, rh + 28, 16)
    set_color(ctx, pal["white"])
    ctx.fill_preserve()
    set_color(ctx, pal["ink"])
    ctx.set_line_width(5.5)
    ctx.stroke()

    # Recorte exato transparente para o vídeo aparecer por baixo
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.rectangle(rx, ry, rw, rh)
    ctx.fill()
    ctx.restore()

    # Contorno interno limpo da janela
    ctx.new_path()
    ctx.rectangle(rx, ry, rw, rh)
    set_color(ctx, pal["ink"])
    ctx.set_line_width(4.5)
    ctx.stroke()


def _desenhar_quadro_overlay(
    ctx: cairo.Context,
    t: float,
    *,
    mundo: str,
    modo: str,
    ator: str,
    pose: str,
    expressao: str,
    posicao: str,
    selo: str | None,
    rotulo: str | None,
) -> None:
    pal = PALETTE_CREAM if mundo == "creme" else PALETTE_KRAFT
    world_str = "cream" if mundo == "creme" else "kraft"

    # Limpa o frame em transparência total
    ctx.set_operator(cairo.OPERATOR_SOURCE)
    ctx.set_source_rgba(0.0, 0.0, 0.0, 0.0)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)

    if modo == "janela":
        rx, ry, rw, rh = 680.0, 150.0, 1120.0, 630.0
        _desenhar_fundo_papel_com_recorte(ctx, pal, rx, ry, rw, rh)
        if rotulo:
            draw_rounded_rect(ctx, rx, ry + rh + 28, 520, 62, 12)
            set_color(ctx, pal["white"])
            ctx.fill_preserve()
            set_color(ctx, pal["ink"])
            ctx.set_line_width(4.0)
            ctx.stroke()
            _draw_text(ctx, rotulo, rx + 260, ry + rh + 68, 28, pal["ink"])
        ax, ay, ascale, afacing = 360.0, 910.0, 1.48, 1.0
        look = (0.65, -0.15)
    elif modo == "split":
        # Metade esquerda papel sólido; metade direita janela transparente
        ctx.set_operator(cairo.OPERATOR_SOURCE)
        ctx.set_source_rgb(*pal["bg"])
        ctx.rectangle(0, 0, 960, H)
        ctx.fill()
        ctx.set_operator(cairo.OPERATOR_OVER)
        ctx.set_source_rgb(*pal["ink"])
        ctx.set_line_width(10.0)
        ctx.new_path()
        ctx.move_to(960, 0)
        ctx.line_to(960, H)
        ctx.stroke()
        if rotulo:
            draw_rounded_rect(ctx, 1020, 48, 840, 74, 14)
            set_color(ctx, pal["white"])
            ctx.fill_preserve()
            set_color(ctx, pal["ink"])
            ctx.set_line_width(4.5)
            ctx.stroke()
            _draw_text(ctx, rotulo, 1440, 96, 30, pal["ink"])
        ax, ay, ascale, afacing = 480.0, 900.0, 1.55, 1.0
        look = (0.55, -0.1)
    else:  # "cheio"
        if posicao == "canto_esq":
            ax, ay, ascale, afacing = 290.0, 1020.0, 1.50, 1.0
            look = (0.55, -0.15)
        elif posicao == "centro":
            ax, ay, ascale, afacing = 960.0, 980.0, 1.45, 1.0
            look = (0.0, -0.05)
        else:
            ax, ay, ascale, afacing = 1630.0, 1020.0, 1.50, -1.0
            look = (-0.55, -0.15)
        # Badge de contexto no canto superior esquerdo
        if rotulo:
            w_b = max(360.0, min(880.0, len(rotulo) * 20.0 + 72.0))
            draw_rounded_rect(ctx, 72, 64, w_b, 74, 14)
            set_color(ctx, pal["white"], 0.94)
            ctx.fill_preserve()
            set_color(ctx, pal["ink"])
            ctx.set_line_width(4.5)
            ctx.stroke()
            _draw_text(ctx, rotulo, 72 + w_b / 2.0, 112, 29, pal["ink"])
        # Base sutil atrás do apresentador em modo cheio para contraste garantido
        ctx.save()
        ctx.new_path()
        ctx.arc(ax, ay - 220, 220, 0, 2 * math.pi)
        set_color(ctx, pal["bg"], 0.72)
        ctx.fill_preserve()
        set_color(ctx, pal["ink"], 0.85)
        ctx.set_line_width(5.0)
        ctx.stroke()
        ctx.restore()

    # Personagem Bean-Body sem boca com seed fixa
    draw_puppet_30(
        ctx,
        ax,
        ay,
        scale=ascale,
        t=t,
        archetype=ator,
        world=world_str,
        pose=pose,
        facing=afacing,
        expression=expressao,
        walk_phase=t * 6.0,
        look_dir=look,
        seed=7.0,
    )

    # Carimbo editorial animado opcional (--selo)
    if selo:
        u = min(1.0, max(0.0, (t - 0.35) / 0.28))
        if u > 0.01:
            sc = max(0.02, 1.55 - 0.55 * u if u < 0.75 else 1.0)
            txt = selo.strip().upper()
            w_s = max(280.0, min(620.0, len(txt) * 28.0 + 80.0))
            sx, sy = (360.0, 210.0) if modo == "janela" else ((480.0, 220.0) if modo == "split" else (960.0, 190.0))
            ctx.save()
            ctx.translate(sx, sy)
            ctx.rotate(-0.14)
            ctx.scale(sc, sc)
            draw_rounded_rect(ctx, -w_s / 2, -48, w_s, 96, 14)
            set_color(ctx, pal["white"], 0.96)
            ctx.fill_preserve()
            set_color(ctx, pal["red"])
            ctx.set_line_width(7.0)
            ctx.stroke()
            draw_rounded_rect(ctx, -w_s / 2 + 8, -40, w_s - 16, 80, 10)
            set_color(ctx, pal["red"])
            ctx.set_line_width(2.5)
            ctx.stroke()
            _draw_text(ctx, txt, 0, 13, 38, pal["red"])
            ctx.restore()


def compor_video(
    video: Path,
    saida: Path,
    *,
    mundo: str = "kraft",
    modo: str = "cheio",
    tratamento: str = "desaturado",
    ator: str = "32",
    pose: str = "present_both",
    expressao: str = "neutral",
    posicao: str = "canto_dir",
    selo: str | None = None,
    rotulo: str | None = None,
    duracao: float | None = None,
    audio: Path | None = None,
    manter_audio_db: float | None = -24.0,
    papel_opacidade: float = 0.28,
) -> dict:
    video = video.resolve(strict=True)
    saida = saida.resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)

    dur_orig = _duracao_video(video)
    dur_final = float(duracao) if duracao is not None else dur_orig
    total_frames = max(1, int(round(dur_final * FPS)))

    cor_filtro = _filtro_cor(tratamento, mundo)
    papel_op = max(0.0, min(1.0, float(papel_opacidade)))

    if modo == "janela":
        # Vídeo centralizado exatamente dentro da janela (680,150, 1120x630) sobre canvas 1920x1080
        video_geom = (
            f"[0:v]fps={FPS},scale=1120:630:force_original_aspect_ratio=increase,"
            f"crop=1120:630,setsar=1,{cor_filtro},"
            f"pad=1920:1080:680:150:color=black[v_scaled];"
        )
    elif modo == "split":
        # Vídeo preenche exatamente a metade direita (960x1080)
        video_geom = (
            f"[0:v]fps={FPS},scale=960:1080:force_original_aspect_ratio=increase,"
            f"crop=960:1080,setsar=1,{cor_filtro},"
            f"pad=1920:1080:960:0:color=black[v_scaled];"
        )
    else:
        video_geom = (
            f"[0:v]fps={FPS},scale=1920:1080:force_original_aspect_ratio=increase,"
            f"crop=1920:1080,setsar=1,{cor_filtro}[v_scaled];"
        )

    filter_complex = (
        f"{video_geom}"
        f"[1:v]format=rgb24,setsar=1[paper];"
        f"[v_scaled]format=rgb24[v_rgb];"
        f"[v_rgb][paper]blend=all_mode=multiply:all_opacity={papel_op:.2f}[v_tex];"
        f"[v_tex][2:v]overlay=0:0:format=auto:shortest=1[outv]"
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        papel_png = Path(tmp_dir) / "papel.png"
        _gerar_textura_papel_png(papel_png, mundo)

        cmd = ["ffmpeg", "-y", "-nostdin", "-v", "error"]
        if dur_final > dur_orig + 0.05:
            cmd.extend(["-stream_loop", "-1"])
        cmd.extend(["-i", str(video), "-loop", "1", "-i", str(papel_png)])
        cmd.extend(["-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0"])

        audio_maps: list[str] = []
        if audio is not None:
            audio = audio.resolve(strict=True)
            cmd.extend(["-i", str(audio)])
            filter_complex += ";[3:a:0]aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11[outa]"
            audio_maps = ["-map", "[outa]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        elif _tem_audio(video) and manter_audio_db is not None:
            filter_complex += f";[0:a:0]volume={manter_audio_db:.1f}dB,aresample=48000[outa]"
            audio_maps = ["-map", "[outa]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]

        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            *audio_maps,
            "-t", f"{dur_final:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(saida),
        ])

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)

        for q in range(total_frames):
            # Pose em 2s (exposicao 2) sobre fluxo 60 fps
            t = ((q // 2) * 2) / FPS
            _desenhar_quadro_overlay(
                ctx, t,
                mundo=mundo, modo=modo, ator=ator, pose=pose,
                expressao=expressao, posicao=posicao, selo=selo, rotulo=rotulo,
            )
            proc.stdin.write(surf.get_data())

        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg falhou com código {ret}")

    return {"saida": str(saida), "duracao_s": round(dur_final, 3), "quadros": total_frames, "modo": modo, "mundo": mundo}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True, help="Vídeo real ou de IA (.mp4/.mov/.webm)")
    parser.add_argument("--saida", type=Path, required=True, help="MP4 final 1080p 60 FPS")
    parser.add_argument("--mundo", choices=["creme", "kraft"], default="kraft")
    parser.add_argument("--modo", choices=MODOS, default="cheio")
    parser.add_argument("--tratamento", choices=TRATAMENTOS, default="desaturado")
    parser.add_argument("--ator", default="32", help="ID 1-40 ou alias do puppet_30.py")
    parser.add_argument("--pose", default="present_both")
    parser.add_argument("--expressao", default="neutral")
    parser.add_argument("--posicao", choices=POSICOES, default="canto_dir")
    parser.add_argument("--selo", help="Carimbo opcional na tela")
    parser.add_argument("--rotulo", help="Legenda editorial da janela/canto")
    parser.add_argument("--duracao", type=float, help="Duração alvo em segundos")
    parser.add_argument("--audio", type=Path, help="Áudio de narração opcional")
    parser.add_argument("--manter-audio-db", type=float, default=-24.0, help="Volume do áudio original se não houver --audio")
    parser.add_argument("--papel-opacidade", type=float, default=0.28, help="Opacidade da textura de papel em multiply (0..1)")
    args = parser.parse_args()

    res = compor_video(
        args.video,
        args.saida,
        mundo=args.mundo,
        modo=args.modo,
        tratamento=args.tratamento,
        ator=args.ator,
        pose=args.pose,
        expressao=args.expressao,
        posicao=args.posicao,
        selo=args.selo,
        rotulo=args.rotulo,
        duracao=args.duracao,
        audio=args.audio,
        manter_audio_db=args.manter_audio_db,
        papel_opacidade=args.papel_opacidade,
    )
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
