"""Linha do tempo, textos e narração do Reels "Maral, terral e lateral".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
"""

FPS = 30
W, H = 1080, 1920

HOOKS = {
    "A": {
        "tipo": "Erro comum ao olhar a previsão",
        "linhas": [("Viu terral no app", False), ("e já comemorou?", False), ("CALMA AÍ.", True)],
        "falas": [(0.1, "Viu terral no app e já comemorou? Calma aí.")],
    },
    "B": {
        "tipo": "Quebra de mito",
        "linhas": [("Só terral presta?", False), ("Às vezes quem salva", False), ("É O LATERAL.", True)],
        "falas": [(0.1, "Só terral presta? Às vezes quem salva é o lateral.")],
    },
    "C": {
        "tipo": "Curiosidade direta",
        "linhas": [("O mesmo vento", False), ("é maral aqui", False), ("E TERRAL ALI.", True)],
        "falas": [(0.1, "O mesmo vento pode ser maral aqui e terral ali.")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

CENAS = [
    ("regra", 5.0, [(0.2, "Maral, terral ou lateral depende de pra onde a praia tá virada.")]),
    ("maral", 8.0, [(0.2, "Maral sopra do mar pra terra."),
                    (2.4, "Bate nas costas da onda, empurra a crista cedo e bagunça tudo.")]),
    ("terral", 8.0, [(0.2, "Terral vem da terra pro mar: penteia a face e segura o lip."),
                     (4.6, "Mas forte demais joga spray na cara.")]),
    ("lateral", 8.0, [(0.2, "Lateral corre ao longo da areia: textura cruzada e correnteza te tirando do pico."),
                      (5.0, "Fraco, ou meio terral, ainda segura a parede.")]),
    ("veredito", 7.0, [(0.2, "Ideal: mar liso ou terral fraco. Depois, lateral-terral."),
                       (3.6, "O que estraga: maral forte e terral forte demais.")]),
    ("litoral", 5.0, [(0.2, "E no litoral recortado, o mesmo vento muda de nome em cada canto.")]),
    ("desafio", 9.5, [(0.2, "Vento de norte: onde tá o terral? A, B ou C?"),
                      (6.6, "C! Ali o vento sai da terra pro mar.")]),
    ("cta", 9.0, [(0.3, "Salva pra não desistir da queda só pelo nome do vento."),
                  (3.6, "Comenta qual vento bate no seu pico e segue o @banzeirosurf.")]),
]

CONTAGEM = (3.6, 6.6)   # desafio: 3·2·1 em silêncio de narração; a resposta acende no fim
VENTOS = ["maral", "terral", "lateral"]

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
