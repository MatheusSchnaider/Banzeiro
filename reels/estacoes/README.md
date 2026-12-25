# Reels: por que no verão tem menos onda

Mapa animado do Atlântico Sul (inverno: ciclones no sentido horário e swell S/SE; verão: ASAS no
sentido anti-horário, bloqueio e vento E/NE), motor do clima, perfil de período, mito, quiz e CTA.
67 s, 9:16, 3 ganchos. Roteiro, narração, checagem técnica, stickers e capa em `roteiro.md`.

    pip install pillow numpy scipy
    python3 render.py --todos           # out/banzeiro_estacoes_gancho-{A,B,C}.mp4 + .srt
    python3 render.py --capa
    python3 render.py --cena mapa_ver   # uma camada/estado isolado: termo_inv, mapa_inv, termo_ver, mapa_ver, periodo...

- `dados/america_sul.json`: contornos simplificados do Natural Earth 1:50m (domínio público).
- `timeline.py`: ganchos, cenas, falas e tempos.
- `render.py`: mapa, camadas (ciclone, ASAS, frentes, vento, swell), cenas.
- `audio.py`: trilha que cruza inverno (Ré menor, tambores) e verão (Fá maior, marimba); efeitos; locução opcional.
