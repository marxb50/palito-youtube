# Pesquisa Técnica e Arquitetura: Cenários Híbridos com Fotos Reais em Camadas (2.5D) + Personagens Palito 2D

> **Consolidação multilíngue (ZH / JA / KO / EN / ES / FR / RU / PT)** e especificação prática de integração para a `fabrica-palito` no ambiente local verificado (**Python 3.12.3 + PyCairo 1.25.1 + Pillow 10.2.0 + FFmpeg 6.1.1**).  
> Complementa [pesquisa.md](pesquisa.md) e alinha-se às paletas oficiais de [direcao-visual.md](direcao-visual.md) (**Creme** `#F5EDD6` + Teal `#0F4B58` e **Kraft** `#C7B59C` + Espresso `#3D2B24`).

---

## 1. Diagnóstico do Ambiente Local e Princípio Arquitetural

Verificação direta executada no ambiente de produção local:

| Componente | Estado Local | Observação Técnica |
| --- | --- | --- |
| **Python** | `3.12.3` (instalado) | Runtime principal da `fabrica-palito` |
| **PyCairo** | `1.25.1` / Cairo C `1.18.0` (instalado) | Suporta nativamente `OPERATOR_MULTIPLY`, `OPERATOR_SOFT_LIGHT`, `OPERATOR_OVERLAY`, `OPERATOR_HSL_COLOR` e `OPERATOR_DEST_IN` |
| **Pillow** | `10.2.0` (instalado) | Suporta `ImageOps.colorize`, `autocontrast`, `GaussianBlur`, `MaxFilter`, `ImageChops.multiply` e `ImageEnhance` |
| **FFmpeg** | `6.1.1` (instalado) | Encodificação MP4, filtros e mixagem |
| **`numpy`, `cv2`, `scipy`, `torch`, `onnxruntime`, `rembg`** | **Não instalados** no `/usr/bin/python3` | Sem GPU NVIDIA ativa (`nvidia-smi` indisponível) |

**Decisão arquitetural central:** separar estritamente o pipeline em duas camadas:
1. **Runtime de renderização (zero dependências extras — operacional hoje):** toda gradação de cor/duotone, blur de profundidade (DoF), molduras rasgadas/polaroid/recorte, paralaxe 2.5D em 3 camadas, sombras de contato e textura de papel em `OPERATOR_MULTIPLY` roda 100% em **Pillow + PyCairo** (validado em teste local sem NumPy).
2. **Pré-processamento offline de camadas (opcional, 1× por foto):** ferramentas de IA local (`Depth-Anything-V2`, `rembg`, `SAM 2`, `LaMa`/`IOPaint`) rodam fora do loop de render (em `venv` separado ou máquina com GPU) apenas para fatiar uma foto única em `bg.jpg`, `mid.png` e `fg.png` (PNG RGBA) na pasta do episódio.

---

## 2. Referências Multilíngues Consolidadas (Deduplicadas)

A convergência entre pipelines asiáticos (ZH *实拍融合 / 拼贴动画 / 2.5D视差 / 漫剧*, JA *実写合成 / 切り絵アニメ / 解説動画*, KO *실사 합성 / 콜라주 / 패럴랙스*) e ocidentais (EN/ES/FR/RU/PT *mixed-media collage*, *Vox / Johnny Harris style*, *2.5D photo parallax*) aponta para o mesmo fluxo de 4 estágios: **Segmentação/Profundidade → Inpainting de oclusão → Paralaxe diferencial em camadas → Unificação tátil (duotone, sombra e papel global)**.

### 2.1 Agent Skills (`SKILL.md`) — Estilo Vox, Colagem Editorial e Palitinho

