"""Linha do tempo, textos e narração do Reels "Como funciona Nazaré".

render.py e audio.py leem este arquivo. Cada fala tem o segundo em que começa dentro
da cena; daqui saem o roteiro sincronizado e as legendas .srt.

Os números seguem a regra de precisão do briefing: faixas consolidadas e aproximações
marcadas com "~". Velocidades das ondas são cálculo teórico (c ≈ 1,56·T em água funda,
c ≈ √(g·h) em água rasa), não medição de um swell específico.
"""

FPS = 30
W, H = 1080, 1920

# ---------------------------------------------------------------------------
# Ganchos (0 s a 4 s), Tela A. Principal: A (escala).
# linhas: (texto, destaque)
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {
        "tipo": "Escala (pergunta)",
        "linhas": [("Por que as ondas", False), ("de Nazaré passam", False), ("dos 20 METROS?", True)],
        "falas": [(0.15, "Por que as ondas de Nazaré passam fácil dos vinte metros?")],
    },
    "B": {
        "tipo": "Mistério (abismo)",
        "linhas": [("Tem um abismo de", False), ("~5 KM", True), ("apontado pra Nazaré.", False)],
        "falas": [(0.15, "Tem um abismo de até cinco quilômetros de fundo apontado pra Nazaré.")],
    },
    "C": {
        "tipo": "Quebra de crença",
        "linhas": [("Não é só o vento.", False), ("Quem faz Nazaré é o", False), ("FUNDO DO MAR.", True)],
        "falas": [(0.15, "Não é só o vento. Quem faz Nazaré gigante é o fundo do mar.")],
    },
}
HOOK_PRINCIPAL = "A"
DUR_GANCHO = 4.0
IMPACTO_GANCHO = 0.25

# ---------------------------------------------------------------------------
# Cenas: (id, duração, falas [(segundo na cena, texto)]). Tela entre parênteses.
# ---------------------------------------------------------------------------
CENAS = [
    # Tela B: mapa batimétrico (Portugal -> zoom em Nazaré)
    ("mapa", 10.0, [(0.2, "O segredo está embaixo d'água: o Canhão da Nazaré, o maior desfiladeiro submarino da Europa."),
                    (5.3, "São uns 220 quilômetros, e ele termina a uns 500 metros da Praia do Norte.")]),
    # Tela C: perfil submarino
    ("perfil", 9.0, [(0.2, "Lá fora, ele chega a uns 5 mil metros de fundo: umas 15 Torres Eiffel empilhadas."),
                     (5.4, "E perto da praia, o fundo sobe de uma vez.")]),
    # Tela G1: dados do swell (período x profundidade da energia)
    ("swell", 8.0, [(0.2, "No inverno, tempestades do Atlântico Norte mandam swells de 14 a 20 segundos."),
                    (4.4, "Quanto maior o período, mais fundo a onda carrega energia.")]),
    # Tela E: frentes de onda (vista de cima, simulação)
    ("frentes", 11.0, [(0.2, "Sobre o canhão, a água é funda demais pra onda raspar no fundo: ela chega rápida, com quase toda a energia."),
                       (6.2, "Na plataforma ao lado, ela sente o fundo, freia, curva e chega atrasada.")]),
    # Tela F: fórmula em camadas
    ("camadas", 10.0, [(0.2, "Perto da Praia do Norte, as duas se cruzam em ângulo e as energias se somam."),
                       (4.7, "Aí o fundo sobe de repente, e uma corrente saindo da praia empina a parede.")]),
    # Tela D: tela dividida
    ("comparativo", 8.0, [(0.2, "Numa praia comum, o fundo sobe devagar e a energia se perde aos poucos."),
                          (4.5, "Em Nazaré, ela sobe inteira de uma vez.")]),
    # Tela B2: zoom no promontório
    ("forte", 7.5, [(0.2, "E o Forte de São Miguel divide a costa: a Praia do Norte leva o swell inteiro,"),
                    (4.3, "e a Praia da Nazaré fica abrigada.")]),
    # Tela G: desafio verdade ou mito com 3·2·1
    ("desafio", 8.0, [(0.2, "Verdade ou mito: o canhão puxa as ondas como um funil?"),
                      (5.5, "Mito! Não é sucção, é soma de energia.")]),
    # Tela H: recapitulação + CTA
    ("cta", 9.5, [(0.2, "Canhão fundo, encontro em cunha, freada e corrente: essa é a fórmula."),
                   (4.8, "Você encararia Nazaré? Comenta aí e segue o @banzeirosurf.")]),
]

CONTAGEM = (2.4, 5.4)   # desafio: 3·2·1 entre esses segundos; a resposta aparece no fim
TELAS = {"gancho": "A", "mapa": "B", "perfil": "C", "swell": "G1", "frentes": "E", "camadas": "F",
         "comparativo": "D", "forte": "B2", "desafio": "G", "cta": "H"}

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
