"""Renderiza o Reels "Como funciona Nazaré" (1080x1920, 30 fps, 85 s).

Uso:
    python3 render.py                 # gancho principal (A, escala)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos (o corpo é renderizado uma vez só)
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 1 8 20      # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional, lida de midia/:
    midia/locucao/<cena>.wav   locução por cena (gancho, mapa, perfil, swell, frentes, camadas,
                               comparativo, forte, desafio, cta; gancho_B.wav / gancho_C.wav).
    midia/cenas/<cena>.mp4     vídeo de fundo opcional de uma cena (escurecido atrás dos gráficos).

Mapas, perfil e frentes de onda saem de batimetria.py: diagramas esquemáticos com
profundidades aproximadas, não levantamento real.
"""
import argparse, math, os, subprocess, sys
from multiprocessing import Pool
import numpy as np
import contourpy
from PIL import Image, ImageDraw, ImageFilter

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import batimetria as BT  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site
NOTA = "Diagrama esquemático · profundidades aproximadas"

# ---------------------------------------------------------------------------
# utilidades de tela
# ---------------------------------------------------------------------------
def topo(base, lt, peca, titulo, sub=None, y=300):
    a = clamp(lt / 0.25)
    centro(base, pilula(peca, 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=a)
    tam = 84
    ti = texto(titulo, tam, "ExtraBold", -0.02)
    while ti.width > 1000: tam -= 4; ti = texto(titulo, tam, "ExtraBold", -0.02)
    centro(base, ti, y, alpha=a, esc=0.92 + 0.08 * eback(lt / 0.3), dx=-60 * (1 - eo(lt / 0.3)))
    if sub:
        centro(base, texto([(sub, MUTED)], 38, "SemiBold"), y + 82, alpha=clamp((lt - 0.15) / 0.3))

def nota(base, alpha=1.0, txt=NOTA, y=1545):
    centro(base, texto([(txt, MUTED)], 24, "SemiBold", 0.04), y, alpha=alpha * 0.85)

_CH = {}
def chip(valor, rotulo, cor=ACCENT):
    k = (valor, rotulo, cor)
    if k in _CH: return _CH[k]
    v = texto([(valor, cor)], 58, "ExtraBold", -0.01)
    r = texto([(rotulo, FG)], 30, "Bold")
    w = max(v.width, r.width) + 84; h = v.height + r.height + 26
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=28, fill=BG2 + (235,), outline=LINE + (255,), width=3)
    d.rounded_rectangle([0, 18, 8, h - 18], radius=4, fill=cor + (255,))
    img.alpha_composite(v, (38, 6)); img.alpha_composite(r, (40, v.height + 4))
    _CH[k] = img
    return img

def cola_chip(base, lt, st, valor, rotulo, x, y, cor=ACCENT):
    k = (lt - st) / 0.3
    if k <= 0: return
    c = chip(valor, rotulo, cor)
    cola(base, c, x, y, clamp(k * 2), 0.8 + 0.2 * eback(k))
    # pulso de radar no canto do card
    u = ((lt - st) % 1.4) / 1.4
    cam = Image.new("RGBA", (90, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(cam); r = 8 + 30 * u
    d.ellipse([45 - r, 45 - r, 45 + r, 45 + r], outline=INFO + (int(200 * (1 - u)),), width=3)
    d.ellipse([39, 39, 51, 51], fill=INFO + (255,))
    cola(base, cam, x + c.width - 62, y - 28, clamp(k * 2))

def seta(d, x0, y0, x1, y1, cor, larg=6, ponta=22):
    d.line([(x0, y0), (x1, y1)], fill=cor, width=larg)
    a = math.atan2(y1 - y0, x1 - x0)
    pts = [(x1 + ponta * 0.4 * math.cos(a), y1 + ponta * 0.4 * math.sin(a)),
           (x1 - ponta * math.cos(a - 0.5), y1 - ponta * math.sin(a - 0.5)),
           (x1 - ponta * math.cos(a + 0.5), y1 - ponta * math.sin(a + 0.5))]
    d.polygon(pts, fill=cor)

def rotulo(txt, tam=30, cor=FG, fundo=BG2 + (210,), peso="ExtraBold"):
    t = texto([(txt, cor)], tam, peso, 0.03)
    img = Image.new("RGBA", (t.width + 22, t.height + 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=10, fill=fundo)
    img.alpha_composite(t, (11, 2))
    return img

# ---------------------------------------------------------------------------
# vistas batimétricas
# ---------------------------------------------------------------------------
class Vista:
    def __init__(self, lat0, lat1, lon0, lon1, w, h, isobatas=(200, 1000, 3000), ss=2):
        self.b = (lat0, lat1, lon0, lon1); self.w, self.h = w, h
        W2, H2 = w * ss, h * ss
        LO, LA = np.meshgrid(np.linspace(lon0, lon1, W2), np.linspace(lat1, lat0, H2))
        d, terra = BT.profundidade(LA, LO)
        img = Image.fromarray(BT.colorir(d, terra)).convert("RGBA")
        dr = ImageDraw.Draw(img)
        gen = contourpy.contour_generator(z=np.where(terra, -1.0, d))
        for nivel in isobatas:
            for ln in gen.lines(nivel):
                if len(ln) > 2: dr.line([tuple(p) for p in ln], fill=FG + (60,), width=2 * ss)
        for ln in contourpy.contour_generator(z=terra.astype(float)).lines(0.5):
            if len(ln) > 2: dr.line([tuple(p) for p in ln], fill=EDGE + (255,), width=3 * ss)
        self.img = img.resize((w, h), Image.LANCZOS)
        self.d = d[::ss, ::ss]

    def px(self, lat, lon):
        lat0, lat1, lon0, lon1 = self.b
        return (lon - lon0) / (lon1 - lon0) * self.w, (lat1 - lat) / (lat1 - lat0) * self.h

MAPA_XY = (40, 450)
MW_, MH_ = 1000, 1080
LARGA = Vista(38.25, 41.05, -11.9, -8.45, MW_ * 2, MH_ * 2, ss=1)
LARGA_P = LARGA.img.resize((MW_, MH_), Image.LANCZOS)
ZOOM = Vista(39.552, 39.662, -9.172, -9.040, MW_, MH_, isobatas=(50, 100, 200, 500))
FORTE_V = Vista(39.583, 39.637, -9.135, -9.060, MW_, MH_, isobatas=(20, 50, 100, 200))
SIM_B = (39.45, 39.80, -9.42, -9.03)
SIM = Vista(*SIM_B, MW_, 1100, isobatas=(100, 200, 500))
NX, NY = 250, 275
TEMPO, _, _ = BT.tempo_chegada(*SIM_B, NX, NY, T=18.0, vindo_de=290.0)
GEN_T = contourpy.contour_generator(z=np.where(np.isnan(TEMPO), 1e9, TEMPO))

def marcador(base, x, y, txt, lado="dir", cor=ACCENT, alpha=1.0, tam=30, dy=0):
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=cor + (255,), outline=BG + (255,), width=4)
    r = rotulo(txt, tam)
    rx = x + 24 if lado == "dir" else x - 24 - r.width
    cam.alpha_composite(r, (int(rx), int(y - r.height / 2 + dy)))
    cola(base, cam, 0, 0, alpha)

# ---------------------------------------------------------------------------
# Tela A: gancho
# ---------------------------------------------------------------------------
REGUA = (880, 1480, 400)   # x, y do 0 m, y dos 30 m
PXM = (REGUA[1] - REGUA[2]) / 30

def altura_gancho(lt):
    imp = TL.IMPACTO_GANCHO
    if lt < imp: return 0
    if lt < 1.6: return 20 * eo((lt - imp) / (1.6 - imp))
    if lt < 2.2: return 20
    return 20 + 10 * eo((lt - 2.2) / 0.8)

def surfista(esc=1.0, cor=FG):
    def des(d, ss, _):
        s = ss * esc
        d.ellipse([18 * s, 0, 34 * s, 16 * s], fill=cor + (255,))
        d.line([(26 * s, 16 * s), (22 * s, 44 * s)], fill=cor + (255,), width=int(7 * s))
        d.line([(24 * s, 24 * s), (6 * s, 30 * s)], fill=cor + (255,), width=int(5 * s))
        d.line([(24 * s, 24 * s), (44 * s, 20 * s)], fill=cor + (255,), width=int(5 * s))
        d.line([(22 * s, 44 * s), (10 * s, 62 * s)], fill=cor + (255,), width=int(6 * s))
        d.line([(22 * s, 44 * s), (36 * s, 62 * s)], fill=cor + (255,), width=int(6 * s))
        d.ellipse([0, 60 * s, 52 * s, 68 * s], fill=ACCENT + (255,))
    return suave(des, int(52 * esc) + 2, int(68 * esc) + 2)

def cena_gancho(base, lt, t, hook):
    x0, y0, y30 = REGUA
    h = altura_gancho(lt)
    # parede de água atrás da régua
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    topo_y = y0 - h * PXM
    pts = [(xx, topo_y + 60 * (1 - math.cos((xx - 360) / 520 * math.pi)) * 0.5 + 8 * math.sin(xx / 40 + t * 6))
           for xx in range(480, W + 20, 10)]
    if h > 0.3:
        d.polygon([(480, y0 + 40)] + pts + [(W + 20, y0 + 40)], fill=TEAL + (120,))
        d.line(pts, fill=FG + (200,), width=5)
    base.alpha_composite(cam)
    # régua
    d = ImageDraw.Draw(base)
    d.line([(x0, y0), (x0, y30)], fill=EDGE + (255,), width=4)
    for m in range(0, 31, 5):
        y = y0 - m * PXM
        d.line([(x0 - 18, y), (x0 + 18, y)], fill=(ACCENT if m in (20, 30) else EDGE) + (255,), width=4)
        base.alpha_composite(texto([(f"{m} m", MUTED)], 26, "Bold"), (x0 + 28, int(y - 18)))
    d.rounded_rectangle([x0 - 9, y0 - h * PXM, x0 + 9, y0], radius=9, fill=ACCENT + (255,))
    cola(base, surfista(1.0), x0 - 120, y0 - 70)
    centro(base, texto([("1,8 m", MUTED)], 22, "Bold"), y0 + 24, cx=x0 - 94)
    # contador
    if lt < 1.6: val = f"{h:.0f} m"
    elif lt < 2.2: val = "20+ m"
    else: val = "~30 m" if lt > 2.9 else f"{h:.0f} m"
    pul = 1 + 0.06 * math.sin(lt * 9) if lt > 2.9 else 1.0
    cor = ACCENT if lt > 1.5 else FG
    cola(base, texto([(val, cor)], 150, "ExtraBold", -0.03), 70, 1260, 1.0, pul)
    base.alpha_composite(texto([("ondas que passam dos 20 m", MUTED)], 32, "SemiBold"), (78, 1440))
    # texto do gancho
    centro(base, pilula("NAZARÉ · PORTUGAL", 28, BG + (230,), ACCENT, borda=ACCENT + (160,)), 230, alpha=clamp(lt / 0.2), cx=330)
    for i, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [380, 480, 620])):
        st = TL.IMPACTO_GANCHO + 0.05 + i * 0.28
        u = (lt - st) / 0.28
        if u <= 0: continue
        tam = 112 if dest else 74
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 780: img = texto([(txt, ACCENT if dest else FG)], int(tam * 780 / img.width), "ExtraBold", -0.02)
        cola(base, img, 62, y - img.height / 2, clamp(u * 2), (1.3 - 0.3 * eback(u)) if dest else 1.0)

