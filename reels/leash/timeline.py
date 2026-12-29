"""Linha do tempo, textos e narração do Reels "Tipos de leash (cordinha)".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
Gancho e CTA únicos, como pede o briefing.
"""

FPS = 30
W, H = 1080, 1920

HOOKS = {
    "A": {
        "tipo": "Gancho único",
        "linhas": [("Qualquer leash serve", False), ("pra qualquer prancha?", False)],
        "alerta": ["Esse erro pode mandar", "A PRANCHA NO SEU ROSTO."],
        "falas": [(0.1, "Qualquer leash serve pra qualquer prancha? Esse erro pode mandar a prancha no seu rosto.")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

CENAS = [
    ("fatores", 4.0, [(1.7, "Três coisas: espessura, comprimento e onde prende.")]),
    ("comp", 5.5, [(0.2, "Leash fino, de cinco milímetros: quase não segura água."),
                   (3.0, "Mas estoura fácil no caldo pesado.")]),
    ("regular", 5.5, [(0.2, "O regular, de seis a sete, é o equilíbrio do dia a dia.")]),
    ("grosso", 6.0, [(0.2, "O grosso, de oito a nove, aguenta série pesada,"),
                     (3.0, "mas pesa na remada no mar pequeno.")]),
    ("comprimento", 11.0, [(0.2, "Comprimento: a regra é o tamanho da prancha. Prancha seis pés, leash seis pés."),
                           (5.2, "Curto demais vira estilingue. Longo demais arrasta, enrosca e alcança quem tá do lado.")]),
    ("fixacao", 7.0, [(0.2, "Pranchinha no tornozelo, longboard na panturrilha."),
                      (3.4, "E checa destorcedor, protetor de rabeta e cortes na corda.")]),
    ("desafio", 9.0, [(0.2, "Seis e dois, mar pesado de dois metros: qual leash?"),
                      (6.6, "B! Mais grosso e no tamanho certo.")]),
    ("cta", 8.0, [(0.3, "Salva pra checar seu leash antes da próxima queda e segue o @banzeirosurf pra não cair em furada!")]),
]

CONTAGEM = (3.6, 6.6)   # desafio: 3·2·1 em silêncio de narração; a resposta acende no fim

# espessuras: diâmetro (mm) para desenho, rótulo, uso, barras (arrasto, resistência, leveza)
ESPESSURAS = {
    "comp": dict(nome="COMP / FINO", mm=5.25, rot="~5–5,5 mm", uso="onda pequena e média · competição",
                 barras=(0.2, 0.4, 0.95)),
    "regular": dict(nome="REGULAR", mm=6.5, rot="~6–7 mm", uso="o dia a dia · a maioria das condições",
                    barras=(0.5, 0.75, 0.7)),
    "grosso": dict(nome="GROSSO / ONDA GRANDE", mm=8.6, rot="~8–9+ mm", uso="série pesada · puxão violento",
                   barras=(0.85, 0.98, 0.35)),
}
ORDEM_ESP = ["comp", "regular", "grosso"]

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
