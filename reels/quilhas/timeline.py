"""Linha do tempo, textos e narração do Reels "Quilhas" do Banzeiro.

Tudo o que muda o conteúdo do vídeo fica aqui: durações das cenas, textos de tela,
narração (que também vira o arquivo de legendas .srt) e os três ganchos.
render.py (imagem) e audio.py (trilha, efeitos e locução) leem este arquivo.
"""

FPS = 30
W, H = 1080, 1920

# ---------------------------------------------------------------------------
# Ganchos (0 s a 3 s). O principal é o B (erro comum).
# ---------------------------------------------------------------------------
HOOKS = {
    "A": {  # curiosidade
        "tipo": "Curiosidade",
        "linhas": [("Mesma prancha,", False), ("outro surf.", False), ("Só trocando a", False), ("QUILHA.", True)],
        "narracao": "Mesma prancha, outro surf. Só trocando a quilha.",
    },
    "B": {  # erro comum (principal)
        "tipo": "Erro comum",
        "linhas": [("Você culpa", False), ("a prancha?", False), ("O problema pode ser a", False), ("QUILHA.", True)],
        "narracao": "Você culpa a prancha? O problema pode ser a quilha.",
    },
    "C": {  # afirmação direta
        "tipo": "Afirmação direta",
        "linhas": [("A quilha muda", False), ("TUDO", True), ("no seu surf.", False)],
        "narracao": "A quilha muda tudo no seu surf.",
    },
}
HOOK_PRINCIPAL = "B"

# ---------------------------------------------------------------------------
# Setups. Notas de 1 a 5, comparativas entre os quatro setups.
# ---------------------------------------------------------------------------
METRICAS = ["Velocidade", "Estabilidade", "Projeção", "Troca de borda"]

SETUPS = [
    {
        "id": "single", "nome": "MONOQUILHA", "en": "Single Fin",
        "notas": [3, 5, 3, 1],
        "frase": "Linha clássica e curvas longas. Firme na reta, troca de borda mais lenta.",
        "narracao": "Monoquilha: linha clássica, curvas longas e muita estabilidade na reta. Só que a troca de borda é mais lenta.",
    },
    {
        "id": "twin", "nome": "BIQUILHA", "en": "Twin Fin",
        "notas": [5, 2, 3, 5],
        "frase": "Sem quilha no meio: menos arrasto, prancha solta e rápida. Segura menos em onda cavada ou pesada.",
        "narracao": "Biquilha: sem quilha no meio, menos arrasto. A prancha fica solta e rápida, mas segura menos em onda cavada ou pesada.",
    },
    {
        "id": "thruster", "nome": "TRIQUILHA", "en": "Thruster",
        "notas": [3, 4, 4, 4],
        "frase": "O equilíbrio clássico: projeção, controle e estabilidade pra batida e rasgada.",
        "narracao": "Triquilha: o equilíbrio clássico. Projeção, controle e estabilidade pra batida e rasgada.",
    },
    {
        "id": "quad", "nome": "QUADRIQUILHA", "en": "Quad",
        "notas": [5, 4, 5, 3],
        "frase": "Água livre no meio da rabeta: velocidade e pegada em onda rápida, cheia ou tubular. Arco mais travado.",
        "narracao": "Quadriquilha: a água passa livre pelo meio da rabeta. Muita velocidade, projeção e pegada em onda rápida, cheia ou tubular. O arco é um pouco mais travado que o da triquilha.",
    },
]

# ---------------------------------------------------------------------------
# Cenas: (id, duração em segundos, narração)
# ---------------------------------------------------------------------------
def cenas(hook=HOOK_PRINCIPAL):
    lista = [
        ("gancho", 3.0, HOOKS[hook]["narracao"]),
        ("contexto", 5.0, "A quilha é o leme da prancha: ela decide se você corre, segura a borda ou solta na curva."),
    ]
    for s in SETUPS:
        lista.append((s["id"], 7.0, s["narracao"]))
    lista += [
        ("dica", 4.0, "Dica rápida: tamanho, inclinação e flex também contam. Menor e flexível solta; maior e rígida controla."),
        ("desafio", 8.0, "Agora é com você: qual quilha você colocaria em cada mar? Crava nos comentários. Três, dois, um! Mar pequeno e cheio: biquilha. Mar rápido e tubular: quadriquilha."),
        ("cta", 8.0, "Antes de escolher a quilha, confere o mar no Banzeiro. Boletim de ondas de 22 praias de SC. Salva esse vídeo e segue o @banzeirosurf."),
    ]
    t = 0.0
    out = []
    for cid, dur, narr in lista:
        out.append({"id": cid, "inicio": t, "dur": dur, "narracao": narr})
        t += dur
    return out


def duracao_total(hook=HOOK_PRINCIPAL):
    c = cenas(hook)
    return c[-1]["inicio"] + c[-1]["dur"]


# Momentos usados pelo áudio (relativos ao início da cena)
IMPACTO_GANCHO = 0.35          # quilha encaixando na rabeta
QUEDA_QUILHAS = 0.30           # primeira quilha cai na cena de cada setup
INTERVALO_QUILHAS = 0.14       # atraso entre uma quilha e a próxima
DESAFIO_CONTAGEM = 2.5         # início da contagem 3-2-1 dentro da cena "desafio"
DESAFIO_REVELA = 5.5           # revelação das respostas dentro da cena "desafio"
MUSICA_ENTRA = 3.0             # banda completa entra no fim do gancho


def srt(hook=HOOK_PRINCIPAL):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    linhas = []
    for i, c in enumerate(cenas(hook), 1):
        linhas += [str(i), f"{ts(c['inicio'] + 0.1)} --> {ts(c['inicio'] + c['dur'] - 0.1)}", c["narracao"], ""]
    return "\n".join(linhas)
