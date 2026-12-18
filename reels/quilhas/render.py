"""Renderiza o Reels "Quilhas" do Banzeiro (1080x1920, 30 fps).

Uso:
    python3 render.py                 # gancho principal (B)
    python3 render.py --gancho A      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos
    python3 render.py --quadros 1.0 9.5 44   # só salva quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda no vídeo

Mídia opcional (placeholders), lida de midia/:
    midia/locucao/<cena>.wav   locução de cada cena (gancho, contexto, single, twin,
                               thruster, quad, dica, desafio, cta). Com o gancho A ou C,
                               use gancho_A.wav / gancho_C.wav.
    midia/cenas/<cena>.mp4     vídeo de fundo de uma cena (fica escurecido atrás dos gráficos)
Sem esses arquivos o vídeo sai completo, só com gráficos, trilha e efeitos.
"""
import argparse, math, os, subprocess, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import timeline as TL
import audio

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = TL.W, TL.H, TL.FPS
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

# ---------------------------------------------------------------------------
# prancha vista por baixo (rabeta squash) e quilhas
# ---------------------------------------------------------------------------
PW, PHT = 640, 760   # tamanho da arte da prancha (d = distância da rabeta, 0 embaixo)

def meia_larg(d):
    return 150 + 150 * math.sin(min(d / 760, 1) * math.pi / 2) ** 0.75

