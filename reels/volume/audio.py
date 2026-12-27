"""Trilha do Reels "Volume da prancha": bossa praiana em Ré maior (124 BPM, levada de bossa).

Violão de nylon dedilhado (Karplus-Strong) em Dmaj7-Bm7-Em7-A7, baixo alternado em
semínima, shaker e aro com a batida de bossa. Efeitos: whoosh nas trocas de faixa, pops
nos medidores, borbulhas no patinho, respingo na quebra do gancho, bipes secos no 3·2·1
(sem narração) e chime na revelação. Tudo gerado por código.
Locução opcional com ducking moderado. Sem locução, sai a -18 LUFS.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
from functools import lru_cache
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from sons import (SR, Mix, filt, media_movel, le_audio, adsr, nota, corda, whoosh,  # noqa: E402
                  impacto, pop, sino, bipe, BUMBO, CHC)
import timeline as TL  # noqa: E402

BPM = 124
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(31)

ACORDES = [([50, 54, 57, 61, 66], 38), ([47, 50, 54, 57, 62], 35), ([52, 55, 59, 62, 66], 40), ([45, 49, 52, 55, 61], 33)]
#            Dmaj7                      Bm7                         Em7                         A7
# batida de bossa (2 compassos, em colcheias): acordes no polegar/dedos
BOSSA = [0, 3, 6, 10, 13]
MEL = [(0, 74), (1.5, 73), (2, 71), (3, 69), (4, 71), (5.5, 73), (6, 74), (7, 76)]


@lru_cache(maxsize=None)
def nylon(m, dur=1.1, brilho=0.35):
    x = corda(nota(m), dur, brilho)
    return filt(x, "lowpass", 3200) * adsr(len(x), 0.002, dur, 1.0, 0.05)


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3) * adsr(n, 0.008, 0.2, 1.0, 0.05)


def shaker():
    n = int(0.07 * SR)
    return filt(rng.standard_normal(n), "highpass", 5000) * np.exp(-np.arange(n) / (0.018 * SR))


def aro():
    n = int(0.06 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1700 * t) * 0.6 + filt(rng.standard_normal(n), "bandpass", [1500, 5000])) * np.exp(-t * 70)


def borbulhas(dur, seed=0):
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR))
    for _ in range(int(dur * 14)):
        i = r.integers(0, len(out) - 4000); n = r.integers(1500, 3500); t = np.arange(n) / SR
        f0 = r.uniform(400, 1100)
        out[i:i + n] += np.sin(2 * np.pi * (f0 * t + f0 * 4 * t * t)) * np.exp(-t * 40) * r.uniform(0.3, 1)
    return filt(out, "lowpass", 3000)


def respingo():
    n = int(0.6 * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "bandpass", [600, 6000]) * np.exp(-t * 7) + 0.4 * borbulhas(0.6, 9)[:n]


def chime():
    out = np.zeros(int(1.6 * SR))
    for i, m in enumerate([74, 78, 81, 86]):
        s = nylon(m, 1.2, 0.8); i0 = int(i * 0.07 * SR); out[i0:i0 + len(s)] += s * 0.7
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.7
    return out


def reverb(x, dur=1.8, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 3.2)
    ir = filt(ir, "lowpass", 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    fim = total - 0.5
    t0 = 0.0; comp = 0
    while t0 < fim:
        ac, raiz = ACORDES[(comp // 1) % 4]
        # baixo alternado (raiz / quinta) em semínima pontuada de bossa
        for b, (st, iv) in enumerate([(0, 0), (1.5, 7), (2, 7), (3.5, 0)]):
            if t0 + st * BEAT < fim and t0 >= 1.5 or b == 0:
                m.add(baixo(raiz + iv, BEAT * 1.3), t0 + st * BEAT, 0.5)
        # violão: batida de bossa (colcheias 0,3,6 deste compasso + 2,5 do próximo, simplificado)
        for e in ([0, 3, 6] if comp % 2 == 0 else [2, 5]):
            tt = t0 + e * BEAT / 2
            if tt >= fim: break
            for k, mm in enumerate(ac[1:]): m.add(nylon(mm), tt + 0.008 * k, 0.15, -0.3 + 0.15 * k)
        if t0 >= 1.5:
            for e in range(8):
                m.add(shaker(), t0 + e * BEAT / 2, 0.1 if e % 2 else 0.16, 0.4)
            for e in ([0, 3, 6] if comp % 2 == 0 else [2, 5]): m.add(aro(), t0 + e * BEAT / 2, 0.12, -0.2)
            m.add(BUMBO, t0, 0.35); m.add(BUMBO, t0 + 2 * BEAT, 0.28)
        if comp % 4 in (2, 3) and t0 > 9:   # frase de melodia
            for st, mm in MEL[(comp % 2) * 4:(comp % 2) * 4 + 4]:
                m.add(nylon(mm + 12, 0.9, 0.6), t0 + (st - (comp % 2) * 4) * BEAT, 0.13, 0.25)
        comp += 1; t0 += BAR
    for k, mm in enumerate([50, 57, 61, 66, 69]): m.add(nylon(mm, 2.0), fim - 0.4 + 0.03 * k, 0.2)
    m.add(baixo(38, 1.6), fim - 0.4, 0.5)

    # efeitos
    for c in TL.cenas(hook)[1:]: fx.add(whoosh(0.42), c["inicio"] - 0.22, 0.32, 0.15)
    fx.add(borbulhas(1.5, 1), 0.0, 0.18); fx.add(respingo(), 1.5, 0.4); fx.add(impacto(), 1.5, 0.35)
    for st in (1.7, 1.9): fx.add(pop(), st, 0.22)
    v0 = cs["volume"]["inicio"]
    for st in (0.3, 0.45, 0.6, 0.75, 1.2, 2.2, 2.5): fx.add(pop(), v0 + st, 0.2)
    for nome in TL.ORDEM:
        f0 = cs[nome]["inicio"]
        fx.add(pop(), f0 + 0.3, 0.26); fx.add(pop(), f0 + 0.6, 0.2)
        k = TL.FAIXAS[nome]["k"]
        t = 0.6
        while t < cs[nome]["dur"] - 0.3:   # patinho: borbulhas a cada mergulho
            fx.add(borbulhas(1.4, int(t * 10) + int(f0)), f0 + t + 0.4, 0.22 * (1.1 - 0.5 * k))
            t += 3.0
        for st in (1.2, 3.0 if nome == "medio" else 4.0 if nome == "pouco" else 4.4): fx.add(pop(), f0 + st, 0.22)
    e0 = cs["espuma"]["inicio"]
    for st in (0.3, 0.6, 1.6, 2.1, 3.4, 4.6): fx.add(pop(), e0 + st, 0.24)
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    for st in (0.3, 0.55, 1.0, 1.2): fx.add(pop(), d0 + st, 0.24)
    for i in range(3): fx.add(bipe(880, 0.12), d0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), d0 + a1, 0.3); fx.add(chime(), d0 + a1, 0.45)
    k0 = cs["cta"]["inicio"]
    for st in (0.0, 3.1, 3.4, 5.6): fx.add(pop(), k0 + st, 0.26)

    env = np.ones(m.n)
    i0, i1, r = int((d0 + a0 - 0.1) * SR), int((d0 + a1) * SR), int(0.15 * SR)
    env[i0:i1] = 0.12; env[i0 - r:i0] = np.linspace(1, 0.12, r); env[i1:i1 + 3 * r] = np.linspace(0.12, 1, 3 * r)
    m.L *= env; m.R *= env
    for mix, q in ((m, 0.2), (fx, 0.1)):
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
