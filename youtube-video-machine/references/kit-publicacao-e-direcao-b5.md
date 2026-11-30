# Kit de Miniatura (Thumbnail) e Publicação + Direção de Comédia Física e Alinhamento Whisper

Este guia incorpora na skill `palito-youtube` os três melhores subsistemas estudados no repositório open-source [`kaomei/stickman-video-director`](https://github.com/kaomei/stickman-video-director):

---

## 1. Alinhamento Automático de Áudio Externo via Whisper (`scripts/align_captions.py`)

Quando o usuário fornecer apenas o arquivo de áudio pré-gravado (ex.: exportado do **Google TTS com expressões**) sem um arquivo `palavras.json`:
1. Caso o pacote `openai-whisper` esteja disponível localmente, execute:
   ```bash
   python3 "palito youtube/scripts/align_captions.py" \
     "/caminho/para/audio_google_tts.mp3" \
     --output "/caminho/para/palavras.json" \
     --language pt
   ```
2. O script extrai `word_timestamps=True` e já salva no formato exato (`{"palavras": [{"texto": "...", "inicio_s": 0.0, "fim_s": 0.4}]}`) consumido tanto por `fabrica-palito/fabrica.py` (para deixas `@palavra`) quanto por `scripts/renderizar.py` (`tempo.palavra()`).
3. Caso o Whisper não esteja instalado na máquina, use [`scripts/inspecionar_audio.py`](../scripts/inspecionar_audio.py) + [`scripts/audio_analyzer.py`](../scripts/audio_analyzer.py) para alinhar pelas pausas reais (`silencedetect`).

---

## 2. Revezamento de Eventos Visuais ("Event Relay") e Comédia Física (Estilo B5)

Para manter retenção máxima em vídeos explicativos com o **Narrador em Primeiro Plano** (canto inferior direito ou esquerdo) e o **Palco de Ação** ao fundo:
- **Revezamento de Protagonismo Visual (*Main-Visual Handoff*)**:
  - Não deixe o mesmo objeto ou boneco parado durante todo o vídeo apenas com ícones flutuando ao redor.
  - Cada frase/ideia deve seguir o ciclo: **Entrada $\rightarrow$ Mudança Decisiva (Contato/Transformação) $\rightarrow$ Resultado Legível (Pausa Intencional) $\rightarrow$ Passagem de Bastão (Handoff)**.
- **Cartão de Ação antes do Código**:
  - Antes de animar um plano difícil, defina:
    1. `antes`: Qual é o estado visível antes da palavra-chave?
    2. `mudanca`: O que muda fisicamente na palavra-âncora (`@palavra`)?
    3. `resultado`: O que o espectador consegue ler mesmo com o som desligado?
- **Deformação Cômica Controlada vs. Anatomia do Rig**:
  - Os 40 bonecos Bean-Body mantêm comprimentos de braço fixos (`solve_2bone_ik`), pés apoiados no chão e cabeça sem boca conectada ao tronco.
  - Se um objeto estiver longe, **mova o boneco (`andar`) ou aproxime o objeto** — nunca estique o braço além do alcance natural.

---

## 3. Gerador de Miniatura (Thumbnail 16:9) e Pacote de Publicação YouTube (`scripts/gerar_kit_publicacao.py`)

Após o vídeo final ser aprovado (ou sempre que o usuário pedir a thumbnail e textos de publicação para o YouTube):

```bash
python3 "palito youtube/scripts/gerar_kit_publicacao.py" \
  "fabrica-palito/episodios/meu-episodio" \
  --estilo tensao \
  --formato A \
  --manchete "ELES ACORDARAM"
```

Os 4 estilos virais suportados (`--estilo`) baseiam-se em [`benchmark-canais-virais.md`](./benchmark-canais-virais.md):
- `tensao` *(The Curious Stick)*: cena dramática escura + micro-texto amarelo ouro de 2–3 palavras.
- `sobrevivencia` *(Simple Paint)*: número chocante gigante + barra de risco + personagem em perigo.
- `split` *(Simple Paint)*: divisão vertical Creme vs Kraft (`--manchete "LADO A|LADO B"`).
- `mito` *(Chat History / Sam O'Nella)*: carimbo gigante inclinado em Creme + reação + `--foto` opcional.

O utilitário gera automaticamente na pasta `publicacao/` do episódio:
1. **`thumbnail.png` (`1280×720`, 16:9)**:
   - Renderizada nativamente em vetor de alto contraste no estilo viral escolhido (personagens Bean-Body sem boca, foto opcional harmonizada via `foto_camada.py` e manchete curta de 0–3 palavras complementares que **nunca** repete o título completo).
2. **`metadata.md`**:
   - **5 Opções de Título** adaptadas ao `--formato` (`A` Antologia, `B` Mini-Docs, `C` História Única *In Medias Res*), sem sufixos amadores como `"| animação de palitinho"`;
   - **Descrição Pronta para Copiar + Capítulos Reais (Timestamps)** extraídos diretamente de `producao/mapa.json` (nunca inventados);
   - **Tags de SEO** pertinentes ao tema;
   - **Comentário Fixado (Pinned Comment)** com uma pergunta aberta que estimula respostas reais nos comentários;
   - **Checklist Pré-Publicação** (legibilidade mobile, contraste, fidelidade título-conteúdo e verificação de áudio/quadros).
