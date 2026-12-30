"""Linha do tempo, textos e narração do Reels promocional "A batalha das 6h da manhã".

Tela dividida: TIME CHUTE (cima) × TIME BANZEIRO (baixo), com relógio no centro.
render.py e audio.py leem este arquivo. Gancho e CTA únicos, como pede o briefing.
Só recursos reais do site (banzeirosurf.com): 22 praias de SC, picos perto de você,
dados atualizados a cada hora, 7 dias + melhor dia, hora a hora e o mapa no satélite.
"""

FPS = 30
W, H = 1080, 1920
URL = "banzeirosurf.com"

HOOKS = {
    "A": {
        "tipo": "Gancho único",
        "linhas": [("Mesmo swell em Santa Catarina.", False), ("Dois surfistas.", False), ("SÓ UM ACERTOU O MAR.", True)],
        "falas": [(0.1, "Mesmo swell em Santa Catarina. Dois surfistas. Só um acertou o mar.")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

CENAS = [
    ("round1", 7.0, [(0.9, "Time Chute decide no grupo: acho que tá bom."),
                     (3.6, "Time Banzeiro abre o site: pico perto e melhor dia.")]),
    ("round2", 9.0, [(0.2, "Um pega estrada no escuro."),
                     (2.6, "O outro vê o hora a hora e o pico no satélite: direto pro canto certo.")]),
    ("round3", 8.0, [(0.2, "Seis e cinquenta e cinco: vento, onda torta, só espuma."),
                     (4.0, "Do outro lado, linha limpa entrando. Drop liso.")]),
    ("pausa", 9.0, [(0.2, "Sábado de manhã em SC: qual lado você escolhe?"),
                    (6.6, "Pico dois. Descobre antes de ligar o carro.")]),
    ("placar", 5.0, [(0.2, "Placar: zero onda pro Chute, queda salva pro Banzeiro.")]),
    ("cta", 9.0, [(0.3, "Para de perder queda no chute: confere as vinte e duas praias de SC no Banzeiro Surf, "
                        "link na bio, e manda esse vídeo pro amigo do Time Chute!")]),
]

CONTAGEM = (3.6, 6.6)   # pausa: 3·2·1 em silêncio de narração; o PICO 2 acende no fim

# relógio do centro: (segundo do vídeo, minutos desde 00:00)
RELOGIO = [(0, 5 * 60 + 45), (3, 5 * 60 + 50), (10, 6 * 60 + 15), (19, 6 * 60 + 35), (20, 6 * 60 + 55),
           (27, 7 * 60), (36, 7 * 60 + 10), (50, 7 * 60 + 10)]

def relogio(t):
    for (a, ma), (b, mb) in zip(RELOGIO, RELOGIO[1:]):
        if a <= t <= b:
            m = ma + (mb - ma) * (t - a) / (b - a)
            return f"{int(m) // 60:02d}:{int(m) % 60:02d}"
    return "07:10"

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
