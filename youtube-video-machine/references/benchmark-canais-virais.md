# Benchmark Empírico de Canais Virais (Palito, Pintura, História & Explicativos)

Análise estrutural, visual, de retenção e empacotamento extraída diretamente dos 8 canais de referência do YouTube (metadados reais, capítulos e thumbnails medidos em 24/11/2026) — adaptada para a estética oficial do canal **Palito YouTube** (**40 bonecos Bean-Body sem boca**, **Dual-World Creme/Kraft**, **1080p 60 FPS** e **fotos reais em 3 camadas**).

---

## 1. Matriz Comparativa dos 8 Canais de Referência

| Canal | Vídeos Estudados (Duração / Views / Capítulos) | O Que Copiar (Engenharia de Retenção) | O Que Evitar / Como Adaptamos |
| :--- | :--- | :--- | :--- |
| **[The Paint Explainer](https://www.youtube.com/channel/UCnwUjPK7dXety-AJ4fNw_RQ)** | `rmLKHxooOWk` (`12m35s`, `4,18M`, `12` caps)<br>`lBM5hFghYzw` (`19m17s`, `1,25M`, `13` caps)<br>`yVN20FcBbwM` (`19m42s`, `2,38M`, `24` caps) | **Antologia rápida:** abertura em `0:00` já dentro do Caso #1; ritmo de 45s–90s por história; *Open Loops* entre casos (*"Mas isso não foi nada perto do próximo..."*); thumbnails quase sem texto focadas na cena absurda. | Não usar fundo branco chapado de MS Paint nem personagens com boca gritando; aplicamos essa velocidade sobre o papel Creme/Kraft com os nossos 40 Bean-Body sem boca. |
| **[Simple Paint](https://www.youtube.com/channel/UCXbCOOoXE09V6StOp0gbTFQ)** | `YJSq60sT6fc` (`13m35s`, `305k`, `12` caps)<br>`mq9_6yAfNbo` (`10m04s`, `2,18M`, `3` caps profundos)<br>`IpHuv8XSeFY` (`16m36s`, `3,85M`, `8` caps) | **Diagramas em corte transversal** (caverna, subsolo, anatomia); **medidores de probabilidade** (`0.1% SURVIVAL`); thumbnails com **split binário** (`CHERNOBYL \| HIROSHIMA`) ou **número chocante**. | Evitar grafismo amador ou sangue explícito excessivo; na fábrica usamos `corte_transversal` e `medidor` com traço limpo Teal/Espresso. |
| **[Chat History](https://www.youtube.com/channel/UCicVSNyM7PMXEzdoAsTB02w)** | `vyy2JuThi9w` (`10m50s`, `1,37M`, `6` caps)<br>`-K5JVE03paw` (`17m45s`, `3,55M`, `7` caps)<br>`ArrOpOpd-qs` (`16m51s`, `4,0M`) | **Humor seco/deadpan** quebrando senso comum; **carimbo inclinado** (`NEVER HAPPENED.`); colagem híbrida misturando bonecos palito com mapas e recortes históricos reais. | Não deixar recortes "flutuando" sem integração de cor: usamos `foto_camada.py` (`duotone`/`jornal`, `polaroid`/`rasgada`). |
| **[Serious History](https://www.youtube.com/channel/UCXI2sj5kaCfMCkYcGk1m44A)** | `HZjbmS_PS0I` (`16m09s`, `1,87M`, `7` atos)<br>`0fA_SpTVBnE` (`17m29s`, `2,77M`, `4` histórias) | **Mini-docs profundos** (`3–5 min` por caso) com arco dramático completo (ascensão → traição/erro → vingança/virada); mistura de coroas, capas e retratos em colagem. | Não segurar cenas estáticas por mais de 4,5s: cortamos entre `PG`, `PM`, `PP` nos olhos e `OTS`. |
| **[The Curious Stick](https://www.youtube.com/channel/UCudHk0lCu5zMD1bBQgzNeVw)** | `kiqiQzn12rc` (`11m02s`, `4,45M`, `12` batidas de `40–80s`) | **Abertura *In Medias Res*** (`0:00 The horse` → `1:21 Two days earlier`); **corte transversal noturno** mostrando dois lados de uma armadilha; **setas táticas**; thumbnail de cena tensa com **2 palavras** (`THEY'RE AWAKE`). | Usar nossa `multidao` (`exercito`) com `seed` fixa para que legiões/multidões nunca tenham cabeças tremendo. |
| **[Sam O'Nella Academy](https://www.youtube.com/channel/UC1DTYW241WD64ah5BFWn4JA)** | `MGVraepNj04` (`11m59s`, `19,5M`, `11` atos)<br>`nYHDj2sB-rc` (`7m49s`, `20,6M`, `4` atos) | **Escalada absurda + humor acadêmico seco** (*deadpan*); gags visuais literais; micro-texto de 1–3 palavras na thumbnail (`HE KILLED GARFIELD`, `TARARRE`). | Evitar arte propositalmente tosca fora do padrão do canal; manter gags literais com nossos 40 personagens e props vetoriais. |
| **[Casual Guy Talks](https://www.youtube.com/channel/UC78xDmQcg8Dyhxxym6JBIKA)** *(Anti-Padrão)* | `FyfH7AFYPi0` (`10m52s`, `976` views, `12` caps) | **O que NÃO fazer (prova empírica de 976 views vs 4,1M no mesmo tema):** *(Ver Seção 3 abaixo).* | Nunca abrir com 14s de intro genérica; nunca repetir o título inteiro na thumbnail; nunca amontoar 6 bonecos num fundo branco vazio. |
| **[Little Bit Better](https://www.youtube.com/@littlebitbetter7)** | Referência-base da fábrica (`exposicao: 2`, `1080p 60 FPS`) | **Acabamento cinematográfico:** sistema Dual-World Creme/Kraft, prancheta puxada à mão, bonecos Bean-Body sem boca, transições limpas e legibilidade impecável. | Manter a retenção rápida dos canais acima sem perder o acabamento de filme desta referência. |

---

## 2. Os 3 Formatos Virais Padronizados (Escolha no `/setup`)

| Formato | Estilo de Referência | Duração Típica | Estrutura de Capítulos e Ritmo |
| :--- | :--- | :--- | :--- |
| **Formato A — Antologia Rápida / Lista** | *The Paint Explainer*, *Chat History*, *Simple Paint (12 caps)* | `8–20 min` | **`6 a 12+` casos** de `45s–120s` cada. **Regra `0:00`**: abre direto no Caso #1. Ciclo por caso: *Setup seco → Escalada → Erro/Virada → Punchline + Open Loop* para o caso seguinte. |
| **Formato B — Mini-Docs Profundos** | *Simple Paint (Mergulhadores)*, *Serious History* | `10–18 min` | **`3 a 4` histórias** de `3–5 min` cada, divididas em sub-atos de `60–90s` (*Cenário → Armadilha/Erro → Clímax no medidor/corte transversal → Consequência*). |
| **Formato C — História Única / Tática *In Medias Res*** | *The Curious Stick*, *Sam O'Nella*, *Little Bit Better* | `1–5 min` ou `6–14 min` | **1 tema contínuo** fatiado em batidas dramáticas de `40–80s`. Abre no ápice da tensão (`0:00–0:35`) antes do recuo temporal (*"Dois dias antes..."*). |

---

## 3. Ciência de Thumbnail e Título (Regras Anti-Amador)

Comparando `rmLKHxooOWk` (`4,18M` views) e `kiqiQzn12rc` (`4,45M` views) contra `FyfH7AFYPi0` (`976` views):

### Proibições Absolutas
1. **NUNCA** repita o título do vídeo dentro da thumbnail em frases longas (ex.: *"History's Craziest Coincidences That Sound Totally Fake!"*).
2. **NUNCA** coloque sufixos de formato no título do YouTube como `"| animação de palitinho"` ou `"| stick figure animation"`.
3. **NUNCA** desperdice os segundos `0:00–0:15` com vinheta, saudação (*"Fala pessoal..."*) ou explicação do título — entre em ação no segundo `0:00`.
4. **NUNCA** amontoe bonecos soltos sem cenário, profundidade (`3 planos`) nem ponto focal único.

### Os 4 Estilos Comprovados de Thumbnail (`gerar_kit_publicacao.py --estilo`)
Use sempre **0 a 3 palavras complementares** ao título (legibilidade instantânea no celular):
1. **`tensao`** *(The Curious Stick `4,45M`)*: Fundo escuro noturno / Kraft tenso ou foto real em duotone, corte dramático de cena e micro-texto amarelo ouro de 2 palavras no canto superior (ex.: `"ELES ACORDARAM"`).
2. **`sobrevivencia`** *(Simple Paint `2,18M`)*: Número chocante gigante no topo (`"0,1% CHANCE"`), barra de risco crítica e cena diagramática de perigo com personagem Bean-Body.
3. **`split`** *(Simple Paint `3,85M`)*: Divisão vertical de alto contraste (`Creme` à esquerda vs `Kraft/Terracotta` à direita), manchete em 2 blocos (`"HIROSHIMA|NAGASAKI"`) e dois personagens/estados opostos.
4. **`mito`** *(Chat History `3,55M` / Sam O'Nella `19,5M`)*: Fundo Creme limpo, carimbo inclinado gigante (`"NUNCA OCORREU"` ou `"MENTIRA"`), elenco reagindo pelos olhos/sobrancelhas + foto histórica opcional em `polaroid`/`recorte`.

---

## 4. A Fusão Vencedora do Canal Palito

```text
Retenção & Estrutura (The Paint Explainer / The Curious Stick / Simple Paint / Sam O'Nella)
   + Acabamento Visual Dual-World & Fluidez 60 FPS (Little Bit Better + puppet_30.py)
   + Fotos Históricas & Cenários 2.5D em 3 Camadas (foto_camada.py + preparar_foto.py)
   + 6 Primitivos Narrativos Nativos (corte_transversal, medidor, selo, capitulo, seta_tatica, multidao)
   = Vídeos Explicativos e Históricos de Alto CTR e Retenção sem Parecer "PowerPoint Amador"
```
