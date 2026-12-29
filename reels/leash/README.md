# Reels: tipos de leash (cordinha)

Vídeo vertical (1080x1920, 30 fps, 59 s) sobre como espessura, comprimento e ponto de fixação mudam o leash.
- Gancho do estilingue: o leash curto faz a prancha voltar no rosto.
- Corte transversal da corda em escala + arrasto na água para Comp, Regular e Grosso.
- Comprimento em 3 faixas: curto, na medida e longo.
- Tornozelo × panturrilha + anatomia do leash: destorcedor, protetor de rabeta e checagem antes de entrar.
- Desafio A/B/C com 3·2·1 e CTA.

Feito em Python, Pillow e ffmpeg, com a identidade de `../comum/marca.py`. A trilha surf-rock é gerada por código em `audio.py`.

- `timeline.py`: cenas, narração, tempos e espessuras.
- `render.py`: animação. Rode `python3 render.py` para o vídeo e `--capa` para a thumbnail.
- `audio.py`: trilha, efeitos e mixagem com a locução opcional de `midia/locucao/`.
- `roteiro.md`: roteiro sincronizado, texto por blocos, stickers, capa e legenda.

Os vídeos saem em `out/`, que não vai para o git.
