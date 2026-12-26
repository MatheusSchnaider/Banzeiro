"""Linha do tempo, textos e narração do Reels "Rabetas: Squash, Swallow, Round e Pin".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.
"""

FPS = 30
W, H = 1080, 1920

HOOKS = {
    "A": {
        "tipo": "Erro comum",
        "linhas": [("Escolhe prancha", False), ("só pelo tamanho?", False), ("OLHA A RABETA.", True)],
        "falas": [(0.1, "Escolhe prancha só pelo tamanho? Olha a rabeta.")],
    },
    "B": {
        "tipo": "Curiosidade",
        "linhas": [("Por que a rabeta", False), ("muda tanto", False), ("A SUA CURVA?", True)],
        "falas": [(0.1, "Por que a rabeta muda tanto a sua curva?")],
    },
    "C": {
        "tipo": "Afirmação direta",
        "linhas": [("Segura ou escorrega?", False), ("Quem decide é", False), ("A RABETA.", True)],
        "falas": [(0.1, "Segura ou escorrega? Quem decide é a rabeta.")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 3.0

CENAS = [
    ("regra", 6.0, [(0.2, "Regra de ouro da rabeta: mais área, mais sustentação e soltura."),
                    (3.2, "Menos área, mais pegada e controle.")]),
    ("squash", 7.0, [(0.2, "Squash: a faz-tudo."),
                     (1.8, "Área na ponta e cantos definidos: sustenta, responde rápido e solta nas batidas.")]),
    ("swallow", 7.0, [(0.2, "Swallow: duas mini rabetas em uma."),
                      (2.4, "Mantém área pra gerar velocidade, e cada ponta vira um pivô.")]),
    ("round", 7.0, [(0.2, "Round: menos área e nenhum canto."),
                    (2.6, "A água contorna suave, e a curva sai longa e fluida.")]),
    ("pin", 7.0, [(0.2, "Pin: área mínima."),
                  (1.6, "Afunda, crava na parede e segura no drop e no tubo de onda grande.")]),
    ("dica", 4.0, [(0.2, "Mas a rabeta não trabalha sozinha: largura, volume e quilhas mudam tudo.")]),
    ("desafio", 9.0, [(0.2, "Qual rabeta você coloca em cada mar?"),
                      (6.2, "Mar um: swallow ou squash. Mar dois: pin.")]),
    ("cta", 9.0, [(0.3, "Salva pra acertar na próxima prancha."),
                  (2.9, "Comenta qual rabeta tá na sua mágica hoje e segue o @banzeirosurf.")]),
]

CONTAGEM = (3.0, 6.0)   # desafio: 3·2·1 em silêncio de narração; a resposta acende no fim
ORDEM = ["squash", "swallow", "round", "pin"]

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
