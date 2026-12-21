"""Linha do tempo, textos e narração do Reels promocional "Banzeiro Surf em SC" (v2).

Formato desta versão: o vídeo é uma conversa entre dois surfistas. O parceiro manda a dor
(gancho), você responde com o Banzeiro, o link abre e mostra o site, a conversa volta com o
mapa e a pergunta para o público, e o final digita o endereço e fecha com o card da marca.

A trilha (pop acústico de praia, 120 BPM) tem compasso de 2 s; as cenas começam nos
compassos (3, 7, 17, 21, 27 s) para os cortes caírem na batida.

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
"""

FPS = 30
W, H = 1080, 1920
BPM = 120
BEAT = 60 / BPM
COMPASSO = 4 * BEAT
FASE = -1.0  # o compasso 0 da música começa em -1 s: os compassos caem em 1, 3, 5, 7 s...

# ---------------------------------------------------------------------------
# Ganchos (0 s a 3 s), em mensagens do parceiro. Principal: A (dor de perder viagem).
# mensagens: (segundo, texto, destaque). O destaque vira um balão grande com impacto.
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {
        "tipo": "Dor de perder viagem",
        "mensagens": [(0.12, "Desci pro mar e dei de cara com", False), (0.75, "MAR MEXIDO", True),
                      (1.8, "perdi a viagem de novo", False)],
        "falas": [(0.15, "Desceu pro mar e deu de cara com mar mexido?")],
    },
    "B": {
        "tipo": "Decisão (comparação)",
        "mensagens": [(0.12, "Vai cair onde amanhã?", False), (0.6, "não quero escolher o pico", False),
                      (1.15, "NO CHUTE", True)],
        "falas": [(0.15, "Vai surfar em SC? Não escolhe o pico no chute.")],
    },
    "C": {
        "tipo": "Pergunta direta",
        "mensagens": [(0.12, "Sabe qual praia de SC", False), (0.6, "tá valendo cair", False),
                      (1.1, "HOJE?", True)],
        "falas": [(0.15, "Sabe qual praia de SC tá valendo cair hoje?")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

def impacto_gancho(hook=HOOK_PRINCIPAL):
    return next(s for s, _, dest in HOOKS[hook]["mensagens"] if dest)

# ---------------------------------------------------------------------------
# Trechos da gravação de tela do site (midia/tela.mp4): início, fim e velocidade.
# São demonstração da interface, não a previsão do dia em que o vídeo é visto.
# ---------------------------------------------------------------------------
TRECHOS = {
    "melhor_pico": (12.4, 16.0, 1.2),
    "sete_dias": (22.0, 25.6, 1.8),
    "hora_a_hora": (35.6, 38.3, 1.35),
    "satelite": (42.4, 46.6, 1.4),
}

# ---------------------------------------------------------------------------
# Cenas: (id, duração, falas [(segundo na cena, texto)])
# ---------------------------------------------------------------------------
CENAS = [
    ("resposta", 4.0, [(0.2, "Para de ir no chute. Olha no Banzeiro Surf.")]),
    ("melhor_pico", 3.0, [(0.1, "Melhor pico perto de você,")]),
    ("sete_dias", 2.0, [(0.05, "sete dias, melhor dia e hora a hora, atualizado toda hora,")]),
    ("hora_a_hora", 2.0, []),  # a fala de sete_dias continua aqui
    ("satelite", 3.0, [(0.1, "e o pico no satélite antes de sair.")]),
    ("mapa", 4.0, [(0.3, "São 22 praias de SC, do Litoral Norte ao Sul.")]),
    ("interacao", 6.0, [(0.2, "E você? Onde mais cai em SC?"),
                        (3.0, "Comenta seu pico aí embaixo.")]),
    ("cta", 7.0, [(0.2, "Acessa pelo link na bio, segue o @banzeirosurf"),
                  (3.2, "e manda pro parceiro que sempre pergunta: como tá o mar?")]),
]
TELA_SITE = ("melhor_pico", "sete_dias", "hora_a_hora", "satelite")

# ---------------------------------------------------------------------------
# Conversa (fora do gancho): (cena, segundo na cena, lado, tipo, conteúdo)
# lado: "in" = parceiro, "out" = você. tipo: texto, link, mapa, opcoes
# ---------------------------------------------------------------------------
CONVERSA = [
    ("resposta", 0.25, "out", "texto", "Para de ir no chute."),
    ("resposta", 1.0, "out", "texto", "Olha no Banzeiro Surf:"),
    ("resposta", 1.6, "out", "link", None),
    ("mapa", 0.25, "in", "texto", "Mas tem a minha praia?"),
    ("mapa", 0.9, "out", "mapa", None),
    ("interacao", 0.35, "in", "opcoes", None),  # enquete "Onde você mais cai em SC?"
]
TOQUE_LINK = 2.6        # segundo de "resposta" em que o link é tocado
ABRE_LINK = 3.35        # o card do link cresce e vira a tela do site
DIGITA = (0.3, 1.7)     # cta: o endereço é digitado entre esses segundos
ENVIA = 1.95            # cta: toque no botão enviar
CARD_FINAL = 2.6        # cta: o card da marca sobe por cima da conversa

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


def falas_absolutas(hook=HOOK_PRINCIPAL):
    """[(inicio, fim, texto)]. Falas que continuam na cena seguinte terminam no fim dela."""
    out = []
    cs = cenas(hook)
    for k, c in enumerate(cs):
        for i, (st, txt) in enumerate(c["falas"]):
            if i + 1 < len(c["falas"]):
                fim = c["inicio"] + c["falas"][i + 1][0] - 0.15
            else:
                fim = c["inicio"] + c["dur"] - 0.15
                if k + 1 < len(cs) and not cs[k + 1]["falas"]:  # fala atravessa a cena seguinte
                    fim = cs[k + 1]["inicio"] + cs[k + 1]["dur"] - 0.15
            out.append((c["inicio"] + st, fim, txt))
    return out


def _ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(hook=HOOK_PRINCIPAL):
    linhas = []
    for i, (a, b, txt) in enumerate(falas_absolutas(hook), 1):
        linhas += [str(i), f"{_ts(a)} --> {_ts(b)}", txt, ""]
    return "\n".join(linhas)
