#!/usr/bin/env python3
"""
align_captions.py — Sincronizador multi-motor de áudio externo (ex.: Google TTS com expressões)
para o formato `palavras.json` ({audio_sha256, metodo, palavras: [{texto, inicio_s, fim_s}]})
usado pela fabrica-palito e pelo renderizar.py.

Motores suportados (`--engine`):
  - `auto`           : tenta stable-ts -> whisperx -> faster-whisper -> whisper -> roteiro (FFmpeg)
  - `stable-ts`      : jianfch/stable-ts (melhor para forced alignment com --roteiro)
  - `whisperx`       : m-bain/whisperX (alinhamento fonético wav2vec2)
  - `faster-whisper` : SYSTRAN/faster-whisper (leve e rápido em CPU)
  - `whisper`        : openai-whisper padrão (word_timestamps=True)
  - `roteiro`        : fallback zero-dependência via FFmpeg silencedetect + texto exato do --roteiro
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def hash_arquivo(caminho: Path) -> str:
    resumo = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            resumo.update(bloco)
    return resumo.hexdigest()


def duracao_audio_ffprobe(audio: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio),
        ],
        text=True,
    ).strip()
    return float(out)


def detectar_intervalos_fala_ffmpeg(
    audio: Path,
    noise_db: str = "-35dB",
    min_silence: float = 0.22,
) -> Tuple[float, List[Tuple[float, float]]]:
    dur = duracao_audio_ffprobe(audio)
    proc = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-i",
            str(audio),
            "-af",
            f"silencedetect=noise={noise_db}:d={min_silence}",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    silencios: List[Tuple[float, float]] = []
    inicio_sil: Optional[float] = None
    for linha in proc.stderr.splitlines():
        m_ini = re.search(r"silence_start:\s*([0-9.]+)", linha)
        if m_ini:
            inicio_sil = float(m_ini.group(1))
        m_fim = re.search(r"silence_end:\s*([0-9.]+)", linha)
        if m_fim and inicio_sil is not None:
            silencios.append((inicio_sil, float(m_fim.group(1))))
            inicio_sil = None
    if inicio_sil is not None:
        silencios.append((inicio_sil, dur))

    falas: List[Tuple[float, float]] = []
    cursor = 0.0
    for s_ini, s_fim in silencios:
        if s_ini - cursor >= 0.08:
            falas.append((cursor, s_ini))
        cursor = max(cursor, s_fim)
    if dur - cursor >= 0.08:
        falas.append((cursor, dur))
    if not falas:
        falas = [(0.0, dur)]
    return dur, falas


def alinhar_por_roteiro_ffmpeg(audio: Path, roteiro_texto: str) -> List[Dict[str, object]]:
    """
    Distribui as palavras exatas do roteiro proporcionalmente ao peso fonético (letras)
    dentro dos trechos de fala reais detectados pelo FFmpeg silencedetect.
    """
    _dur, intervalos = detectar_intervalos_fala_ffmpeg(audio)
    palavras_brutas = [w for w in re.findall(r"[^\s]+", roteiro_texto.strip()) if w]
    if not palavras_brutas:
        raise ValueError("O arquivo --roteiro está vazio.")

    def peso(p: str) -> float:
        letras = len(re.sub(r"[^\wÀ-ÿ]", "", p))
        pausa = 2.2 if p.endswith((".", "!", "?")) else (1.1 if p.endswith((",", ";", ":")) else 0.0)
        return max(1.0, letras * 0.75 + 1.0 + pausa)

    pesos = [peso(p) for p in palavras_brutas]
    peso_total = sum(pesos)
    tempo_fala_total = sum(b - a for a, b in intervalos)

    def tempo_no_fala(pos_fala: float) -> float:
        acum = 0.0
        for a, b in intervalos:
            span = b - a
            if pos_fala <= acum + span:
                return a + (pos_fala - acum)
            acum += span
        return intervalos[-1][1]

    saida: List[Dict[str, object]] = []
    acum_peso = 0.0
    for texto, w in zip(palavras_brutas, pesos):
        ini_fala = (acum_peso / peso_total) * tempo_fala_total
        fim_fala = ((acum_peso + w) / peso_total) * tempo_fala_total
        ini_s = tempo_no_fala(ini_fala)
        fim_s = max(ini_s + 0.04, tempo_no_fala(fim_fala))
        saida.append(
            {
                "texto": texto,
                "inicio_s": round(ini_s, 3),
                "fim_s": round(fim_s, 3),
            }
        )
        acum_peso += w
    return saida


def alinhar_stable_ts(audio: Path, model_name: str, language: str, device: str, roteiro_texto: Optional[str]) -> List[Dict[str, object]]:
    import stable_whisper

    model = stable_whisper.load_model(model_name, device=device)
    if roteiro_texto:
        result = model.align(str(audio), roteiro_texto, language=language)
    else:
        result = model.transcribe(str(audio), language=language, word_timestamps=True)
    palavras = []
    for seg in result.segments:
        for w in seg.words:
            texto = w.word.strip()
            if texto and w.end > w.start:
                palavras.append({"texto": texto, "inicio_s": round(float(w.start), 3), "fim_s": round(float(w.end), 3)})
    return palavras


def alinhar_whisperx(audio: Path, model_name: str, language: str, device: str) -> List[Dict[str, object]]:
    import whisperx

    compute_type = "float16" if device == "cuda" else "int8"
    model = whisperx.load_model(model_name, device, compute_type=compute_type)
    audio_arr = whisperx.load_audio(str(audio))
    res = model.transcribe(audio_arr, batch_size=8, language=language)
    model_a, meta = whisperx.load_align_model(language_code=language, device=device)
    aligned = whisperx.align(res["segments"], model_a, meta, audio_arr, device, return_char_alignments=False)
    palavras = []
    for w in aligned.get("word_segments", []):
        texto = str(w.get("word", "")).strip()
        if texto and "start" in w and "end" in w and float(w["end"]) > float(w["start"]):
            palavras.append({"texto": texto, "inicio_s": round(float(w["start"]), 3), "fim_s": round(float(w["end"]), 3)})
    return palavras


def alinhar_faster_whisper(audio: Path, model_name: str, language: str, device: str) -> List[Dict[str, object]]:
    from faster_whisper import WhisperModel

    compute_type = "float16" if device == "cuda" else "int8"
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    segments, _info = model.transcribe(str(audio), language=language, word_timestamps=True)
    palavras = []
    for seg in segments:
        for w in seg.words or []:
            texto = w.word.strip()
            if texto and w.end > w.start:
                palavras.append({"texto": texto, "inicio_s": round(float(w.start), 3), "fim_s": round(float(w.end), 3)})
    return palavras


def alinhar_openai_whisper(audio: Path, model_name: str, language: str, device: str, allow_download: bool) -> List[Dict[str, object]]:
    import whisper

    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "whisper"
    cached = cache / f"{model_name}.pt"
    if not cached.is_file() and not allow_download:
        raise RuntimeError("Modelo Whisper não está em cache; passe --allow-model-download.")
    model = whisper.load_model(model_name if allow_download else str(cached), device=device, download_root=str(cache))
    result = model.transcribe(str(audio), language=language, word_timestamps=True, fp16=False, verbose=False)
    palavras = []
    for seg in result.get("segments", []):
        for w in seg.get("words", []):
            texto = w.get("word", "").strip()
            ini = float(w.get("start", 0.0))
            fim = float(w.get("end", 0.0))
            if texto and fim > ini:
                palavras.append({"texto": texto, "inicio_s": round(ini, 3), "fim_s": round(fim, 3)})
    return palavras


def _modulo_disponivel(nome: str) -> bool:
    try:
        __import__(nome)
        return True
    except ImportError:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="Arquivo de áudio (.wav, .mp3, .m4a)")
    parser.add_argument("--output", type=Path, required=True, help="Saída palavras.json")
    parser.add_argument(
        "--engine",
        choices=["auto", "stable-ts", "whisperx", "faster-whisper", "whisper", "roteiro"],
        default="auto",
        help="Motor de alinhamento (padrão: auto)",
    )
    parser.add_argument("--roteiro", type=Path, help="Texto exato do roteiro (.txt) para forced alignment")
    parser.add_argument("--model", default="base", help="Modelo Whisper/Faster-Whisper (tiny, base, small, medium)")
    parser.add_argument("--language", default="pt", help="Idioma do áudio (padrão: pt)")
    parser.add_argument("--device", default="cpu", help="cpu ou cuda")
    parser.add_argument("--allow-model-download", action="store_true", help="Autoriza download de modelo local")
    args = parser.parse_args()

    if not args.audio.is_file():
        parser.error(f"Áudio não encontrado: {args.audio}")

    roteiro_texto = args.roteiro.read_text(encoding="utf-8-sig") if args.roteiro else None

    engine = args.engine
    if engine == "auto":
        if _modulo_disponivel("stable_whisper"):
            engine = "stable-ts"
        elif _modulo_disponivel("whisperx"):
            engine = "whisperx"
        elif _modulo_disponivel("faster_whisper"):
            engine = "faster-whisper"
        elif _modulo_disponivel("whisper"):
            engine = "whisper"
        elif roteiro_texto:
            engine = "roteiro"
        else:
            parser.error(
                "Nenhum motor Whisper instalado (stable-ts, whisperx, faster-whisper ou openai-whisper). "
                "Passe --roteiro roteiro.txt para alinhar imediatamente via FFmpeg silencedetect."
            )

    if engine == "stable-ts":
        palavras = alinhar_stable_ts(args.audio, args.model, args.language, args.device, roteiro_texto)
        metodo = f"stable-ts ({args.model}) {'forced-align' if roteiro_texto else 'transcribe'}"
    elif engine == "whisperx":
        palavras = alinhar_whisperx(args.audio, args.model, args.language, args.device)
        metodo = f"whisperX ({args.model}) wav2vec2"
    elif engine == "faster-whisper":
        palavras = alinhar_faster_whisper(args.audio, args.model, args.language, args.device)
        metodo = f"faster-whisper ({args.model}) word_timestamps"
    elif engine == "whisper":
        palavras = alinhar_openai_whisper(args.audio, args.model, args.language, args.device, args.allow_model_download)
        metodo = f"openai-whisper ({args.model}) word_timestamps"
    else:
        if not roteiro_texto:
            parser.error("O motor `roteiro` exige --roteiro roteiro.txt.")
        palavras = alinhar_por_roteiro_ffmpeg(args.audio, roteiro_texto)
        metodo = "ffmpeg-silencedetect + roteiro"

    if not palavras:
        parser.error("Nenhuma palavra alinhada retornada.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "audio_sha256": hash_arquivo(args.audio),
        "metodo": metodo,
        "palavras": palavras,
    }
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "engine": engine, "palavras": len(palavras)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
