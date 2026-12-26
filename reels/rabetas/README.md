# Reels: por que a rabeta muda tudo

Mesma silhueta de prancha com morph da rabeta (Squash, Swallow, Round e Pin), contorno-fantasma,
fluxo de água, arco na onda, barras comparativas, dica, desafio e CTA. 59 s, 9:16, 3 ganchos.
Roteiro, narração, stickers e capa em `roteiro.md`.

    pip install pillow numpy scipy
    python3 render.py --todos         # out/banzeiro_rabetas_gancho-{A,B,C}.mp4 + .srt
    python3 render.py --capa
    python3 render.py --cena swallow  # um estado isolado: squash, swallow, round, pin, regra, dica, desafio, cta

- `timeline.py`: ganchos, cenas, falas e tempos.
- `render.py`: geometria das rabetas (`_forma`), morph, fluxo, arco, barras e cenas.
- `audio.py`: surf rock leve (Lá maior, 118 BPM) e efeitos; locução opcional em `midia/locucao/`.
