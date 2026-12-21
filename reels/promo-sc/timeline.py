"""Linha do tempo, textos e narração do Reels promocional "Banzeiro Surf em SC".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
"""

FPS = 30
W, H = 1080, 1920

# ---------------------------------------------------------------------------
# Ganchos (0 s a 3 s). Principal: A (dor de perder viagem).
# linhas: (texto, destaque)
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {
        "tipo": "Dor de perder viagem",
        "linhas": [("Desceu pro mar", False), ("e deu de cara com", False), ("MAR MEXIDO?", True)],
        "falas": [(0.15, "Desceu pro mar e deu de cara com mar mexido?")],
    },
    "B": {
        "tipo": "Decisão (comparação)",
        "linhas": [("Vai surfar em SC?", False), ("Não escolhe o pico", False), ("NO CHUTE.", True)],
        "falas": [(0.15, "Vai surfar em SC? Não escolhe o pico no chute.")],
    },
    "C": {
        "tipo": "Pergunta direta",
        "linhas": [("Sabe qual praia", False), ("de SC tá valendo", False), ("HOJE?", True)],
        "falas": [(0.15, "Sabe qual praia de SC tá valendo cair hoje?")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

# ---------------------------------------------------------------------------
# Trechos da gravação de tela do site (midia/tela.mp4): início, fim e velocidade.
# São demonstração da interface, não a previsão do dia em que o vídeo é visto.
# ---------------------------------------------------------------------------
TRECHOS = {
    "melhor_pico": (12.4, 16.0, 1.4),
    "sete_dias": (22.0, 25.6, 2.0),
    "hora_a_hora": (35.6, 38.3, 1.5),
    "satelite": (42.4, 46.6, 1.5),
}

# ---------------------------------------------------------------------------
# Cenas: (id, duração, falas [(segundo na cena, texto)])
# ---------------------------------------------------------------------------
CENAS = [
    ("dor", 4.0, [(0.1, "Em SC o mar muda rápido. No chute, você perde viagem.")]),
    ("mapa", 3.0, [(0.05, "O Banzeiro Surf tem 22 praias de SC.")]),
    ("melhor_pico", 2.6, [(0.1, "Vê o melhor pico perto de você.")]),
    ("sete_dias", 1.8, [(0.1, "Sete dias, melhor dia e hora a hora, atualizado toda hora.")]),
    ("hora_a_hora", 1.8, []),  # a fala de sete_dias continua aqui
    ("satelite", 2.8, [(0.1, "E o pico no satélite antes de sair.")]),
    ("interacao", 6.0, [(0.2, "Onde você mais cai em SC?"),
                        (3.0, "Comenta seu pico aí embaixo.")]),
    ("cta", 9.0, [(0.2, "Acessa o Banzeiro Surf, o link tá na bio."),
                  (3.5, "Segue o @banzeirosurf e manda pro parceiro que sempre pergunta: como tá o mar?")]),
]

IMPACTO_GANCHO = 0.30
MUSICA_ENTRA = 3.0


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
