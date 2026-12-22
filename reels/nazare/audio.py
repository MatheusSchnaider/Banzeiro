"""Trilha do Reels "Como funciona Nazaré": atmosfera crescente em Ré menor (90 BPM).

Pad de sintetizador que abre e fecha conforme a cena, drone grave, pulso de sonar, arpejo
e tambores graves só nas cenas de força (frentes, camadas, comparativo), respiro no desafio
e fechamento no CTA. Efeitos: whoosh nas trocas de tela, ping de radar nos dados, impacto
nas colisões, riser no gancho e bipes na contagem. Tudo gerado por código.
Locução opcional com ducking. Sem locução, sai a -18 LUFS para sobrar espaço para a voz.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import fftconvolve

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from sons import (SR, Mix, filt, media_movel, le_audio, adsr, nota, whoosh, impacto,  # noqa: E402
                  pop, tique, sino, bipe, tom, CHC)
import timeline as TL  # noqa: E402

BPM = 90
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.55
rng = np.random.default_rng(31)

ACORDES = [([50, 57, 62, 65], 38), ([50, 53, 58, 62], 34), ([48, 53, 57, 60], 41), ([48, 52, 55, 60], 36)]  # Dm Bb F C
ENERGIA = {"gancho": 0.55, "mapa": 0.3, "perfil": 0.4, "swell": 0.5, "frentes": 0.72, "camadas": 0.88,
           "comparativo": 0.8, "forte": 0.55, "desafio": 0.22, "cta": 0.62}


def curva_energia(hook, n):
    e = np.zeros(n)
    for c in TL.cenas(hook):
        i, j = int(c["inicio"] * SR), int((c["inicio"] + c["dur"]) * SR)
        e[i:j] = ENERGIA[c["id"]]
    return np.clip(media_movel(e, int(1.2 * SR)), 0, 1)


def pad(acorde, dur, corte):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in acorde:
        for det in (-0.07, 0.0, 0.07):
            f = nota(m + det)
            fase = (f * t + rng.uniform()) % 1
            s += 2 * fase - 1  # dente de serra
    s = filt(s, "lowpass", corte, 2) / (len(acorde) * 3)
    env = np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 0.9 + 0.0)
    return s * np.clip(env, 0, 1)


def drone(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t + 0.3)
    return s * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t)) * np.clip(np.minimum(t / 1.5, (dur - t) / 1.5), 0, 1)


def pulso(m):
    n = int(0.35 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * nota(m) * t) * np.exp(-t * 14)


def pluck(m):
    n = int(0.4 * SR); t = np.arange(n) / SR; f = nota(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t)
    return filt(s, "lowpass", 3500) * np.exp(-t * 11)


def taiko():
    n = int(0.9 * SR); t = np.arange(n) / SR
    corpo = np.sin(2 * np.pi * np.cumsum(62 + 45 * np.exp(-t * 18)) / SR) * np.exp(-t * 4.5)
    pele = filt(rng.standard_normal(n), "lowpass", 700) * np.exp(-t * 22) * 0.6
    return np.tanh(1.3 * (corpo + pele))


def ping():  # sonar
    n = int(0.9 * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for k, (d, g) in enumerate([(0, 1.0), (0.13, 0.4), (0.26, 0.16)]):
        i = int(d * SR); tt = t[: n - i]
        s[i:] += g * np.sin(2 * np.pi * 1480 * tt) * np.exp(-tt * 9)
    return s


def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n); out = np.zeros(n); bloco = 512
    for i in range(0, n, bloco):
        f = 300 + 5000 * (i / n) ** 2
        out[i:i + bloco] = filt(x[max(0, i - 2048):i + bloco], "bandpass", [f * 0.7, f * 1.3])[-len(out[i:i + bloco]):]
    return out * (t / dur) ** 1.5


def reverb(x, dur=2.4, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 2.6)
    ir = filt(ir, "lowpass", 4000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    e = curva_energia(hook, m.n)
    E = lambda tt: float(e[min(m.n - 1, max(0, int(tt * SR)))])
    fim = total - 0.3

    # pad e drone, um acorde a cada 2 compassos
    k = 0; t0 = 0.0
    while t0 < fim:
        ac, raiz = ACORDES[k % 4]
        dur = min(2 * BAR + 0.9, fim - t0 + 0.6)
        en = E(t0 + BAR)
        m.add(pad(ac, dur, 450 + 2600 * en ** 1.4), t0, 0.9 + 0.7 * en, 0.0)
        m.add(drone(raiz - 12 if raiz > 36 else raiz, dur), t0, 0.12 + 0.08 * en)
        # pulso em colcheias (tensão), arpejo e tambores nas cenas de força
        for b in range(16):
            tt = t0 + b * BEAT / 2
            if tt >= fim: break
            en = E(tt)
            if en > 0.28: m.add(pulso(raiz + 12), tt, (0.10 + 0.18 * en) * (1.0 if b % 2 == 0 else 0.55))
            if en > 0.62:
                for s16 in range(2):
                    nota_ = ac[(b * 2 + s16) % len(ac)] + 12
                    m.add(pluck(nota_), tt + s16 * BEAT / 4, 0.2 * (en - 0.5) * 2, 0.35 if s16 else -0.35)
            if en > 0.68 and b % 4 == 0: m.add(taiko(), tt, 0.3 * en)
            if en > 0.82 and b % 4 == 3: m.add(taiko(), tt + BEAT / 4, 0.18)
            if en > 0.5: m.add(CHC, tt + BEAT / 4, 0.05 + 0.06 * en, 0.3)
        k += 1; t0 += 2 * BAR
    m.add(pad([50, 57, 62, 65, 69], 3.0, 1800), fim - 2.0, 0.7)

    # efeitos
    for c in TL.cenas(hook)[1:]:
        fx.add(whoosh(0.45), c["inicio"] - 0.25, 0.32, 0.15)
    imp = TL.IMPACTO_GANCHO
    fx.add(impacto(), imp, 1.0); fx.add(riser(2.5), 0.4, 0.35); fx.add(impacto(), 2.9, 0.75)
    pings = [("mapa", 2.2), ("mapa", 3.2), ("mapa", 7.2), ("perfil", 3.4), ("swell", 4.3), ("frentes", 1.4), ("frentes", 6.3)]
    pings += [("swell", 1.0 + 0.75 * i) for i in range(4)]
    for cena, st in pings: fx.add(ping(), cs[cena]["inicio"] + st, 0.3, 0.2)
    p0 = cs["perfil"]["inicio"]
    for i in range(15): fx.add(tique(), p0 + 1.2 + 2.4 * (i + 0.5) / 15, 0.12, -0.2 + 0.03 * i)
    fx.add(whoosh(0.7), p0 + 5.0, 0.3)
    fx.add(impacto(), cs["frentes"]["inicio"] + 8.3, 0.75)
    c0 = cs["camadas"]["inicio"]
    for st in (0.3, 1.9, 4.7, 6.7): fx.add(pop(), c0 + st, 0.35)
    fx.add(riser(1.4), c0 + 6.9, 0.3); fx.add(impacto(), c0 + 8.3, 0.95)
    fx.add(impacto(), cs["comparativo"]["inicio"] + 4.8, 0.7)
    f0 = cs["forte"]["inicio"]; fx.add(whoosh(0.6), f0 + 0.5, 0.25); fx.add(pop(), f0 + 4.3, 0.3)
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    for i in range(3): fx.add(bipe(880), d0 + a0 + i, 0.3)
    fx.add(bipe(1320, 0.4), d0 + a1, 0.35); fx.add(sino(), d0 + a1, 0.35)
    k0 = cs["cta"]["inicio"]
    for i in range(4): fx.add(pop(), k0 + 0.25 + 0.6 * i, 0.3)
    fx.add(whoosh(0.5), k0 + 4.45, 0.35)
    for st in (0.6, 1.4, 2.0): fx.add(pop(), k0 + 4.6 + st, 0.3)

    for mix, q in ((m, 0.35), (fx, 0.15)):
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
    efe = np.stack([fx.L, fx.R], 1)[:n]; efe = efe / np.max(np.abs(efe)) * 0.75
    vo, tem_vo = locucao(hook, n)
    if tem_vo:
        env = media_movel(np.sqrt(media_movel(vo.mean(1) ** 2, int(0.05 * SR))), int(0.25 * SR))
        mus = mus * (1 - 0.6 * np.clip(env / 0.03, 0, 1))[:, None]
        mix = mus + efe * 0.8 + vo / max(1e-6, np.max(np.abs(vo))) * 0.95
    else:
        mix = mus + efe
    fo = int(1.2 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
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
