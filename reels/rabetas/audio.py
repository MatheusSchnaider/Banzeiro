"""Trilha do Reels "Rabetas": surf rock leve em Lá maior (118 BPM).

Guitarra dedilhada/batida (Karplus-Strong) em A-E-F#m-D, baixo, bateria (bumbo, caixa,
chimbal) e uma melodia de guitarra limpa no refrão. A trilha some durante o 3·2·1.
Efeitos: whoosh nas trocas de rabeta, "clique" de encaixe quando o morph termina, chiado
de água quando o fluxo e o arco aparecem, pops nos cards, bipes secos na contagem e chime
na revelação do desafio. Tudo gerado por código.
Locução opcional com ducking moderado. Sem locução, sai a -18 LUFS.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from sons import (SR, Mix, filt, media_movel, le_audio, adsr, nota, corda, whoosh,  # noqa: E402
                  impacto, pop, clique, sino, bipe, BUMBO, CAIXA, CHC, CHA)
import timeline as TL  # noqa: E402

BPM = 118
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(57)

ACORDES = [([57, 64, 69, 73, 76], 45), ([52, 59, 64, 68, 71], 40), ([54, 61, 66, 69, 73], 42), ([50, 57, 62, 66, 69], 38)]
#            A                          E                          F#m                        D
RIFF = [76, None, 78, 80, None, 78, 76, None, 73, None, 76, None, 71, None, 73, None]
# levada: (tempo em colcheias, para baixo?, abafado?)
LEVADA = [(0, True, False), (1.5, False, True), (2, True, False), (3, False, False), (4, True, True), (5.5, False, False),
          (6, True, False), (7, False, True)]


def batida(acorde, para_baixo, abafado):
    n = int((0.18 if abafado else 0.6) * SR)
    out = np.zeros(n + int(0.05 * SR))
    ordem = acorde if para_baixo else acorde[::-1]
    for k, m in enumerate(ordem):
        s = corda(nota(m), 0.18 if abafado else 0.6, 0.45 if abafado else 0.7)[:n]
        i = int(k * 0.009 * SR); out[i:i + len(s)] += s
    return filt(out, "highpass", 140) * (0.6 if abafado else 1.0)


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    x = np.tanh(1.5 * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)))
    return x * adsr(n, 0.004, 0.25, 0.4, 0.05)


def agua(dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), "bandpass", [700, 3500]) * np.sin(np.pi * t / dur) ** 1.5
    return x * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t))


def chime():
    out = np.zeros(int(1.4 * SR))
    for i, m in enumerate([81, 85, 88, 93]):
        n = int(1.0 * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * nota(m) * tt) * np.exp(-tt * 5) * 0.6
        i0 = int(i * 0.06 * SR); out[i0:i0 + n] += s
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.6
    return out


def reverb(x, dur=1.6, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 3.5)
    ir = filt(ir, "lowpass", 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    fim = total - 0.4
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    cheio = lambda tt: not (cs["dica"]["inicio"] <= tt < cs["dica"]["inicio"] + cs["dica"]["dur"]) and tt >= 3.0
    compasso = 0; t0 = 0.0
    while t0 < fim:
        ac, raiz = ACORDES[compasso % 4]
        for pos, baixo_, abaf in LEVADA:
            tt = t0 + pos * BEAT / 2
            if tt < fim: m.add(batida(ac, baixo_, abaf), tt, 0.55, -0.25 if baixo_ else 0.25)
        for b in range(8):
            tt = t0 + b * BEAT / 2
            if tt >= fim: break
            m.add(CHC if b % 2 == 0 else CHA, tt, 0.18 if b % 2 else 0.12, 0.3)
            if b in (0, 3, 4) and tt >= 1.0: m.add(BUMBO, tt, 0.7)
            if b in (2, 6) and tt >= 1.0: m.add(CAIXA, tt, 0.5)
            if cheio(tt) and compasso % 4 in (2, 3):
                mel = RIFF[(compasso % 2) * 8 + b]
                if mel: m.add(corda(nota(mel), 0.5, 0.8), tt, 0.38, 0.35)
        if t0 >= 1.0:
            m.add(baixo(raiz, BEAT * 1.4), t0, 0.5); m.add(baixo(raiz, BEAT * 0.5), t0 + 1.5 * BEAT, 0.4)
            m.add(baixo(raiz + 7, BEAT * 0.9), t0 + 2 * BEAT, 0.45); m.add(baixo(raiz + 12, BEAT * 0.5), t0 + 3 * BEAT, 0.35)
        compasso += 1; t0 += BAR
    m.add(batida(ACORDES[0][0], True, False), fim - 0.5, 0.8); m.add(baixo(33 + 12, 1.5), fim - 0.5, 0.5)

    # efeitos
    for c in TL.cenas(hook)[1:]: fx.add(whoosh(0.4), c["inicio"] - 0.22, 0.3, 0.15)
    for k in range(1, 5): fx.add(whoosh(0.25), 0.62 * k - 0.05, 0.18, 0.3 * (-1) ** k)
    fx.add(impacto(), 0.55, 0.55)
    r0 = cs["regra"]["inicio"]; fx.add(pop(), r0 + 0.3, 0.3); fx.add(pop(), r0 + 3.0, 0.3)
    for nome in TL.ORDEM:
        c0 = cs[nome]["inicio"]
        fx.add(whoosh(0.5), c0 + 0.1, 0.22, -0.2)
        fx.add(clique(), c0 + 0.75, 0.35)
        fx.add(agua(0.8), c0 + 0.9, 0.22, -0.3); fx.add(agua(1.2), c0 + 1.6, 0.16, 0.3)
        fx.add(pop(), c0 + 2.2, 0.25); fx.add(pop(), c0 + 4.2, 0.22)
    k0 = cs["dica"]["inicio"]
    for st in (1.4, 1.9, 2.4): fx.add(pop(), k0 + st, 0.3)
    for st in (0.4, 0.6): fx.add(pop(), d0 + st, 0.28)
    for i in range(3): fx.add(bipe(880, 0.12), d0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), d0 + a1, 0.3); fx.add(chime(), d0 + a1, 0.42)
    c0 = cs["cta"]["inicio"]
    for st in (0.0, 2.8, 3.0, 3.2, 3.4, 3.6, 5.2): fx.add(pop(), c0 + st, 0.26)

    # a trilha some na contagem e respira na dica
    env = np.ones(m.n)
    def cai(a, b, prof, r=0.15):
        i0, i1, rr = int(a * SR), int(b * SR), int(r * SR)
        env[i0:i1] = np.minimum(env[i0:i1], 1 - prof)
        env[max(0, i0 - rr):i0] = np.minimum(env[max(0, i0 - rr):i0], np.linspace(1, 1 - prof, i0 - max(0, i0 - rr)))
        env[i1:i1 + 3 * rr] = np.minimum(env[i1:i1 + 3 * rr], np.linspace(1 - prof, 1, 3 * rr))
    cai(d0 + a0 - 0.1, d0 + a1, 0.88)
    cai(k0, k0 + cs["dica"]["dur"] - 0.2, 0.35)
    m.L *= env; m.R *= env
    for mix, q in ((m, 0.2), (fx, 0.12)):
        mix.L += q * reverb(mix.L, seed=1); mix.R += q * reverb(mix.R, seed=2)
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
    efe = np.stack([fx.L, fx.R], 1)[:n]; efe = efe / np.max(np.abs(efe)) * 0.7
    vo, tem_vo = locucao(hook, n)
    if tem_vo:   # ducking moderado
        env = media_movel(np.sqrt(media_movel(vo.mean(1) ** 2, int(0.05 * SR))), int(0.25 * SR))
        mus = mus * (1 - 0.5 * np.clip(env / 0.03, 0, 1))[:, None]
        mix = mus + efe * 0.8 + vo / max(1e-6, np.max(np.abs(vo))) * 0.95
    else:
        mix = mus + efe
    fo = int(1.0 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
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
