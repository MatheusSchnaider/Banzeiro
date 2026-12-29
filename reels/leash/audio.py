"""Trilha do Reels "Tipos de leash": surf-rock suave em Sol maior (100 BPM).

Guitarra limpa em arpejo com tremolo e reverb de mola (Karplus-Strong), baixo em
colcheias, bateria reta com caixa nos tempos 2 e 4. Efeitos: whoosh nas transições,
elástico + impacto seco no estilingue do leash curto, rangido de tensão e estalo no leash
fino estourando, água arrastando, pops nos cards, bipes secos no 3·2·1 (sem narração) e
chime na resposta do desafio. Tudo gerado por código.
Locução opcional com ducking moderado. Sem locução, sai a -18 LUFS.

    python3 audio.py saida.wav
"""
import os, subprocess, sys, wave
from functools import lru_cache
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from sons import (SR, Mix, filt, media_movel, le_audio, adsr, nota, corda, whoosh,  # noqa: E402
                  impacto, pop, sino, bipe, BUMBO, CAIXA, CHC)
import timeline as TL  # noqa: E402

BPM = 100
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(41)

ACORDES = [([55, 59, 62, 67], 43), ([52, 55, 59, 64], 40), ([48, 52, 55, 60], 36), ([50, 54, 57, 62], 38)]
#            G                      Em                     C                      D
ARP = [0, 1, 2, 3, 2, 1, 2, 3]
MEL = [79, None, 78, 76, None, 74, None, None, 76, None, 74, 71, None, 74, None, None]


@lru_cache(maxsize=None)
def guitarra(m, dur=0.9):
    x = corda(nota(m), dur, 0.8)
    t = np.arange(len(x)) / SR
    return filt(x, "bandpass", [180, 4500]) * (0.8 + 0.2 * np.sin(2 * np.pi * 6.5 * t))


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sign(np.sin(2 * np.pi * f * t)) * 0.3) * adsr(n, 0.005, 0.15, 0.6, 0.04)


def elastico():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 160 + 380 * np.exp(-t * 9)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * (1 + 0.4 * np.sin(2 * np.pi * 28 * t))


def rangido(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    pulsos = (np.sin(2 * np.pi * (35 + 25 * t / dur) * t) > 0.92).astype(float)
    return filt(pulsos * rng.standard_normal(n), "bandpass", [500, 2500]) * np.minimum(1, t / dur * 2)


def estalo():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "highpass", 1500) * np.exp(-t * 40) + 0.6 * np.sin(2 * np.pi * 90 * t) * np.exp(-t * 25)


def arrasto(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "bandpass", [250, 1400]) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * t)) * np.minimum(1, np.minimum(t, dur - t) / 0.4)


def chime():
    out = np.zeros(int(1.6 * SR))
    for i, m in enumerate([79, 83, 86, 91]):
        s = guitarra(m, 1.2) * 0.7; i0 = int(i * 0.06 * SR); out[i0:i0 + len(s)] += s
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.7
    return out


