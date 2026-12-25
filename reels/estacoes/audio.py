"""Trilha do Reels "Por que no verão tem menos onda": transição de clima (100 BPM).

Duas camadas que se cruzam conforme a cena:
- INVERNO: Ré menor (Dm-Bb-F-C), pad escuro, drone, pulso em colcheias e tambores graves.
- VERÃO: Fá maior (F-C-Dm-Bb), cordas dedilhadas no contratempo, marimba, shaker e bumbo leve.
Efeitos: whoosh nas trocas de tela, vento nos mapas, ping de radar nos dados, giro da turbina
no motor do clima, pops nos cards e bipes secos no 3·2·1 (sem narração). Tudo gerado por código.
Locução opcional com ducking. Sem locução, sai a -18 LUFS para sobrar espaço para a voz.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from sons import (SR, Mix, filt, media_movel, le_audio, adsr, nota, corda, whoosh,  # noqa: E402
                  impacto, pop, tique, sino, bipe)
import timeline as TL  # noqa: E402

BPM = 100
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(41)

INV = [([50, 57, 62, 65], 38), ([50, 53, 58, 62], 34), ([48, 53, 57, 60], 41), ([48, 52, 55, 60], 36)]  # Dm Bb F C
VER = [([65, 69, 72], 41), ([64, 67, 72], 36), ([62, 65, 69], 38), ([62, 65, 70], 34)]               # F C Dm Bb
MEL = [72, None, 76, None, 74, 72, None, 69, 67, None, 69, None, 72, None, None, None]

# peso de cada camada por cena: (inverno, verão); listas = pedaços (segundo na cena, inv, ver)
PESOS = {"gancho": [(0, 0.35, 0.8), (0.55, 0.85, 0.5)], "origem": [(0, 0.35, 0.3)],
         "termo_inv": [(0, 0.75, 0.0)], "mapa_inv": [(0, 1.0, 0.0)],
         "termo_ver": [(0, 0.15, 0.6)], "mapa_ver": [(0, 0.0, 0.85)],
         "periodo": [(0, 0.7, 0.15), (4.8, 0.1, 0.75)], "mito": [(0, 0.0, 1.0)],
         "desafio": [(0, 0.25, 0.25), (TL.CONTAGEM[0] - 0.1, 0.06, 0.06), (TL.CONTAGEM[1], 0.3, 0.6)],
         "cta": [(0, 0.3, 1.0)]}


def pad(acorde, dur, corte):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in acorde:
        for det in (-0.07, 0.0, 0.07):
            f = nota(m + det); s += 2 * ((f * t + rng.uniform()) % 1) - 1
    s = filt(s, "lowpass", corte, 2) / (len(acorde) * 3)
    return s * np.clip(np.minimum(t / 0.8, (dur - t) / 0.8), 0, 1)


def drone(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t + 0.3)
    return s * np.clip(np.minimum(t / 1.2, (dur - t) / 1.2), 0, 1)


def pulso(m):
    n = int(0.3 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * nota(m) * t) * np.exp(-t * 14)


def taiko():
    n = int(0.8 * SR); t = np.arange(n) / SR
    corpo = np.sin(2 * np.pi * np.cumsum(62 + 45 * np.exp(-t * 18)) / SR) * np.exp(-t * 4.5)
    pele = filt(rng.standard_normal(n), "lowpass", 700) * np.exp(-t * 22) * 0.6
    return np.tanh(1.3 * (corpo + pele))


def marimba(m, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 30)
    return x * adsr(n, 0.002, 0.25, 0.0, 0.03)


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * adsr(n, 0.004, 0.22, 0.35, 0.05)


def bumbo():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (48 + 90 * np.exp(-t * 32)) * t) * np.exp(-t * 11)


def shaker():
    n = int(0.07 * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "highpass", 5000) * np.exp(-t * 60) * 0.6


def ping():  # radar
    n = int(0.9 * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for d, g in [(0, 1.0), (0.13, 0.4), (0.26, 0.16)]:
        i = int(d * SR); tt = t[: n - i]
        s[i:] += g * np.sin(2 * np.pi * 1480 * tt) * np.exp(-tt * 9)
    return s


def vento(dur, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.random.default_rng(seed).standard_normal(n)
    lo = filt(x, "bandpass", [250, 900]); hi = filt(x, "bandpass", [900, 2400]) * 0.4
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t + 1) * np.sin(2 * np.pi * 0.07 * t)
    return (lo + hi) * mod * np.clip(np.minimum(t / 0.6, (dur - t) / 0.6), 0, 1)


def turbina(dur, f0, f1):
    """zumbido de giro: tom com batimento que acelera ou desacelera."""
    n = int(dur * SR); t = np.arange(n) / SR
    k = np.clip((t - 0.3) / 1.3, 0, 1); k = 1 - (1 - k) ** 3
    f = f0 + (f1 - f0) * k
    rot = f / 6
    ph = 2 * np.pi * np.cumsum(f) / SR; pr = 2 * np.pi * np.cumsum(rot) / SR
    x = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * (0.6 + 0.4 * np.sin(pr * 3))
    x += filt(rng.standard_normal(n), "bandpass", [600, 2000]) * 0.25 * (f / max(f0, f1))
    return x * np.clip(np.minimum(t / 0.2, (dur - t) / 0.3), 0, 1)


def chime():
    out = np.zeros(int(1.4 * SR))
    for i, m in enumerate([77, 81, 84, 89]):
        s = marimba(m, 1.0) * 0.7; i0 = int(i * 0.06 * SR); out[i0:i0 + len(s)] += s
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.6
    return out


def reverb(x, dur=2.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 3.0)
    ir = filt(ir, "lowpass", 4500); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def envelopes(hook, n):
    wi, wv = np.zeros(n), np.zeros(n)
    for c in TL.cenas(hook):
        pedacos = PESOS[c["id"]] + [(c["dur"], None, None)]
        for (s0, a, b), (s1, _, _) in zip(pedacos, pedacos[1:]):
            i, j = int((c["inicio"] + s0) * SR), int((c["inicio"] + s1) * SR)
            wi[i:j], wv[i:j] = a, b
    k = int(0.6 * SR)
    return np.clip(media_movel(wi, k), 0, 1), np.clip(media_movel(wv, k), 0, 1)


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    inv, ver, fx = Mix(total), Mix(total, 2), Mix(total, 3)
    fim = total - 0.4
    compasso = 0; t0 = 0.0
    while t0 < fim:
        ac, raiz = INV[(compasso // 2) % 4]
        if compasso % 2 == 0:
            dur = min(2 * BAR + 0.8, fim - t0 + 0.6)
            inv.add(pad(ac, dur, 1400), t0, 1.0); inv.add(drone(raiz - 12, dur), t0, 0.22)
        acv, raizv = VER[compasso % 4]
        for b in range(8):
            tt = t0 + b * BEAT / 2
            if tt >= fim: break
            # inverno: pulso e tambores
            inv.add(pulso(raiz + 12), tt, 0.22 if b % 2 == 0 else 0.12)
            if b % 4 == 0: inv.add(taiko(), tt, 0.4)
            if b == 7: inv.add(taiko(), tt + BEAT / 4, 0.2)
            # verão: cordas no contratempo, marimba, shaker, bumbo
            if b % 2 == 1:
                for k, mm in enumerate(acv): ver.add(corda(nota(mm), 0.35, 0.6), tt + k * 0.012, 0.34, -0.3 + 0.3 * k)
            mel = MEL[(compasso % 2) * 8 + b]
            if mel: ver.add(marimba(mel), tt, 0.32, 0.25)
            if b % 4 == 0: ver.add(bumbo(), tt, 0.45)
            ver.add(shaker(), tt + BEAT / 4, 0.12, 0.4)
        ver.add(baixo(raizv, BEAT * 1.4), t0, 0.45); ver.add(baixo(raizv + 7, BEAT * 0.8), t0 + 2 * BEAT, 0.35)
        compasso += 1; t0 += BAR
    ver.add(marimba(77, 1.5), fim - 0.5, 0.5); ver.add(baixo(41, 1.5), fim - 0.5, 0.5)

    # efeitos
    for c in TL.cenas(hook)[1:]: fx.add(whoosh(0.42), c["inicio"] - 0.22, 0.3, 0.15)
    fx.add(impacto(), 0.55, 0.6); fx.add(pop(), 0.7, 0.3)
    o0 = cs["origem"]["inicio"]; fx.add(vento(3.0, 1), o0, 0.5); fx.add(ping(), o0 + 3.2, 0.25)
    m0 = cs["mapa_inv"]["inicio"]; fx.add(vento(cs["mapa_inv"]["dur"], 2), m0, 0.32)
    for st in (0.4, 3.8, 4.6): fx.add(ping(), m0 + st, 0.25, 0.2)
    v0 = cs["mapa_ver"]["inicio"]; fx.add(vento(cs["mapa_ver"]["dur"], 3), v0, 0.14)
    for st in (1.0, 5.6): fx.add(ping(), v0 + st, 0.25, -0.2)
    fx.add(impacto(), v0 + 4.1, 0.35)
    fx.add(turbina(cs["termo_inv"]["dur"], 90, 260), cs["termo_inv"]["inicio"], 0.18)
    fx.add(turbina(cs["termo_ver"]["dur"], 260, 80), cs["termo_ver"]["inicio"], 0.18)
    p0 = cs["periodo"]["inicio"]; fx.add(pop(), p0 + 0.4, 0.25); fx.add(pop(), p0 + 4.9, 0.25)
    i0 = cs["mito"]["inicio"]; fx.add(impacto(), i0 + 0.9, 0.35)
    for st in (1.5, 2.5, 3.5): fx.add(pop(), i0 + st, 0.32)   # cards da quebra de mito
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    for st in (0.5, 0.7): fx.add(pop(), d0 + st, 0.28)
    for i in range(3): fx.add(bipe(880, 0.12), d0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), d0 + a1, 0.3); fx.add(chime(), d0 + a1, 0.4)
    k0 = cs["cta"]["inicio"]
    for st in (0.0, 0.15, 3.5, 3.8, 5.3): fx.add(pop(), k0 + st, 0.3)

    wi, wv = envelopes(hook, inv.n)
    for mix, w in ((inv, wi), (ver, wv)):
        mix.L *= w; mix.R *= w
    m = Mix(total); m.L = inv.L + ver.L; m.R = inv.R + ver.R
    for mix, q in ((m, 0.25), (fx, 0.12)):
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
    if tem_vo:
        env = media_movel(np.sqrt(media_movel(vo.mean(1) ** 2, int(0.05 * SR))), int(0.25 * SR))
        mus = mus * (1 - 0.55 * np.clip(env / 0.03, 0, 1))[:, None]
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
