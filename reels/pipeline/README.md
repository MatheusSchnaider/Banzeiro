# Reels "Pipeline × Backdoor" do Banzeiro

Vídeo explicativo de 58 s em formato vertical (1080 × 1920, 30 fps) sobre a diferença entre Pipeline e Backdoor, que são o mesmo pico no North Shore de Oahu. Os gráficos, o diagrama animado da bancada, a trilha de reggae e os efeitos são gerados por código. O roteiro, a narração sincronizada e a legenda do post estão em [`roteiro.md`](roteiro.md).

## Como rodar

Precisa de Python 3 com Pillow, NumPy e SciPy, e do `ffmpeg` instalado.

```bash
pip install pillow numpy scipy
```

```bash
python3 render.py
```

O vídeo sai em `out/banzeiro_pipe_backdoor_gancho-C.mp4`, junto com `out/legendas_gancho-C.srt`. Outras opções:

```bash
python3 render.py --todos
```

```bash
python3 render.py --capa
```

```bash
python3 render.py --gancho A --legendas
```

`--todos` gera os três ganchos (A, B e C). `--capa` gera a capa em `out/capa_pipe_backdoor.png`. `--legendas` queima a narração como legenda.

## Áudio e locução

Sem locução, a trilha sai mais baixa (-18 LUFS), com whooshes nas transições, impacto no gancho e bipes na contagem. Assim sobra espaço para gravar a narração por cima em qualquer editor. A contagem 3 · 2 · 1 fica em silêncio de voz e de bateria, só com os bipes.

Para a locução entrar direto no render, grave um arquivo por cena em `midia/locucao/` e rode de novo:

| Arquivo | Cena |
|---|---|
| `gancho.wav` (ou `gancho_A.wav`, `gancho_B.wav`) | 0–3 s |
| `revelacao.wav` | 3–8 s |
| `pipeline.wav` | 8–17 s |
| `backdoor.wav` | 17–26 s |
| `comparativo.wav` | 26–34 s |
| `dica.wav` | 34–40 s |
| `desafio.wav` | 40–48 s (fale a pergunta, deixe de 2,2 s a 5,2 s em silêncio e fale a resposta) |
| `cta.wav` | 48–58 s |

Cada arquivo começa 0,1 s depois do início da cena (também aceita `.mp3` e `.m4a`). A trilha abaixa sozinha quando há voz, e o volume final vai para -14 LUFS. Um vídeo de fundo por cena pode ir em `midia/cenas/<cena>.mp4`.

## Arquivos

- `timeline.py`: durações, textos, falas com os segundos de cada uma e os três ganchos. Mude o conteúdo aqui.
- `render.py`: diagrama da bancada, cenas e codificação do vídeo.
- `audio.py`: trilha, efeitos sincronizados e mistura da locução.
- `../comum/`: identidade visual (`marca.py`), sons (`sons.py`) e a fonte Manrope, compartilhados entre os Reels.