| Repositório | Idiomas / Foco | Práticas Aproveitáveis |
| --- | --- | --- |
| [sadekxD/vox-style-collage-video-skill](https://github.com/sadekxD/vox-style-collage-video-skill) | EN | `SKILL.md` + `style-dna.md` + `pipeline.md` + `beat-mapping.md`: recortes de papel, meio-tom (*halftone*), animação *staccato* (FPS reduzido) e montagem FFmpeg. |
| [Alisa0808/vox-director](https://github.com/Alisa0808/vox-director) | ZH / EN | Fluxo *Voiceover-First* com colagem editorial, bordas rasgadas, recortes de jornal e ducking local via FFmpeg. |
| [CK42BB/vox-explainer-skill](https://github.com/CK42BB/vox-explainer-skill) | ZH / EN | Pipeline explicativo end-to-end estilo Vox com loops de QC (sincronia VO/legenda e consistência estética) e FFmpeg local. |
| [Anil-matcha/vox-ai-motion-graphics-generator](https://github.com/Anil-matcha/vox-ai-motion-graphics-generator) | EN | Skill de pôster/colagem de papel e motion graphics com montagem em FFmpeg. |
| [Ai-Leslie/Leslie-vox-style.skill](https://github.com/Ai-Leslie/Leslie-vox-style.skill) | EN | Storytelling documental e linguagem visual de colagem editorial. |
| [pyang5166/gbro-collage-broll](https://github.com/pyang5166/gbro-collage-broll) | ZH / EN | Skill Python/FFmpeg dedicada a B-roll de colagem em papel com meio-tom (*editorial halftone paper-collage*). |
| [alchaincyf/huashu-art-motion](https://github.com/alchaincyf/huashu-art-motion) | ZH / JA / EN | 36 estilos artísticos e gramáticas de câmera para vídeos explicativos (*解説動画*); já referenciada em `pesquisa.md`. |
| [nutllwhy/whiteboard-book-video-skill](https://github.com/nutllwhy/whiteboard-book-video-skill) | ZH / JA | Vídeos explicativos com palitinho (*火柴人 / 棒人間*) sobre papel/quadro com sincronia de voz e trilha. |
| [OrangeViolin/stick-figure-comic](https://github.com/OrangeViolin/stick-figure-comic) | ZH / EN | Roteirização e enquadramento para palitinhos de traço rabiscado à mão. |
| [Hao0321/ai-short-drama](https://github.com/Hao0321/ai-short-drama) e [lixiaoxiao9888-create/manju-laoli-skill](https://github.com/lixiaoxiao9888-create/manju-laoli-skill) | ZH | Suites de *漫剧* (comic drama) com travamento de estilo visual, registro de assets e pipeline FFmpeg. |
| [gestura-ai/stick-gen](https://github.com/gestura-ai/stick-gen) | EN / ZH | Animação de palitinho com noção de oclusão no eixo Z (2.5D) e física. |

### 2.2 Paralaxe 2.5D e Mapas de Profundidade

| Repositório | Stack | Função no Pipeline |
| --- | --- | --- |
| [inematds/pixflow](https://github.com/inematds/pixflow) | Python (`Depth-Anything-V2`, YAML) | Motor documental open-source (PT/EN) com paralaxe 2.5D, câmera programática (`push-in`, `pan`, `ken burns`, `orbit`) e color grading declarativo. |
| [BrokenSource/DepthFlow](https://github.com/BrokenSource/DepthFlow) | Python + GLSL + FFmpeg | Motor consolidado para transformar foto + depth map em vídeo 2.5D contínuo sem artefatos (útil como gerador offline de BG contemplativo). |
| [provos/parallax-maker](https://github.com/provos/parallax-maker) | Python (MiDaS/ZoeDepth/DINOv2 + SAM) | Converte foto 2D em camadas 2.5D com segmentação e inpainting de fundo. |
| [vt-vl-lab/3d-photo-inpainting](https://github.com/vt-vl-lab/3d-photo-inpainting) | Python / PyTorch | Referência clássica CVPR de *Layered Depth Image (LDI)* com inpainting de oclusões. |
| [r-gheda/depth-based-parallax-effect](https://github.com/r-gheda/depth-based-parallax-effect) | Python (Depth + SAM) | Combina profundidade e segmentação para separar planos e gerar paralaxe. |
| [IlhamriSKY/Simple-DepthMap-3D-Animation](https://github.com/IlhamriSKY/Simple-DepthMap-3D-Animation) e [strikeraryu/Parallax_Image](https://github.com/strikeraryu/Parallax_Image) | Python / OpenCV / FFmpeg | Scripts leves de deslocamento diferencial por depth map e preenchimento simples de furos. |

### 2.3 Segmentação de Primeiro Plano e Inpainting de Oclusão

| Repositório | Stack | Função no Pipeline |
| --- | --- | --- |
| [DepthAnything/Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2) | Python / PyTorch / ONNX | Padrão ouro para mapas de profundidade monoculares (fatiamento automático BG/MG/FG e mapa de DoF). |
| [danielgatis/rembg](https://github.com/danielgatis/rembg) | Python / ONNX (U²-Net, BiRefNet, BRIA) | Recorte automático de primeiro plano via CLI/Python gerando PNG RGBA transparente. |
| [facebookresearch/segment-anything-2](https://github.com/facebookresearch/segment-anything-2) | Python / PyTorch | SAM 2 para recorte preciso por ponto/caixa de elementos arquitetônicos ou objetos históricos. |
| [Sanster/IOPaint](https://github.com/Sanster/IOPaint) e [enesmsahin/simple-lama-inpainting](https://github.com/enesmsahin/simple-lama-inpainting) | Python (LaMa / Fourier Conv) | Preenchem o "buraco" no fundo após recortar o primeiro plano, eliminando bordas duplicadas ou fantasmas durante o pan/zoom 2.5D. |

### 2.4 Halftone, Duotone, Blend Modes e Animação Desenhada

| Repositório | Stack | Função no Pipeline |
| --- | --- | --- |
| [curegit/halftone-converter](https://github.com/curegit/halftone-converter) | **PyCairo**, Pillow, NumPy | Retícula halftone de alta precisão (Gray/RGB/CMYK) compatível com o ecossistema Cairo. |
| [flrs/blend_modes](https://github.com/flrs/blend_modes) | Python / NumPy | Modos de mesclagem Photoshop/GIMP vetorizados (`multiply`, `overlay`, `soft_light`, `grain_merge`). |
| [carloe/duotone-py](https://github.com/carloe/duotone-py) | Python / Pillow | Mapeamento duotone para paleta de duas cores (reproduzível direto com `ImageOps.colorize`). |
| [GravO8/halftone](https://github.com/GravO8/halftone) e [frx/halftone](https://github.com/frx/halftone) | Python / Pillow / OpenCV | Conversão halftone leve para estética de jornal/arquivo. |
| [subroy13/handanim](https://github.com/subroy13/handanim), [ManimCommunity/manim](https://github.com/ManimCommunity/manim), [lukerbs/pytoon](https://github.com/lukerbs/pytoon) | Python / FFmpeg | Referências de composição procedural desenhada à mão e explicativos sobre fundos reais. |
| [stefanwayon/collage](https://github.com/stefanwayon/collage) | Python | Composição automática de colagens (algoritmo BRIC). |

---

## 3. Técnicas de Mesclagem Foto Real + Palitinho (Evitar Efeito "Adesivo Colado")

### 3.1 Harmonização Cromática (Duotone, Desaturação e Levantamento de Pretos)
Fotos cruas possuem saturação alta e pretos absolutos (`#000000`) que "furam" visualmente o papel e fazem o traço vetorial parecer colado por cima (conceito japonês de *馴染ませる* — harmonizar níveis).

- **Preset `duotone` (fotos históricas, ex.: Hiroshima/Nagasaki):** `ImageOps.grayscale` → `ImageOps.autocontrast(cutoff=2)` → `ImageOps.colorize(black, white, mid)`:
  - **Mundo Creme:** `black="#0F4B58"` (Teal), `mid="#53848E"` (Slate Teal), `white="#F5EDD6"` (Papel Creme).
  - **Mundo Kraft:** `black="#3D2B24"` (Espresso), `mid="#866356"` (Marrom quente), `white="#E6D9C3"` / `#C7B59C` (Papel Kraft).
- **Preset `desaturado` (fotos atuais):** desaturação de ~72% (`ImageEnhance.Color(0.28)`), compressão suave de contraste (`0.90`), `Image.blend` (22–28%) com a cor base do papel e levantamento de ponto preto (~14%).
- **Preset `jornal` (estilo arquivo/Vox):** `duotone` + leve granulação determinística (ou halftone offline).
- **Preset `natural`:** compressão sutil de saturação (`0.78`) e contraste (`0.95`) para preservar a legibilidade dos palitinhos.

### 3.2 Método "Sanduíche" de Textura de Papel (`OPERATOR_MULTIPLY`) e *Boiling Grain*
1. **Base:** pinta o papel de fundo (`arte.papel(mundo)`).
2. **Foto + Fibras:** sobre a foto, aplica uma superfície cacheada `arte.textura_papel_overlay(mundo)` (base branca `1,1,1` com as mesmas fibras/grãos determinísticos da paleta) em `cairo.OPERATOR_MULTIPLY` (`alpha` 0.35–0.60) ou `OPERATOR_SOFT_LIGHT` (`alpha` 0.30).
3. **Vinheta radial:** gradiente radial em `OPERATOR_MULTIPLY` com `p['tinta']` (`alpha` 0.18–0.30) para concentrar a atenção no plano médio onde os palitinhos atuam.
4. **Passe unificador global:** após desenhar personagens e primeiro plano, um passe sutil da textura de papel em `OPERATOR_MULTIPLY` (`alpha` 0.10–0.14) "imprime" foto e vetor na mesma folha física.
5. ***Stepped Texture / Boiling Grain* (opcional):** alternar entre 3–4 sementes fixas de textura (ou pequeno offset/flip) a cada 4–6 quadros (~4–6 fps, *posterizeTime* clássico de Vox/Johnny Harris) remove a rigidez digital sem gerar cintilação excessiva.

### 3.3 Separação em 3 Camadas com Paralaxe 2.5D e Depth-of-Field (DoF)
A câmera lógica `(cx, cy, zoom)` em torno do centro `(480, 270)` é aplicada com fator diferencial `p_fac` por camada:

```python
dx = (cx - 480.0) * p_fac
dy = (cy - 270.0) * p_fac
z_cam = 1.0 + (zoom - 1.0) * p_fac
ctx.translate(480.0, 270.0)
ctx.scale(z_cam, z_cam)
ctx.translate(-(480.0 + dx), -(270.0 + dy))
```

| Camada | Fator de Paralaxe | Depth-of-Field (Blur) | Papel na Composição |
| --- | --- | --- | --- |
| **1. Fundo (`fundo`)** | `0.3` (0.2–0.35) | `GaussianBlur(2.5–4.0)` | Foto base com overscan de `1.12×`–`1.18×` (evita bordas vazias no pan/zoom). Se houver recorte de FG, preencher o buraco no BG via inpainting (LaMa ou `cv2.inpaint`). |
| **2. Meio (`meio` + palco)** | `1.0` | `0.0` (foco nítido) | Opcional recorte intermediário + os 40 personagens palito + props vetoriais/SVG + sombras no chão. Mantém integridade do IK de mão (`toques` em `palco.py:230`). |
| **3. Primeiro Plano (`frente`)** | `1.5` (1.4–1.6) | `0.0–1.5` (bokeh leve) | PNG RGBA recortado (escombro, coluna, grade, folhagem, silhueta) desenhado **após** os personagens e **antes** dos overlays `tela: true`, criando oclusão real. |

### 3.4 Sombras de Aterramento no Chão Real (`OPERATOR_MULTIPLY`)
A sombra padrão atual (`arte.sombra`, elipse única com alpha `0.17`) é fraca sobre fotografias. O modo `foto` aplica **2 estágios** em `OPERATOR_MULTIPLY` (deixando a textura real do piso aparecer através da sombra):
1. **Ambient Occlusion de contato (*接地影*):** elipse compacta e escura exatamente sob os sapatos (`rx=22*s`, `ry=4.2*s`, alpha `0.48–0.55`, cor `p['tinta']`) — elimina a sensação de boneco flutuando.
2. **Sombra projetada direcional (*Cast Shadow*):** elipse achatada com cisalhamento configurável (`luz_x`, alpha `0.22–0.28`, gradiente radial suave) alinhada à direção da luz da fotografia.

### 3.5 Linguagem Editorial Vox / Johnny Harris (Molduras e Ritmo)
- **Molduras procedurais em PyCairo (zero assets externos):**
  - `cheia`: ocupa o quadro com overscan para paralaxe.
  - `rasgada`: path serrilhado orgânico (semente pelo `id`) em 2 passes — margem de papel `p['pele']` (+3–5px) + sombra em `OPERATOR_MULTIPLY`, seguido de `ctx.clip()` para pintar a foto.
  - `polaroid`: moldura `p['pele']` com base inferior larga (suporta `rotulo`), rotação `angulo`, sombra projetada e "fita adesiva" semi-transparente opcional.
  - `recorte` (*cutout/sticker*): dilatação da máscara alfa em Pillow (`ImageFilter.MaxFilter(9)`) preenchida com `p['pele']` para criar borda de papel cortado à tesoura + *drop shadow*.
- **Anti-recorte duro:** aplicar micro-suavização (`0.5–1.0px`) na borda alfa de recortes fotográficos sem moldura branca.
- **Ritmo *staccato*:** fotos de apoio (`tipo: "foto"`) podem entrar/alterar pose em cadência de colagem (8–12 fps) enquanto a câmera principal mantém movimento suave.

---

## 4. Matriz de Ferramentas: Zero-Dependência vs. IA Local (Pré-processamento)

| Necessidade | Caminho Zero-Dependência (Operacional Hoje) | Caminho IA Local / Offline (Venv Dedicado) | Recomendação |
| --- | --- | --- | --- |
| **Gradação / Duotone / Desaturação** | Pillow `ImageOps.colorize`, `ImageEnhance`, `Image.blend` | `duotone-py`, LUTs OpenCV | **Zero-dependência** (100% nativo e instantâneo). |
| **Textura de papel + Vinheta + Sombras** | PyCairo `OPERATOR_MULTIPLY` / `SOFT_LIGHT` | `blend_modes` (NumPy) | **Zero-dependência** (nativo em C via Cairo). |
| **Depth-of-Field (Blur por camada)** | Pillow `ImageFilter.GaussianBlur` (pré-calculado no cache) | Blur variável por depth map (`cv2`) | **Zero-dependência** para 3 planos discretos. |
| **Molduras (`rasgada`, `polaroid`, `recorte`)** | PyCairo path procedural + Pillow `MaxFilter(9)` | Máscaras PNG externas | **Zero-dependência** (determinístico e leve). |
| **Paralaxe 2.5D em 3 camadas** | Matriz de câmera diferencial no `palco.py` (BG 0.3x / MG 1.0x / FG 1.5x) | `DepthFlow` / `pixflow` / `cv2.remap` | **Zero-dependência** no render; `DepthFlow` opcional para clipes BG contemplativos. |
| **Recorte de 1º plano (FG → PNG RGBA)** | Recorte manual (GIMP/Photopea) ou `tipo: "foto"` com `moldura: "rasgada"` | `rembg` (U²-Net/BiRefNet) ou `SAM 2` | **IA offline** via script `preparar_foto.py` quando houver muitas fotos. |
| **Fatiamento automático por profundidade** | Separação manual em 2–3 arquivos | `Depth-Anything-V2` (ONNX CPU ou PyTorch GPU) | **IA offline** (1× por foto). |
| **Preenchimento de buracos no fundo (Inpainting)** | Overscan menor ou recorte sem deslocamento extremo | `IOPaint` / `simple-lama-inpainting` (LaMa) ou `cv2.inpaint` | **IA offline** (LaMa) sempre que o FG for recortado da própria foto BG. |

---

## 5. Proposta Prática de Integração na `fabrica-palito`

### 5.1 Bridge Pillow → PyCairo Sem NumPy e Com Cache
Validado no Python 3.12.3 + Pillow 10.2.0 + PyCairo 1.25.1 local:
- **Fotos opacas (`RGB24`):** `bytearray(img.convert("RGB").tobytes("raw", "BGRX"))` → `cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_RGB24, w, h)`.
- **Recortes com alfa (`ARGB32` premultiplicado sem NumPy):** separar `a = img.getchannel("A")` antes da gradação RGB; após graduar `(r, g, b)`, premultiplicar cada canal com `ImageChops.multiply(c, a)`, recombinar em RGBA e converter com `bytearray(pm.tobytes("raw", "BGRA"))` → `cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, w, h)`.
- **Cache em memória:** `@lru_cache(maxsize=32)` chaveado por `(path, mtime, mundo, tratamento, blur, largura_alvo, borda_recorte)` — todo custo de Pillow/blur roda **1× na carga**, preservando o desempenho de renderização em 60 fps (`exposicao: 2`).

### 5.2 Schema Retrocompatível no `episodio.json` (`versao: 1`)
Aceita `.jpg`, `.jpeg`, `.png` e `.webp` via Pillow em dois modos complementares:

**A) Cenário fotográfico em 3 camadas no plano (`camadas_foto`):**
```json
{
  "id": "hiroshima-1945",
  "mundo": "kraft",
  "fala": "...",
  "camera": [[0, 480, 270, 1.0], ["@explosao", 508, 262, 1.14]],
  "camadas_foto": {
    "tratamento": "duotone",
    "papel_multiply": 0.45,
    "vinheta": 0.25,
    "sombra_chao": {"modo": "foto", "intensidade": 0.52, "luz_x": 0.35},
    "fundo":  {"arquivo": "fotos/bg.jpg",  "paralaxe": 0.3, "blur": 2.8, "opacidade": 0.92},
    "meio":   {"arquivo": "fotos/mid.png", "paralaxe": 1.0, "blur": 0.0, "moldura": "recorte"},
    "frente": {"arquivo": "fotos/fg.png",  "paralaxe": 1.5, "blur": 1.2, "opacidade": 1.0}
  },
  "elementos": [ ]
}
```

**B) Foto animável como elemento editorial (`tipo: "foto"` em `elementos`):**
```json
{
  "id": "doc-arquivo",
  "tipo": "foto",
  "arquivo": "fotos/nagasaki.jpg",
  "pos": [[0, 680, 420, 0.95], ["@arquivo", 650, 390, 1.05]],
  "angulo": [-3.5],
  "largura": 380,
  "paralaxe": 1.0,
  "tratamento": "duotone",
  "moldura": "polaroid",
  "rotulo": "Agosto, 1945",
  "papel_multiply": 0.40,
  "blur": 0.0,
  "sombra": true
}
```

### 5.3 Pontos Exatos de Modificação na Codebase

| Arquivo | Mudança Proposta |
| --- | --- |
| `palito youtube/scripts/foto_camada.py` *(novo)* | Espelha `svg_cairo.py`: carga/gradação Pillow (`duotone`, `desaturado`, `jornal`, `natural`), bridge `RGB24`/`ARGB32` sem NumPy, cache `@lru_cache`, molduras (`cheia`, `rasgada`, `polaroid`, `recorte`) e helpers de vinheta. |
| `fabrica-palito/arte.py` | Adicionar `textura_papel_overlay(mundo)` (cacheada, base branca + fibras) e estender `sombra()` com `modo="foto"` (AO de contato + sombra projetada direcional em `OPERATOR_MULTIPLY`). |
| `fabrica-palito/palco.py` | Em `Cena.desenhar`: aplicar matriz de câmera parametrizada por `paralaxe` (ordem: `papel` → `fundo` + `papel_multiply` + `vinheta` → `meio` + elementos `paralaxe=1.0` → `frente` → passe global sutil de papel → elementos `tela: true`). Em `Elemento`: suportar `tipo == "foto"` e campo opcional `paralaxe`. |
| `fabrica-palito/fabrica.py` *(~linha 173)* | Incluir caminhos de `camadas_foto` (`fundo`/`meio`/`frente`) e de elementos `tipo == "foto"` no conjunto `entradas` validado antes do render/prova. |
| `palito youtube/scripts/preparar_foto.py` *(novo, opcional offline)* | CLI independente (executável em `venv` com `rembg` / `Depth-Anything-V2` / `simple-lama-inpainting`) que recebe 1 foto e gera `bg.jpg` (inpainted), `mid.png` e `fg.png` (RGBA) prontos para o `episodio.json`. |

### 5.4 Roadmap Incremental de Implementação
1. **Fase 1 (Imediata — Zero Dependências):** implementar `foto_camada.py`, `textura_papel_overlay`/`sombra(modo="foto")` em `arte.py`, suporte a `camadas_foto` e `tipo: "foto"` em `palco.py`, e checagem de entradas em `fabrica.py`. Testar com 1 cena piloto (ex.: foto histórica em Kraft/duotone + 2 palitinhos + 1 foto `polaroid`).
2. **Fase 2 (Pré-processamento IA Opcional):** criar `venv` dedicado (ou fluxo externo) para `preparar_foto.py` combinando `Depth-Anything-V2` + `rembg` + `LaMa` para automatizar a geração de camadas `bg`/`mid`/`fg` em episódios com dezenas de fotografias.
