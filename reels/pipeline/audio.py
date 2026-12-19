"""Trilha do Reels "Pipeline x Backdoor": reggae roots sutil (gerado por código, sem
direitos autorais), whooshes nas transições, impacto no gancho, bipes na contagem e
locução opcional com ducking. O volume da trilha fica baixo de propósito, para a
narração entrar por cima.

    python3 audio.py saida.wav [--gancho C]
"""
import os, subprocess, sys, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "comum"))
from sons import *  # noqa: E402,F401
import timeline as TL  # noqa: E402

NIVEL_TRILHA = 0.55   # trilha mais baixa que no Reels de quilhas: espaço para a voz


def trilha(hook):
    cenas = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m = Mix(total)          # música
    fx = Mix(total, 3)      # efeitos
    entra = TL.MUSICA_ENTRA
    d0 = cenas["desafio"]["inicio"]
    pausa_ini, pausa_fim = d0 + TL.DESAFIO_CONTAGEM, d0 + TL.DESAFIO_REVELA
    fim = total - 1.0
    na_pausa = lambda t: pausa_ini - 0.05 <= t < pausa_fim - 0.05

    # mar ao fundo
    n = m.n; t = np.arange(n) / SR
    mar = filt(np.cumsum(m.rng.standard_normal(n)) * 0.02, "bandpass", [80, 1200]); mar /= np.max(np.abs(mar))
    nivel = media_movel(np.where(t < entra, 0.10, 0.035), int(0.8 * SR))
    vai_vem = 0.55 + 0.45 * np.sin(2 * np.pi * t / 5.5 - 1.2)
    m.L += mar * vai_vem * nivel; m.R += np.roll(mar, 2000) * vai_vem * nivel

    # gancho
    imp = TL.IMPACTO_GANCHO
    fx.add(whoosh(0.3), imp - 0.28, 0.5)
    fx.add(impacto(), imp, 1.5)
    for b in range(-2, 0):
        t0 = entra + b * BAR; raiz, ac = PROG[b % 4]
        for bt in (1, 3):
            if t0 + bt * BEAT > imp + 0.15: m.add(skank(ac), t0 + bt * BEAT, 2.0, -0.35)
        for e in range(4):
            tt = t0 + e * BEAT + BEAT / 2 + SW
            if tt > imp + 0.15: m.add(orgao([x - 12 for x in ac], BEAT * 0.4), tt, 0.4, 0.35)
    for k, (dt, f) in enumerate([(0, 220), (0.25, 180), (0.5, 140), (0.75, 110)]):
        m.add(tom(f), entra - BEAT + dt * BEAT, 0.4, 0.3 - 0.2 * k)

    # banda (sem a guitarra dobrada, para ficar mais leve)
    b = 0
    while entra + b * BAR < fim:
        t0 = entra + b * BAR; raiz, ac = PROG[b % 4]; ultimo = b % 4 == 3
        for bt in (1, 3):
            if t0 + bt * BEAT < fim: m.add(skank(ac), t0 + bt * BEAT, 2.6, -0.35)
        for e in range(4):
            tt = t0 + e * BEAT + BEAT / 2 + SW
            if tt < fim: m.add(orgao([x - 12 for x in ac], BEAT * 0.38), tt, 0.42, 0.35)
        if t0 + 2 * BEAT < fim and not na_pausa(t0 + 2 * BEAT):
            m.add(BUMBO, t0 + 2 * BEAT, 0.65); m.add(ARO, t0 + 2 * BEAT, 0.4, 0.1)
        for e in range(8):
            tt = t0 + e * BEAT / 2 + (SW if e % 2 else 0)
            if tt < fim and not na_pausa(tt): m.add(CHA if (e == 7 and ultimo) else CHC, tt, 0.18 if e % 2 else 0.11, 0.3)
        for s16 in range(16):
            tt = t0 + s16 * BEAT / 4 + (SW / 2 if s16 % 2 else 0)
            if tt < fim and not na_pausa(tt): m.add(CHOC, tt, 0.08 if s16 % 2 else 0.04, -0.4)
        for st, ln, off in (LINHA_V if ultimo else LINHA):
            tt = t0 + st * BEAT + (SW if st % 1 else 0)
            if tt < fim and not na_pausa(tt): m.add(baixo(raiz + off, ln * BEAT), tt, 0.24)
        b += 1
    m.add(BUMBO, fim, 0.7); m.add(orgao([57, 61, 64, 69], 1.0), fim, 0.45, 0.3)
    m.add(skank([64, 69, 73], 1.0), fim, 2.6, -0.3); m.add(baixo(45, 1.0), fim, 0.26)

    # efeitos da timeline
    for c in TL.cenas(hook)[1:]:
        fx.add(whoosh(), c["inicio"] - 0.22, 0.3, 0.2)
    wsl = cenas["comparativo"]["inicio"] + TL.COMPARATIVO_WSL
    fx.add(whoosh(0.35), wsl - 0.25, 0.25, -0.2)
    for k in range(3): fx.add(bipe(880), pausa_ini + k, 0.5)
    fx.add(bipe(1320, 0.35), pausa_fim, 0.45)
    fx.add(sino(), pausa_fim + 0.05, 0.25)
    c0 = cenas["cta"]["inicio"]
    for st in (3.4, 3.55, 6.4): fx.add(pop(), c0 + st, 0.35)
    return m, fx, total


def locucao(hook, n):
    vo = np.zeros((n, 2)); achou = False
    for c in TL.cenas(hook):
        nomes = [f"gancho_{hook}", "gancho"] if c["id"] == "gancho" else [c["id"]]
        feito = False
        for nome in nomes:
            for ext in (".wav", ".mp3", ".m4a"):
                p = os.path.join(AQUI, "midia", "locucao", nome + ext)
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
    efe = np.stack([fx.L, fx.R], 1)[:n]; efe = efe / np.max(np.abs(efe)) * 0.8
    vo, tem_vo = locucao(hook, n)
    if tem_vo:  # ducking: trilha abaixa quando há voz
        env = np.sqrt(media_movel(vo.mean(1) ** 2, int(0.05 * SR)))
        env = media_movel(env, int(0.25 * SR))
        mus = mus * (1 - 0.6 * np.clip(env / 0.03, 0, 1))[:, None]
        mix = mus + efe * 0.8 + vo / max(1e-6, np.max(np.abs(vo))) * 0.95
    else:
        mix = mus + efe
    fo = int(0.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = np.tanh(mix / np.max(np.abs(mix)) * 1.1) / np.tanh(1.1) * 0.89
    tmp = saida + ".raw.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    # sem locução, fica mais baixo (-18 LUFS) para sobrar espaço para a voz depois
    alvo = "-14" if tem_vo else "-18"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"loudnorm=I={alvo}:TP=-1.5:LRA=11", "-ar", "48000", saida], check=True)
    os.remove(tmp)
    print(f"  áudio: {'com locução' if tem_vo else 'sem locução (trilha a -18 LUFS, espaço para a voz)'}", file=sys.stderr)


if __name__ == "__main__":
    hook = sys.argv[sys.argv.index("--gancho") + 1] if "--gancho" in sys.argv else TL.HOOK_PRINCIPAL
    monta(hook, sys.argv[1])
