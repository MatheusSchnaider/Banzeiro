# Reels: volume da prancha (litragem)

Vídeo vertical (1080x1920, 30 fps, 59 s) sobre o que muda com cada faixa de volume.
- Corte na linha d'água com o bonequinho remando, em três faixas: pouco volume, equilibrado e muito volume.
- Mini patinho (duck-dive), medidor de litros com ~L/kg (referência ~75 kg) e barras comparativas.
- Distribuição da espuma: duas pranchas de 30 L em corte transversal.
- Convite para o site: banzeirosurf.com, olhar o mar antes de escolher a prancha.
- CTA final.

Feito em Python, Pillow e ffmpeg, com a identidade de `../comum/marca.py`. A trilha de bossa é gerada por código em `audio.py`.

- `timeline.py`: cenas, narração, tempos e faixas de litros.
- `render.py`: animação. Rode `python3 render.py --todos` para os três ganchos e `--capa` para a thumbnail.
- `audio.py`: trilha, efeitos e mixagem com a locução opcional de `midia/locucao/`.
- `roteiro.md`: ganchos, roteiro sincronizado, texto por blocos, sticker, capa e legenda.

Os vídeos saem em `out/`, que não vai para o git.
