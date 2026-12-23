"""Trilha do Reels "Erro de posicionamento no mar cheio": pop praiano leve em Fá maior (112 BPM).

Marimba e cordas dedilhadas, baixo redondo, palmas e shaker. A trilha dá uma freada cômica
nos erros e abre de novo no acerto. Efeitos: whoosh nas trocas de tela, remada (água) nas
braçadas, "flop/buzz" discreto no erro, chime limpo no acerto e bipes secos no 3·2·1, que
fica em silêncio de narração. Tudo gerado por código.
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
                  impacto, pop, tique, sino, bipe, CHC)
import timeline as TL  # noqa: E402

BPM = 112
BEAT = 60 / BPM
BAR = 4 * BEAT
NIVEL_TRILHA = 0.5
rng = np.random.default_rng(23)

# F  C  Dm  Bb   (graus em MIDI e a raiz do baixo)
ACORDES = [([65, 69, 72], 41), ([64, 67, 72], 36), ([62, 65, 69], 38), ([62, 65, 70], 34)]
MELODIA = [72, None, 74, 76, None, 72, 69, None, 67, None, 69, 72, None, None, 74, None]


def marimba(m, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 30)
    return x * adsr(n, 0.002, 0.25, 0.0, 0.03)


def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return x * adsr(n, 0.004, 0.22, 0.35, 0.05)


def bumbo():
    n = int(0.32 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (48 + 90 * np.exp(-t * 32)) * t) * np.exp(-t * 11)


def palma():
    n = int(0.18 * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n) * (np.exp(-t * 30) + 0.5 * np.exp(-((t - 0.012) * 400) ** 2))
    return filt(filt(x, "highpass", 900), "lowpass", 6000) * 0.8


def shaker():
    n = int(0.07 * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "highpass", 5000) * np.exp(-t * 60) * 0.6


def remada():
    """braçada na água: chiado filtrado com ataque mole."""
    n = int(0.32 * SR); t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), "bandpass", [500, 2600]) * (1 - np.exp(-t * 60)) * np.exp(-t * 11)
    g = filt(rng.standard_normal(n), "lowpass", 300) * np.exp(-t * 18) * 0.6
    return x + g


def flop():
    """erro cômico: tom caindo com zumbido grave curto."""
    n = int(0.55 * SR); t = np.arange(n) / SR
    f = 330 * np.exp(-t * 2.2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.35 + np.sin(ph)
    x = filt(x, "lowpass", 1400) * adsr(n, 0.004, 0.35, 0.3, 0.12)
    return x * 0.8


def chime():
    """acerto: arpejo brilhante curto (Fá maior) com sino."""
    out = np.zeros(int(1.4 * SR))
    for i, m in enumerate([77, 81, 84, 89]):
        s = marimba(m, 1.0) * 0.7 + np.pad(sino()[: int(1.0 * SR)], (0, 0))[: int(1.0 * SR)] * 0.0
        i0 = int(i * 0.06 * SR); out[i0:i0 + len(s)] += s
    sn = sino(); out[: len(sn)] += sn[: len(out)] * 0.6
    return out


def reverb(x, dur=1.6, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 3.6)
    ir = filt(ir, "lowpass", 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


def janelas_remada(cs):
    """(início absoluto, fim absoluto, intervalo entre braçadas) de cada remada do boneco."""
    j = [(0.0, 3.0, 0.16)]
    e1 = cs["erro1"]["inicio"]; j.append((e1 + 3.0, e1 + 4.0, 0.25))
    c0 = cs["certo"]["inicio"]; j += [(c0 + 0.5, c0 + 1.9, 0.35), (c0 + 2.3, c0 + 3.7, 0.35), (c0 + 4.6, c0 + 6.55, 0.3)]
    s0 = cs["split"]["inicio"]; j += [(s0 + 1.2, s0 + 3.45, 0.32), (s0 + 2.0, s0 + 3.3, 0.25)]
    d0 = cs["desafio"]["inicio"] + TL.CONTAGEM[1] + 0.3; j.append((d0 + 0.4, d0 + 0.9, 0.25))
    return j


def silencios(cs):
    """trechos em que a trilha some (erro cômico, contagem) — (início, fim, profundidade)."""
    s = [(TL.ERRO_X["gancho"], TL.ERRO_X["gancho"] + 0.6, 0.7)]
    for cena in ("erro1", "erro2"):
        st = cs[cena]["inicio"] + TL.ERRO_X[cena]; s.append((st, st + 0.7, 0.75))
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    s.append((d0 + a0 - 0.1, d0 + a1, 0.8))
    return s


def trilha(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    fim = total - 0.4
    compasso = 0; t0 = 0.0
    while t0 < fim:
        ac, raiz = ACORDES[compasso % 4]
        cheio = t0 >= 3.0  # o gancho é só marimba + palma, pra deixar a correria aparecer
        for b in range(8):
            tt = t0 + b * BEAT / 2
            if tt >= fim: break
            # cordas dedilhadas (tipo ukulele) no contratempo
            if b % 2 == 1:
                for k, mm in enumerate(ac):
                    m.add(corda(nota(mm), 0.35, 0.6), tt + k * 0.012, 0.32, -0.3 + 0.3 * k)
            mel = MELODIA[(compasso % 2) * 8 + b]
            if mel and cheio: m.add(marimba(mel), tt, 0.35, 0.25)
            if b % 4 == 0: m.add(bumbo(), tt, 0.55 if cheio else 0.35)
            if b in (2, 6): m.add(palma(), tt, 0.35, 0.1)
            m.add(shaker(), tt + BEAT / 4, 0.12, 0.4)
            m.add(shaker(), tt, 0.08, 0.4)
        if cheio:
            m.add(baixo(raiz, BEAT * 1.4), t0, 0.5)
            m.add(baixo(raiz + 7, BEAT * 0.8), t0 + BEAT * 2, 0.4)
            m.add(baixo(raiz + 12, BEAT * 0.5), t0 + BEAT * 3, 0.35)
        else:
            for k in range(4): m.add(marimba(ac[k % 3] + 12, 0.25), t0 + k * BEAT, 0.3)
        compasso += 1; t0 += BAR
    m.add(marimba(77, 1.5), fim - 0.6, 0.5); m.add(baixo(41, 1.5), fim - 0.6, 0.5)

    # efeitos
    for c in TL.cenas(hook)[1:]:
        fx.add(whoosh(0.4), c["inicio"] - 0.22, 0.3, 0.15)
    for a, b, passo in janelas_remada(cs):
        k = 0; tt = a
        while tt < b:
            fx.add(remada(), tt, 0.22 if passo < 0.2 else 0.28, -0.25 if k % 2 else 0.25)
            tt += passo; k += 1
    fx.add(flop(), TL.ERRO_X["gancho"], 0.5)
    for cena in ("erro1", "erro2"): fx.add(flop(), cs[cena]["inicio"] + TL.ERRO_X[cena], 0.55)
    fx.add(flop(), cs["split"]["inicio"] + 3.3, 0.4)
    for cena, st in TL.ACERTO.items(): fx.add(chime(), cs[cena]["inicio"] + st, 0.45)
    c0 = cs["certo"]["inicio"]
    for st in (2.0, 3.9): fx.add(pop(), c0 + st, 0.3)
    for st in (2.2, 2.6, 3.0, 3.4): fx.add(tique(), c0 + st, 0.12)   # poste piscando
    d0 = cs["desafio"]["inicio"]; a0, a1 = TL.CONTAGEM
    for st in (0.8, 1.1, 1.4): fx.add(pop(), d0 + st, 0.28)
    for i in range(3): fx.add(bipe(880, 0.12), d0 + a0 + i, 0.32)
    fx.add(bipe(1320, 0.3), d0 + a1, 0.3)
    k0 = cs["cta"]["inicio"]
    for st in (0.0, 3.9, 4.2, 5.6): fx.add(pop(), k0 + st, 0.3)

    # freadas cômicas: a trilha cai nos erros e na contagem
    env = np.ones(m.n)
    for a, b, prof in silencios(cs):
        i0, i1 = int(a * SR), int(b * SR); r = int(0.05 * SR)
        env[i0:i1] = np.minimum(env[i0:i1], 1 - prof)
        env[i1:i1 + int(0.25 * SR)] = np.minimum(env[i1:i1 + int(0.25 * SR)], np.linspace(1 - prof, 1, int(0.25 * SR)))
        env[max(0, i0 - r):i0] = np.minimum(env[max(0, i0 - r):i0], np.linspace(1, 1 - prof, i0 - max(0, i0 - r)))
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
    if tem_vo:  # ducking moderado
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
