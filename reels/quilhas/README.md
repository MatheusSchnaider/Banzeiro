# Reels "Quilhas" do Banzeiro

Vídeo explicativo de 56 s, em formato vertical (1080 × 1920, 30 fps), sobre configurações de quilha: monoquilha, biquilha, triquilha e quadriquilha. Os gráficos, as animações, a trilha de reggae e os efeitos são gerados por código, sem nenhum arquivo de mídia de terceiros. O roteiro completo está em [`roteiro.md`](roteiro.md).

## Como rodar

Precisa de Python 3 com Pillow, NumPy e SciPy, e do `ffmpeg` instalado.

```bash
pip install pillow numpy scipy
```

```bash
python3 render.py
```

O vídeo sai em `out/banzeiro_quilhas_gancho-B.mp4`, junto com `out/legendas_gancho-B.srt`. Outras opções:

```bash
python3 render.py --todos
```

```bash
python3 render.py --gancho A --legendas
```

```bash
python3 render.py --quadros 1.0 18.5 46.5
```

`--todos` gera os três ganchos (A, B e C). `--legendas` queima a narração como legenda. `--quadros` salva só quadros de prévia em PNG.

## Placeholders de mídia (opcionais)

Sem nenhum arquivo extra, o vídeo sai completo, só com gráficos, trilha e efeitos. Para enriquecer, coloque os arquivos abaixo e rode de novo:

| Arquivo | Uso |
|---|---|
| `midia/locucao/gancho.wav` | Locução do gancho B (o principal) |
| `midia/locucao/gancho_A.wav`, `gancho_C.wav` | Locução dos ganchos alternativos |
| `midia/locucao/contexto.wav`, `single.wav`, `twin.wav`, `thruster.wav`, `quad.wav`, `dica.wav`, `desafio.wav`, `cta.wav` | Locução de cada cena (também aceita `.mp3` e `.m4a`) |
| `midia/cenas/<cena>.mp4` | Vídeo de fundo de uma cena, por exemplo uma filmagem de surf em `twin.mp4`. É recortado para 9:16 e fica escurecido atrás dos gráficos |

Cada locução começa 0,1 s depois do início da sua cena, e a trilha abaixa sozinha quando há voz.

## Arquivos

- `timeline.py`: durações, textos de tela, narração, ganchos e notas dos medidores. Mude o conteúdo aqui.
- `render.py`: desenho das cenas e codificação do vídeo.
- `audio.py`: trilha de reggae, efeitos sincronizados, mistura da locução e volume final (-14 LUFS).
- `fonts/Manrope.ttf`: a mesma fonte do site, com licença SIL Open Font License (`fonts/OFL.txt`).
