# Reels promocional "Banzeiro Surf em SC"

Vídeo de 34 s em formato vertical (1080 × 1920, 30 fps) que apresenta o Banzeiro Surf a surfistas de Santa Catarina, contado como uma conversa entre dois surfistas. Os gráficos, o mapa de SC com as 22 praias reais, a trilha (pop acústico de praia, 120 BPM) e os efeitos são gerados por código. A parte do site usa trechos da gravação de tela dentro de um celular. O roteiro, a narração sincronizada e a legenda do post estão em [`roteiro.md`](roteiro.md).

## Como rodar

Precisa de Python 3 com Pillow, NumPy e SciPy, e do `ffmpeg` instalado.

```bash
pip install pillow numpy scipy
```

```bash
python3 render.py
```

O vídeo sai em `out/banzeiro_promo_sc_gancho-A.mp4`, junto com `out/legendas_gancho-A.srt`. Outras opções:

```bash
python3 render.py --todos
```

```bash
python3 render.py --capa
```

`--todos` gera os três ganchos (A, B e C) e `--capa` gera `out/capa_promo_sc.png`. Também há `--legendas`, para queimar a narração como legenda, e `--quadros`, para salvar quadros de prévia.

## Mídia

| Arquivo | Uso |
|---|---|
| `midia/tela.mp4` | Gravação de tela do site no celular, na vertical. **Necessária** para os cards de recurso; não vai para o Git por causa do tamanho. Os trechos usados (início, fim e velocidade) estão em `timeline.TRECHOS`. Sem ela, o celular mostra um aviso no lugar da tela |
| `midia/locucao/<cena>.wav` | Locução por cena, opcional: `gancho`, `resposta`, `melhor_pico`, `sete_dias` (a fala segue durante `hora_a_hora`), `satelite`, `mapa`, `interacao`, `cta`. Use `gancho_B.wav` / `gancho_C.wav` para os outros ganchos. Também aceita `.mp3` e `.m4a` |
| `midia/cenas/<cena>.mp4` | Vídeo de fundo opcional de uma cena, escurecido atrás dos gráficos |

Sem locução, a trilha sai a -18 LUFS, com espaço para a voz. Com locução, a música abaixa sozinha quando há fala, e o volume final vai para -14 LUFS.

As 22 praias do mapa são lidas do `index.html` do site. Se uma praia entrar ou sair do site, o mapa acompanha.
