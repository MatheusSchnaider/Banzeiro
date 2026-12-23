"""Linha do tempo, textos e narração do Reels "Erro de posicionamento no mar cheio".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
"""

FPS = 30
W, H = 1080, 1920

# ---------------------------------------------------------------------------
# Ganchos (0 s a 3 s). Principal: A (identificação/dor).
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {
        "tipo": "Identificação / dor",
        "linhas": [("Remou com tudo", False), ("e a onda", False), ("PASSOU RETO?", True)],
        "falas": [(0.1, "Remou com tudo e a onda passou reto?")],
    },
    "B": {
        "tipo": "Erro comum",
        "linhas": [("No mar cheio,", False), ("o erro é", False), ("ONDE VOCÊ SENTA.", True)],
        "falas": [(0.1, "No mar cheio, você não perde a onda na remada. Perde no lugar onde senta.")],
    },
    "C": {
        "tipo": "Curiosidade técnica",
        "linhas": [("Por que no mar cheio", False), ("a onda passa", False), ("POR BAIXO?", True)],
        "falas": [(0.1, "Por que no mar cheio a onda passa por baixo de você?")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

# ---------------------------------------------------------------------------
# Cenas: (id, duração, falas [(segundo na cena, texto)])
# ---------------------------------------------------------------------------
CENAS = [
    ("mare", 7.0, [(0.2, "No mar cheio, tem mais água sobre o banco."),
                   (3.0, "A onda vem gorda lá fora e só arma rampa mais pra dentro.")]),
    ("erro1", 7.0, [(0.2, "Erro um: sentar onde você senta no mar seco."),
                    (3.4, "A onda passa por baixo e você vira elevador.")]),
    ("erro2", 7.0, [(0.2, "Erro dois: fugir pro ombro. Ali a onda abre fraca, sem parede,"),
                    (4.2, "e a correnteza ainda te leva pra longe.")]),
    ("certo", 8.0, [(0.2, "O ajuste: entra mais pro inside, alinha no pico com uma referência na areia"),
                    (5.1, "e rema antes, com o peso pra frente.")]),
    ("split", 8.0, [(0.2, "Mesma onda: lá fora, ela passa reto."),
                    (3.4, "No lugar certo, você dropa liso e corre a parede.")]),
    ("desafio", 9.0, [(0.2, "Onde você senta pra dropar essa? A, B ou C?"),
                      (6.3, "B! Mais pro inside, perto do pico.")]),
    ("cta", 10.0, [(0.3, "Salva pra não virar elevador na próxima queda cheia."),
                   (4.0, "Comenta qual erro você mais comete e segue o @banzeirosurf.")]),
]

CONTAGEM = (3.0, 6.0)   # desafio: 3·2·1 em silêncio entre esses segundos; a resposta acende no fim
ERRO_X = {"gancho": 2.2, "erro1": 4.6, "erro2": 5.3}   # segundo do X em cada cena de erro
ACERTO = {"certo": 7.0, "split": 5.6, "desafio": 7.8}  # segundo do check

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