def reverb(x, dur=1.6, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 3.5)
    ir += 0.4 * np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 9) * np.random.default_rng(seed + 5).standard_normal(n)  # mola
    ir = filt(ir, "lowpass", 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    fim = total - 0.5
    t0 = 0.0; comp = 0
    while t0 < fim:
        ac, raiz = ACORDES[comp % 4]
        for e in range(8):
            tt = t0 + e * BEAT / 2
            if tt >= fim: break
            m.add(guitarra(ac[ARP[e]] + 12, 0.9), tt, 0.16, -0.35)
            if t0 >= 1.8:
                m.add(baixo(raiz, BEAT / 2 * 0.95), tt, 0.32)
                m.add(CHC, tt, 0.12 if e % 2 else 0.17, 0.3)
                if e in (0, 3, 4): m.add(BUMBO, tt, 0.55)
                if e in (2, 6): m.add(CAIXA, tt, 0.34)
            if comp % 4 >= 2 and t0 > 7:
                mel = MEL[(comp % 2) * 8 + e]
                if mel: m.add(guitarra(mel, 1.0), tt, 0.14, 0.35)
        comp += 1; t0 += BAR
    for k, mm in enumerate([55, 59, 62, 67, 71]): m.add(guitarra(mm + 12, 2.0), fim - 0.4 + 0.03 * k, 0.2)
    m.add(baixo(43, 1.4), fim - 0.4, 0.4)

    # efeitos
    for c in TL.cenas(hook)[1:]: fx.add(whoosh(0.42), c["inicio"] - 0.22, 0.32, 0.15)
    fx.add(whoosh(0.6), 0.1, 0.25); fx.add(elastico(), 0.85, 0.4); fx.add(impacto(), 1.45, 0.55)
    f0 = cs["fatores"]["inicio"]
    for j in range(3): fx.add(pop(), f0 + 0.3 + 0.55 * j, 0.28)
    for nome in TL.ORDEM_ESP:
        e0 = cs[nome]["inicio"]; dur = cs[nome]["dur"]
        fx.add(pop(), e0 + 0.3, 0.24); fx.add(pop(), e0 + 0.9, 0.2)
        fx.add(arrasto(dur - 0.3), e0 + 0.2, 0.12 + 0.18 * TL.ESPESSURAS[nome]["barras"][0])
    c0 = cs["comp"]["inicio"]; fx.add(rangido(0.7), c0 + 2.9, 0.35); fx.add(estalo(), c0 + 3.6, 0.5)
    fx.add(pop(), cs["regular"]["inicio"] + 2.0, 0.24)
    l0 = cs["comprimento"]["inicio"]
    for st in (1.8, 5.4, 7.8): fx.add(pop(), l0 + st, 0.26)
    t = 5.2
    while t < cs["comprimento"]["dur"] - 0.3:   # estilingue da faixa curta (ciclo de 2,4 s)
        fx.add(elastico(), l0 + t + 0.8, 0.18); fx.add(impacto(), l0 + t + 1.3, 0.16)
        t += 2.4
    x0 = cs["fixacao"]["inicio"]
    for st in (0.3, 0.7, 1.6, 3.2, 3.5, 4.3, 5.1, 5.8): fx.add(pop(), x0 + st, 0.24)
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    for st in (0.2, 0.8, 1.05, 1.3): fx.add(pop(), d0 + st, 0.24)
    for i in range(3): fx.add(bipe(880, 0.12), d0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), d0 + a1, 0.3); fx.add(chime(), d0 + a1, 0.45)
    k0 = cs["cta"]["inicio"]
    for st in (0.0, 2.6, 2.8, 3.0, 4.2): fx.add(pop(), k0 + st, 0.26)

    env = np.ones(m.n)
    i0, i1, r = int((d0 + a0 - 0.1) * SR), int((d0 + a1) * SR), int(0.15 * SR)
    env[i0:i1] = 0.12; env[i0 - r:i0] = np.linspace(1, 0.12, r); env[i1:i1 + 3 * r] = np.linspace(0.12, 1, 3 * r)
    m.L *= env; m.R *= env
    for mix, q in ((m, 0.25), (fx, 0.1)):
        mix.L += q * reverb(mix.L, seed=1); mix.R += q * reverb(mix.R, seed=2)
    return m, fx, total


def locucao(hook, n):
    vo = np.zeros((n, 2)); achou = False
    for c in TL.cenas(hook):
        for ext in (".wav", ".mp3", ".m4a"):
            p = os.path.join(PASTA, "midia", "locucao", c["id"] + ext)
            if os.path.exists(p):
                x = le_audio(p); i = int((c["inicio"] + 0.1) * SR); k = min(len(x), n - i)
                vo[i:i + k] += x[:k]; achou = True
                break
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
    monta(TL.HOOK_PRINCIPAL, sys.argv[1])
