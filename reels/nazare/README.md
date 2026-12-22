# Reels "Como funciona Nazaré"

Vídeo de 85 s em formato vertical (1080 × 1920, 30 fps) que explica por que as ondas de Nazaré ficam gigantes. Tudo é gerado por código: mapa batimétrico, perfil submarino, gráfico do swell, simulação das frentes de onda, fórmula em camadas, tela dividida, desafio, trilha e efeitos. O roteiro, a narração sincronizada, os stickers e a legenda do post estão em [`roteiro.md`](roteiro.md).

## Como rodar

Precisa de Python 3 com Pillow, NumPy, SciPy e contourpy, e do `ffmpeg` instalado.

```bash
pip install pillow numpy scipy contourpy
```

```bash
python3 render.py
```

O vídeo sai em `out/banzeiro_nazare_gancho-A.mp4`, junto com `out/legendas_gancho-A.srt`. Outras opções:

```bash
python3 render.py --todos
```

```bash
python3 render.py --capa
```

`--todos` gera os três ganchos (A, B e C). O corpo do vídeo, a partir dos 4 s, é renderizado uma vez só e emendado a cada gancho. `--capa` gera `out/capa_nazare.png`. Também há `--legendas`, para queimar a narração como legenda, e `--quadros`, para salvar quadros de prévia. Os quadros são renderizados em paralelo, um processo por núcleo.

## Arquivos

| Arquivo | Uso |
|---|---|
| `timeline.py` | Ganchos, cenas, durações e narração; gera as legendas `.srt` |
| `batimetria.py` | Costa aproximada, modelo do fundo com o canhão (~218 km, até ~5.000 m) e simulação do tempo de chegada das frentes de onda |
| `render.py` | As 10 telas e a montagem do vídeo |
| `audio.py` | Trilha atmosférica e efeitos |

A identidade (cores, fonte Manrope, logo) e os sons básicos vêm de `../comum/`.

## Mídia opcional

| Arquivo | Uso |
|---|---|
| `midia/locucao/<cena>.wav` | Locução por cena: `gancho`, `mapa`, `perfil`, `swell`, `frentes`, `camadas`, `comparativo`, `forte`, `desafio`, `cta`. Use `gancho_B.wav` / `gancho_C.wav` para os outros ganchos. Também aceita `.mp3` e `.m4a` |
| `midia/cenas/<cena>.mp4` | Vídeo de fundo opcional de uma cena, escurecido atrás dos gráficos |

Sem locução, a trilha sai a -18 LUFS, com espaço para a voz. Com locução, a música abaixa sozinha quando há fala, e o volume final vai para -14 LUFS.

Os mapas são diagramas esquemáticos com profundidades aproximadas, e a tela avisa isso.
