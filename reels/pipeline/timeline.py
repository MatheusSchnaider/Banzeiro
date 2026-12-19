"""Linha do tempo, textos e narração do Reels "Pipeline x Backdoor" do Banzeiro.

render.py (imagem) e audio.py (trilha e efeitos) leem este arquivo. A narração de cada
cena está quebrada em falas com o segundo em que cada uma começa (relativo ao vídeo),
e daqui saem o roteiro sincronizado e o arquivo de legendas .srt.
"""

FPS = 30
W, H = 1080, 1920

# ---------------------------------------------------------------------------
# Ganchos (0 s a 3 s). O principal é o C (gancho quente da WSL).
# Cada linha: (texto, destaque)
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {
        "tipo": "Erro comum",
        "selo": "PIPE · BACKDOOR",
        "linhas": [("Pipe e Backdoor", False), ("são duas praias?", False), ("ERRADO.", True)],
        "falas": [(0.15, "Pipe e Backdoor são duas praias? Errado.")],
    },
    "B": {
        "tipo": "Curiosidade",
        "selo": "NORTH SHORE · OAHU",
        "linhas": [("A onda mais famosa", False), ("do mundo tem", False), ("DOIS NOMES.", True)],
        "falas": [(0.15, "Por que a onda mais famosa do mundo tem dois nomes?")],
    },
    "C": {
        "tipo": "Gancho quente da WSL",
        "selo": "ETAPA FINAL DA WSL",
        "linhas": [("Pipe e Backdoor", False), ("NÃO", True), ("são duas praias.", False)],
        "falas": [(0.15, "Vendo a WSL? Pipe e Backdoor não são duas praias.")],
    },
}
HOOK_PRINCIPAL = "C"

# ---------------------------------------------------------------------------
# Cenas: id, duração, falas [(segundo dentro da cena, texto)]
# ---------------------------------------------------------------------------
CENAS = [
    ("revelacao", 5.0, [(0.2, "É o mesmo pico, na mesma bancada."),
                        (2.5, "Muda o lado e o ângulo do swell.")]),
    ("pipeline", 9.0, [(0.3, "Pipeline é a esquerda."),
                       (2.0, "Tubo longo, fundo e aberto: o clássico da bancada."),
                       (5.6, "Acende com swell de oeste e oeste-noroeste.")]),
    ("backdoor", 9.0, [(0.3, "Backdoor é a direita: mesmo pico, rumo a Off The Wall."),
                       (3.6, "Tubo curto, rápido e apertado, que fecha no final."),
                       (6.6, "Gosta de norte e norte-noroeste.")]),
    ("comparativo", 8.0, [(0.3, "Lado a lado: Pipe é mais longo, Backdoor mais rápido."),
                          (4.2, "Na bateria, com swell misto, os dois lados ligam: decisão na hora.")]),
    ("dica", 6.0, [(0.4, "Detalhe: as duas quebram em coral vulcânico raso."),
                   (3.3, "Errou a leitura, a bancada não perdoa.")]),
    ("desafio", 8.0, [(0.3, "Pra qual lado você rema?"),
                      (5.2, "Oeste: Pipe, esquerda. Norte: Backdoor, direita.")]),
    ("cta", 10.0, [(0.4, "Salva pra assistir a WSL lendo o pico."),
                   (3.2, "Comenta aí: time Pipe ou time Backdoor?"),
                   (6.4, "E segue o @banzeirosurf pra mais leitura de onda.")]),
]
DUR_GANCHO = 3.0

# Momentos usados pelo áudio e pela animação (relativos ao início da cena)
IMPACTO_GANCHO = 0.30
DESAFIO_CONTAGEM = 2.2   # 3 · 2 · 1 (sem narração), um bipe por segundo
DESAFIO_REVELA = 5.2
MUSICA_ENTRA = 3.0
COMPARATIVO_WSL = 4.2    # detalhe da bateria dentro do comparativo


def cenas(hook=HOOK_PRINCIPAL):
    lista = [("gancho", DUR_GANCHO, HOOKS[hook]["falas"])] + CENAS
    t, out = 0.0, []
    for cid, dur, falas in lista:
        out.append({"id": cid, "inicio": t, "dur": dur, "falas": falas,
                    "narracao": " ".join(f for _, f in falas)})
        t += dur
    return out


def duracao_total(hook=HOOK_PRINCIPAL):
    c = cenas(hook)
    return c[-1]["inicio"] + c[-1]["dur"]


def palavras(hook=HOOK_PRINCIPAL):
    return sum(len(c["narracao"].split()) for c in cenas(hook))


def _ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def falas_absolutas(hook=HOOK_PRINCIPAL):
    """[(inicio, fim, texto)] de cada fala, terminando antes da próxima ou do fim da cena."""
    out = []
    for c in cenas(hook):
        for i, (st, txt) in enumerate(c["falas"]):
            fim = c["falas"][i + 1][0] - 0.15 if i + 1 < len(c["falas"]) else c["dur"] - 0.2
            if c["id"] == "desafio" and i == 0:
                fim = DESAFIO_CONTAGEM - 0.1  # silêncio na contagem
            out.append((c["inicio"] + st, c["inicio"] + fim, txt))
    return out


def srt(hook=HOOK_PRINCIPAL):
    linhas = []
    for i, (a, b, txt) in enumerate(falas_absolutas(hook), 1):
        linhas += [str(i), f"{_ts(a)} --> {_ts(b)}", txt, ""]
    return "\n".join(linhas)
