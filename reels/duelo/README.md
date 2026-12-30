# Reels promocional: a batalha das 6h da manhã

Vídeo vertical (1080x1920, 30 fps, 50 s) em tela dividida: Time Chute (cima) × Time Banzeiro (baixo), com relógio no centro (05:45 → 07:10).
- Três rounds: decisão, estrada e areia.
- Pausa interativa com 3·2·1.
- Placar final e CTA para banzeirosurf.com.

Mostra só recursos reais do site: 22 praias de SC, picos perto de você, atualização a cada hora, 7 dias + melhor dia, hora a hora e satélite. As praias saem de `../../index.html`. As telas de previsão são simulação ilustrativa da interface.

Feito em Python, Pillow e ffmpeg, com a identidade de `../comum/marca.py`. A trilha pop crescente é gerada por código em `audio.py`.

- `timeline.py`: cenas, narração, tempos e relógio.
- `render.py`: animação. Rode `python3 render.py` para o vídeo e `--capa` para a thumbnail.
- `audio.py`: trilha, efeitos e mixagem com a locução opcional de `midia/locucao/`.
- `roteiro.md`: roteiro sincronizado, texto por blocos, stickers, capa e legenda.

Os vídeos saem em `out/`, que não vai para o git.
