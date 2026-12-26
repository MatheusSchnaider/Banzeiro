# Reels: Maral, terral ou lateral?

Vídeo vertical (1080x1920, 30 fps, 62,5 s) sobre como o vento muda a onda.
- Corte lateral da mesma onda base com maral, terral (fraco e forte) e lateral-terral.
- Vista de cima da praia com a deriva do lateral.
- Regra do ângulo da praia: o vento fica e a praia gira.
- Veredito, litoral recortado e desafio da península (vento N → S: A maral, B lateral, C terral).
- CTA final.

Feito em Python, Pillow e ffmpeg, com a identidade de `../comum/marca.py`. A trilha lo-fi é gerada por código em `audio.py`.

- `timeline.py`: cenas (gancho, regra, maral, terral, lateral, veredito, litoral, desafio, cta), narração e tempos.
- `render.py`: animação. Rode `python3 render.py --todos` para os três ganchos e `--capa` para a thumbnail.
- `audio.py`: trilha, efeitos e mixagem com a locução opcional de `midia/locucao/`.
- `roteiro.md`: ganchos, roteiro sincronizado, texto por blocos, stickers, capa e legenda.

Os vídeos saem em `out/`, que não vai para o git.
