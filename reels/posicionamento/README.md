# Reels: erro de posicionamento no mar cheio

Bonequinho surfista que erra (fundo demais / ombro morto), se reposiciona e dropa certo.
59 s, 9:16, 3 ganchos. Roteiro, narração, stickers e capa em `roteiro.md`.

    pip install pillow numpy scipy
    python3 render.py --todos        # out/banzeiro_posicionamento_gancho-{A,B,C}.mp4 + .srt
    python3 render.py --capa
    python3 render.py --cena erro1   # estado isolado / replay: gancho, mare, erro1, erro2, certo, split, desafio, cta

- `timeline.py`: ganchos, cenas, falas e tempos (X, check, contagem).
- `render.py`: animação (boneco, corte lateral, vista de cima, tela dividida, quiz, CTA).
- `audio.py`: trilha pop praiana (Fá maior, 112 BPM) e efeitos; locução opcional em `midia/locucao/`.