def contorno_prancha(s=1.0, ox=PW / 2, base=PHT - 20):
    pts = []
    for d in range(760, 40, -20): pts.append((ox - meia_larg(d), base - d))
    for a in range(0, 91, 10):  # canto esquerdo arredondado
        r = 40; cx, cy = ox - meia_larg(40) + r, base - 40
        pts.append((cx - r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    for a in range(90, -1, -10):
        r = 40; cx, cy = ox + meia_larg(40) - r, base - 40
        pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    for d in range(40, 761, 20): pts.append((ox + meia_larg(d), base - d))
    return [(x * s, y * s) for x, y in pts]

def _prancha(des_extra=None):
    def des(d, ss, img):
        d.polygon(contorno_prancha(ss), fill=CREAM + (255,), outline=BAR + (255,))
        d.line(contorno_prancha(ss) + [contorno_prancha(ss)[0]], fill=BAR + (255,), width=4 * ss)
        d.line([(PW / 2 * ss, (PHT - 20) * ss), (PW / 2 * ss, 0)], fill=BAR + (255,), width=3 * ss)  # longarina
    img = suave(des, PW, PHT)
    # topo some em degradê (a prancha continua até o bico)
    a = img.getchannel("A"); g = Image.new("L", (PW, PHT), 255); gd = ImageDraw.Draw(g)
    for y in range(0, 300): gd.line([(0, y), (PW, y)], fill=int(255 * (y / 300) ** 1.4))
    from PIL import ImageChops
    img.putalpha(ImageChops.multiply(a, g))
    return img

PRANCHA = _prancha()
MASCARA_PRANCHA = PRANCHA.getchannel("A")

# quilhas: (x, d, comprimento, convergência em graus)
LAYOUTS = {
    "single":   [(0, 175, 190, 0)],
    "twin":     [(-125, 195, 140, 4), (125, 195, 140, -4)],
    "thruster": [(-125, 235, 120, 4), (125, 235, 120, -4), (0, 95, 125, 0)],
    "quad":     [(-132, 245, 115, 4), (132, 245, 115, -4), (-92, 140, 100, 2), (92, 140, 100, -2)],
}

def sprite_quilha(comp, conv, cor=ACCENT):
    esp = comp * 0.16
    def des(d, ss, _):
        c = comp * ss; e = esp * ss; cx, cy = (comp * 0.6) * ss, (comp * 0.6) * ss
        lado1, lado2 = [], []
        for j in range(31):
            u = j / 30
            meia = e / 2 * 1.9 * math.sqrt(u) * (1 - u) ** 0.9
            y = -c / 2 + u * c
            lado1.append((meia, y)); lado2.append((-meia, y))
        pts = lado1 + lado2[::-1]
        a = math.radians(conv)
        pts = [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        d.polygon(pts, fill=cor + (255,), outline=(170, 100, 55, 255))
        d.line(pts + [pts[0]], fill=(170, 100, 55, 255), width=2 * ss)
    tam = int(comp * 1.2)
    return suave(des, tam, tam)

def quilhas_em(layout, ox, oy, s, t_queda=None, t=0.0, intervalo=TL.INTERVALO_QUILHAS):
    """devolve [(sprite, x, y, alpha, esc)] para colar; oy = y da rabeta (d=0) na tela."""
    out = []
    for i, (x, d, comp, conv) in enumerate(layout):
        sp = sprite_quilha(comp * s, conv)
        cx = ox + x * s; cy = oy - d * s
        alpha, esc = 1.0, 1.0
        if t_queda is not None:
            u = (t - t_queda - i * intervalo) / 0.22
            if u <= 0: continue
            alpha = clamp(u * 2); esc = 1 + 1.2 * (1 - eo(u))
        out.append((sp, cx - sp.width / 2, cy - sp.height / 2, alpha, esc))
    return out

def fluxo(t, larg, alt, s, setup, forca=1.0):
    """riscos de água correndo do bico para a rabeta, recortados pela prancha."""
    cam = Image.new("RGBA", (larg, alt), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    vel = 520 * s
    livre = setup in ("twin", "quad")
    for k, x in enumerate(range(-280, 281, 40)):
        xx = larg / 2 + x * s
        centro_livre = livre and abs(x) <= 60
        cor = INFO if centro_livre else (120, 160, 170)
        a = 230 if centro_livre else 110
        comp = (70 if centro_livre else 40) * s
        passo = 120 * s
        fase = (t * vel + k * 37 * s) % passo
        y = -passo + fase
        while y < alt:
            d.line([(xx, y), (xx, y + comp)], fill=cor + (int(a * forca),), width=max(2, int(5 * s)))
            y += passo
    return cam

def desenha_prancha(base, ox, oy, s, setup, t, t_queda=None, fluxo_forca=0.0, rot=0.0, alpha=1.0):
    """ox, oy: posição na tela do centro da rabeta (d=0)."""
    pr = PRANCHA if abs(s - 1) < 1e-3 else PRANCHA.resize((int(PW * s), int(PHT * s)), Image.LANCZOS)
    comp = Image.new("RGBA", pr.size, (0, 0, 0, 0)); comp.alpha_composite(pr)
    if fluxo_forca > 0:
        fl = fluxo(t, pr.width, pr.height, s, setup, fluxo_forca)
        m = pr.getchannel("A")
        from PIL import ImageChops
        fl.putalpha(ImageChops.multiply(fl.getchannel("A"), m))
        comp.alpha_composite(fl)
    ox_local, oy_local = pr.width / 2, pr.height - 20 * s
    for sp, x, y, a, e in quilhas_em(LAYOUTS[setup], ox_local, oy_local, s, t_queda, t):
        cola(comp, sp, x, y, a, e)
    cx, cy = ox, oy - oy_local + pr.height / 2  # centro da arte na tela
    if rot:
        comp = comp.rotate(rot, resample=Image.BICUBIC, expand=True)
    cola(base, comp, cx - comp.width / 2, cy - comp.height / 2, alpha)

# ---------------------------------------------------------------------------
# quilha de perfil (dica)
# ---------------------------------------------------------------------------
def quilha_perfil(base_l, alt, rake, flex=0.0, cor=ACCENT):
    tam_w, tam_h = int(base_l * 1.9), int(alt * 1.25)
    def des(d, ss, _):
        b, h = base_l * ss, alt * ss; x0, y0 = 0.12 * tam_w * ss, (tam_h - 8) * ss
        tipx = b * (0.45 + rake)
        def bez(p0, c, p1, n=30):
            return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0],
                     (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]) for u in (j / n for j in range(n + 1))]
        lead = bez((0, 0), (b * 0.05, -h * 0.8), (tipx, -h))
        trail = bez((tipx, -h), (b * 0.55 + rake * b * 0.6, -h * 0.35), (b * 0.88, 0))
        pts = lead + trail[1:]
        pts = [(x0 + x + flex * ss * (-y / h) ** 2 * 1, y0 + y) for x, y in pts]
        d.polygon(pts, fill=cor + (255,))
        d.line([(x0 - 10 * ss, y0), (x0 + b + 10 * ss, y0)], fill=CREAM + (255,), width=10 * ss)
    return suave(des, tam_w, tam_h)

def raio(tam, cor=ON_ACCENT):
    def des(d, ss, _):
        s = tam * ss / 24
        pts = [(13, 2), (4, 14), (11, 14), (9, 22), (20, 9), (13, 9), (15, 2)]
        d.polygon([(x * s, y * s) for x, y in pts], fill=cor + (255,))
    return suave(des, tam, tam)

# ---------------------------------------------------------------------------
# ondas das condições de mar (desafio)
# ---------------------------------------------------------------------------
def desenho_mar(tipo, w, h, t):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    # céu/mar
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=22, fill=(22, 58, 74, 255))
    nivel = h * 0.78
    if tipo == "cheia":
        pts = []
        for x in range(0, w + 1, 4):
            u = x / w
            y = nivel - h * 0.22 * math.exp(-((u - 0.5 - 0.03 * math.sin(t * 1.5)) / 0.22) ** 2)
            pts.append((x, y))
        d.polygon(pts + [(w, h), (0, h)], fill=TEAL + (255,))
        d.line(pts, fill=BAR + (255,), width=4)
        for i in range(14):  # espuma no topo
            u = 0.42 + 0.16 * i / 13
            x = u * w; y = nivel - h * 0.22 * math.exp(-((u - 0.5) / 0.22) ** 2) - 2
            r = 5 + 3 * math.sin(i * 1.7 + t * 4)
            d.ellipse([x - r, y - r, x + r, y + r], fill=FG + (230,))
    else:
        top = h * 0.12; base_x = w * 0.62 + 6 * math.sin(t * 1.4)
        face = []
        for j in range(31):
            u = j / 30
            face.append((base_x + w * 0.38 * u, nivel - (nivel - top) * (1 - u) ** 1.4))
        corpo = [(base_x - w * 0.02, nivel)] + [(x, y) for x, y in face[::-1]][::-1]
        # costas da onda até a direita
        poly = [(w * 0.18, nivel)] + [(base_x - 4, top + 10)] + [(base_x + 20, top - 4)] + face[1:] + [(w, nivel), (w, h), (0, h), (0, nivel)]
        d.polygon(poly, fill=TEAL + (255,))
        # lábio jogando pra frente (tubo)
        lip = []
        for j in range(41):
            a = math.pi * 0.05 + math.pi * 1.05 * j / 40
            r = (nivel - top) * 0.42
            cx, cy = base_x - r * 0.55, top + r
            lip.append((cx + r * math.cos(math.pi - a + math.pi / 2) * 1.0, cy - r * math.sin(math.pi - a + math.pi / 2)))
        d.line(lip, fill=TEAL + (255,), width=int(h * 0.11), joint="curve")
        d.line(lip, fill=BAR + (255,), width=4, joint="curve")
        # sombra do tubo
        r = (nivel - top) * 0.42; cx, cy = base_x - r * 0.55, top + r
        d.ellipse([cx - r * 0.55, cy - r * 0.45, cx + r * 0.5, cy + r * 0.75], fill=(14, 40, 52, 255))
        d.line([(0, nivel), (w * 0.2, nivel)], fill=BAR + (255,), width=4)
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=22, fill=255)
    from PIL import ImageChops
    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return img

