# Composição Mista (*Mixed Media*): Vídeos Reais + Vídeos/Imagens de IA + Boneco Palito 2D

Como canais documentais e explicativos de alta retenção (*Vox*, *Johnny Harris*, *Chat History*, *Serious History*) combinam **filmagens reais de arquivo**, **B-rolls gerados por IA** (Veo, Kling, Seedance, Runway), **fotografias recortadas** e **personagens palito 2D** no mesmo filme sem parecer uma colagem amadora.

---

## 1. A Pilha de 4 Camadas (*4-Track Mixed Media*)

Em vez de depender de *chroma key* verde (que deixa serrilhados e bordas verdes nos bonecos), o nosso pipeline compõe tudo em **4 camadas com canal alfa real (`ARGB32` / `BGRA`)**:

1. **Camada 1 — Base em Movimento (`1920×1080`, `60 FPS`):**
   - Clipe de vídeo real (`.mp4`/`.mov`) ou vídeo gerado por IA.
   - Clipes gravados a `24 fps` ou `30 fps` são normalizados para `60 fps` e têm o som ambiente silenciado ou reduzido para `-24 dB` (*ducking*), mantendo a locução em destaque.
2. **Camada 2 — Fotos 2.5D & Recortes (`foto_camada.py`):**
   - Fotografias reais ou imagens geradas por IA (Gemini) em moldura `polaroid`, `rasgada` ou `recorte`, ou cenários em 3 planos de profundidade (`0.3× / 1.0× / 1.5×`).
3. **Camada 3 — Overlay 2D Transparente (`PyCairo FORMAT_ARGB32`):**
   - Os **40 personagens Bean-Body sem boca** (`puppet_30.py`, `seed` estável), setas táticas, carimbos (`selo`), medidores e molduras editoriais desenhados com **fundo 100% transparente** (zero fundo verde!) e aplicados via filtro `overlay` do FFmpeg.
4. **Camada 4 — Passe Unificador Global (*O Segredo Anti-Colagem*):**
   - **Harmonização cromática do vídeo real/IA:** aplicar `desaturado` (~45% de saturação + levantamento leve de pretos) ou `duotone` Creme/Kraft para a filmagem nunca brigar com a tinta Teal (`#0F4B58`) ou Espresso (`#3D2B24`).
   - **Textura de papel em `blend=multiply` + grão fílmico sutil (`noise`):** "imprime" o vídeo real, o vídeo de IA e o boneco vetorial na mesma folha física.
   - **Sound design tátil:** `paper_flip`, `whoosh`, `click`, `thud` e `scribble` pontuando entradas de cena e carimbos, com áudio final normalizado em **`-16 LUFS`**.

---

## 2. Os 4 Modos de Mistura (`compor_video_misto.py`)

| Modo | Composição na Tela | Melhor Uso |
| :--- | :--- | :--- |
| **`cheio`** *(Overlay / PiP)* | Vídeo real ou de IA ocupa `1920×1080` harmonizado com textura de papel; boneco palito atua em primeiro plano no canto (`canto_dir`, `canto_esq`, `centro`) com rótulo e selo opcionais. | Comentário ao vivo sobre filmagem histórica, reação do narrador ou destaque com carimbo (`FATO REAL`). |
| **`janela`** *(Arquivo Editorial)* | O papel Creme ou Kraft cobre a tela toda; o vídeo real/IA roda **dentro de uma moldura editorial com sombra física** recortada via `OPERATOR_CLEAR` (`1080×620`), enquanto o boneco palito aponta ao lado. | Estética *Vox / Chat History* mantendo o DNA visual do canal 100% reconhecível. |
| **`split`** *(Tela Dividida)* | Metade esquerda em papel Creme/Kraft com boneco palito explicando; metade direita exibindo o vídeo real/IA com divisória firme e legenda no topo. | Comparação direta (*"O que dizem vs. O que aconteceu"*), antes/depois ou regra vs. evidência. |
| **Alternância por Corte (`2,0s–4,5s`)** | Blocos inteiros gerados pela `fabrica-palito` (`camadas_foto` + vetores) intercalados com clipes de `compor_video_misto.py` e concatenados no FFmpeg com o áudio master único. | Vídeos longos (`8–20+ min`) mantendo variedade visual constante sem cansar o espectador. |

---

## 3. Guia Rápido de Prompts para Vídeos/Imagens de IA Compatíveis com o Canal

Quando gerar B-roll em **Veo, Kling, Seedance, Runway** ou imagens no **Gemini** para misturar com os palitinhos:
* **Peça estética limpa e compatível:** *"Documentary archival style, muted desaturated colors, natural lighting, steady slow camera push, clean composition, no on-screen text, no watermarks, no subtitles."*
* **Evite cortes internos frenéticos no clipe de IA:** clipes de `4s–6s` com movimento contínuo único se encaixam muito melhor nos nossos cortes de `2,0s–4,5s`.
* **Para fotos/objetos no Gemini:** use `palito youtube/scripts/importar_prop.py` (sprites PNG/SVG) ou `palito youtube/scripts/preparar_foto.py` (camadas `bg.jpg` + `fg.png` com paralaxe 2.5D).

---

## 4. Referências Open-Source de Composição Mista
* [Anil-matcha/vox-ai-motion-graphics-generator](https://github.com/Anil-matcha/vox-ai-motion-graphics-generator) — Colagem estilo Vox + vídeo/foto + FFmpeg local.
* [kajisho5/remotion-ffmpeg-skill](https://github.com/kajisho5/remotion-ffmpeg-skill) — Receitas de composição `overlay` + B-roll + legendas com FFmpeg.
* [alichherawalla/video-overlay-kit](https://github.com/alichherawalla/video-overlay-kit) — Camadas de B-roll + overlays gráficos 2D sincronizados à narração.
