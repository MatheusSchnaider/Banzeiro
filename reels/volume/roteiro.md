# Volume da prancha: o que muda com cada litragem (Reels / TikTok)

1080x1920 · 30 fps · **59 s** · narração com 146 palavras (gancho A) · trilha de bossa praiana em Ré maior, 124 BPM

Todos os litros usam um **surfista de referência de ~75 kg** e são **faixas aproximadas (~)**: mudam com nível, preparo físico, idade e tipo de onda. A nota aparece na tela em todas as cenas com números.

## 1. Três opções de gancho (0–3 s)

| | Tipo | Na tela | Narração |
|---|---|---|---|
| **A** (principal) | Erro de copiar a litragem dos prós | Copiou a litragem / do seu ídolo? / **TÁ AFUNDANDO.** | "Copiou a litragem do pró e tá afundando na remada?" |
| B | Dor na remada | Rema, rema / e não entra? / **PODE SER O VOLUME.** | "Rema, rema e não entra na onda? Pode ser o volume." |
| C | Curiosidade | Poucos litros / mudam / **O SEU SURF INTEIRO.** | "Sabia que poucos litros mudam o seu surf inteiro?" |

Visual dos três ganchos:
- **0–1,5 s:** bonequinho remando numa prancha de "litragem de pró: ~24 L". O deck está lavado, ele sua e a prancha afunda.
- **1,5 s:** tranco com respingo. A tela divide em "afunda ✗" × "desliza ✓", com "volume errado trava o surf inteiro".

## 2. Roteiro sincronizado (gancho A)

| Início–fim | Visual / animação | Na tela | Narração |
|---|---|---|---|
| 0:00–0:03 | Gancho: texto em pancada, prancha afundando, depois a tela dividida | ver acima | "Copiou a litragem do pró e tá afundando na remada?" |
| 0:03–0:09 | Corte na linha d'água: a prancha engrossa e afina e sobe e desce, com as setas de empuxo | "Litros = flutuação" · comprimento × largura × espessura × curvas = o espaço total que a prancha ocupa · "− litros = afunda mais" / "+ litros = boia mais alto" | "Litragem é o tamanho total da prancha. Na água, vira flutuação." / (0:06,6) "Menos litro, afunda. Mais litro, boia." |
| 0:09–0:17 | Linha d'água: senta funda e o deck é lavado. Mini patinho vai fundo e "passa por baixo". | Medidor **~26–29 L · ~0,35–0,39 L/kg** · "senta fundo · crava a borda", depois "O preço: remada pesada, entra tarde" · barras: Remada · Patinho · Controle na cavada · Estabilidade | "Pouco volume: senta fundo, fura fácil e crava a borda." / (0:13) "O preço? Remada pesada e entra tarde na onda." |
| 0:17–0:25 | O medidor desliza. A prancha sobe até o meio-termo e o patinho fica no meio. | **~30–33 L · ~0,40–0,44 L/kg** · "equilíbrio na linha d'água", depois "entra bem · embalo · fura sem sofrer" | "Volume equilibrado: o dia a dia do intermediário." / (0:20) "Entra bem, atravessa seção com embalo e ainda fura sem sofrer." |
| 0:25–0:33 | Boia alto e rema leve. No patinho a prancha não afunda e "a espuma te pega". | **~36–42+ L · ~0,48–0,56+ L/kg** · "fish · groveler · funboard" · "O preço: patinho difícil, borda quica" · selo (0:30,8–0:32,8) "mid-length / longboard: ~45–90+ L" | "Muito volume: boia alto, rema fácil e entra cedo, mesmo no mar fraco." / (0:29,4) "Mas pra afundar no patinho e cravar a borda, sofre." |
| 0:33–0:40 | Corte transversal de duas pranchas de **30 L** | Esquerda: ESPUMA NO PEITO, borda fina: "rema bem e crava a borda fácil" · Direita: ESPUMA NAS BORDAS, borda grossa: "boia muito de lado, mais força pra cavar" · "Mesma litragem, prancha completamente diferente." · "volume + distribuição + rocker + formato" | "E volume não é tudo: duas pranchas de trinta litros podem ser bem diferentes." / (0:37,4) "Manda onde a espuma fica." |
| 0:40–0:43,6 | Desafio: MAR 1 e MAR 2 lado a lado, chips 28 L e 38 L flutuando | "Qual litragem pra cada mar?" · MAR 1: 0,5 m gorda e fraca · MAR 2: 2,0 m cavada e rápida | "Mar fraco ou mar cavado: qual litragem pra cada um?" |
| **0:43,6–0:46,6** | **Contagem 3 · 2 · 1** | Círculo com o número + "Crava nos comentários!" | **(silêncio, só os bipes)** |
| 0:46,6–0:49 | Revelação + chime: os chips voam para o mar certo, com check | **MAR 1 → 38 L · MAR 2 → 28 L** · "Pro dia a dia? ~30–33 L." | "Fraco, trinta e oito. Cavado, vinte e oito." |
| 0:49–0:59 | CTA + assinatura | "Salva esse vídeo pra não errar na próxima prancha." · "Comenta: seu peso + litros da sua mágica" (ex.: 75 kg · 31 L) · "SEGUE @banzeirosurf" · "Volume certo, surf solto." | "Salva pra não errar na próxima prancha." / (0:52,2) "Comenta seu peso e quantos litros tem a sua mágica, e segue o @banzeirosurf." |

