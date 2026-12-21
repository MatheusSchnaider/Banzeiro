"""Trilha do Reels promocional (v2): pop acústico de praia, 120 BPM, em Sol maior.

Violão de aço dedilhado em batida (Karplus-Strong), stomp e palmas, shaker, baixo e
um assobio como melodia. Diferente do reggae dos outros vídeos: andamento mais rápido,
batida reta (sem contratempo) e progressão C-G-D-Em. Os efeitos imitam o app de
conversa: plim de mensagem chegando, "fiu" de mensagem enviada, toque e digitação.
Locução opcional com ducking. Sem locução, sai a -18 LUFS para sobrar espaço para a voz.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
from sons import (SR, Mix, filt, media_movel, le_audio, corda, adsr, nota, whoosh, impacto,  # noqa: E402
                  pop, tique, clique, CAIXA, CHOC)
import timeline as TL  # noqa: E402

BEAT, BAR, FASE = TL.BEAT, TL.COMPASSO, TL.FASE
NIVEL_TRILHA = 0.55
rng = np.random.default_rng(23)

# ---------------------------------------------------------------------------
# harmonia: compasso b usa o acorde ACORDES[(b + 3) % 4] (começa em Dó e termina em Sol)
# ---------------------------------------------------------------------------
ACORDES = [  # (nome, cordas do violão, baixo)
    ("G", [43, 47, 50, 55, 59, 67], 43),
    ("D", [50, 57, 62, 66], 38),
    ("Em", [40, 47, 52, 55, 59, 64], 40),
    ("C", [48, 52, 55, 60, 64], 36),
]
MELODIA = {  # (nota, tempo de início, duração em tempos), uma frase por acorde
    0: [(71, 0, 1), (74, 1, .5), (71, 1.5, .5), (69, 2, 1), (67, 3, 1)],
    1: [(69, 0, 1.5), (66, 1.5, .5), (69, 2, .5), (74, 2.5, 1.5)],
    2: [(76, 0, 1), (74, 1, .5), (71, 1.5, 1), (67, 2.5, .5), (69, 3, 1)],
    3: [(67, 0, .5), (64, .5, .5), (67, 1, 1), (69, 2, .5), (71, 2.5, 1.5)],
}
# batida do violão em colcheias: (posição, direção, força)
BATIDA = [(0, "d", 1.0), (2, "d", 0.8), (3, "u", 0.55), (5, "u", 0.6), (6, "d", 0.8), (7, "u", 0.55)]


def acorde_do_compasso(b):
    return ACORDES[(b + 3) % 4], (b + 3) % 4


_C = {}
def batida_violao(cordas, direcao, forca, abafado=False):
    k = (tuple(cordas), direcao, round(forca, 2), abafado)
    if k not in _C:
        dur = 0.45 if abafado else 1.1
        n = int(dur * SR); s = np.zeros(n)
        seq = cordas if direcao == "d" else list(reversed(cordas))[:4]
        passo = 0.010 if direcao == "d" else 0.007
        for i, m in enumerate(seq):
            o = int(i * passo * SR)
            s[o:] += corda(nota(m), dur, 0.55 if direcao == "d" else 0.8)[: n - o] * (1 - 0.06 * i)
        s = filt(filt(s, "highpass", 90), "lowpass", 7000)
        s += 0.35 * filt(s, "bandpass", [170, 260])  # corpo do violão
        env = adsr(n, 0.002, 0.08 if abafado else 0.5, 0.0, 0.05)
        _C[k] = s * env * forca / len(seq) * 5.0
    return _C[k]


def assobio(m, dur):
    n = int((dur + 0.08) * SR); t = np.arange(n) / SR
    f = nota(m) * 2 ** ((-0.5 * np.exp(-t * 30)) / 12)  # entra de leve por baixo
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.12) / 0.2, 0, 1)
    fase = 2 * np.pi * np.cumsum(f * vib) / SR
    s = np.sin(fase) + 0.04 * np.sin(2 * fase)
    sopro = filt(rng.standard_normal(n), "bandpass", [nota(m) * 0.8, nota(m) * 1.3]) * 0.10
    return (s + sopro) * adsr(n, 0.035, 0.6, 0.75, 0.07)


def _stomp():
    n = int(0.5 * SR); t = np.arange(n) / SR
    corpo = np.sin(2 * np.pi * np.cumsum(52 + 60 * np.exp(-t * 35)) / SR) * np.exp(-t * 9)
    madeira = filt(rng.standard_normal(n), "lowpass", 900) * np.exp(-t * 28) * 0.5
    return np.tanh(1.4 * (corpo + madeira))


def _palma():
    n = int(0.35 * SR); s = np.zeros(n)
    for k, d in enumerate((0, 0.009, 0.017, 0.026)):  # várias mãos, um pouco fora de tempo
        i = int(d * SR); m = n - i
        s[i:] += filt(rng.standard_normal(m), "bandpass", [900, 4800]) * np.exp(-np.arange(m) / SR * (90 if k < 3 else 16))
    return s * 0.8


def _estalo():
    n = int(0.12 * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "bandpass", [1800, 6000]) * np.exp(-t * 70) + 0.3 * np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 90)


STOMP, PALMA, ESTALO = _stomp(), _palma(), _estalo()


def baixo_dedo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return filt(s, "lowpass", 500) * adsr(n, 0.006, 0.28, 0.35, 0.04)


def plim():  # mensagem chegando
    n = int(0.32 * SR); t = np.arange(n) / SR
    a = np.sin(2 * np.pi * 1175 * t) * np.exp(-t * 18)
    b = np.zeros(n); i = int(0.075 * SR)
    b[i:] = np.sin(2 * np.pi * 1568 * t[: n - i]) * np.exp(-t[: n - i] * 14)
    return 0.6 * a + 0.7 * b


def fiu():  # mensagem enviada
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 500 + 1300 * (t / t[-1]) ** 1.5
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) * 0.7


def reverb(x, dur=1.3, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    ir = r.standard_normal(n) * np.exp(-t * 5.0)
    ir = filt(ir, "lowpass", 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


# ---------------------------------------------------------------------------
def secao(t):
    """qual parte do arranjo toca no instante t."""
    if t < 3: return "intro"
    if t < 21: return "cheio"
    if t < 25: return "quebra"
    if t < 27: return "subida"
    return "cheio"


def assobia(t):
    return 7 <= t < 17 - 0.01 or 27 <= t < 33 - 0.01


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    fim = total - 1.0  # acorde final em 33 s
    m, ass, fx = Mix(total), Mix(total, 3), Mix(total, 5)

    b = 0
    while FASE + b * BAR < fim - 0.01:
        t0 = FASE + b * BAR
        (_, cordas, raiz), idx = acorde_do_compasso(b)
        sec = secao(max(t0, 0))
        # violão
        for pos, dirc, forca in BATIDA:
            tt = t0 + pos * BEAT / 2
            if tt < 0 or tt >= fim: continue
            s = secao(tt)
            if s == "quebra" and pos not in (0, 3, 6): continue
            pan = -0.25 if dirc == "d" else -0.15
            m.add(batida_violao(cordas, dirc, forca), tt + rng.uniform(-0.004, 0.004), 0.95, pan)
            if s != "quebra":  # segundo violão dobrado do outro lado
                m.add(batida_violao(cordas, dirc, forca * 0.8), tt + 0.012, 0.55, 0.45)
        for beat in range(4):
            tt = t0 + beat * BEAT
            if tt < 0 or tt >= fim: continue
            s = secao(tt)
            if s == "cheio":
                if beat in (0, 2): m.add(STOMP, tt, 0.5)
                if beat in (1, 3): m.add(PALMA, tt, 0.55, 0.1)
            elif s == "subida":
                m.add(STOMP, tt, 0.4 + 0.06 * beat)
                if beat in (1, 3): m.add(PALMA, tt, 0.5, 0.1)
            elif s == "quebra":
                if beat in (1, 3): m.add(ESTALO, tt, 0.45, 0.35)
                if beat == 3 and tt >= 23: m.add(PALMA, tt, 0.35, 0.1)
        for e in range(16):  # shaker em semicolcheias
            tt = t0 + e * BEAT / 4
            if tt < 1 or tt >= fim: continue
            if secao(tt) == "intro" and e % 2: continue
            m.add(CHOC, tt, (0.16 if e % 4 == 2 else 0.09) * (0.7 if secao(tt) == "quebra" else 1.0), 0.4)
        # baixo
        if sec in ("cheio", "subida"):
            for st, ln, off in ((0, 0.9, 0), (1.5, 0.4, 0), (2, 0.9, 7), (3, 0.4, 12), (3.5, 0.4, 0)):
                tt = t0 + st * BEAT
                if 0 <= tt < fim: m.add(baixo_dedo(raiz + off - (12 if raiz > 40 else 0), ln * BEAT), tt, 0.5)
        # assobio
        for mm, st, ln in MELODIA[idx]:
            tt = t0 + st * BEAT
            if assobia(tt): ass.add(assobio(mm + 12, ln * BEAT * 0.92), tt, 0.32, 0.1)
        b += 1

    # virada de caixa na subida (26 a 27 s)
    for k in range(12):
        m.add(CAIXA, 26 + 1.0 * (1 - (1 - k / 12) ** 1.6), 0.18 + 0.03 * k, -0.1)
    # final: Sol aberto com stomp e palmas
    m.add(batida_violao(ACORDES[0][1], "d", 1.0), fim, 1.0, -0.2)
    m.add(batida_violao(ACORDES[0][1], "d", 0.8), fim + 0.012, 0.6, 0.4)
    m.add(STOMP, fim, 0.55); m.add(PALMA, fim, 0.6, 0.1); m.add(baixo_dedo(31, 1.0), fim, 0.55)
    ass.add(assobio(79, 0.9), fim, 0.3, 0.1)

    # efeitos do app de conversa
    itens = [(s, "in", dest) for s, _, dest in TL.HOOKS[hook]["mensagens"]]
    itens += [(cs[cena]["inicio"] + s, lado, False) for cena, s, lado, _, _ in TL.CONVERSA]
    for tt, lado, dest in itens:
        if dest:
            fx.add(whoosh(0.3), tt - 0.25, 0.4); fx.add(impacto(), tt, 0.75)
        elif lado == "in":
            fx.add(plim(), tt, 0.32, -0.2)
        else:
            fx.add(fiu(), tt - 0.05, 0.3, 0.2)
    r0 = cs["resposta"]["inicio"]
    fx.add(clique(), r0 + TL.TOQUE_LINK, 0.5)
    fx.add(whoosh(0.6), r0 + TL.ABRE_LINK - 0.05, 0.5)
    for nome in TL.TELA_SITE[1:]:
        fx.add(whoosh(0.25), cs[nome]["inicio"] - 0.12, 0.2, 0.3)
    s0 = cs["satelite"]; fx.add(whoosh(0.4), s0["inicio"] + s0["dur"] - 0.35, 0.3, -0.3)
    mapa_t = cs["mapa"]["inicio"] + next(s for _, s, _, tp, _ in TL.CONVERSA if tp == "mapa")
    for i in range(22):
        fx.add(tique(), mapa_t + 0.15 + 1.6 * (1 - (1 - (i + 0.5) / 22) ** (1 / 3)), 0.06, -0.3 + 0.03 * i)
    op_t = cs["interacao"]["inicio"] + next(s for _, s, _, tp, _ in TL.CONVERSA if tp == "opcoes")
    for st in (0.7, 1.3, 1.9): fx.add(pop(), op_t + st, 0.3)
    it0 = cs["interacao"]["inicio"]
    fx.add(whoosh(0.3), it0 + 2.8, 0.25); fx.add(pop(), it0 + 3.05, 0.35)
    c0 = cs["cta"]["inicio"]
    a0, a1 = TL.DIGITA; url = "banzeirosurf.com.br"
    for k in range(len(url)):
        fx.add(tique(), c0 + a0 + (a1 - a0) * (k + 0.5) / len(url), 0.05, 0.2)
    fx.add(clique(), c0 + TL.ENVIA, 0.45); fx.add(fiu(), c0 + TL.ENVIA + 0.07, 0.35, 0.2)
    fx.add(whoosh(0.5), c0 + TL.CARD_FINAL - 0.1, 0.35)
    for st in (0.55, 1.25): fx.add(pop(), c0 + TL.CARD_FINAL + st, 0.28)

    # reverb: assobio molhado, banda com um pouco de sala
    for mix, q in ((ass, 0.55), (m, 0.18)):
        mix.L += q * reverb(mix.L, seed=1); mix.R += q * reverb(mix.R, seed=2)
    m.L += ass.L; m.R += ass.R
    return m, fx, total


def locucao(hook, n):
    vo = np.zeros((n, 2)); achou = False
    for c in TL.cenas(hook):
        nomes = [f"gancho_{hook}", "gancho"] if c["id"] == "gancho" else [c["id"]]
        feito = False
        for nome in nomes:
            for ext in (".wav", ".mp3", ".m4a"):
                p = os.path.join(PASTA, "midia", "locucao", nome + ext)
                if os.path.exists(p):
                    x = le_audio(p); i = int((c["inicio"] + 0.1) * SR); k = min(len(x), n - i)
                    vo[i:i + k] += x[:k]; achou = feito = True
                    break
            if feito: break
    return vo, achou


def monta(hook, saida):
    m, fx, total = trilha(hook)
    n = int(total * SR)
    mus = np.stack([m.L, m.R], 1)[:n]; mus = mus / np.max(np.abs(mus)) * NIVEL_TRILHA
    efe = np.stack([fx.L, fx.R], 1)[:n]; efe = efe / np.max(np.abs(efe)) * 0.75
    vo, tem_vo = locucao(hook, n)
    if tem_vo:
        env = media_movel(np.sqrt(media_movel(vo.mean(1) ** 2, int(0.05 * SR))), int(0.25 * SR))
        mus = mus * (1 - 0.6 * np.clip(env / 0.03, 0, 1))[:, None]
        mix = mus + efe * 0.8 + vo / max(1e-6, np.max(np.abs(vo))) * 0.95
    else:
        mix = mus + efe
    fo = int(0.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = np.tanh(mix / np.max(np.abs(mix)) * 1.1) / np.tanh(1.1) * 0.89
    tmp = saida + ".raw.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    alvo = "-14" if tem_vo else "-18"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"loudnorm=I={alvo}:TP=-1.5:LRA=11", "-ar", "48000", saida], check=True)
    os.remove(tmp)
    print(f"  áudio: {'com locução' if tem_vo else 'sem locução (trilha a -18 LUFS, espaço para a voz)'}", file=sys.stderr)


if __name__ == "__main__":
    hook = sys.argv[sys.argv.index("--gancho") + 1] if "--gancho" in sys.argv else TL.HOOK_PRINCIPAL
    monta(hook, sys.argv[1])
