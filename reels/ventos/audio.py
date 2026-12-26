"""Trilha do Reels "Maral, terral e lateral": lo-fi praiano em Mi menor (86 BPM).

Piano elétrico (Em7-Cmaj7-Am7-D), baixo redondo, bateria com balanço e chiado de vinil.
O vento muda de textura em cada cena: maral agitado (rajadas e respingos), terral limpo
e macio, lateral passando de um lado para o outro e chiado forte na rajada do terral
forte demais. Efeitos: whoosh nas transições, pops nos cards, bipes secos no 3·2·1 (sem
narração) e chime na revelação do desafio. Tudo gerado por código.
Locução opcional com ducking moderado. Sem locução, sai a -18 LUFS.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from sons import (SR, Mix, filt, media_movel, le_audio, adsr, nota, whoosh,  # noqa: E402
                  impacto, pop, sino, bipe, BUMBO, CAIXA, CHC)
import timeline as TL  # noqa: E402

BPM = 86
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(73)

ACORDES = [([52, 55, 59, 62, 66], 40), ([48, 52, 55, 59, 64], 36), ([45, 48, 52, 55, 60], 33), ([50, 54, 57, 60, 64], 38)]
#            Em9                         Cmaj7                       Am7                         D7/9
MEL = [71, None, None, 74, None, 71, 69, None, 67, None, None, 69, None, None, 66, None]


def rhodes(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    x = np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3))
    x += 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 12)
    return x * np.exp(-t * 1.6) * (0.85 + 0.15 * np.sin(2 * np.pi * 4.5 * t)) * adsr(n, 0.004, 9, 1.0, 0.08)


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    return (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * adsr(n, 0.01, 0.3, 0.5, 0.06)


def vinil(dur):
    n = int(dur * SR); x = filt(rng.standard_normal(n), "bandpass", [1500, 7000]) * 0.04
    for i in rng.integers(0, n - 200, int(dur * 6)): x[i:i + 60] += rng.standard_normal(60) * 0.5 * np.exp(-np.arange(60) / 12)
    return x


def vento(dur, tipo, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.random.default_rng(seed).standard_normal(n)
    env = np.clip(np.minimum(t / 0.5, (dur - t) / 0.5), 0, 1)
    if tipo == "maral":   # agitado: rajadas e respingos
        s = filt(x, "bandpass", [300, 2500]) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 0.9 * t)) * np.sin(2 * np.pi * 0.37 * t + 1))
        resp = np.zeros(n)
        for i in np.random.default_rng(seed + 1).integers(0, n - 4000, int(dur * 5)):
            k = np.arange(3000); resp[i:i + 3000] += filt(rng.standard_normal(3000), "highpass", 2500) * np.exp(-k / 500) * 0.8
        return (s + resp) * env
    if tipo == "terral":  # limpo e macio
        return filt(x, "lowpass", 700) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * t)) * env * 1.4
    if tipo == "forte":   # chiado de rajada
        return filt(x, "highpass", 2200) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.7 * t) ** 2) * env * 1.2
    return filt(x, "bandpass", [400, 1600]) * env   # lateral


def chime():
    out = np.zeros(int(1.4 * SR))
    for i, m in enumerate([76, 79, 83, 88]):
        s = rhodes(m, 1.0) * 0.6; i0 = int(i * 0.06 * SR); out[i0:i0 + len(s)] += s
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.6
    return out


def reverb(x, dur=2.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 3.0)
    ir = filt(ir, "lowpass", 4500); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    fim = total - 0.4
    compasso = 0; t0 = 0.0
    sw = 0.06 * BEAT   # balanço
    while t0 < fim:
        ac, raiz = ACORDES[compasso % 4]
        for k, mm in enumerate(ac): m.add(rhodes(mm, BAR + 0.3), t0 + 0.015 * k, 0.16, -0.2 + 0.1 * k)
        m.add(baixo(raiz, BEAT * 1.6), t0, 0.5); m.add(baixo(raiz + 7, BEAT * 0.8), t0 + 2.5 * BEAT, 0.4)
        for b in range(8):
            tt = t0 + b * BEAT / 2 + (sw if b % 2 else 0)
            if tt >= fim: break
            if tt >= 1.0:
                if b in (0, 5): m.add(BUMBO, tt, 0.6)
                if b in (2, 6): m.add(CAIXA, tt, 0.38)
            m.add(CHC, tt, 0.1 if b % 2 else 0.14, 0.3)
            if compasso % 4 >= 2 and tt >= 8.0:
                mel = MEL[(compasso % 2) * 8 + b]
                if mel: m.add(rhodes(mel + 12, 0.8), tt, 0.14, 0.3)
        compasso += 1; t0 += BAR
    m.add(rhodes(64, 2.0), fim - 0.6, 0.3); m.add(baixo(40, 1.6), fim - 0.6, 0.5)
    vn = vinil(total); m.L[:len(vn)] += vn; m.R[:len(vn)] += vn * 0.9

    # efeitos
    for c in TL.cenas(hook)[1:]: fx.add(whoosh(0.42), c["inicio"] - 0.22, 0.3, 0.15)
    fx.add(vento(3.0, "terral", 1), 0.0, 0.18); fx.add(vento(1.8, "forte", 2), 1.2, 0.22); fx.add(impacto(), 1.5, 0.4)
    r0 = cs["regra"]["inicio"]
    for k in range(4): fx.add(pop(), r0 + 0.65 + 1.15 * k, 0.22)
    fx.add(vento(cs["regra"]["dur"], "terral", 3), r0, 0.12)
    fx.add(vento(cs["maral"]["dur"], "maral", 4), cs["maral"]["inicio"], 0.32)
    fx.add(impacto(), cs["maral"]["inicio"] + 3.6, 0.3)
    t0 = cs["terral"]["inicio"]
    fx.add(vento(4.6, "terral", 5), t0, 0.3); fx.add(vento(3.6, "forte", 6), t0 + 4.4, 0.32)
    fx.add(pop(), t0 + 4.7, 0.25); fx.add(impacto(), t0 + 5.1, 0.25)
    l0 = cs["lateral"]["inicio"]; vl = vento(cs["lateral"]["dur"], "lateral", 7)
    pan = np.sin(2 * np.pi * 0.25 * np.arange(len(vl)) / SR)
    i0 = int(l0 * SR); k = min(len(vl), fx.n - i0)
    fx.L[i0:i0 + k] += 0.26 * vl[:k] * (1 - pan[:k]) ; fx.R[i0:i0 + k] += 0.26 * vl[:k] * (1 + pan[:k])
    for st in (1.0, 5.2): fx.add(pop(), l0 + st, 0.22)
    v0 = cs["veredito"]["inicio"]
    for st in (0.3, 2.3, 3.8, 5.0): fx.add(pop(), v0 + st, 0.28)
    c0 = cs["litoral"]["inicio"]; fx.add(vento(cs["litoral"]["dur"], "lateral", 8), c0, 0.16)
    for st in (1.0, 1.8, 2.6): fx.add(pop(), c0 + st, 0.28)
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    for st in (0.8, 1.05, 1.3): fx.add(pop(), d0 + st, 0.26)
    for i in range(3): fx.add(bipe(880, 0.12), d0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), d0 + a1, 0.3); fx.add(chime(), d0 + a1, 0.42)
    k0 = cs["cta"]["inicio"]
    for st in (0.0, 3.5, 3.75, 4.0, 5.4): fx.add(pop(), k0 + st, 0.26)

    env = np.ones(m.n)
    i0, i1, r = int((d0 + a0 - 0.1) * SR), int((d0 + a1) * SR), int(0.15 * SR)
    env[i0:i1] = 0.12; env[i0 - r:i0] = np.linspace(1, 0.12, r); env[i1:i1 + 3 * r] = np.linspace(0.12, 1, 3 * r)
    m.L *= env; m.R *= env
    for mix, q in ((m, 0.22), (fx, 0.12)):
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