# ---------------------------------------------------------------------------
# vídeo de fundo opcional por cena
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    imp = TL.IMPACTO_GANCHO
    # zoom rápido na rabeta enquanto a quilha central encaixa
    z = 1.15 + 0.45 * eo(lt / imp) + 0.06 * clamp((lt - imp) / 2.6)
    desenha_prancha(base, W / 2, 1760, z, "thruster", t, t_queda=imp - 0.22, fluxo_forca=0.0)
    # scrim para o texto
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(scrim)
    for y in range(0, 1150): sd.line([(0, y), (W, y)], fill=BG + (int(235 * (1 - max(0, y - 800) / 350)),))
    base.alpha_composite(scrim)
    linhas = TL.HOOKS[hook]["linhas"]
    ys = {4: [430, 560, 720, 880], 3: [470, 660, 860]}[len(linhas)]
    for i, ((txt, destaque), y) in enumerate(zip(linhas, ys)):
        st = imp + 0.08 + i * 0.32
        u = (lt - st) / 0.28
        if u <= 0: continue
        tam = 190 if destaque else 104
        img = texto([(txt, ACCENT if destaque else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if destaque else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(u * 2), esc=(1.35 - 0.35 * eback(u)) if destaque else (0.9 + 0.1 * eback(u)))
    chip = pilula("BANZEIRO · QUILHAS", 28, BG + (220,), ACCENT, borda=ACCENT + (150,))
    centro(base, chip, 300, alpha=clamp((lt - imp) / 0.3))

def cena_contexto(base, lt, t):
    ondas_rodape(base, t, 0.7)
    a = clamp(lt / 0.3)
    centro(base, texto([("A quilha é o", FG)], 76, "Bold", -0.02), 300, alpha=a, dx=-60 * (1 - eo(lt / 0.3)))
    centro(base, texto([("LEME", ACCENT), (" da prancha", FG)], 104, "ExtraBold", -0.02), 410,
           alpha=clamp((lt - 0.2) / 0.3), esc=0.9 + 0.1 * eback((lt - 0.2) / 0.35))
    rot = 9 * math.sin(lt * 1.6)
    ent = eo(lt / 0.5)
    desenha_prancha(base, W / 2, 1180 + 300 * (1 - ent), 0.72, "thruster", t, fluxo_forca=1.0, rot=rot, alpha=ent)
    for i, (txt, st) in enumerate([("Corre", 1.5), ("Segura a borda", 2.4), ("Solta na curva", 3.3)]):
        u = (lt - st) / 0.3
        if u <= 0: continue
        p = pilula(txt.upper(), 34, ACCENT + (255,), ON_ACCENT, padx=34, pady=16)
        centro(base, p, 1330 + i * 105, alpha=clamp(u * 2), esc=0.7 + 0.3 * eback(u))

def medidores(base, notas, lt, y0=1215):
    for i, (nome, n) in enumerate(zip(TL.METRICAS, notas)):
        st = 0.9 + 0.22 * i
        a = clamp((lt - st) / 0.2)
        if a <= 0: continue
        y = y0 + i * 74
        cola(base, texto([(nome, FG)], 38, "SemiBold"), 150, y - 26, a)
        cam = Image.new("RGBA", (420, 34), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        for k in range(5):
            x = k * 82
            cheio = lt > st + 0.12 + k * 0.07 and k < n
            d.rounded_rectangle([x, 4, x + 72, 30], radius=13, fill=(ACCENT if cheio else LINE) + (255,))
        cola(base, cam, 520, y - 12, a)

def pontos_progresso(base, idx, y=520):
    x = W / 2 - (4 * 22 + 3 * 14) / 2 - 18
    cam = Image.new("RGBA", (W, 40), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for i in range(4):
        w = 58 if i == idx else 22
        d.rounded_rectangle([x, 9, x + w, 31], radius=11, fill=(ACCENT if i <= idx else LINE) + (255,))
        x += w + 14
    base.alpha_composite(cam, (0, y - 20))

def cena_setup(base, lt, t, idx):
    s = TL.SETUPS[idx]
    ondas_rodape(base, t, 0.6, 1690)
    u = lt / 0.3
    centro(base, pilula(f"SETUP {idx + 1} DE 4", 26, ACCENT + (255,), ON_ACCENT), 268, alpha=clamp(u * 2), esc=0.8 + 0.2 * eback(u))
    tit = texto([(s["nome"], FG)], 112, "ExtraBold", -0.01)
    if tit.width > 980: tit = texto([(s["nome"], FG)], int(112 * 980 / tit.width), "ExtraBold", -0.01)
    centro(base, tit, 372, alpha=clamp((lt - 0.08) / 0.2), dx=-90 * (1 - eo((lt - 0.08) / 0.3)))
    centro(base, texto([(s["en"], ACCENT)], 44, "Bold", 0.02), 458, alpha=clamp((lt - 0.2) / 0.25))
    pontos_progresso(base, idx, 525)
    desenha_prancha(base, W / 2, 1085, 0.78, s["id"], t, t_queda=TL.QUEDA_QUILHAS, fluxo_forca=clamp((lt - 0.6) / 0.4))
    if s["id"] in ("twin", "quad"):
        a = clamp((lt - 2.4) / 0.3)
        if a > 0:
            et = pilula("ÁGUA LIVRE NO MEIO", 24, INFO + (255,), ON_ACCENT, padx=20, pady=9)
            centro(base, et, 1128, alpha=a, esc=0.8 + 0.2 * eback((lt - 2.4) / 0.3))
    medidores(base, s["notas"], lt)
    linhas = quebra(s["frase"], 36, "Medium", 920)
    for i, ln in enumerate(linhas[:3]):
        centro(base, texto([(ln, MUTED)], 36, "Medium"), 1525 + i * 46, alpha=clamp((lt - 1.8 - 0.1 * i) / 0.3))

def cena_dica(base, lt, t):
    ondas_rodape(base, t, 0.6)
    u = lt / 0.25
    p = pilula("DICA RELÂMPAGO", 30, ACCENT + (255,), ON_ACCENT, padx=70)
    centro(base, p, 290, alpha=clamp(u * 2), esc=0.7 + 0.3 * eback(u))
    cola(base, raio(34), W / 2 - p.width / 2 + 24, 290 - 17, clamp(u * 2))
    for i, ln in enumerate(["Tamanho, inclinação (rake)", "e flex mudam o jogo"]):
        centro(base, texto([(ln, FG)], 64, "ExtraBold", -0.02), 400 + i * 78, alpha=clamp((lt - 0.15 - 0.1 * i) / 0.25))
    # duas quilhas de perfil
    a1 = clamp((lt - 0.5) / 0.3); a2 = clamp((lt - 1.1) / 0.3)
    flex = 26 * math.sin(lt * 9) * a1
    q1 = quilha_perfil(190, 250, 0.05, flex)
    q2 = quilha_perfil(250, 360, 0.32, 0)
    cola(base, q1, 290 - q1.width / 2, 1120 - q1.height, a1, 0.85 + 0.15 * eback((lt - 0.5) / 0.3))
    cola(base, q2, 790 - q2.width / 2, 1120 - q2.height, a2, 0.85 + 0.15 * eback((lt - 1.1) / 0.3))
    if a2 > 0:  # linha do rake
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        x0 = 790 - q2.width / 2 + 0.12 * q2.width; y0 = 1112
        for k in range(9):
            u0, u1 = k / 9, (k + 0.55) / 9
            d.line([(x0 + 200 * u0, y0 - 330 * u0), (x0 + 200 * u1, y0 - 330 * u1)], fill=INFO + (int(255 * a2),), width=5)
        base.alpha_composite(cam)
        cola(base, texto([("rake", INFO)], 34, "Bold"), x0 + 160, y0 - 400, a2)
    for cx, a, t1, t2 in [(290, a1, "Menor + flexível", "mais solta"), (790, a2, "Maior + rígida", "mais controle")]:
        centro(base, texto([(t1, FG)], 40, "Bold"), 1200, alpha=a, cx=cx)
        centro(base, texto([(t2, ACCENT)], 48, "ExtraBold"), 1262, alpha=a, cx=cx)

def cartao(tipo, rotulo, altura, desc, t, badge=None, badge_u=0.0):
    w, h = 900, 330
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=30, fill=SURFACE + (255,), outline=LINE + (255,), width=3)
    mar = desenho_mar(tipo, 380, 270, t)
    img.alpha_composite(mar, (30, 30))
    img.alpha_composite(texto([(rotulo, ACCENT)], 30, "ExtraBold", 0.12), (440, 40))
    img.alpha_composite(texto([(altura, FG)], 76, "ExtraBold", -0.02), (436, 80))
    for i, ln in enumerate(quebra(desc, 32, "Medium", 430)):
        img.alpha_composite(texto([(ln, MUTED)], 32, "Medium"), (440, 182 + i * 42))
    if badge and badge_u > 0:
        p = pilula(badge, 34, ACCENT + (255,), ON_ACCENT, padx=30, pady=14)
        cola(img, p, 30 + (380 - p.width) / 2, h - p.height - 44, clamp(badge_u * 2), 0.6 + 0.4 * eback(badge_u))
    return img

def cena_desafio(base, lt, t):
    ondas_rodape(base, t, 0.5)
    u = lt / 0.25
    centro(base, pilula("DESAFIO", 30, ACCENT + (255,), ON_ACCENT, padx=36), 260, alpha=clamp(u * 2), esc=0.7 + 0.3 * eback(u))
    for i, ln in enumerate(["Qual quilha você", "colocaria nesse mar?"]):
        centro(base, texto([(ln, FG)], 78, "ExtraBold", -0.02), 368 + i * 92, alpha=clamp((lt - 0.12 - 0.1 * i) / 0.25))
    rev = lt - TL.DESAFIO_REVELA
    for i, (tipo, rot, alt, desc, resp, st, y) in enumerate([
            ("cheia", "MAR 1", "0,6 m", "Onda pequena e cheia, período de 7 s", "BIQUILHA", 0.45, 750),
            ("tubular", "MAR 2", "1,8 m", "Onda rápida e tubular, período de 13 s", "QUADRIQUILHA", 0.7, 1110)]):
        k = (lt - st) / 0.35
        if k <= 0: continue
        c = cartao(tipo, rot, alt, desc, t, resp, (rev - 0.15 * i) / 0.3)
        centro(base, c, y, alpha=clamp(k * 2), dx=(-1 if i == 0 else 1) * 500 * (1 - eo(k)))
    c0 = TL.DESAFIO_CONTAGEM
    if c0 <= lt < TL.DESAFIO_REVELA:
        n = 3 - int(lt - c0); frac = (lt - c0) % 1
        cam = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([20, 20, 280, 280], fill=SURFACE + (255,), outline=LINE + (255,), width=10)
        d.arc([20, 20, 280, 280], -90, -90 + 360 * (1 - frac), fill=ACCENT + (255,), width=14)
        centro(base, cam, 1440)
        centro(base, texto([(str(n), FG)], 150, "ExtraBold"), 1428, esc=1.25 - 0.25 * eback(frac / 0.25))
        centro(base, texto([("Crava nos comentários!", ACCENT)], 44, "ExtraBold"), 1625, alpha=clamp((lt - c0) / 0.3))
    elif lt >= TL.DESAFIO_REVELA:
        centro(base, texto([("A triquilha também", MUTED)], 40, "SemiBold"), 1400, alpha=clamp((rev - 0.6) / 0.3))
        centro(base, texto([("vai bem nos dois mares.", MUTED)], 40, "SemiBold"), 1452, alpha=clamp((rev - 0.7) / 0.3))
    elif lt > 1.4:
        centro(base, texto([("Pausa e pensa…", MUTED)], 44, "SemiBold"), 1440, alpha=clamp((lt - 1.4) / 0.3))

def anel_toque(base, cx, cy, t):
    cam = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for off in (0, 0.5):
        u = ((t / 1.2) + off) % 1; r = 22 + 80 * eo(u)
        d.ellipse([130 - r, 130 - r, 130 + r, 130 + r], outline=FG + (int(200 * (1 - u)),), width=6)
    d.ellipse([108, 108, 152, 152], fill=FG + (170,))
    base.alpha_composite(cam, (int(cx - 130), int(cy - 130)))

def cena_cta(base, lt, t):
    ondas_rodape(base, t, 1.0, 1640)
    ap = lambda st, d=0.3: (lt - st) / d
    a = ap(0.05)
    centro(base, assinatura(70), 300, alpha=clamp(a * 2), esc=0.85 + 0.15 * eback(a))
    centro(base, texto([("Antes de escolher a quilha,", FG)], 66, "Bold", -0.02), 520, alpha=clamp(ap(0.4) * 2))
    centro(base, texto([("confere o mar.", ACCENT)], 112, "ExtraBold", -0.02), 625, alpha=clamp(ap(0.6) * 2), esc=0.85 + 0.15 * eback(ap(0.6)))
    centro(base, texto([("Boletim de ondas de 22 praias de SC", MUTED)], 40, "SemiBold"), 735, alpha=clamp(ap(1.0) * 2))
    b = ap(1.3)
    bt = texto([("banzeirosurf.com.br", ON_ACCENT)], 56, "ExtraBold", -0.01)
    bw, bh = bt.width + 120, 124
    btn = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(btn).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=bh // 2, fill=ACCENT + (255,))
    btn.alpha_composite(bt, ((bw - bt.width) // 2, (bh - bt.height) // 2 - 3))
    resp = 1 + 0.03 * math.sin((lt - 1.3) * 5.5) if lt > 1.9 else 1.0
    centro(base, btn, 880, alpha=clamp(b * 2), esc=(0.6 + 0.4 * eback(b)) * resp)
    if lt > 2.0: anel_toque(base, W / 2 + bw / 2 - 80, 900, lt - 2.0)
    for i, (txt, st) in enumerate([("SALVA", 2.2), ("COMPARTILHA", 2.4), ("SEGUE @banzeirosurf", 2.6)]):
        k = ap(st)
        if k <= 0: continue
        p = pilula(txt, 30, SURFACE + (255,), FG, padx=28, pady=14, borda=EDGE + (255,), track=0.04)
        centro(base, p, 1060 + i * 96, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
    centro(base, texto([("Comenta aí: qual é o seu setup?", FG)], 46, "Bold"), 1380, alpha=clamp(ap(3.2) * 2))
    centro(base, texto([("O mar não para.", ACCENT)], 52, "ExtraBold", -0.01), 1500, alpha=clamp(ap(4.2) * 2))

# ---------------------------------------------------------------------------
LEGENDA_Y = 1580

def legenda(base, txt, lt, dur):
    # mostra a narração em blocos de até 2 linhas, distribuídos no tempo da cena
    linhas = quebra(txt, 36, "SemiBold", 900)
    blocos = [linhas[i:i + 2] for i in range(0, len(linhas), 2)]
    k = min(len(blocos) - 1, int(lt / dur * len(blocos)))
    for i, ln in enumerate(blocos[k]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (200,))
        centro(base, fundo, LEGENDA_Y + i * 50); centro(base, img, LEGENDA_Y + i * 50)

def render_quadro(fi, hook, cenas, fundos, com_legenda):
    t = fi / FPS
    c = next(c for c in reversed(cenas) if c["inicio"] <= t + 1e-6)
    lt = t - c["inicio"]
    base = FUNDO.copy()
    fb = fundos.get(c["id"])
    if fb is not None:
        q = fb.quadro()
        if q is not None:
            base.alpha_composite(q); base.alpha_composite(Image.new("RGBA", (W, H), BG + (205,)))
    cid = c["id"]
    if cid == "gancho": cena_gancho(base, lt, t, hook)
    elif cid == "contexto": cena_contexto(base, lt, t)
    elif cid in ("single", "twin", "thruster", "quad"):
        cena_setup(base, lt, t, [s["id"] for s in TL.SETUPS].index(cid))
    elif cid == "dica": cena_dica(base, lt, t)
    elif cid == "desafio": cena_desafio(base, lt, t)
    elif cid == "cta": cena_cta(base, lt, t)
    if com_legenda: legenda(base, c["narracao"], lt, c["dur"])
    # impacto do gancho: clarão + tremida; flash curto em cada corte
    flash = 0.0; tremor = 0.0
    if cid == "gancho":
        k = (lt - TL.IMPACTO_GANCHO) * FPS
        if 0 <= k < 5: flash = 0.75 * (1 - k / 5)
        if 0 <= k < 10: tremor = 22 * (1 - k / 10)
    elif lt * FPS < 2 and cid != "gancho":
        flash = 0.25 * (1 - lt * FPS / 2)
    img = base.convert("RGB")
    if tremor:
        dx = int(tremor * math.sin(fi * 2.3)); dy = int(tremor * math.cos(fi * 3.1))
        quadro = Image.new("RGB", (W, H), BG); quadro.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = quadro
    if flash:
        img = Image.blend(img, Image.new("RGB", (W, H), FG), flash)
    return img

def renderiza(hook, com_legenda, saida_dir):
    cenas = TL.cenas(hook)
    total = TL.duracao_total(hook)
    nf = int(round(total * FPS))
    fundos = {}
    for c in cenas:
        p = os.path.join(AQUI, "midia", "cenas", c["id"] + ".mp4")
        if os.path.exists(p): fundos[c["id"]] = Fundo(p, c["dur"])
    os.makedirs(saida_dir, exist_ok=True)
    so_video = os.path.join(saida_dir, f"_video_{hook}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", so_video], stdin=subprocess.PIPE)
    for fi in range(nf):
        p.stdin.write(render_quadro(fi, hook, cenas, fundos, com_legenda).tobytes())
        if fi % 300 == 0: print(f"  gancho {hook}: quadro {fi}/{nf}", file=sys.stderr)
    p.stdin.close(); p.wait()
    trilha = os.path.join(saida_dir, f"_audio_{hook}.wav")
    audio.monta(hook, trilha)
    final = os.path.join(saida_dir, f"banzeiro_quilhas_gancho-{hook}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", so_video, "-i", trilha, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
    with open(os.path.join(saida_dir, f"legendas_gancho-{hook}.srt"), "w") as f: f.write(TL.srt(hook))
    os.remove(so_video); os.remove(trilha)
    print(final)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gancho", default=TL.HOOK_PRINCIPAL, choices=list(TL.HOOKS))
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--legendas", action="store_true")
    ap.add_argument("--quadros", nargs="*", type=float)
    ap.add_argument("--saida", default=os.path.join(AQUI, "out"))
    a = ap.parse_args()
    if a.quadros:
        os.makedirs(a.saida, exist_ok=True)
        cenas = TL.cenas(a.gancho)
        for ts in a.quadros:
            render_quadro(int(ts * FPS), a.gancho, cenas, {}, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    for h in (TL.HOOKS if a.todos else [a.gancho]):
        renderiza(h, a.legendas, a.saida)
