"""Trilha do Reels promocional: reggae leve um pouco mais animado (84 BPM), gerado por
código, com whooshes suaves, pops discretos nos gráficos e locução opcional com ducking.
Sem locução, sai a -18 LUFS para sobrar espaço para a voz.

    python3 audio.py saida.wav [--gancho A]
"""
import os, subprocess, sys, wave
import numpy as np

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
from sons import (SR, Mix, filt, media_movel, le_audio, skank, orgao, baixo, tom, whoosh, impacto,  # noqa: E402
                  pop, tique, BUMBO, ARO, CHC, CHA, CHOC, PROG, LINHA, LINHA_V)
import timeline as TL  # noqa: E402

BPM = 84
BEAT = 60 / BPM
BAR = 4 * BEAT
SW = 0.06 * BEAT
NIVEL_TRILHA = 0.55


def trilha(hook):
    cenas = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m, fx = Mix(total), Mix(total, 3)
    entra, fim = TL.MUSICA_ENTRA, total - 1.0

    n = m.n; t = np.arange(n) / SR
    mar = filt(np.cumsum(m.rng.standard_normal(n)) * 0.02, "bandpass", [80, 1200]); mar /= np.max(np.abs(mar))
    nivel = media_movel(np.where(t < entra, 0.08, 0.03), int(0.8 * SR))
    m.L += mar * nivel; m.R += np.roll(mar, 2000) * nivel

    imp = TL.IMPACTO_GANCHO
    fx.add(whoosh(0.3), imp - 0.28, 0.5); fx.add(impacto(), imp, 1.4)
    for b in range(-2, 0):  # guitarra e órgão no gancho
        t0 = entra + b * BAR; raiz, ac = PROG[b % 4]
        for bt in (1, 3):
            if t0 + bt * BEAT > imp + 0.15: m.add(skank(ac), t0 + bt * BEAT, 2.0, -0.35)
        for e in range(4):
            tt = t0 + e * BEAT + BEAT / 2 + SW
            if tt > imp + 0.15: m.add(orgao([x - 12 for x in ac], BEAT * 0.4), tt, 0.4, 0.35)
    for k, (dt, f) in enumerate([(0, 220), (0.25, 180), (0.5, 140), (0.75, 110)]):
        m.add(tom(f), entra - BEAT + dt * BEAT, 0.4, 0.3 - 0.2 * k)

    b = 0
    while entra + b * BAR < fim:
        t0 = entra + b * BAR; raiz, ac = PROG[b % 4]; ultimo = b % 4 == 3
        for bt in (1, 3):
            if t0 + bt * BEAT < fim: m.add(skank(ac), t0 + bt * BEAT, 2.6, -0.35)
        if t0 + 3.25 * BEAT < fim: m.add(skank(ac, 0.1), t0 + 3.25 * BEAT, 1.0, -0.35)
        for e in range(4):
            tt = t0 + e * BEAT + BEAT / 2 + SW
            if tt < fim: m.add(orgao([x - 12 for x in ac], BEAT * 0.38), tt, 0.42, 0.35)
        # steppers leve: bumbo nos tempos 1 e 3 para dar mais energia que o one drop
        for bt in (0, 2):
            if t0 + bt * BEAT < fim: m.add(BUMBO, t0 + bt * BEAT, 0.55 if bt == 0 else 0.65)
        if t0 + 2 * BEAT < fim: m.add(ARO, t0 + 2 * BEAT, 0.4, 0.1)
        for e in range(8):
            tt = t0 + e * BEAT / 2 + (SW if e % 2 else 0)
            if tt < fim: m.add(CHA if (e == 7 and ultimo) else CHC, tt, 0.18 if e % 2 else 0.11, 0.3)
        for s16 in range(16):
            tt = t0 + s16 * BEAT / 4 + (SW / 2 if s16 % 2 else 0)
            if tt < fim: m.add(CHOC, tt, 0.08 if s16 % 2 else 0.04, -0.4)
        for st, ln, off in (LINHA_V if ultimo else LINHA):
            tt = t0 + st * BEAT + (SW if st % 1 else 0)
            if tt < fim: m.add(baixo(raiz + off, ln * BEAT), tt, 0.24)
        b += 1
    m.add(BUMBO, fim, 0.7); m.add(orgao([57, 61, 64, 69], 1.0), fim, 0.45, 0.3)
    m.add(skank([64, 69, 73], 1.0), fim, 2.6, -0.3); m.add(baixo(45, 1.0), fim, 0.26)

    # efeitos
    for c in TL.cenas(hook)[1:]:
        g = 0.18 if c["id"] in ("sete_dias", "hora_a_hora", "satelite") else 0.28
        fx.add(whoosh(), c["inicio"] - 0.22, g, 0.2)
    d = cenas["dor"]["inicio"]
    fx.add(pop(), d + 1.3, 0.3); fx.add(pop(), d + 2.3, 0.35)
    mp = cenas["mapa"]["inicio"]
    for i in range(22):  # tique baixinho a cada praia que acende
        fx.add(tique(), mp + 0.2 + 1.9 * (1 - (1 - (i + 0.5) / 22) ** (1 / 3)), 0.07, -0.3 + 0.03 * i)
    for k in ("sete_dias", "hora_a_hora"):
        fx.add(pop(), cenas[k]["inicio"] + 0.3, 0.25)
    it = cenas["interacao"]["inicio"]
    for st in (0.6, 1.2, 1.8, 2.8): fx.add(pop(), it + st, 0.3)
    c0 = cenas["cta"]["inicio"]
    for st in (0.8, 1.3, 3.5, 5.2): fx.add(pop(), c0 + st, 0.3)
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
    fo = int(0.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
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
