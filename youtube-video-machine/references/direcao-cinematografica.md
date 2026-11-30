# Direção Cinematográfica, Jogo de Câmera e Profundidade (Padrão Filme)

Regras destiladas de skills internacionais de direção e decupagem pesquisadas no GitHub em múltiplos idiomas:
- **Chinês:** [`alchaincyf/huashu-art-motion`](https://github.com/alchaincyf/huashu-art-motion) (`镜头语言.md` / `镜头表模板.md`), [`s1dashu/director`](https://github.com/s1dashu/director), [`RainLib/AI-Storyboard`](https://github.com/RainLib/AI-Storyboard), [`cyuanxv/ai-mandrama-skills`](https://github.com/cyuanxv/ai-mandrama-skills)
- **Inglês / Russo:** [`smixs/visual-skills`](https://github.com/smixs/visual-skills) (`video/SKILL.md` & `dramaturgy.md`)
- **Coreano / Chinês:** [`jijiutong/ai-visual-director`](https://github.com/jijiutong/ai-visual-director)
- **Português / Espanhol:** [`inematds/videoanima-skill`](https://github.com/inematds/videoanima-skill) (`decupagem.yaml` / `gramatica.py`)

---

## 1. Regra Anti-PowerPoint (Nunca faça planos chapados)
* **Proibido** manter todas as cenas na mesma distância de corpo inteiro (`zoom 1.0–1.15`). Um zoom lento igual em todo plano parece apresentação de slides, não cinema.
* **Alterne a escala de enquadramento a cada corte** (`2,0s` a `4,5s` por plano em cenas dramáticas):
  * **`PG` (Plano Geral / Wide `0.75x–1.0x`):** Mostra geografia, cidade, escritório inteiro ou multidão (`6 a 16+ personagens`).
  * **`PM` (Plano Médio `1.35x–1.65x`):** Cintura para cima — ação física, objetos na mão, postura corporal.
  * **`PP` (Primeiro Plano / Close-Up `2.0x–2.6x`):** Ombros e cabeça — reação nos olhos e sobrancelhas (nosso elenco não tem boca; o rosto fala pelos olhos!).
  * **`PD` (Plano Detalhe / ECU `2.8x–3.8x`):** Relógio, janela, mapa, mão segurando objeto, olhar tenso.
  * **`OTS` (Over-the-Shoulder) + Contraplano:** Silhueta grande de um personagem em primeiro plano na borda da tela (`scale 2.2x+`, tom mais escuro) olhando para quem fala; no corte seguinte, inverte o ângulo mostrando a reação dos ouvintes.

## 2. Profundidade em 3 Planos (Paralaxe Real)
Toda cena narrativa deve ser montada em **3 camadas com velocidades de câmera diferentes**:
1. **Fundo (Parallax `0.25x–0.45x`):** Arquitetura, horizonte, silhuetas menores (`scale 0.55x–0.75x`), multidão ao fundo.
2. **Plano Médio (Parallax `1.0x`):** Protagonista, colegas, objetos principais e pontos de contato (IK).
3. **Primeiro Plano / Foreground (Parallax `1.45x–1.85x`):** Transeuntes passando perto da lente, ombros de plateia, molduras de janela, mesas ou objetos grandes nas bordas (em silhueta escura ou semi-transparente) para criar sensação imediata de câmera física.

## 3. Regra de Vai-e-Vem da Câmera ("推近要有来有回")
* **Nunca** faça 3 planos seguidos só dando zoom-in (`push`).
* Alterne os verbos de câmera conforme a intenção emocional:
  * **Corte seco / Jump-in (`cut`):** Troca instantânea de `PG` para `PP` (reação) ou `OTS` para `Contraplano`.
  * **Push-in lento (`0.6–1.5s`):** Aumenta foco ou tensão antes de uma revelação.
  * **Pull-out (`0.8–1.8s`):** Começa fechado num detalhe (`PP`/`PD`) e abre revelando a multidão ou escala do desastre.
  * **Punch-in rápido (`0.22–0.35s`):** Ênfase seca em número-chave, virada ou impacto (no máximo 1/3 dos cortes).
  * **Tracking lateral (`glide`):** Acompanha o personagem andando enquanto o fundo e o primeiro plano deslizam em velocidades diferentes.

## 4. Multidões e Vida de Cena
* Ruas, estações, abrigos, escritórios e auditórios **nunca** devem parecer vazios com apenas 1–3 bonecos.
* Preencha cenas públicas com **6 a 16+ personagens variados** do catálogo de 40 arquétipos (`puppet_30.py`), usando **sementes (`seed`) distintas** e velocidades de passo ligeiramente diferentes para que ninguém ande em sincronia robótica e a cabeça nunca trema.
