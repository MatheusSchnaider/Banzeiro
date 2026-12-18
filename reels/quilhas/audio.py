"""Trilha do Reels "Quilhas": reggae roots gerado por código (sem direitos autorais),
efeitos sonoros sincronizados com a timeline e locução opcional com ducking.

    python3 audio.py saida.wav [--gancho B]
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

import timeline as TL

AQUI = os.path.dirname(os.path.abspath(__file__))
SR = 44100
BPM = 76
BEAT = 60 / BPM
BAR = 4 * BEAT
SW = 0.07 * BEAT


def filt(x, tipo, f, ordem=2):
    return sosfilt(butter(ordem, f, btype=tipo, fs=SR, output="sos"), x)


def media_movel(x, k):
    """média móvel centrada em O(n) (np.convolve com janela longa é lento demais)."""
    c = np.concatenate([[0.0], np.cumsum(x)])
    i = np.arange(len(x)); a = np.clip(i - k // 2, 0, len(x)); b = np.clip(i + k - k // 2, 0, len(x))
    return (c[b] - c[a]) / k


def nota(m): return 440 * 2 ** ((m - 69) / 12)


def adsr(n, a=0.005, d=0.1, s=0.0, r=0.02):
    e = np.zeros(n); t = np.arange(n) / SR
    na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e[na:] = s + (1 - s) * np.exp(-(t[na:] - a) / d)
    nr = min(n, int(r * SR)); e[-nr:] *= np.linspace(1, 0, nr)
    return e


class Mix:
    def __init__(self, dur, seed=11):
        self.n = int(dur * SR) + 2 * SR
        self.L = np.zeros(self.n); self.R = np.zeros(self.n)
        self.rng = np.random.default_rng(seed)

    def add(self, sig, t, ganho=1.0, pan=0.0):
        i = int(round(t * SR))
        if i >= self.n or i + len(sig) <= 0: return
        if i < 0: sig = sig[-i:]; i = 0
        k = min(len(sig), self.n - i)
        l = np.cos((pan + 1) * np.pi / 4) * 1.414; r = np.sin((pan + 1) * np.pi / 4) * 1.414
        self.L[i:i + k] += sig[:k] * ganho * l; self.R[i:i + k] += sig[:k] * ganho * r


# ---------------------------------------------------------------------------
# instrumentos
# ---------------------------------------------------------------------------
rng = np.random.default_rng(5)
_C = {}

def corda(f, dur, brilho=0.7):
    """Karplus-Strong."""
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = filt(np.tile(rng.uniform(-1, 1, p) * 0.8, 2), "lowpass", 2500 + 6000 * brilho)[-p:].copy()
    out = np.zeros(n)
    for i in range(n):
        j = i % p
        out[i] = buf[j]
        buf[j] = 0.996 * 0.5 * (buf[j] + buf[(j + 1) % p])
    return out

def skank(acorde, dur=0.16):
    k = ("sk", tuple(acorde), dur)
    if k not in _C:
        n = int(dur * SR); s = np.zeros(n)
        for i, m in enumerate(acorde):
            o = int(i * 0.004 * SR); s[o:] += corda(nota(m), dur)[: n - o]
        s = filt(filt(s, "highpass", 350), "lowpass", 4500)
        _C[k] = s * adsr(n, 0.001, 0.085, 0, 0.02) / len(acorde)
    return _C[k]

def orgao(acorde, dur):
    k = ("org", tuple(acorde), round(dur, 3))
    if k not in _C:
        n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
        for m in acorde:
            f = nota(m)
            s += np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t)
        s *= 1 + 0.12 * np.sin(2 * np.pi * 6.2 * t)
        _C[k] = s * adsr(n, 0.004, 0.08, 0.35, 0.02) / len(acorde) / 1.75
    return _C[k]

def baixo(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = nota(m)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)
    return filt(s, "lowpass", 380) * adsr(n, 0.008, 0.35, 0.4, 0.04)

def _bumbo():
    n = int(0.4 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t * 30)) / SR) * np.exp(-t * 7)

def _aro():
    n = int(0.08 * SR); t = np.arange(n) / SR
    return 0.6 * np.sin(2 * np.pi * 1750 * t) * np.exp(-t * 90) + filt(rng.standard_normal(n), "bandpass", [1800, 5000]) * np.exp(-t * 120)

def _caixa():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return (0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25) + filt(rng.standard_normal(n), "bandpass", [1200, 7000]) * np.exp(-t * 18)) * 0.8

def _chimbal(d):
    n = int(0.2 * SR); return filt(rng.standard_normal(n), "highpass", 8000) * adsr(n, 0.001, d, 0, 0.01)

def tom(f):
    n = int(0.35 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.4 * np.exp(-t * 20))) / SR) * np.exp(-t * 9)

def _chocalho():
    n = int(0.07 * SR); return filt(rng.standard_normal(n), "bandpass", [4500, 10000]) * adsr(n, 0.012, 0.02, 0, 0.01)

BUMBO, ARO, CAIXA, CHC, CHA, CHOC = _bumbo(), _aro(), _caixa(), _chimbal(0.02), _chimbal(0.11), _chocalho()

# efeitos
def impacto():
    n = int(1.2 * SR); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t * 18)) / SR) * np.exp(-t * 3.2)
    ruido = filt(rng.standard_normal(n), "lowpass", 3000) * np.exp(-t * 14)
    clack = filt(rng.standard_normal(n), "bandpass", [1500, 6000]) * np.exp(-t * 60)
    return np.tanh(1.5 * (sub + 0.5 * ruido + 0.6 * clack))

def clique():  # quilha encaixando na caixa
    n = int(0.09 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1100 * t) * np.exp(-t * 70) + 0.7 * filt(rng.standard_normal(n), "bandpass", [2000, 7000]) * np.exp(-t * 90))

def whoosh(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n); bloco = 512
    for i in range(0, n, bloco):  # varredura de filtro
        u = i / n; f = 600 + 5000 * np.sin(np.pi * u)
        out[i:i + bloco] = filt(x[max(0, i - 2048):i + bloco], "bandpass", [f * 0.7, f * 1.3])[-len(out[i:i + bloco]):]
    return out * np.sin(np.pi * t / dur) ** 2

def tique():
    n = int(0.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1600 * t) * np.exp(-t * 45) + 0.4 * np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 60)

def sino():
    n = int(1.6 * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(1318.5, 1, 2.5), (1975.5, 0.6, 3.5), (2637, 0.35, 5)])

def pop():
    n = int(0.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(500 + 900 * np.exp(-t * 40)) / SR) * np.exp(-t * 35)

def prato():
    n = int(2.0 * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "highpass", 5000) * np.exp(-t * 2.2) * 0.5

# ---------------------------------------------------------------------------
PROG = [(45, [64, 69, 73]), (50, [66, 69, 74]), (45, [64, 69, 73]), (52, [64, 68, 71])]  # A D A E
LINHA = [(0, 1.4, 0), (1.5, 0.45, 0), (2.5, 0.45, 7), (3.0, 0.45, 9), (3.5, 0.45, 12)]
LINHA_V = [(0, 1.4, 0), (1.5, 0.45, -1), (2.5, 0.45, 4), (3.0, 0.45, 7), (3.5, 0.45, 5)]


def trilha(hook):
    cenas = {c["id"]: c for c in TL.cenas(hook)}
    total = TL.duracao_total(hook)
    m = Mix(total)
    entra = TL.MUSICA_ENTRA
    pausa_ini = cenas["desafio"]["inicio"] + TL.DESAFIO_CONTAGEM
    pausa_fim = cenas["desafio"]["inicio"] + TL.DESAFIO_REVELA
    fim = total - 1.0
    na_pausa = lambda t: pausa_ini - 0.05 <= t < pausa_fim - 0.05

    # mar ao fundo
    n = m.n; t = np.arange(n) / SR
    mar = filt(np.cumsum(m.rng.standard_normal(n)) * 0.02, "bandpass", [80, 1200]); mar /= np.max(np.abs(mar))
    nivel = media_movel(np.where(t < entra, 0.10, 0.04), int(0.8 * SR))
    vai_vem = 0.55 + 0.45 * np.sin(2 * np.pi * t / 5.5 - 1.2)
    m.L += mar * vai_vem * nivel; m.R += np.roll(mar, 2000) * vai_vem * nivel

    # gancho: silêncio curto, impacto da quilha e guitarra solta até a banda entrar
    imp = TL.IMPACTO_GANCHO
    m.add(whoosh(0.35), imp - 0.33, 0.5)
    m.add(impacto(), imp, 1.6)
    for k in range(3): m.add(clique(), imp + k * 0.012, 0.5, -0.3 + 0.3 * k)
    compassos_intro = int(np.ceil((entra - imp) / BAR)) + 1
    for b in range(-compassos_intro, 0):
        t0 = entra + b * BAR; raiz, ac = PROG[b % 4]
        for bt in (1, 3):
            if t0 + bt * BEAT > imp + 0.15: m.add(skank(ac), t0 + bt * BEAT, 2.2, -0.35)
        for e in range(4):
            tt = t0 + e * BEAT + BEAT / 2 + SW
            if tt > imp + 0.15: m.add(orgao([x - 12 for x in ac], BEAT * 0.4), tt, 0.45, 0.35)
    for k, (dt, f) in enumerate([(0, 220), (0.25, 180), (0.5, 140), (0.75, 110)]):
        m.add(tom(f), entra - BEAT + dt * BEAT, 0.45, 0.3 - 0.2 * k)

    # banda: one drop em 76 BPM
    b = 0
    while True:
        t0 = entra + b * BAR
        if t0 >= fim: break
        raiz, ac = PROG[b % 4]; ultimo = b % 4 == 3
        for bt in (1, 3):
            tt = t0 + bt * BEAT
            if tt < fim: m.add(skank(ac), tt, 3.0, -0.35)
        if t0 + 3.25 * BEAT < fim and not na_pausa(t0 + 3.25 * BEAT): m.add(skank(ac, 0.1), t0 + 3.25 * BEAT, 1.2, -0.35)
        for e in range(4):
            tt = t0 + e * BEAT + BEAT / 2 + SW
            if tt < fim: m.add(orgao([x - 12 for x in ac], BEAT * 0.38), tt, 0.5, 0.35)
        if not na_pausa(t0 + 2 * BEAT) and t0 + 2 * BEAT < fim:
            m.add(BUMBO, t0 + 2 * BEAT, 0.7); m.add(ARO, t0 + 2 * BEAT, 0.45, 0.1)
        for e in range(8):
            tt = t0 + e * BEAT / 2 + (SW if e % 2 else 0)
            if tt < fim and not na_pausa(tt): m.add(CHA if (e == 7 and ultimo) else CHC, tt, 0.22 if e % 2 else 0.14, 0.3)
        for s16 in range(16):
            tt = t0 + s16 * BEAT / 4 + (SW / 2 if s16 % 2 else 0)
            if tt < fim and not na_pausa(tt): m.add(CHOC, tt, 0.10 if s16 % 2 else 0.05, -0.4)
        if ultimo and not na_pausa(t0 + 3.5 * BEAT) and t0 + 3.75 * BEAT < fim:
            m.add(CAIXA, t0 + 3.5 * BEAT + SW, 0.35); m.add(tom(150), t0 + 3.75 * BEAT, 0.3, -0.2)
        for st, ln, off in (LINHA_V if ultimo else LINHA):
            tt = t0 + st * BEAT + (SW if st % 1 else 0)
            if tt < fim and not na_pausa(tt): m.add(baixo(raiz + off, ln * BEAT), tt, 0.26)
        b += 1
    # final
    m.add(BUMBO, fim, 0.8); m.add(ARO, fim, 0.4)
    m.add(orgao([57, 61, 64, 69], 1.0), fim, 0.5, 0.3); m.add(skank([64, 69, 73], 1.0), fim, 3.0, -0.3)
    m.add(baixo(45, 1.0), fim, 0.3)

    # efeitos da timeline
    for c in TL.cenas(hook)[1:]:
        m.add(whoosh(), c["inicio"] - 0.22, 0.35, 0.2)
    for s in TL.SETUPS:
        c = cenas[s["id"]]
        from render import LAYOUTS  # mesmas quilhas que aparecem na tela
        for i in range(len(LAYOUTS[s["id"]])):
            m.add(clique(), c["inicio"] + TL.QUEDA_QUILHAS + i * TL.INTERVALO_QUILHAS + 0.2, 0.55, -0.4 + 0.27 * i)
    d0 = cenas["desafio"]["inicio"]
    for k in range(3): m.add(tique(), d0 + TL.DESAFIO_CONTAGEM + k, 0.6)
    m.add(sino(), d0 + TL.DESAFIO_REVELA, 0.45); m.add(prato(), d0 + TL.DESAFIO_REVELA, 0.6)
    c0 = cenas["cta"]["inicio"]
    for st in (1.3, 2.2, 2.4, 2.6): m.add(pop(), c0 + st, 0.4)
    return m, total


def le_audio(caminho):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", caminho, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def locucao(hook, n):
    vo = np.zeros((n, 2)); achou = False
    for c in TL.cenas(hook):
        nomes = [f"gancho_{hook}.wav", "gancho.wav"] if c["id"] == "gancho" else [c["id"] + ".wav"]
        for nome in nomes:
            for ext in ("", ".mp3", ".m4a"):
                p = os.path.join(AQUI, "midia", "locucao", nome.replace(".wav", ext) if ext else nome)
                if os.path.exists(p):
                    x = le_audio(p); i = int((c["inicio"] + 0.1) * SR); k = min(len(x), n - i)
                    vo[i:i + k] += x[:k]; achou = True
                    break
            else:
                continue
            break
    return vo, achou


def monta(hook, saida):
    m, total = trilha(hook)
    n = int(total * SR)
    musica = np.stack([m.L, m.R], 1)[:n]
    musica = musica / np.max(np.abs(musica)) * 0.9
    vo, tem_vo = locucao(hook, n)
    if tem_vo:  # ducking: abaixa a trilha quando há voz
        env = np.sqrt(media_movel(vo.mean(1) ** 2, int(0.05 * SR)))
        env = media_movel(env, int(0.25 * SR))
        ganho = 1 - 0.65 * np.clip(env / 0.03, 0, 1)
        musica = musica * ganho[:, None] + vo / max(1e-6, np.max(np.abs(vo))) * 0.9
    fo = int(0.6 * SR); musica[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = np.tanh(musica / np.max(np.abs(musica)) * 1.1) / np.tanh(1.1) * 0.89
    tmp = saida + ".raw.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", "48000", saida], check=True)
    os.remove(tmp)
    print(f"  áudio: {'com locução' if tem_vo else 'sem locução (placeholder)'}", file=sys.stderr)


if __name__ == "__main__":
    hook = sys.argv[sys.argv.index("--gancho") + 1] if "--gancho" in sys.argv else TL.HOOK_PRINCIPAL
    monta(hook, sys.argv[1])