## 3. Texto por blocos (para gravar ou gerar em TTS)

Cada bloco gravado entra no início da sua cena, como `midia/locucao/<bloco>.wav`.

- **gancho** (gancho_B / gancho_C para os outros): Copiou a litragem do pró e tá afundando na remada?
- **volume**: Litragem é o tamanho total da prancha. Na água, vira flutuação. … Menos litro, afunda. Mais litro, boia.
- **pouco**: Pouco volume: senta fundo, fura fácil e crava a borda. … O preço? Remada pesada e entra tarde na onda.
- **medio**: Volume equilibrado: o dia a dia do intermediário. … Entra bem, atravessa seção com embalo e ainda fura sem sofrer.
- **alto**: Muito volume: boia alto, rema fácil e entra cedo, mesmo no mar fraco. … Mas pra afundar no patinho e cravar a borda, sofre.
- **espuma**: E volume não é tudo: duas pranchas de trinta litros podem ser bem diferentes. … Manda onde a espuma fica.
- **desafio**: Mar fraco ou mar cavado: qual litragem pra cada um? … *(pausa de 3 s: deixe silêncio no arquivo)* … Fraco, trinta e oito. Cavado, vinte e oito.
- **cta**: Salva pra não errar na próxima prancha. … Comenta seu peso e quantos litros tem a sua mágica, e segue o arroba banzeirosurf.

A narração diz "patinho" em vez de *duck-dive*. Os termos em inglês aparecem só na tela, mas se quiser ler:
- *duck-dive* = "dâk-dáiv"
- *groveler* = "gróveler"
- *funboard* = "fân-bórd"
- `L/kg` = "litros por quilo"

## 4. Sticker

- **Enquete** de 0:25 a 0:33 (cena do muito volume): "Na sua prancha hoje: sobra volume, falta volume ou tá cravada?"
- Opcional: **Quiz** de 0:40 a 0:46: "Mar 2 (2,0 m cavada): qual litragem?" 28 L · 38 L (certa: **28 L**).

## 5. Capa e legenda

**Título da capa:** "Quantos litros você precisa?" (arquivo `out/capa_volume.png`).

**Legenda:**

```
Copiou a litragem do pró e agora tá afundando na remada? 🏄‍♂️

Volume (litragem) é flutuação, e muda tudo: remada, patinho, entrada na onda e controle de borda.

📉 Pouco volume (~26–29 L): fura fácil e crava a borda, mas rema pesado
⚖️ Equilibrado (~30–33 L): o dia a dia do intermediário
📈 Muito volume (~36–42+ L): rema fácil e entra cedo, mas sofre no patinho

⚠️ Valores pra um surfista de ~75 kg, faixas aproximadas: nível, preparo, idade e onda mudam a conta. E volume não é tudo: onde a espuma fica, o rocker e o formato também mudam a prancha.

🧩 Desafio: mar 0,5 m fraco e mar 2,0 m cavado. 28 L ou 38 L pra cada? Crava nos comentários 👇

Comenta seu peso e quantos litros tem a sua mágica, salva pra não errar na próxima prancha e segue @banzeirosurf.

#surf #pranchadesurf #litragem #volume #shape #surfbrasil #dicasdesurf #banzeirosurf
```