# ---------------------------------------------------------------------------
# Tela B: mapa batimétrico
# ---------------------------------------------------------------------------
def legenda_prof(base, alpha=1.0, x=60, y=1100):
    cam = Image.new("RGBA", (220, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.rounded_rectangle([0, 0, 219, 379], radius=20, fill=BG2 + (215,))
    for i in range(260):
        prof = 10 ** (math.log10(10) + (math.log10(5010) - 1) * i / 259) - 10
        cor = tuple(int(v) for v in BT.colorir(np.array([[prof]]), np.array([[False]]))[0, 0])
        d.line([(26, 60 + i), (58, 60 + i)], fill=cor + (255,))
    cam.alpha_composite(texto([("PROFUNDIDADE", MUTED)], 20, "ExtraBold", 0.08), (24, 18))
    for prof, txt in [(0, "0 m"), (200, "~200 m"), (1000, "~1.000 m"), (5000, "~5.000 m")]:
        i = (math.log10(prof + 10) - 1) / (math.log10(5010) - 1) * 259
        d.line([(58, 60 + i), (70, 60 + i)], fill=FG + (255,), width=2)
        cam.alpha_composite(texto([(txt, FG)], 24, "Bold"), (78, int(60 + i - 16)))
    cola(base, cam, x, y, alpha)

def janela_zoom():
    lat0, lat1, lon0, lon1 = ZOOM.b
    x0, y0 = LARGA.px(lat1, lon0); x1, y1 = LARGA.px(lat0, lon1)
    return x0, y0, x1, y1

def cena_mapa(base, lt, t):
    topo(base, lt, "PEÇA 1 · O CANHÃO", "Canhão da Nazaré", "o maior desfiladeiro submarino da Europa")
    mx, my = MAPA_XY
    Z0, Z1 = 4.9, 6.0
    if lt < Z0:
        esc = 1.04 - 0.04 * eo(lt / 0.8)
        cola(base, LARGA_P, mx, my, clamp(lt / 0.3), esc)
        # eixo do canhão desenhado aos poucos
        u = clamp((lt - 0.4) / 1.6)
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        pts = [LARGA.px(a, o) for a, o in BT.EIXO][::-1]
        pts = [(mx + x / 2, my + y / 2) for x, y in pts]
        n = max(2, int(len(pts) * u + 1))
        seg = pts[:n]
        if u < 1 and n < len(pts):
            f = len(pts) * u + 1 - n
            seg = pts[:n] + [(pts[n - 1][0] + (pts[n][0] - pts[n - 1][0]) * f, pts[n - 1][1] + (pts[n][1] - pts[n - 1][1]) * f)]
        if u > 0: d.line(seg, fill=ACCENT + (255,), width=5, joint="curve")
        base.alpha_composite(cam)
        a = clamp((lt - 0.6) / 0.4)
        nx_, ny_ = LARGA.px(39.60, -9.07)
        marcador(base, mx + nx_ / 2, my + ny_ / 2, "Nazaré", alpha=a)
        lx, ly = LARGA.px(38.72, -9.14); marcador(base, mx + lx / 2, my + ly / 2, "Lisboa", cor=FG, alpha=a, tam=26)
        cola(base, texto([("PORTUGAL", ON_ACCENT)], 34, "ExtraBold", 0.2), mx + 720, my + 330, a * 0.8)
        cola(base, texto([("OCEANO ATLÂNTICO", MUTED)], 30, "ExtraBold", 0.2), mx + 70, my + 140, a)
        legenda_prof(base, clamp((lt - 1.0) / 0.4), x=60, y=1100)
        cola_chip(base, lt, 2.2, "~210–230 km", "de comprimento", 90, 640)
        cola_chip(base, lt, 3.2, "até ~5.000 m", "de profundidade", 90, 830)
    else:
        u = eo((lt - Z0) / (Z1 - Z0))
        x0, y0, x1, y1 = janela_zoom()
        cx0, cy0, cx1, cy1 = 0, 0, LARGA.w, LARGA.h
        lg = lambda a, b: a + (b - a) * u
        # interpola em escala logarítmica para o zoom parecer contínuo
        k = (math.log(x1 - x0) - math.log(cx1)) * u
        larg = cx1 * math.exp(k)
        fx = lg(LARGA.w / 2, (x0 + x1) / 2); fy = lg(LARGA.h / 2, (y0 + y1) / 2)
        alt = larg * MH_ / MW_
        cr = LARGA.img.crop((int(fx - larg / 2), int(fy - alt / 2), int(fx + larg / 2), int(fy + alt / 2))).resize((MW_, MH_), Image.BICUBIC)
        base.alpha_composite(cr, (mx, my))
        a = clamp((lt - Z1 + 0.35) / 0.35)
        if a > 0: cola(base, ZOOM.img, mx, my, a)
        if lt > Z1:
            b = lambda st: clamp((lt - st) / 0.3)
            px_ = lambda lat, lon: (mx + ZOOM.px(lat, lon)[0], my + ZOOM.px(lat, lon)[1])
            x, y = px_(39.640, -9.072); marcador(base, x, y, "Praia do Norte", alpha=b(Z1))
            x, y = px_(*BT.FORTE); marcador(base, x, y, "Forte de São Miguel Arcanjo", lado="esq", cor=FG, alpha=b(Z1 + 0.3), tam=26, dy=-36)
            x, y = px_(39.588, -9.072); marcador(base, x, y, "Praia da Nazaré", alpha=b(Z1 + 0.5), cor=FG)
            x, y = px_(39.585, -9.150); cola(base, rotulo("CANHÃO", 30, ACCENT), x, y, b(Z1))
            # régua de ~500 m entre a cabeceira e a praia
            hx, hy = px_(*BT.EIXO[0]); cx, cy = px_(39.611, -9.0835)
            k2 = clamp((lt - Z1 - 0.8) / 0.5)
            if k2 > 0:
                cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
                yy = hy + 70
                d.line([(hx, yy), (hx + (cx - hx) * k2, yy)], fill=ACCENT + (255,), width=5)
                for xx in (hx, hx + (cx - hx) * k2): d.line([(xx, yy - 14), (xx, yy + 14)], fill=ACCENT + (255,), width=5)
                d.ellipse([hx - 12, hy - 12, hx + 12, hy + 12], outline=ACCENT + (255,), width=4)
                base.alpha_composite(cam)
                centro(base, rotulo("~500 m", 34, ON_ACCENT, ACCENT + (255,)), yy + 46, cx=(hx + cx) / 2, alpha=k2)
            cola_chip(base, lt, Z1 + 1.2, "< 1 km", "da cabeceira até a Praia do Norte", 120, 1200)
    nota(base, clamp(lt / 0.5))

# ---------------------------------------------------------------------------
# Tela C: perfil submarino
# ---------------------------------------------------------------------------
PX0, PX1, PY0, PY1 = 150, 1010, 520, 1440

def prof_perfil(xkm):
    """profundidade ao longo do eixo; xkm = distância da praia."""
    x = np.asarray(xkm, float)
    d = BT.perfil_eixo(np.maximum(x - 0.5, 0))
    return np.where(x < 0.5, 40 * (x / 0.5) ** 1.5, d)

def torre(alt, cor=MUTED):
    w = alt * 0.42
    def des(d, ss, _):
        a, l = alt * ss, w * ss
        d.polygon([(l * 0.05, a), (l * 0.42, a * 0.25), (l * 0.5, 0), (l * 0.58, a * 0.25), (l * 0.95, a)], fill=cor + (255,))
        d.polygon([(l * 0.30, a), (l * 0.5, a * 0.78), (l * 0.70, a)], fill=BG + (255,))
        d.line([(l * 0.18, a * 0.62), (l * 0.82, a * 0.62)], fill=cor + (255,), width=max(1, int(2 * ss)))
    return suave(des, max(2, int(w)), max(2, int(alt)), 3)

def cena_perfil(base, lt, t):
    topo(base, lt, "PEÇA 1 · O CANHÃO", "Fundo de até ~5.000 m", "corte ao longo do canhão, do oceano até a praia")
    Z0, Z1 = 5.0, 6.2
    z = eo((lt - Z0) / (Z1 - Z0))
    xmax = math.exp(math.log(230) + (math.log(3.0) - math.log(230)) * z)
    dmax = math.exp(math.log(5200) + (math.log(420) - math.log(5200)) * z)
    xs = np.linspace(0, xmax, 400)
    ds = prof_perfil(xs)
    X = lambda xk: PX1 - xk / xmax * (PX1 - PX0)
    Y = lambda dm: PY0 + dm / dmax * (PY1 - PY0)
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    # água em gradiente de profundidade
    for yy in range(PY0, PY1, 4):
        dm = (yy - PY0) / (PY1 - PY0) * dmax
        cor = tuple(int(v) for v in BT.colorir(np.array([[dm]]), np.array([[False]]))[0, 0])
        d.rectangle([PX0, yy, PX1, yy + 4], fill=cor + (255,))
    rev = clamp(lt / 1.2) if lt < Z0 else 1.0
    corte = PX0 + (PX1 - PX0) * (1 - rev)
    fundo = [(X(x), Y(dd)) for x, dd in zip(xs, ds)]
    leito = (58, 76, 84)
    d.polygon(fundo + [(PX0, PY1 + 40), (PX1, PY1 + 40)], fill=leito + (255,))
    d.line(fundo, fill=ACCENT + (255,), width=5)
    d.rectangle([PX0 - 10, PY0 - 10, corte, PY1 + 45], fill=BG + (0,))
    # terra (praia) à direita
    d.polygon([(PX1, PY0), (PX1 + 70, PY0 - 30), (PX1 + 70, PY1 + 40), (PX1, PY1 + 40)], fill=CREAM + (255,))
    d.line([(PX0, PY0), (PX1, PY0)], fill=FG + (220,), width=3)
    if rev < 1:
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([corte, 0, W, H], fill=255)
        cam.putalpha(Image.fromarray(np.minimum(np.array(cam.getchannel("A")), np.array(m))))
    base.alpha_composite(cam)
    # eixo de profundidade
    d = ImageDraw.Draw(base)
    passo = 1000 if dmax > 2500 else (100 if dmax < 900 else 250)
    for dm in np.arange(0, dmax + 1, passo):
        y = Y(dm)
        d.line([(PX0 - 14, y), (PX0, y)], fill=FG + (255,), width=3)
        tx = texto([(f"{int(dm):,} m".replace(",", "."), MUTED)], 24, "Bold")
        base.alpha_composite(tx, (PX0 - 22 - tx.width, int(y - 16)))
    ax = texto([("distância da praia →", MUTED)], 24, "Bold")
    base.alpha_composite(ax, (PX1 - ax.width, PY1 + 52))
    lbl = f"~{xmax:.0f} km" if xmax > 10 else f"~{xmax:.1f} km".replace(".", ",")
    base.alpha_composite(texto([(lbl, FG)], 26, "ExtraBold"), (PX0, PY1 + 50))
    cola(base, texto([("PRAIA", ON_ACCENT)], 22, "ExtraBold", 0.1).rotate(90, expand=True), PX1 + 22, PY0 + 40)
    # Torres Eiffel empilhadas
    if lt < Z0 + 0.5:
        a_t = 1 - clamp((lt - Z0) / 0.4)
        h_t = 330 / dmax * (PY1 - PY0)
        n = int(clamp((lt - 1.2) / 2.4) * 15 + 0.999) if lt > 1.2 else 0
        tw = torre(h_t, CREAM)
        for i in range(n):
            cola(base, tw, 300, PY0 + i * h_t, a_t)
        if n:
            cola(base, texto([(f"×{n}", ACCENT)], 84, "ExtraBold", -0.02), 300 + tw.width + 26, PY0 + 40, a_t)
        if lt > 3.4:
            cola_chip(base, lt, 3.4, "~15 Torres Eiffel", "empilhadas (330 m cada)", 470, 980)
    if lt > Z1:
        hx = X(0.5); hy = Y(40)
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
        k = clamp((lt - Z1) / 0.4)
        yy = PY0 - 40
        dd.line([(X(0.5), yy), (X(0.5) + (X(0) - X(0.5)) * k, yy)], fill=ACCENT + (255,), width=5)
        for xx in (X(0.5), X(0)): dd.line([(xx, yy - 14), (xx, yy + 14)], fill=ACCENT + (int(255 * k),), width=5)
        base.alpha_composite(cam)
        centro(base, rotulo("~500 m", 30, ON_ACCENT, ACCENT + (255,)), yy - 38, cx=min(W - 110, (X(0.5) + X(0)) / 2), alpha=k)
        k2 = clamp((lt - Z1 - 0.6) / 0.4)
        if k2 > 0:
            cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
            xs2 = np.linspace(0.5, 1.6, 40)
            dd.line([(X(x), Y(v)) for x, v in zip(xs2, prof_perfil(xs2))], fill=ACCENT + (int(255 * k2),), width=14, joint="curve")
            base.alpha_composite(cam)
            cola(base, rotulo("degrau: o fundo sobe de uma vez", 32, ON_ACCENT, ACCENT + (255,)), X(2.85), Y(330), k2)
    nota(base)

# ---------------------------------------------------------------------------
# Tela G1: swell de longo período (dados)
# ---------------------------------------------------------------------------
PERIODOS = [(8, "vento local"), (14, ""), (17, ""), (20, "")]

def cena_swell(base, lt, t):
    topo(base, lt, "PEÇA 2 · O SWELL", "Swell de 14 a 20 s", "tempestades de inverno no Atlântico Norte")
    # painel: tempestade e ondulação viajando
    cam = Image.new("RGBA", (W, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.rounded_rectangle([40, 0, W - 40, 380], radius=34, fill=BG2 + (200,), outline=LINE + (255,), width=2)
    cx, cy = 190, 190
    for k in range(5):  # espiral da tempestade
        r = 30 + k * 22; a0 = t * 90 + k * 40
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 250, fill=INFO + (230 - k * 35,), width=7)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=FG + (255,))
    for k in range(6):  # arcos do swell se afastando
        r = 140 + ((t * 120 + k * 120) % 720)
        al = int(255 * clamp(1 - (r - 140) / 720))
        d.arc([cx - r, cy - r, cx + r, cy + r], -28, 28, fill=ACCENT + (al,), width=6)
    cam.alpha_composite(texto([("ATLÂNTICO NORTE", MUTED)], 24, "ExtraBold", 0.1), (110, 330))
    cam.alpha_composite(texto([("NAZARÉ →", FG)], 28, "ExtraBold", 0.08), (W - 250, 170))
    cola(base, cam, 0, 440, clamp(lt / 0.3))
    # gráfico: até onde a onda sente o fundo (~metade do comprimento, L ≈ 1,56·T²)
    y0 = 1000; esc_m = 1.45
    xs = [200, 420, 640, 860]
    d = ImageDraw.Draw(base)
    d.line([(90, y0), (W - 90, y0)], fill=FG + (220,), width=3)
    base.alpha_composite(texto([("superfície", MUTED)], 22, "Bold"), (92, y0 - 34))
    for i, ((T, extra), x) in enumerate(zip(PERIODOS, xs)):
        st = 1.0 + i * 0.75
        k = (lt - st) / 0.6
        if k <= 0: continue
        L = 1.56 * T * T; prof = L / 2
        cor = MUTED if T == 8 else ACCENT
        hpx = prof * esc_m * eo(k)
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
        dd.rounded_rectangle([x - 60, y0, x + 60, y0 + hpx], radius=16, fill=cor + (40,), outline=cor + (200,), width=3)
        n = int(hpx / 46)
        for j in range(n):  # órbitas que encolhem com a profundidade
            yy = y0 + 26 + j * 46
            r = 22 * math.exp(-(yy - y0) / esc_m / (prof * 0.45))
            dd.ellipse([x - r, yy - r, x + r, yy + r], outline=cor + (230,), width=3)
            a = t * 5 + j
            dd.ellipse([x + r * math.cos(a) - 5, yy + r * math.sin(a) - 5, x + r * math.cos(a) + 5, yy + r * math.sin(a) + 5], fill=cor + (255,))
        base.alpha_composite(cam)
        centro(base, texto([(f"{T} s", cor)], 54, "ExtraBold"), y0 - 70, cx=x, alpha=clamp(k * 2))
        if extra: centro(base, texto([(extra, MUTED)], 22, "Bold"), y0 - 118, cx=x, alpha=clamp(k * 2))
        if k > 0.9:
            centro(base, texto([(f"~{prof:.0f} m", FG)], 34, "ExtraBold"), y0 + hpx + 30, cx=x, alpha=clamp((k - 0.9) * 4))
    if lt > 4.3:
        cola_chip(base, lt, 4.3, "período maior", "= energia mais funda", 90, 1370)
    centro(base, texto([("A onda sente o fundo a ~metade do comprimento (L ≈ 1,56·T²), cálculo teórico", MUTED)], 23, "SemiBold"),
           1545, alpha=clamp((lt - 2.0) / 0.4))

# ---------------------------------------------------------------------------
# Tela E: frentes de onda (vista de cima)
# ---------------------------------------------------------------------------
SIM_XY = (40, 440)
CUNHA = (39.622, -9.098)

def frentes(tau, espaco=110.0):
    cam = Image.new("RGBA", (MW_ * 2, 1100 * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    sx, sy = MW_ * 2 / (NX - 1), 1100 * 2 / (NY - 1)
    k = 0
    while True:
        nivel = tau - k * espaco
        if nivel < 5: break
        for ln in GEN_T.lines(nivel):
            if len(ln) < 2: continue
            pts = [(x * sx, y * sy) for x, y in ln]
            prof = [SIM.d[min(SIM.d.shape[0] - 1, int(y * SIM.d.shape[0] / (NY - 1))), min(SIM.d.shape[1] - 1, int(x * SIM.d.shape[1] / (NX - 1)))] for x, y in ln]
            atual = None; trecho = []
            for p, dd in zip(pts, prof):
                c = dd > 280
                if c != atual and trecho:
                    trecho.append(p)
                    d.line(trecho, fill=(ACCENT + (255,)) if atual else (FG + (225,)), width=9 if atual else 6, joint="curve")
                    trecho = []
                atual = c; trecho.append(p)
            if len(trecho) > 1:
                d.line(trecho, fill=(ACCENT + (255,)) if atual else (FG + (225,)), width=9 if atual else 6, joint="curve")
        k += 1
    return cam.resize((MW_, 1100), Image.LANCZOS)

def cena_frentes(base, lt, t):
    topo(base, lt, "PEÇA 3 · VELOCIDADE E REFRAÇÃO", "A onda chega em 2 tempos", "simulação de frentes de um swell de 18 s vindo de WNW")
    mx, my = SIM_XY
    cola(base, SIM.img, mx, my, clamp(lt / 0.3))
    tau = 60 + lt * 165
    base.alpha_composite(frentes(tau), (mx, my))
    px_ = lambda lat, lon: (mx + SIM.px(lat, lon)[0], my + SIM.px(lat, lon)[1])
    x, y = px_(39.548, -9.36); cola(base, rotulo("CANHÃO", 30, ACCENT), x, y, clamp((lt - 0.4) / 0.3))
    x, y = px_(39.67, -9.36); cola(base, rotulo("PLATAFORMA RASA", 28, FG), x, y, clamp((lt - 5.8) / 0.3))
    x, y = px_(39.645, -9.066); marcador(base, x, y, "Praia do Norte", lado="esq", alpha=clamp((lt - 0.6) / 0.3), tam=26, dy=-30)
    cola_chip(base, lt, 1.4, "~100 km/h", "água funda: não raspa no fundo", 70, 1180)
    cola_chip(base, lt, 6.3, "~50–80 km/h", "fundo de ~20–50 m: freia e curva", 70, 540)
    if lt > 8.3:
        k = (lt - 8.3) / 0.35
        x, y = px_(*CUNHA)
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        r = 40 + 30 * (0.5 + 0.5 * math.sin((lt - 8.3) * 7))
        d.ellipse([x - r, y - r, x + r, y + r], outline=ACCENT + (220,), width=6)
        for s in (1, -1):
            d.line([(x - 28, y - s * 28), (x + 28, y + s * 28)], fill=FG + (255,), width=8)
        cola(base, cam, 0, 0, clamp(k * 2))
        cola(base, rotulo("ENCONTRO EM CUNHA", 32, ON_ACCENT, ACCENT + (255,)), x - 420, y + 60, clamp(k * 2))
    nota(base, txt="Simulação esquemática · velocidades teóricas aprox. (swell de 18 s)")

# ---------------------------------------------------------------------------
# Tela F: fórmula em camadas
# ---------------------------------------------------------------------------
CAMADAS = [
    (0.3, "Swell longo pelo canhão", "chega rápido e inteiro"),
    (1.9, "Encontro em cunha", "as cristas se cruzam e somam"),
    (4.7, "Fundo sobe abrupto", "a energia é jogada pra cima"),
    (6.7, "Corrente contra o swell", "empurra e empina a parede"),
]
FIM_CAMADAS = 8.3

def cena_camadas(base, lt, t):
    topo(base, lt, "PEÇA 4 · A SOMA", "A fórmula em camadas", "zoom no pico da Praia do Norte (corte)")
    nivel = sum(1 for st, _, _ in CAMADAS if lt >= st) + (1 if lt >= FIM_CAMADAS else 0)
    # medidor de energia (qualitativo)
    mx, my, mh = 70, 470, 640
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([mx, my, mx + 60, my + mh], radius=30, fill=BG2 + (255,), outline=LINE + (255,), width=3)
    alvo = nivel / 5
    prev = (nivel - 1) / 5 if nivel else 0
    st_n = ([st for st, _, _ in CAMADAS] + [FIM_CAMADAS])[nivel - 1] if nivel else 0
    f = prev + (alvo - prev) * eo((lt - st_n) / 0.4) if nivel else 0
    hh = (mh - 12) * f
    if hh > 4:
        d.rounded_rectangle([mx + 6, my + mh - 6 - hh, mx + 54, my + mh - 6], radius=24, fill=(ACCENT if nivel >= 5 else INFO) + (255,))
    cola(base, texto([("ENERGIA", MUTED)], 20, "ExtraBold", 0.1).rotate(90, expand=True), mx + 70, my + 10)
    # lista de camadas à direita do medidor
    for i, (st, tit, sub) in enumerate(CAMADAS):
        k = (lt - st) / 0.3
        if k <= 0: continue
        y = my + i * 160
        ativo = i == nivel - 1 and nivel < 5
        cam = Image.new("RGBA", (820, 140), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
        dd.rounded_rectangle([0, 0, 819, 139], radius=26, fill=(SURFACE if ativo else BG2) + (235,),
                             outline=(ACCENT if ativo else LINE) + (255,), width=3)
        dd.ellipse([24, 36, 92, 104], fill=ACCENT + (255,))
        n = texto([(str(i + 1), ON_ACCENT)], 40, "ExtraBold"); cam.alpha_composite(n, (58 - n.width // 2, 42))
        cam.alpha_composite(texto([(tit, FG)], 42, "ExtraBold", -0.01), (116, 20))
        cam.alpha_composite(texto([(sub, MUTED)], 30, "SemiBold"), (118, 80))
        cola(base, cam, 190, y, clamp(k * 2), 0.85 + 0.15 * eback(k))
    # corte com a onda crescendo
    y_sup, y_base = 1350, 1500
    alturas = [0.25, 0.45, 0.7, 0.85, 1.0]
    ha = alturas[max(0, nivel - 1)] if nivel else 0.15
    hp = alturas[max(0, nivel - 2)] if nivel > 1 else 0.15
    hcur = hp + (ha - hp) * eo((lt - st_n) / 0.5) if nivel else 0.15
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
    # fundo subindo abrupto (destacado na camada 3)
    leito = [(60, y_base + 30), (660, y_base + 30), (720, y_sup + 45), (W - 60, y_sup + 35)]
    pico = 740; amp = 210 * hcur
    onda = [(x, y_sup - amp * math.exp(-((x - pico) / (90 + 60 * (1 - hcur))) ** 2) - 6 * math.sin(x / 30 + t * 4))
            for x in range(60, W - 59, 8)]
    dd.polygon(onda + [(W - 60, 1600), (60, 1600)], fill=TEAL + (150,))
    dd.line(onda, fill=FG + (255,), width=5)
    dd.polygon(leito + [(W - 60, 1600), (60, 1600)], fill=(58, 76, 84, 255))
    dd.line(leito, fill=(ACCENT if nivel >= 3 else EDGE) + (255,), width=6 if nivel >= 3 else 4)
    if nivel >= 4:  # corrente saindo da praia, contra o swell
        off = (t * 220) % 160
        for k in range(3):
            x0 = W - 120 - off - k * 160
            if x0 > 300: seta(dd, x0, y_sup + 70, x0 - 90, y_sup + 70, INFO + (230,), 6, 22)
    if nivel >= 2:  # ícone: duas frentes se cruzando em X
        cx_, cy_ = 930, 1170
        dd.ellipse([cx_ - 78, cy_ - 78, cx_ + 78, cy_ + 78], fill=BG2 + (230,), outline=LINE + (255,), width=3)
        seta(dd, cx_ - 48, cy_ - 40, cx_ + 42, cy_ + 34, ACCENT + (255,), 7, 22)
        seta(dd, cx_ - 48, cy_ + 40, cx_ + 42, cy_ - 34, FG + (255,), 7, 22)
    base.alpha_composite(cam)
    if nivel >= 2:
        centro(base, rotulo("CUNHA", 24, ACCENT), 1270, cx=930)
    if lt >= FIM_CAMADAS:
        k = (lt - FIM_CAMADAS) / 0.3
        centro(base, rotulo("PAREDE GIGANTE", 48, ON_ACCENT, ACCENT + (255,)), 1200, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k), cx=330)

# ---------------------------------------------------------------------------
# Tela D: tela dividida
# ---------------------------------------------------------------------------
def painel_corte(lt, t, nazare):
    w, h = 1000, 500
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=34, fill=BG2 + (230,), outline=(ACCENT if nazare else LINE) + (255,), width=3)
    ys = 230  # superfície
    if nazare:
        leito = [(0, 470), (700, 470), (760, 310), (w, 290)]
    else:
        leito = [(0, 400), (w, 290)]
    def fundo_y(x):
        for (x0, y0), (x1, y1) in zip(leito, leito[1:]):
            if x0 <= x <= x1: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return leito[-1][1]
    pos = 40 + 860 * clamp((lt - 0.3) / 5.2)
    def alt(x):
        if nazare:
            return 26 if x < 720 else 26 + 170 * eo((x - 720) / 90)
        return 26 + 30 * clamp(x / 500) - 40 * clamp((x - 520) / 300)
    def energia(x):
        if nazare: return 1.0
        return clamp(1 - clamp((x - 150) / 750) * 0.9)
    # água e leito
    d.rectangle([20, ys, w - 20, h - 20], fill=TEAL + (70,))
    d.polygon([(20, leito[0][1])] + leito + [(w - 20, h - 20), (20, h - 20)], fill=(58, 76, 84, 255))
    d.line(leito, fill=(ACCENT if nazare else EDGE) + (255,), width=5)
    a = max(0, alt(pos))
    onda = [(x, ys - a * math.exp(-((x - pos) / 70) ** 2) - 4 * math.sin(x / 25 + t * 5)) for x in range(20, w - 19, 6)]
    d.line(onda, fill=FG + (255,), width=5)
    if not nazare and pos > 520:  # espuma: energia se perdendo aos poucos
        for k in range(14):
            fx = 520 + (k * 37) % max(1, int(pos - 520) + 1)
            d.ellipse([fx - 5, ys - 8 - (k % 3) * 6, fx + 5, ys + 2 - (k % 3) * 6], fill=FG + (120,))
    # barra de energia ao longo do caminho
    for x in range(40, int(pos), 8):
        e = energia(x)
        d.rectangle([x, h - 64, x + 6, h - 40], fill=ACCENT + (int(60 + 195 * e),))
    img.alpha_composite(texto([("ENERGIA", MUTED)], 20, "ExtraBold", 0.1), (40, h - 100))
    return img

def cena_comparativo(base, lt, t):
    centro(base, pilula("POR QUE É DIFERENTE", 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=clamp(lt / 0.25))
    for nazare, y, tit, sub, st in [(False, 260, "PRAIA COMUM", "fundo sobe devagar → energia se perde aos poucos", 0.0),
                                    (True, 920, "NAZARÉ", "fundo despenca → energia sobe inteira de uma vez", 0.5)]:
        k = (lt - st) / 0.35
        if k <= 0: continue
        p = painel_corte(lt - st * 0.6, t, nazare)
        cola(base, p, 40, y + 120, clamp(k * 2), 1.0)
        cola(base, texto([(tit, ACCENT if nazare else FG)], 54, "ExtraBold", 0.02), 70, y, clamp(k * 2))
        cola(base, texto([(sub, MUTED)], 30, "SemiBold"), 72, y + 62, clamp(k * 2))
    if lt > 5.8:
        k = (lt - 5.8) / 0.3
        centro(base, rotulo("TUDO DE UMA VEZ", 40, ON_ACCENT, ACCENT + (255,)), 950, cx=800, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))

# ---------------------------------------------------------------------------
# Tela B2: promontório e as duas praias
# ---------------------------------------------------------------------------
def forte_icone(tam=46):
    def des(d, ss, _):
        s = tam * ss
        d.rectangle([s * 0.12, s * 0.35, s * 0.88, s * 0.95], fill=CREAM + (255,), outline=BG + (255,), width=int(3 * ss))
        for i in range(4):
            x = s * (0.12 + i * 0.22)
            d.rectangle([x, s * 0.15, x + s * 0.14, s * 0.38], fill=CREAM + (255,))
        d.rectangle([s * 0.42, s * 0.62, s * 0.58, s * 0.95], fill=BG + (255,))
    return suave(des, tam, tam)

def cena_forte(base, lt, t):
    topo(base, lt, "PEÇA 5 · A GEOGRAFIA", "Promontório do Sítio", "o Forte de São Miguel Arcanjo divide a costa")
    mx, my = MAPA_XY
    cola(base, FORTE_V.img, mx, my, clamp(lt / 0.3), 1.03 - 0.03 * eo(lt / 1.0))
    px_ = lambda lat, lon: (mx + FORTE_V.px(lat, lon)[0], my + FORTE_V.px(lat, lon)[1])
    fx, fy = px_(*BT.FORTE)
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    # zona abrigada ao sul do forte
    ka = clamp((lt - 4.2) / 0.5)
    if ka > 0:
        sx, sy = px_(39.599, -9.080)
        for r in range(150, 20, -10):
            d.ellipse([sx - r * 1.3, sy - r * 0.9, sx + r * 1.3, sy + r * 0.9], fill=BG2 + (int(16 * ka),))
    # swell chegando de WNW
    fase = (lt * 0.9) % 1
    for i in range(5):
        y0 = 560 + i * 120
        x0 = 60 + fase * 120
        cor = ACCENT if y0 < fy + 40 - my + my else MUTED
        alvo_x, alvo_y = px_(39.615 + 0.006 * (2 - i) * 0.6, -9.083)
        if i <= 2:
            seta(d, x0 + mx, y0 + my - 450, alvo_x - 40, alvo_y, ACCENT + (int(255 * clamp((lt - 0.5 - i * 0.15) / 0.3)),), 10, 34)
    for i in range(2):  # o que dobra a ponta chega fraco na Praia da Nazaré
        k = clamp((lt - 4.0 - i * 0.2) / 0.4)
        if k <= 0: continue
        x0, y0 = px_(39.600, -9.128 + i * 0.006)
        x1, y1 = px_(39.597, -9.082 + i * 0.003)
        seta(d, x0, y0 + 40 * i, x1, y1, MUTED + (int(200 * k),), 5, 20)
    base.alpha_composite(cam)
    cola(base, forte_icone(54), fx - 27, fy - 27, clamp((lt - 0.8) / 0.3))
    cola(base, rotulo("Forte de São Miguel Arcanjo", 28, FG), fx - 470, fy + 30, clamp((lt - 0.9) / 0.3))
    x, y = px_(39.627, -9.076); marcador(base, x, y, "PRAIA DO NORTE · swell inteiro", lado="esq", alpha=clamp((lt - 1.6) / 0.3), tam=30, dy=-34)
    x, y = px_(39.593, -9.0715); marcador(base, x, y, "PRAIA DA NAZARÉ · abrigada", lado="esq", cor=MUTED, alpha=clamp((lt - 4.3) / 0.3), tam=30, dy=36)
    nota(base)

# ---------------------------------------------------------------------------
# Tela G: desafio
# ---------------------------------------------------------------------------
def botao(txt, ativo, errado=False, w=440, h=170):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    cor = ACCENT if ativo else (SURFACE if not errado else BG2)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=40, fill=cor + (255,), outline=(ACCENT if ativo else EDGE) + (255,), width=4)
    t = texto([(txt, ON_ACCENT if ativo else (MUTED if errado else FG))], 62, "ExtraBold", 0.04)
    img.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2 - 4))
    if errado:
        d.line([(40, h / 2), (w - 40, h / 2)], fill=ERRO + (230,), width=6)
    return img

def cena_desafio(base, lt, t):
    ondas_rodape(base, t, 0.6, 1680)
    centro(base, pilula("DESAFIO", 28, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=clamp(lt / 0.25))
    centro(base, texto([("Verdade ou mito?", FG)], 92, "ExtraBold", -0.02), 300, alpha=clamp(lt / 0.25), esc=0.9 + 0.1 * eback(lt / 0.3))
    k = (lt - 0.3) / 0.35
    if k > 0:
        w, h = 960, 300
        card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=36, fill=SURFACE + (255,), outline=LINE + (255,), width=3)
        for i, ln in enumerate(["\u201cO canhão puxa as ondas", "como um funil.\u201d"]):
            ti = texto([(ln, FG)], 64, "ExtraBold", -0.02); card.alpha_composite(ti, ((w - ti.width) // 2, 64 + i * 86))
        centro(base, card, 560, alpha=clamp(k * 2), esc=0.9 + 0.1 * eback(k))
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    k2 = (lt - 1.0) / 0.3
    if k2 > 0:
        cola(base, botao("VERDADE", False, errado=rev), 80, 790, clamp(k2 * 2), 1.0)
        cola(base, botao("MITO", rev), W - 80 - 440, 790, clamp(k2 * 2), 1.06 if rev else 1.0)
    if a0 <= lt < a1:
        n = 3 - int(lt - a0)
        u = (lt - a0) % 1
        cam = Image.new("RGBA", (320, 320), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([20, 20, 300, 300], outline=LINE + (255,), width=14)
        d.arc([20, 20, 300, 300], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=14)
        ti = texto([(str(n), FG)], 150, "ExtraBold"); cam.alpha_composite(ti, ((320 - ti.width) // 2, (320 - ti.height) // 2 - 8))
        centro(base, cam, 1220, esc=1.15 - 0.15 * eo(u / 0.25))
        centro(base, texto([("Comenta antes da resposta!", MUTED)], 36, "Bold"), 1430)
    if rev:
        k3 = (lt - a1) / 0.3
        w, h = 960, 330
        card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=36, fill=BG2 + (240,), outline=ACCENT + (255,), width=4)
        linhas = [([("MITO: ", ACCENT), ("não é sucção.", FG)], 54),
                  ([("A onda corre rápido no canhão, a da", MUTED)], 34),
                  ([("plataforma freia e curva, e as duas", MUTED)], 34),
                  ([("somam energia na Praia do Norte.", MUTED)], 34)]
        y = 34
        for partes, tam in linhas:
            ti = texto(partes, tam, "ExtraBold" if tam > 40 else "SemiBold", -0.01)
            card.alpha_composite(ti, ((w - ti.width) // 2, y)); y += tam + 30
        centro(base, card, 1200, alpha=clamp(k3 * 2), esc=0.85 + 0.15 * eback(k3))

# ---------------------------------------------------------------------------
# Tela H: recapitulação + CTA
# ---------------------------------------------------------------------------
FORMULA = [("Canhão fundo", "onda rápida e inteira"), ("Encontro em cunha", "energias se somam"),
           ("Freada brusca", "energia vai pra cima"), ("Corrente contra", "empina a parede")]
CARD_CTA = 4.6

def cena_cta(base, lt, t):
    ondas_rodape(base, t, 1.0, 1660)
    if lt < CARD_CTA:
        a = clamp((CARD_CTA - lt) / 0.25)
        centro(base, pilula("RESUMO", 28, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=clamp(lt / 0.25) * a)
        centro(base, texto([("A fórmula de Nazaré", FG)], 80, "ExtraBold", -0.02), 300, alpha=clamp(lt / 0.25) * a)
        for i, (tit, sub) in enumerate(FORMULA):
            st = 0.25 + i * 0.6
            k = (lt - st) / 0.3
            if k <= 0: continue
            y = 440 + i * 190
            cam = Image.new("RGBA", (960, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
            d.rounded_rectangle([0, 0, 959, 159], radius=30, fill=SURFACE + (240,), outline=LINE + (255,), width=3)
            d.ellipse([28, 40, 108, 120], fill=ACCENT + (255,))
            n = texto([(str(i + 1), ON_ACCENT)], 46, "ExtraBold"); cam.alpha_composite(n, (68 - n.width // 2, 44))
            cam.alpha_composite(texto([(tit, FG)], 48, "ExtraBold", -0.01), (136, 26))
            cam.alpha_composite(texto([(sub, MUTED)], 32, "SemiBold"), (138, 92))
            cola(base, cam, 60, y, clamp(k * 2) * a, 0.85 + 0.15 * eback(k))
        k = (lt - 2.9) / 0.3
        if k > 0:
            centro(base, texto([("= ondas de 20+ m, perto de ~30 m", ACCENT)], 50, "ExtraBold", -0.01), 1250, alpha=clamp(k * 2) * a,
                   esc=0.85 + 0.15 * eback(k))
        return
    ap = lambda st, d=0.3: (lt - CARD_CTA - st) / d
    centro(base, assinatura(70), 300, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto([("Você encararia", FG)], 96, "ExtraBold", -0.02), 500, alpha=clamp(ap(0.15) * 2))
    centro(base, texto([("Nazaré?", ACCENT)], 120, "ExtraBold", -0.02), 625, alpha=clamp(ap(0.3) * 2), esc=0.85 + 0.15 * eback(ap(0.3)))
    k = ap(0.6)
    if k > 0:
        centro(base, pilula("COMENTA AÍ", 40, ACCENT + (255,), ON_ACCENT, padx=40, pady=20), 790, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
    k = ap(1.4)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 38, FG + (255,), ON_ACCENT, padx=36, pady=18), 930, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
    k = ap(2.0)
    if k > 0:
        centro(base, pilula("SALVA · MANDA PRO PARCEIRO", 28, SURFACE + (255,), FG, borda=EDGE + (255,)), 1050, alpha=clamp(k * 2))
    k = ap(2.6)
    if k > 0:
        centro(base, texto([("banzeirosurf.com · boletim de ondas de SC", MUTED)], 34, "Bold"), 1170, alpha=clamp(k * 2))
    centro(base, texto([("O mar não para.", ACCENT)], 52, "ExtraBold", -0.01), 1330, alpha=clamp(ap(3.4) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1630 + i * 50); centro(base, img, 1630 + i * 50)

CENAS_FN = {"mapa": cena_mapa, "perfil": cena_perfil, "swell": cena_swell, "frentes": cena_frentes,
            "camadas": cena_camadas, "comparativo": cena_comparativo, "forte": cena_forte,
            "desafio": cena_desafio, "cta": cena_cta}

def render_quadro(fi, hook, com_legenda, fundos=None):
    cenas = TL.cenas(hook)
    t = fi / FPS
    c = next(c for c in reversed(cenas) if c["inicio"] <= t + 1e-6)
    lt = t - c["inicio"]; cid = c["id"]
    base = FUNDO.copy()
    fb = (fundos or {}).get(cid)
    if fb is not None:
        q = fb.quadro()
        if q is not None:
            base.alpha_composite(q); base.alpha_composite(Image.new("RGBA", (W, H), BG + (205,)))
    if cid == "gancho": cena_gancho(base, lt, t, hook)
    else: CENAS_FN[cid](base, lt, t)
    if com_legenda:
        legenda(base, c["falas"], lt)
    flash = tremor = 0.0
    if cid == "gancho":
        k = (lt - TL.IMPACTO_GANCHO) * FPS
        if 0 <= k < 5: flash = 0.5 * (1 - k / 5)
        if 0 <= k < 10: tremor = 16 * (1 - k / 10)
        k = (lt - 2.9) * FPS
        if 0 <= k < 8: tremor = 10 * (1 - k / 8)
    elif cid == "frentes":
        k = (lt - 8.3) * FPS
        if 0 <= k < 8: tremor = 10 * (1 - k / 8)
    elif cid == "camadas":
        k = (lt - FIM_CAMADAS) * FPS
        if 0 <= k < 10: tremor = 12 * (1 - k / 10)
    elif cid == "comparativo":
        k = (lt - 4.9) * FPS
        if 0 <= k < 8: tremor = 8 * (1 - k / 8)
    if lt * FPS < 2 and cid != "gancho":
        flash = 0.1 * (1 - lt * FPS / 2)
    img = base.convert("RGB")
    if tremor:
        dx = int(tremor * math.sin(fi * 2.3)); dy = int(tremor * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    if flash:
        img = Image.blend(img, Image.new("RGB", (W, H), FG), flash)
    return img

def _trab(args):
    fi, hook, leg = args
    return render_quadro(fi, hook, leg).tobytes()

def capa(saida):
    base = FUNDO.copy()
    mapa = SIM.img.copy(); mapa.alpha_composite(frentes(60 + 9.0 * 165))
    mapa = mapa.crop((0, 150, MW_, 910))
    m = Image.new("L", mapa.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, mapa.width - 1, mapa.height - 1], radius=40, fill=255)
    mapa.putalpha(m)
    cola(base, mapa, 40, 790)
    centro(base, pilula("NAZARÉ · PORTUGAL", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 330)
    centro(base, texto([("Por que Nazaré", FG)], 112, "ExtraBold", -0.02), 470)
    centro(base, texto([("fica gigante?", ACCENT)], 112, "ExtraBold", -0.02), 590)
    centro(base, texto([("o segredo está no fundo do mar", MUTED)], 42, "SemiBold"), 700)
    centro(base, assinatura(44), 1640)
    base.convert("RGB").save(saida)
    print(saida)

def _encode(saida, frames_iter, nf, rotulo_):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    for i, b in enumerate(frames_iter):
        p.stdin.write(b)
        if i % 300 == 0: print(f"  {rotulo_}: quadro {i}/{nf}", file=sys.stderr)
    p.stdin.close(); p.wait()

def renderiza(hooks, com_legenda, saida_dir):
    os.makedirs(saida_dir, exist_ok=True)
    ng = int(round(TL.DUR_GANCHO * FPS)); nf = int(round(TL.duracao_total() * FPS))
    corpo = os.path.join(saida_dir, "_corpo.mp4")
    with Pool(os.cpu_count()) as pool:
        _encode(corpo, pool.imap(_trab, [(fi, TL.HOOK_PRINCIPAL, com_legenda) for fi in range(ng, nf)], chunksize=8), nf - ng, "corpo")
        for hook in hooks:
            gan = os.path.join(saida_dir, f"_gancho_{hook}.mp4")
            _encode(gan, pool.imap(_trab, [(fi, hook, com_legenda) for fi in range(ng)], chunksize=4), ng, f"gancho {hook}")
            lista = os.path.join(saida_dir, f"_lista_{hook}.txt")
            with open(lista, "w") as f: f.write(f"file '{gan}'\nfile '{corpo}'\n")
            so_video = os.path.join(saida_dir, f"_video_{hook}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", so_video], check=True)
            trilha = os.path.join(saida_dir, f"_audio_{hook}.wav")
            audio.monta(hook, trilha)
            final = os.path.join(saida_dir, f"banzeiro_nazare_gancho-{hook}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", so_video, "-i", trilha, "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
            with open(os.path.join(saida_dir, f"legendas_gancho-{hook}.srt"), "w") as f: f.write(TL.srt(hook))
            for x in (gan, lista, so_video, trilha): os.remove(x)
            print(final)
    os.remove(corpo)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gancho", default=TL.HOOK_PRINCIPAL, choices=list(TL.HOOKS))
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--legendas", action="store_true")
    ap.add_argument("--capa", action="store_true")
    ap.add_argument("--quadros", nargs="*", type=float)
    ap.add_argument("--saida", default=os.path.join(PASTA, "out"))
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    if a.capa:
        capa(os.path.join(a.saida, "capa_nazare.png")); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), a.gancho, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(list(TL.HOOKS) if a.todos else [a.gancho], a.legendas, a.saida)
