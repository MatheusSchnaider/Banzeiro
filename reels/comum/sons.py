"""Sons dos Reels do Banzeiro: instrumentos de reggae roots, efeitos e mistura.

Tudo é sintetizado por código (sem direitos autorais).
"""
import subprocess
import numpy as np
from scipy.signal import butter, sosfilt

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


def bipe(f=880, dur=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)
    return s * adsr(n, 0.004, 0.9, 0.6, 0.03)


PROG = [(45, [64, 69, 73]), (50, [66, 69, 74]), (45, [64, 69, 73]), (52, [64, 68, 71])]  # A D A E
LINHA = [(0, 1.4, 0), (1.5, 0.45, 0), (2.5, 0.45, 7), (3.0, 0.45, 9), (3.5, 0.45, 12)]
LINHA_V = [(0, 1.4, 0), (1.5, 0.45, -1), (2.5, 0.45, 4), (3.0, 0.45, 7), (3.5, 0.45, 5)]


def le_audio(caminho):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", caminho, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


