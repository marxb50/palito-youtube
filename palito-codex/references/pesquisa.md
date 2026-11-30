# Pesquisa de skills públicas e referências técnicas

Pesquisa feita em 23 de novembro de 2026 em repositórios com materiais em inglês, chinês, espanhol e indonésio. A identidade visual vem da skill local `palito youtube`. As fontes abaixo informaram decisões de direção, sincronismo e checagem.

## Skills públicas consultadas

| Skill | Prática aproveitada no Palito Codex |
| --- | --- |
| [stickman-video, de nispa](https://github.com/nispa/stickman-video/blob/main/SKILL.md) | Encaixar a encenação em uma locução gravada e usar marcações pontuais para acontecimentos ligados à fala. |
| [stick-motion, de cafermutluozkan](https://github.com/cafermutluozkan/stick-motion/blob/main/SKILL.md) | Fixar o pé de apoio no espaço da cena e calcular a pose em função do tempo. |
| [stick-figure-film, de lauroguedes](https://github.com/lauroguedes/stick-figure-film-skill) | Usar quadros amostrados para conferir poses, enquadramentos e continuidade antes da exportação completa. |
| [explainer-video, de lubomier](https://github.com/lubomier/explainer-video-skill/blob/main/explainer-video/SKILL.md) | Especificar fala, cenário, ação, objetos e câmera por plano e mostrar visualmente o conceito explicado. |
| [hand-drawn-explainer-video-nikola, de hi-nikola](https://github.com/hi-nikola/hand-drawn-explainer-video-nikola) | Compartilhar entre elementos vetoriais, gráficos e legenda a linha do tempo da narração real. |
| [anything2explainer, de Vincentwei1021](https://github.com/Vincentwei1021/anything2explainer/blob/main/SKILL.md) | Organizar os planos em cenas programáveis que possam ser conferidas e corrigidas separadamente. |
| [codex-motions-movie, de silenveritas](https://github.com/silenveritas/codex-motions-movie) | Referência em indonésio para continuidade visual de personagens entre cenas em uma produção vertical. |
| [edicion-video, de jalvarez-tech](https://github.com/jalvarez-tech/video-creator-producto/blob/main/manuales/edicion-video/SKILL.md) | Referência em espanhol para escolher o movimento pela intenção do plano e manter a voz à frente da mixagem. |
| [stickman-video-director, de kaomei](https://github.com/kaomei/stickman-video-director) | Revezamento de eventos visuais (*Event Relay* B5: entrada → mudança decisiva → resultado legível → handoff), transferência de posse de objeto com intervalo compartilhado (`ContactTimeline`: dono 1 → ambos seguram → dono 2), alinhamento opcional via Whisper (`align_captions.py`) e kit pós-produção de miniatura 16:9 + metadados YouTube (`gerar_kit_publicacao.py`). |
| [stickman-director, de rocketmandrey](https://github.com/rocketmandrey/stickman-director) | Estrutura enxuta de 8 cenas com gancho no primeiro plano e verificação de silêncio entre falas. |
| [Stickman-Studio, de atharv01h](https://github.com/atharv01h/Stickman-Studio) | Referência de pipeline offline em Python + cinemática procedural + FFmpeg para vídeos de palitinho. |
| [claude-motion, de whaleyxbt](https://github.com/whaleyxbt/claude-motion) | Motor de SFX procedural em Python puro (`scribble`, `click`, `ding`, `thud`, `riser`) sincronizado por linha do tempo JSON e masterizado em LUFS (integrado em `stickman_engine.py` e `fabrica-palito/mixagem.py`). |
| [thumbnail-skill, de kajisho5](https://github.com/kajisho5/thumbnail-skill) | Geração determinística de miniaturas YouTube com Pillow, validação de contraste e hierarquia visual. |
| [huashu-art-motion, de alchaincyf](https://github.com/alchaincyf/huashu-art-motion) *(ZH/EN/ID)* | Gramática de câmera (`镜头语言.md` e `镜头表模板.md`): regra anti-PowerPoint, alternância de verbos de câmera (corte seco, push, pull-out, tracking, punch-in) e proibição de 3 zooms seguidos. |
| [visual-skills, de smixs](https://github.com/smixs/visual-skills) *(EN/RU)* | Dramaturgia cinematográfica (`video/SKILL.md` / `dramaturgy.md`), montagem em 3 planos de profundidade, blocking, OTS e contraplano. |
| [videoanima-skill, de inematds](https://github.com/inematds/videoanima-skill) *(PT/ES/EN)* | Decupagem cinematográfica (`decupagem.yaml` / `gramatica.py`) com escalas de plano (`PG`, `PM`, `PP`, `PD`, `OTS`) e medição de movimento real. |
| [director, de s1dashu](https://github.com/s1dashu/director) *(ZH/EN)* | Skill de direção de topo separando dramaturgia, decupagem e controle de ritmo. |
| [ai-visual-director, de jijiutong](https://github.com/jijiutong/ai-visual-director) *(KO/ZH/EN)* | Arquitetura modular de direção (`/character`, `/scene`, `/storyboard`, `/video`) com variação de planos e continuidade. |
| [AI-Storyboard, de RainLib](https://github.com/RainLib/AI-Storyboard) *(ZH/JA)* | Pipeline 9-panel Beat Board → 4-panel Sequence Board com checagem de continuidade de direção. |
| [vox-ai-motion-graphics-generator, de Anil-matcha](https://github.com/Anil-matcha/vox-ai-motion-graphics-generator) | Composição mista (*mixed media*) estilo Vox combinando vídeo real/IA, colagem em papel e FFmpeg local (`composicao-mista-video-ia-palito.md`). |
| [remotion-ffmpeg-skill, de kajisho5](https://github.com/kajisho5/remotion-ffmpeg-skill) | Padrões de `overlay` transparente em FFmpeg, *ducking* de áudio e cortes rítmicos sobre B-roll. |
| [video-overlay-kit, de alichherawalla](https://github.com/alichherawalla/video-overlay-kit) | Camadas gráficas 2D sincronizadas sobre vídeos reais e clipes gerados por IA. |

## Vetorização, SVG, traço manual e bibliotecas de props

- **[visioncortex/vtracer](https://github.com/visioncortex/vtracer)** e **[joanrod/star-vector](https://github.com/joanrod/star-vector)**: vetorização de imagens PNG/JPG (ex.: móveis ou cenários gerados no Gemini) para SVG limpo; integrado via `scripts/importar_prop.py`.
- **[cktlco/rough-py](https://github.com/cktlco/rough-py)** / **[rough-stuff/rough](https://github.com/rough-stuff/rough)** / **[fskpf/svg2roughjs](https://github.com/fskpf/svg2roughjs)**: estética de traço desenhado à mão (sketchy); reproduzida nativamente em PyCairo via `scripts/svg_cairo.py` e `tipo: svg` com `rabisco: true` na `fabrica-palito`.
- **[excalidraw/excalidraw-libraries](https://github.com/excalidraw/excalidraw-libraries)**, **[tabler/tabler-icons](https://github.com/tabler/tabler-icons)**, **[lucide-icons/lucide](https://github.com/lucide-icons/lucide)** e **[openmoji/openmoji](https://github.com/openmoji/openmoji)**: catálogos open-source de props e ícones SVG compatíveis com `tipo: svg` + `recolorir: true`.
- **[KDE/glaxnimate](https://github.com/KDE/glaxnimate)**, **[meerk40t/svgelements](https://github.com/meerk40t/svgelements)** e **[Kozea/CairoSVG](https://github.com/Kozea/CairoSVG)**: edição e manipulação vetorial 2D open-source em Python.

## Alinhamento de áudio externo (Google TTS) e documentação técnica

- Para áudio gravado externamente (ex.: Google TTS com expressões), `scripts/align_captions.py` suporta 5 motores: **[jianfch/stable-ts](https://github.com/jianfch/stable-ts)** (*forced alignment* com `--roteiro`), **[m-bain/whisperX](https://github.com/m-bain/whisperX)** (alinhamento fonético `wav2vec2`), **[SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper)** (rápido em CPU), `openai-whisper` e o fallback zero-dependência `--engine roteiro` (FFmpeg `silencedetect` + roteiro exato).
- Para composição em React, veja as [skills oficiais do Remotion](https://github.com/remotion-dev/skills) e a documentação de [quadro atual](https://www.remotion.dev/docs/use-current-frame).
- Para medição de mídia, detecção de pausas e verificação das trilhas exportadas, consulte [FFprobe](https://ffmpeg.org/ffprobe.html) e [`silencedetect` no FFmpeg](https://ffmpeg.org/ffmpeg-filters.html#silencedetect).
- O princípio de apresentar uma informação visual junto à explicação correspondente orienta o disparo de eventos na fala. A sinalização e a coerência ajudam a escolher o que destacar e o que retirar do plano. [Mayer e Fiorella, The Cambridge Handbook of Multimedia Learning](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning/F29A19FCD34C542806F736E0661C05F5)
