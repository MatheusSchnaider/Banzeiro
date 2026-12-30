"""Trilha do Reels "A batalha das 6h da manhã": pop animado em Lá maior (120 BPM), crescente.

Começa só com sintetizador em pulso e palmas; ganha bumbo, baixo e melodia a cada round;
cai na pausa interativa (3·2·1 sem narração) e volta cheia no placar e no CTA.
Efeitos: despertador no segundo 0, whooshes, pop de notificação a cada mensagem do grupo,
flop de frustração (buzina leve descendo) no Time Chute, chime de acerto no Time Banzeiro,
carimbos no placar, bipes secos na contagem e chime na revelação. Tudo gerado por código.
Locução opcional com ducking moderado. Sem locução, sai a -18 LUFS.

    python3 audio.py saida.wav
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

BPM = 120
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(57)

ACORDES = [([57, 61, 64, 69], 45), ([54, 57, 61, 66], 42), ([50, 54, 57, 62], 38), ([52, 56, 59, 64], 40)]
#            A                      F#m                    D                      E
MEL = [76, None, 73, 76, 78, None, 76, None, 73, None, 71, 73, None, 69, None, None]


def synth(m, dur, brilho=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    x = sum(np.sin(2 * np.pi * f * k * t + 0.1 * k) / k ** (1.6 - brilho) for k in range(1, 7))
    return filt(x, "lowpass", 2500 + 3000 * brilho) * adsr(n, 0.004, 0.12, 0.35, 0.05)


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * adsr(n, 0.004, 0.1, 0.7, 0.03)


def palma():
    n = int(0.12 * SR); t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), "bandpass", [900, 3500])
    env = np.exp(-t * 40) + 0.5 * np.exp(-np.maximum(0, t - 0.012) * 50) * (t > 0.012)
    return x * env


def despertador(dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    tom = np.sign(np.sin(2 * np.pi * 2100 * t)) * 0.4 + np.sin(2 * np.pi * 2100 * t)
    gate = ((t * 8) % 1 < 0.5) & ((t % 0.5) < 0.38)
    return filt(tom, "bandpass", [1200, 5000]) * gate * 0.7


def notificacao():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1320 * t) * (t < 0.1) + np.sin(2 * np.pi * 1760 * t) * (t >= 0.08)) * np.exp(-t * 14)


def flop():
    n = int(0.9 * SR); t = np.arange(n) / SR
    f = 330 * np.exp(-t * 0.9) * (1 + 0.03 * np.sin(2 * np.pi * 6 * t))
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    return filt(x, "lowpass", 1600) * adsr(n, 0.02, 0.5, 0.7, 0.2)


def chime():
    out = np.zeros(int(1.5 * SR))
    for i, m in enumerate([81, 85, 88, 93]):
        s = synth(m, 0.9, 0.8) * 0.6; i0 = int(i * 0.06 * SR); out[i0:i0 + len(s)] += s
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.7
    return out


def reverb(x, dur=1.4, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 4)
    ir = filt(ir, "lowpass", 6000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def intensidade(t, cs):
    """0..3: quantas camadas tocam."""
    if t < cs["round1"]["inicio"]: return 0
    if t < cs["round2"]["inicio"]: return 1
    if t < cs["round3"]["inicio"]: return 2
    return 3


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    fim = total - 0.5
    p0 = cs["pausa"]["inicio"]; p1 = cs["placar"]["inicio"]
    t0 = 0.0; comp = 0
    while t0 < fim:
        ac, raiz = ACORDES[comp % 4]
        for e in range(8):
            tt = t0 + e * BEAT / 2
            if tt >= fim: break
            lv = intensidade(tt, cs)
            pausa = p0 <= tt < p1
            # pulso de sintetizador nas colcheias
            for k, mm in enumerate(ac): m.add(synth(mm + 12, BEAT / 2 * 0.9, 0.4), tt + 0.004 * k, 0.05 if pausa else 0.07, -0.2 + 0.13 * k)
            if pausa:
                continue
            if e in (2, 6): m.add(palma(), tt, 0.35, 0.1)
            m.add(CHC, tt, 0.12 if e % 2 else 0.16, 0.3)
            if lv >= 1:
                if e in (0, 3, 4, 7) if lv >= 3 else e in (0, 4): m.add(BUMBO, tt, 0.6)
                m.add(baixo(raiz + (12 if e % 2 else 0), BEAT / 2 * 0.9), tt, 0.32)
            if lv >= 2 and e in (2, 6): m.add(CAIXA, tt, 0.3)
            if lv >= 3:
                mel = MEL[(comp % 2) * 8 + e]
                if mel: m.add(synth(mel, BEAT * 0.9, 0.7), tt, 0.15, 0.25)
        comp += 1; t0 += BAR
    for k, mm in enumerate([57, 64, 69, 73, 76]): m.add(synth(mm, 2.0, 0.6), fim - 0.4 + 0.02 * k, 0.16)
    m.add(baixo(33, 1.4), fim - 0.4, 0.4)

    # efeitos
    fx.add(despertador(1.4), 0.0, 0.42); fx.add(despertador(0.8), 1.6, 0.3)
    for st in (0.15, 0.6, 1.05): fx.add(pop(), st, 0.22)
    for c in TL.cenas(hook)[1:]: fx.add(whoosh(0.4), c["inicio"] - 0.2, 0.32, 0.15)
    r1 = cs["round1"]["inicio"]
    for st in (0.4, 1.3, 2.2): fx.add(notificacao(), r1 + st, 0.3, -0.3)
    fx.add(pop(), r1 + 3.2, 0.3)
    for st in (0.0, 2.2, 4.4): fx.add(pop(), r1 + st + 0.05, 0.24, 0.3)
    r2 = cs["round2"]["inicio"]
    fx.add(pop(), r2 + 0.1, 0.22, 0.3); fx.add(pop(), r2 + 4.2, 0.24, 0.3); fx.add(sino(), r2 + 7.2, 0.18, 0.3)
    r3 = cs["round3"]["inicio"]
    fx.add(flop(), r3 + 1.6, 0.36, -0.2); fx.add(impacto(), r3 + 2.2, 0.25)
    fx.add(chime(), r3 + 4.4, 0.36, 0.2)
    a0, a1 = TL.CONTAGEM
    for st in (0.6, 0.95): fx.add(pop(), p0 + st, 0.24)
    for i in range(3): fx.add(bipe(880, 0.12), p0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), p0 + a1, 0.3); fx.add(chime(), p0 + a1, 0.42)
    for j in range(2):
        for i in range(3): fx.add(impacto(), p1 + 0.5 + 0.45 * i + 0.2 * j, 0.22)
    k0 = cs["cta"]["inicio"]
    for st in (0.0, 1.2, 3.0, 3.3, 5.4): fx.add(pop(), k0 + st, 0.26)

    env = np.ones(m.n)
    i0, i1, r = int((p0 + a0 - 0.1) * SR), int((p0 + a1) * SR), int(0.15 * SR)
    env[i0:i1] = 0.15; env[i0 - r:i0] = np.linspace(1, 0.15, r); env[i1:i1 + 3 * r] = np.linspace(0.15, 1, 3 * r)
    m.L *= env; m.R *= env
    for mix, q in ((m, 0.18), (fx, 0.1)):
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
