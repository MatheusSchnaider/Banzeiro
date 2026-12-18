# Reels "Quilhas": roteiro e pacote de edição

Vertical 9:16, 1080 × 1920, 30 fps, **56 s**. Identidade do Banzeiro, igual ao tema escuro do site: fundo `#102C3A`, texto `#F5F0E6`, acento `#E49A62`, apoio `#B8C9CD` / `#2F5A6B` / `#1D4554`, fonte **Manrope** e o logo de três ondas com a assinatura "BANZEIRO · SURF & OCEAN DATA".

O tom segue o do site: frases curtas, diretas, em português do dia a dia ("pra", "confere o mar"), fechando com "O mar não para."

## Ganchos (0 s a 3 s)

Os três abrem com o mesmo efeito: zoom rápido na rabeta, a quilha encaixando com som de impacto, clarão e tremida, e o texto entrando em seguida. Um corte seco aos 3 s leva à próxima cena.

| | Tipo | Texto na tela | Narração |
|---|---|---|---|
| **B (principal)** | Erro comum | Você culpa a prancha? / O problema pode ser a **QUILHA.** | "Você culpa a prancha? O problema pode ser a quilha." |
| A | Curiosidade | Mesma prancha, outro surf. / Só trocando a **QUILHA.** | "Mesma prancha, outro surf. Só trocando a quilha." |
| C | Afirmação direta | A quilha muda **TUDO** no seu surf. | "A quilha muda tudo no seu surf." |

Escolhi o **B** como principal porque fala de uma frustração que o surfista já viveu. Isso cria identificação e uma pergunta aberta na hora. O A depende de curiosidade, e o C é uma afirmação que o espectador pode ignorar.

## Timeline

| Tempo | Cena | Na tela | Narração | Som |
|---|---|---|---|---|
| 0–3 s | Gancho | Rabeta em close, quilha central encaixa, texto grande | (ver acima) | Silêncio curto → impacto + clique das quilhas; guitarra de reggae entra |
| 3–8 s | Contexto | "A quilha é o **LEME** da prancha"; prancha balançando com o fluxo de água; selos CORRE / SEGURA A BORDA / SOLTA NA CURVA | "A quilha é o leme da prancha: ela decide se você corre, segura a borda ou solta na curva." | Virada de bateria e a banda inteira entra aos 3 s; whoosh no corte |
| 8–15 s | Monoquilha (Single Fin) | Setup 1 de 4; a quilha cai na rabeta; 4 medidores; frase de apoio | "Monoquilha: linha clássica, curvas longas e muita estabilidade na reta. Só que a troca de borda é mais lenta." | Whoosh + clique da quilha |
| 15–22 s | Biquilha (Twin Fin) | Setup 2 de 4; selo "água livre no meio" | "Biquilha: sem quilha no meio, menos arrasto. A prancha fica solta e rápida, mas segura menos em onda cavada ou pesada." | Whoosh + 2 cliques |
| 22–29 s | Triquilha (Thruster) | Setup 3 de 4 | "Triquilha: o equilíbrio clássico. Projeção, controle e estabilidade pra batida e rasgada." | Whoosh + 3 cliques |
| 29–36 s | Quadriquilha (Quad) | Setup 4 de 4; selo "água livre no meio" | "Quadriquilha: a água passa livre pelo meio da rabeta. Muita velocidade, projeção e pegada em onda rápida, cheia ou tubular. O arco é um pouco mais travado que o da triquilha." | Whoosh + 4 cliques |
| 36–40 s | Dica relâmpago | Quilha pequena balançando (flex) × quilha grande com linha de rake | "Dica rápida: tamanho, inclinação e flex também contam. Menor e flexível solta; maior e rígida controla." | Whoosh |
| 40–48 s | Desafio | "Qual quilha você colocaria nesse mar?"; Mar 1: 0,6 m, onda pequena e cheia, 7 s; Mar 2: 1,8 m, rápida e tubular, 13 s; contagem 3-2-1 com "Crava nos comentários!"; revela BIQUILHA e QUADRIQUILHA; nota: "A triquilha também vai bem nos dois mares." | "Agora é com você: qual quilha você colocaria em cada mar? Crava nos comentários. Três, dois, um! Mar pequeno e cheio: biquilha. Mar rápido e tubular: quadriquilha." | Bateria e baixo param na contagem, com tique a cada segundo; sino + prato na revelação e a banda volta |
| 48–56 s | CTA | Assinatura Banzeiro; "Antes de escolher a quilha, **confere o mar.**"; "Boletim de ondas de 22 praias de SC"; botão banzeirosurf.com.br; selos SALVA / COMPARTILHA / SEGUE @banzeirosurf; "Comenta aí: qual é o seu setup?"; "O mar não para." | "Antes de escolher a quilha, confere o mar no Banzeiro. Boletim de ondas de 22 praias de SC. Salva esse vídeo e segue o @banzeirosurf." | Pops nos selos; acorde final |

### Medidores (1 a 5, comparando os quatro setups)

| Setup | Velocidade | Estabilidade | Projeção | Troca de borda |
|---|---|---|---|---|
| Monoquilha | 3 | 5 | 3 | 1 |
| Biquilha | 5 | 2 | 3 | 5 |
| Triquilha | 3 | 4 | 4 | 4 |
| Quadriquilha | 5 | 4 | 5 | 3 |

As notas são uma comparação didática, não uma medição. Para mudar, edite `METRICAS` e `SETUPS` em `timeline.py`.

## Gravação da locução

- Grave um arquivo por cena, com os nomes da tabela de placeholders no `README.md`, e respeite o tempo de cada cena. As narrações dos setups têm cerca de 7 s cada, então o ritmo é ágil.
- Use voz próxima, animada e sem formalidade, como quem conversa na areia antes de cair.
- Se a fala passar do tempo da cena, encurte o texto em `timeline.py` (o arquivo de legendas `.srt` acompanha a mudança).

## Legenda sugerida para o post

> Single, twin, thruster ou quad? A quilha muda tudo no seu surf 🏄
> Velocidade, estabilidade, projeção e troca de borda: entenda cada setup em menos de 1 minuto.
> E aí, qual quilha você colocaria em cada mar? Crava nos comentários 👇
> Antes de escolher, confere o mar no Banzeiro: boletim de ondas de 22 praias de SC.
> 👉 banzeirosurf.com.br (link na bio)
>
> #surf #quilhas #pranchadesurf #surfsc #twinfin #thruster #quadfin #singlefin #dicasdesurf
