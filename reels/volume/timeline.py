"""Linha do tempo, textos e narração do Reels "Volume da prancha (litragem)".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
Valores em litros: surfista de referência de ~75 kg, faixas aproximadas.
"""

FPS = 30
W, H = 1080, 1920
PESO_REF = 75

HOOKS = {
    "A": {
        "tipo": "Erro de copiar a litragem dos prós",
        "linhas": [("Copiou a litragem", False), ("do seu ídolo?", False), ("TÁ AFUNDANDO.", True)],
        "falas": [(0.1, "Copiou a litragem do pró e tá afundando na remada?")],
    },
    "B": {
        "tipo": "Dor na remada",
        "linhas": [("Rema, rema", False), ("e não entra?", False), ("PODE SER O VOLUME.", True)],
        "falas": [(0.1, "Rema, rema e não entra na onda? Pode ser o volume.")],
    },
    "C": {
        "tipo": "Curiosidade",
        "linhas": [("Poucos litros", False), ("mudam", False), ("O SEU SURF INTEIRO.", True)],
        "falas": [(0.1, "Sabia que poucos litros mudam o seu surf inteiro?")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

CENAS = [
    ("volume", 6.0, [(0.2, "Litragem é o tamanho total da prancha. Na água, vira flutuação."),
                     (3.6, "Menos litro, afunda. Mais litro, boia.")]),
    ("pouco", 8.0, [(0.2, "Pouco volume: senta fundo, fura fácil e crava a borda."),
                    (4.0, "O preço? Remada pesada e entra tarde na onda.")]),
    ("medio", 8.0, [(0.2, "Volume equilibrado: o dia a dia do intermediário."),
                    (3.0, "Entra bem, atravessa seção com embalo e ainda fura sem sofrer.")]),
    ("alto", 8.0, [(0.2, "Muito volume: boia alto, rema fácil e entra cedo, mesmo no mar fraco."),
                   (4.4, "Mas pra afundar no patinho e cravar a borda, sofre.")]),
    ("espuma", 7.0, [(0.2, "E volume não é tudo: duas pranchas de trinta litros podem ser bem diferentes."),
                     (4.4, "Manda onde a espuma fica.")]),
    ("site", 9.0, [(0.2, "Pra saber qual prancha levar, primeiro olha o mar."),
                   (3.4, "No banzeirosurf.com tem altura, período e vento do seu pico. Link na bio.")]),
    ("cta", 10.0, [(0.3, "Salva pra não errar na próxima prancha."),
                   (3.2, "Comenta seu peso e quantos litros tem a sua mágica, e segue o @banzeirosurf.")]),
]

DIGITA = (0.3, 1.5)     # site: o endereço é digitado na barra
URL = "banzeirosurf.com"

# faixas (~75 kg): litros, L/kg, barras (remada, patinho, controle na cavada, estabilidade)
FAIXAS = {
    "pouco": dict(nome="POUCO VOLUME", sub="afinada · avançado / onda forte", lmin=26, lmax=29, k=0.0,
                  barras=(0.35, 0.95, 0.95, 0.35)),
    "medio": dict(nome="EQUILIBRADO", sub="dia a dia · intermediário", lmin=30, lmax=33, k=0.5,
                  barras=(0.7, 0.7, 0.75, 0.65)),
    "alto": dict(nome="MUITO VOLUME", sub="evolução · onda pequena e cheia", lmin=36, lmax=42, k=1.0,
                 barras=(0.95, 0.25, 0.35, 0.95)),
}
ORDEM = ["pouco", "medio", "alto"]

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
