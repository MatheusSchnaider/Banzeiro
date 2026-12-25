"""Linha do tempo, textos e narração do Reels "Por que no verão tem menos onda".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
"""

FPS = 30
W, H = 1080, 1920

# ---------------------------------------------------------------------------
# Ganchos (0 s a 3 s). Principal: A (identificação / verão chegando).
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {
        "tipo": "Identificação / verão chegando",
        "linhas": [("Chegou o verão", False), ("e o mar", False), ("MURCHOU?", True)],
        "falas": [(0.1, "Chegou o verão e o mar murchou? Não é azar.")],
    },
    "B": {
        "tipo": "Quebra de mito",
        "linhas": [("Verão sem onda?", False), ("Não é bem assim:", False), ("O MOTOR MUDOU.", True)],
        "falas": [(0.1, "No verão o mar não some: o motor das ondas muda.")],
    },
    "C": {
        "tipo": "Curiosidade científica",
        "linhas": [("É a Antártida que", False), ("decide o tamanho", False), ("DA SUA ONDA.", True)],
        "falas": [(0.1, "O frio da Antártida decide o tamanho da sua onda.")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

# ---------------------------------------------------------------------------
# Cenas: (id, duração, falas [(segundo na cena, texto)])
# ---------------------------------------------------------------------------
CENAS = [
    ("origem", 6.0, [(0.2, "Onda não nasce na praia: nasce de vento forte soprando por dias no meio do mar.")]),
    ("termo_inv", 5.0, [(0.2, "No inverno, o contraste entre o frio polar e o calor tropical dispara.")]),
    ("mapa_inv", 8.0, [(0.2, "Isso gera ciclones fortes perto da costa."),
                       (2.6, "Girando no sentido horário, eles mandam vento sul e swell de período longo.")]),
    ("termo_ver", 5.0, [(0.2, "No verão, o contraste cai e as tempestades recuam pra perto da Antártida.")]),
    ("mapa_ver", 9.0, [(0.2, "E entra a Alta Subtropical do Atlântico Sul, girando no sentido anti-horário:"),
                       (4.6, "segura as frentes frias e mantém vento leste e nordeste.")]),
    ("periodo", 9.0, [(0.2, "Inverno: swell de doze a dezesseis segundos, linhas espaçadas e muita energia."),
                      (5.0, "Verão: vaga de seis a dez, curta e mexida.")]),
    ("mito", 6.0, [(0.2, "Mas verão ainda dá surf: swell de leste, frente fria rápida e queda bem cedo.")]),
    ("desafio", 8.0, [(0.2, "Qual cenário manda o swell de maior período? A ou B?"),
                      (6.2, "A! Mais frio lá embaixo, mais ciclone, mais swell.")]),
    ("cta", 8.0, [(0.3, "Salva e manda pro amigo que reclama do verão flat."),
                  (3.6, "Água quente ou onda grande? Comenta e segue o @banzeirosurf.")]),
]

CONTAGEM = (3.0, 6.0)   # desafio: 3·2·1 em silêncio de narração; a resposta acende no fim
# clima de cada cena para o indicador do topo e a trilha: 0 = inverno, 1 = verão, None = neutro
CLIMA = {"gancho": None, "origem": None, "termo_inv": 0, "mapa_inv": 0, "termo_ver": 1, "mapa_ver": 1,
         "periodo": None, "mito": 1, "desafio": None, "cta": None}
FORCA = {"termo_inv": 0.92, "mapa_inv": 0.95, "termo_ver": 0.32, "mapa_ver": 0.28, "mito": 0.4}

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
