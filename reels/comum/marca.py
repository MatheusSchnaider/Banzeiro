"""Identidade visual do Banzeiro para os Reels (cores, fonte, logo e utilitários de desenho).

Cores do tema escuro do site (index.html), fonte Manrope (a mesma do site) e o logo
de três ondas com a assinatura "BANZEIRO · SURF & OCEAN DATA".
"""
import math, os, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
FONTE = os.path.join(AQUI, "fonts", "Manrope.ttf")

# ---------------------------------------------------------------------------
# Identidade Banzeiro (tema escuro do site: index.html)
# ---------------------------------------------------------------------------
BG = (16, 44, 58)          # --bg
BG2 = (9, 28, 38)
SURFACE = (29, 69, 84)     # --surface
LINE = (47, 90, 107)       # --line
EDGE = (76, 117, 133)      # --edge
FG = (245, 240, 230)       # --fg
MUTED = (184, 201, 205)    # --muted
ACCENT = (228, 154, 98)    # --accent
TEAL = (61, 119, 119)      # --accent (tema claro)
BAR = (157, 189, 186)      # --bar
INFO = (140, 203, 234)     # --info
ON_ACCENT = (16, 44, 58)   # --on-accent
CREAM = (233, 227, 214)    # --bg tema claro (prancha)

# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def F(peso, tam):
    f = ImageFont.truetype(FONTE, tam)
    f.set_variation_by_name(peso)
    return f

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(t): t = clamp(t); return 1 - (1 - t) ** 3
def eback(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2

_TXT = {}
def texto(partes, tam, peso="ExtraBold", track=0.0):
    """partes: [(texto, cor)] -> RGBA justo. track em em (como letter-spacing do CSS)."""
    if isinstance(partes, str): partes = [(partes, FG)]
    key = (tuple(partes), tam, peso, track)
    if key in _TXT: return _TXT[key]
    f = F(peso, tam); asc, desc = f.getmetrics(); sp = track * tam
    larg = sum(f.getlength(t) + sp * len(t) for t, _ in partes)
    img = Image.new("RGBA", (int(larg) + 10, asc + desc + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img); x = 5
    for t, c in partes:
        if sp:
            for ch in t: d.text((x, 5), ch, font=f, fill=c); x += f.getlength(ch) + sp
        else:
            d.text((x, 5), t, font=f, fill=c); x += f.getlength(t)
    _TXT[key] = img
    return img

def quebra(frase, tam, peso, larg_max):
    f = F(peso, tam); linhas = []; atual = ""
    for p in frase.split():
        teste = (atual + " " + p).strip()
        if f.getlength(teste) <= larg_max: atual = teste
        else: linhas.append(atual); atual = p
    if atual: linhas.append(atual)
    return linhas

def cola(base, img, x, y, alpha=1.0, esc=1.0):
    if alpha <= 0.01 or img is None: return
    if abs(esc - 1) > 0.003:
        nw, nh = max(1, int(img.width * esc)), max(1, int(img.height * esc))
        x += (img.width - nw) / 2; y += (img.height - nh) / 2
        img = img.resize((nw, nh), Image.BICUBIC)
    if alpha < 0.999:
        img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(img, (int(round(x)), int(round(y))))

def centro(base, img, cy, alpha=1.0, esc=1.0, dx=0.0, cx=W / 2):
    cola(base, img, cx - img.width / 2 + dx, cy - img.height / 2, alpha, esc)

def pilula(txt, tam, fundo, cor, padx=26, pady=12, peso="ExtraBold", track=0.08, borda=None):
    key = ("pil", txt, tam, fundo, cor, borda, padx)
    if key in _TXT: return _TXT[key]
    ti = texto([(txt, cor)], tam, peso, track)
    f = F(peso, tam); bb = f.getbbox("H")
    h = int(tam + 2 * pady + 6)
    img = Image.new("RGBA", (ti.width + 2 * padx, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, img.width - 1, h - 1], radius=h // 2, fill=fundo,
                                          outline=borda, width=3 if borda else 0)
    img.alpha_composite(ti, (padx, int((h - (bb[3] - bb[1])) / 2 - bb[1] - 5)))
    _TXT[key] = img
    return img

def suave(desenho, w, h, ss=3):
    """desenha em ss x e reduz (antisserrilhado)."""
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    desenho(ImageDraw.Draw(img), ss, img)
    return img.resize((w, h), Image.LANCZOS)

# ---------------------------------------------------------------------------
# fundo e ondas da marca
# ---------------------------------------------------------------------------
FUNDO = Image.new("RGBA", (W, H))
_d = ImageDraw.Draw(FUNDO)
for y in range(H):
    k = y / H
    _d.line([(0, y), (W, y)], fill=tuple(int(BG[i] * (1 - k) + BG2[i] * k) for i in range(3)) + (255,))
_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(_g).ellipse([140, 300, 940, 1100], fill=TEAL + (70,))
FUNDO.alpha_composite(_g.filter(ImageFilter.GaussianBlur(170)))

def ondas_rodape(base, t, forca=1.0, y0=1650):
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(camada)
    for yb, amp, vel, cor, a in [(y0, 24, 0.9, TEAL, 90), (y0 + 70, 18, -0.7, ACCENT, 55), (y0 + 140, 28, 0.5, TEAL, 60)]:
        pts = [(x, yb + amp * math.sin(x / 140 + t * vel * 2.2) + amp * 0.4 * math.sin(x / 57 - t * vel * 1.3))
               for x in range(-20, W + 21, 12)]
        d.polygon(pts + [(W + 20, H + 10), (-20, H + 10)], fill=cor + (int(a * 0.45 * forca),))
        d.line(pts, fill=cor + (int(min(255, a * 2.2 * forca)),), width=4)
    base.alpha_composite(camada)

def marca_ondas(larg, cor, esp=2.6):
    """logo do site: três ondas (viewBox 44x30, path M3 7q6-8 12 0t12 0t12 0)."""
    esc = larg / 44
    def des(d, ss, _):
        s = esc * ss
        for y0 in (7, 15, 23):
            pts = []
            for k in range(3):
                x0 = 3 + 12 * k; sinal = 1 if k % 2 == 0 else -1
                for j in range(25):
                    u = j / 24
                    x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * (x0 + 6) + u * u * (x0 + 12)
                    y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * (y0 - 8 * sinal) + u * u * y0
                    pts.append((x * s, y * s))
            lw = esp * s
            d.line(pts, fill=cor, width=int(lw), joint="curve")
            for px, py in (pts[0], pts[-1]):
                d.ellipse([px - lw / 2, py - lw / 2, px + lw / 2, py + lw / 2], fill=cor)
    return suave(des, int(larg), int(30 * esc))

def assinatura(tam):
    """BANZEIRO (800, .05em) + SURF & OCEAN DATA (700, .12em, acento), como no cabeçalho do site."""
    key = ("assin", tam)
    if key in _TXT: return _TXT[key]
    marca = marca_ondas(tam * 1.85, ACCENT)
    wm = texto([("BANZEIRO", FG)], tam, "ExtraBold", 0.05)
    ds = texto([("SURF & OCEAN DATA", ACCENT)], int(tam * 0.42), "Bold", 0.12)
    gap = int(tam * 0.5)
    larg = marca.width + gap + max(wm.width, ds.width)
    alt = max(marca.height, wm.height + ds.height - 8)
    img = Image.new("RGBA", (larg, alt), (0, 0, 0, 0))
    img.alpha_composite(marca, (0, (alt - marca.height) // 2))
    ty = (alt - (wm.height + ds.height - 8)) // 2
    img.alpha_composite(wm, (marca.width + gap, ty))
    img.alpha_composite(ds, (marca.width + gap + 2, ty + wm.height - 8))
    _TXT[key] = img
    return img


def raio(tam, cor=ON_ACCENT):
    def des(d, ss, _):
        s = tam * ss / 24
        pts = [(13, 2), (4, 14), (11, 14), (9, 22), (20, 9), (13, 9), (15, 2)]
        d.polygon([(x * s, y * s) for x, y in pts], fill=cor + (255,))
    return suave(des, tam, tam)


class Fundo:
    def __init__(self, caminho, dur):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", caminho, "-t", f"{dur:.3f}",
            "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.ultimo = None
    def quadro(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.ultimo = Image.frombytes("RGB", (W, H), b).convert("RGBA")
        return self.ultimo


def anel_toque(base, cx, cy, t):
    cam = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for off in (0, 0.5):
        u = ((t / 1.2) + off) % 1; r = 22 + 80 * eo(u)
        d.ellipse([130 - r, 130 - r, 130 + r, 130 + r], outline=FG + (int(200 * (1 - u)),), width=6)
    d.ellipse([108, 108, 152, 152], fill=FG + (170,))
    base.alpha_composite(cam, (int(cx - 130), int(cy - 130)))

