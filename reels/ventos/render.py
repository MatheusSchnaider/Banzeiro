"""Renderiza o Reels "Maral, terral e lateral" (1080x1920, 30 fps, 62,5 s).

Alterna corte lateral da onda (mar à esquerda, areia à direita, onda andando para a direita)
e vista de cima da praia. A mesma onda base muda só com o vento: maral (bate nas costas e
bagunça), terral (penteia a face e segura o lip; forte demais = spray), lateral (textura
cruzada e deriva) e lateral-terral. Regra do ângulo da praia (a praia gira, o vento fica),
veredito, litoral recortado, desafio da península (vento N → S: A maral, B lateral, C terral)
e CTA.

Uso:
    python3 render.py                 # gancho principal (A)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos (o corpo é renderizado uma vez só)
    python3 render.py --cena terral   # um estado isolado: gancho, regra, maral, terral, lateral,
                                      # veredito, litoral, desafio, cta
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 5 20  # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional: midia/locucao/<cena>.wav (gancho, regra, maral, ..., cta; gancho_B.wav ...).
"""
import argparse, math, os, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageChops

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site
TERRA = (56, 92, 96)     # mistura de SURFACE e LINE (terra/costão nos mapas)

def mistura(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

TERRA = mistura(BG, SURFACE, 0.6)

# ---------------------------------------------------------------------------
# utilidades de tela
# ---------------------------------------------------------------------------
def rotulo(txt, tam=30, cor=FG, fundo=BG2 + (215,), peso="ExtraBold"):
    t = texto([(txt, cor)], tam, peso, 0.02)
    img = Image.new("RGBA", (t.width + 24, t.height + 6), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=12, fill=fundo)
    img.alpha_composite(t, (12, 3))
    return img

def ponta_seta(d, x, y, ang, cor, ponta=20):
    d.polygon([(x + ponta * 0.5 * math.cos(ang), y + ponta * 0.5 * math.sin(ang)),
               (x - ponta * math.cos(ang - 0.55), y - ponta * math.sin(ang - 0.55)),
               (x - ponta * math.cos(ang + 0.55), y - ponta * math.sin(ang + 0.55))], fill=cor)

def seta(d, x0, y0, x1, y1, cor, larg=6, ponta=22):
    d.line([(x0, y0), (x1, y1)], fill=cor, width=larg)
    ponta_seta(d, x1, y1, math.atan2(y1 - y0, x1 - x0), cor, ponta)

def peca(base, lt, txt, y=175):
    centro(base, pilula(txt, 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), y, alpha=clamp(lt / 0.25))

def titulo(base, lt, txt, y=290, tam=84, cor=FG):
    partes = [(txt, cor)] if isinstance(txt, str) else txt
    ti = texto(partes, tam, "ExtraBold", -0.02)
    while ti.width > 1000: tam -= 4; ti = texto(partes, tam, "ExtraBold", -0.02)
    centro(base, ti, y, alpha=clamp(lt / 0.25), esc=0.92 + 0.08 * eback(lt / 0.3), dx=-50 * (1 - eo(lt / 0.3)))

def cartao(w, h, borda=LINE, fundo=BG2 + (228,), raio=30, larg=3):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, w - 1, h - 1], radius=raio, fill=fundo, outline=borda + (255,), width=larg)
    return img

def recorta(img, raio=30):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([3, 3, img.width - 4, img.height - 4], radius=raio - 3, fill=255)
    img.putalpha(ImageChops.darker(img.getchannel("A"), m))
    return img

_IC = {}
def icone(tipo, tam=120):
    k = (tipo, tam)
    if k in _IC: return _IC[k]
    def des(d, ss, _):
        s = tam * ss
        cor = ERRO if tipo == "x" else ACCENT
        d.ellipse([0, 0, s - 1, s - 1], fill=cor + (255,))
        lw = int(s * 0.11)
        if tipo == "x":
            for a in (1, -1):
                d.line([(s * 0.32, s * (0.5 - 0.18 * a)), (s * 0.68, s * (0.5 + 0.18 * a))], fill=ON_ACCENT + (255,), width=lw)
        else:
            d.line([(s * 0.27, s * 0.52), (s * 0.44, s * 0.68), (s * 0.74, s * 0.34)], fill=ON_ACCENT + (255,), width=lw, joint="curve")
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def carimbo(base, lt, st, tipo, cx, cy, tam=100):
    k = (lt - st) / 0.25
    if k > 0: centro(base, icone(tipo, tam), cy, alpha=clamp(k * 2), esc=1.5 - 0.5 * eback(k), cx=cx)

def selo(base, lt, st, txt, y, cor=ACCENT, cor_txt=ON_ACCENT):
    k = (lt - st) / 0.3
    if k > 0: centro(base, rotulo(txt, 38, cor_txt, cor + (255,)), y, alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))

# ---------------------------------------------------------------------------
# corte lateral da onda (mar à esquerda, areia à direita; a onda anda para a direita)
# ---------------------------------------------------------------------------
PERFIL = {   # A = altura, wf = largura da face (menor = mais em pé), chop = mar mexido
    "base": dict(A=160, wf=100, chop=0.0), "maral": dict(A=138, wf=128, chop=1.0),
    "terral": dict(A=175, wf=66, chop=0.0), "terral_forte": dict(A=170, wf=64, chop=0.15),
    "lateral": dict(A=158, wf=92, chop=0.45), "lateral_terral": dict(A=168, wf=74, chop=0.1),
}

def onda_lado(w, h, t, modo, vento=1.0, rotulos=True):
    """painel w x h com a onda em corte; vento: 0..1 (intensidade das setas)."""
    s = w / 1000
    img = cartao(w, h); d = ImageDraw.Draw(img)
    P = PERFIL[modo]
    yw = h * 0.64
    xc = w * 0.47 + 14 * s * math.sin(t * 0.7)
    A, wb, wf = P["A"] * s, 220 * s, P["wf"] * s

    def y_sup(x):
        g = math.exp(-((x - xc) / (wb if x < xc else wf)) ** 2)
        y = yw - A * g
        if P["chop"]:
            y += P["chop"] * s * (6 * math.sin(x / (13 * s) - t * 9) + 4 * math.sin(x / (8 * s) + t * 7.3))
        return y

    xs = list(range(-6, w + 7, 5))
    sup = [(x, y_sup(x)) for x in xs]
    agua = Image.new("RGBA", (w, h), (0, 0, 0, 0)); da = ImageDraw.Draw(agua)
    da.polygon(sup + [(w + 6, h), (-6, h)], fill=TEAL + (225,))
    gr = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dg = ImageDraw.Draw(gr)
    for y in range(int(yw - A), h, 6):
        dg.rectangle([0, y, w, y + 6], fill=BG2 + (int(min(120, max(0, y - yw) * 0.45)),))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon(sup + [(w + 6, h), (-6, h)], fill=255)
    gr.putalpha(ImageChops.darker(gr.getchannel("A"), m)); agua.alpha_composite(gr)
    if modo in ("terral", "lateral_terral"):   # face lisa: brilho
        br = Image.new("RGBA", (w, h), (0, 0, 0, 0)); db = ImageDraw.Draw(br)
        db.line([(x, y_sup(x) + 18 * s) for x in range(int(xc + 6 * s), int(xc + 110 * s), 4)], fill=FG + (70,), width=int(10 * s))
        agua.alpha_composite(br)
    # fundo de areia e praia à direita
    fundo = [(x, h - 24 * s if x < w * 0.42 else h - 24 * s - (x - w * 0.42) * ((h - 24 * s) - (yw - 46 * s)) / (w * 0.5)) for x in range(-6, w + 7, 10)]
    fundo = [(x, max(y, yw - 46 * s)) for x, y in fundo]
    agua_img = recorta(agua); img.alpha_composite(agua_img)
    ar = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dar = ImageDraw.Draw(ar)
    dar.polygon(fundo + [(w + 6, h + 6), (-6, h + 6)], fill=CREAM + (255,))
    dar.line(fundo, fill=EDGE + (255,), width=3)
    img.alpha_composite(recorta(ar))
    d.line([(x, y) for x, y in sup if 4 < x < w - 4 and x < w * 0.9], fill=FG + (255,), width=max(2, int(5 * s)), joint="curve")
    yc = y_sup(xc)
    if modo in ("terral", "terral_forte", "lateral_terral"):   # lip segurado no alto
        labio = [(xc - 6 * s, yc + 2 * s), (xc + 36 * s, yc - 6 * s), (xc + 72 * s, yc + 14 * s), (xc + 88 * s, yc + 50 * s)]
        d.line(labio, fill=TEAL + (255,), width=int(26 * s), joint="curve")
        d.line(labio, fill=FG + (255,), width=max(2, int(5 * s)), joint="curve")
    if modo == "maral":   # crista desmanchando cedo + carneirinhos
        for i in range(16):
            x = xc - 10 * s + i * 13 * s
            yy = y_sup(x) - 6 * s + 5 * s * math.sin(t * 11 + i)
            r = (5 + (i * 7) % 6) * s
            d.ellipse([x - r, yy - r, x + r, yy + r], fill=FG + (int(230 - 9 * i),))
        for j in range(9):
            x = (j * 117 + t * 60 * s) % w
            if abs(x - xc) < 120 * s or x > w * 0.85: continue
            yy = y_sup(x)
            d.line([(x - 10 * s, yy - 2), (x + 10 * s, yy - 5)], fill=FG + (200,), width=max(2, int(4 * s)))
    if modo in ("lateral", "lateral_terral"):   # textura cruzada
        for j in range(30):
            x = 20 * s + (j * 37 * s + t * 10 * s) % (w * 0.82)
            yy = y_sup(x) + (10 + (j % 4) * 14) * s
            d.line([(x - 8 * s, yy + 6 * s), (x + 8 * s, yy - 6 * s)], fill=FG + (90,), width=2)
    # spray do terral (para trás, pro mar)
    if modo in ("terral", "terral_forte", "lateral_terral"):
        n, alc = (44, 300) if modo == "terral_forte" else (10, 110)
        for k in range(n):
            f = (t * (1.8 if modo == "terral_forte" else 1.2) + k / n) % 1
            x = xc + 30 * s - alc * s * f; y = yc - 4 * s - (70 if modo == "terral_forte" else 40) * s * f + 25 * s * f * f
            r = (3 + (k % 3)) * s * (1.4 if modo == "terral_forte" else 1)
            d.ellipse([x - r, y - r, x + r, y + r], fill=FG + (int(230 * (1 - f)),))
    # vento
    if vento > 0.01:
        if modo in ("lateral",):
            for k in range(14):   # vento cruzando a tela (paralelo à areia): símbolos ⊙
                x = 70 * s + (k % 7) * 130 * s; y = 70 * s + (k // 7) * 90 * s
                ph = (t * 1.6 + k * 0.23) % 1
                r = 16 * s * (0.7 + 0.3 * math.sin(ph * math.pi))
                al = int(220 * vento * math.sin(ph * math.pi))
                d.ellipse([x - r, y - r, x + r, y + r], outline=FG + (al,), width=max(2, int(4 * s)))
                d.ellipse([x - 4 * s, y - 4 * s, x + 4 * s, y + 4 * s], fill=FG + (al,))
        else:
            dirx = 1 if modo == "maral" else -1
            fortes = modo == "terral_forte"
            for k in range(10 if not fortes else 14):
                f = (t * (0.55 if not fortes else 0.95) + k * 0.137) % 1
                y = (50 + (k * 53) % int(max(60, (yw - A - 70 * s) / s))) * s
                comp = (110 if not fortes else 150) * s
                x0 = -comp + (w + comp) * f if dirx > 0 else w + comp - (w + comp) * f
                al = int(230 * vento * math.sin(math.pi * f))
                xa, xb = (x0, x0 + comp) if dirx > 0 else (x0, x0 - comp)
                yb = y + (8 * s if modo == "lateral_terral" else 0)
                seta(d, xa, y, xb, yb, FG + (al,), max(2, int((4 if not fortes else 6) * s)), int(20 * s))
    if rotulos:
        img.alpha_composite(texto([("MAR", MUTED)], int(24 * max(s, 0.7)), "ExtraBold", 0.12), (int(24 * s), int(h - 50 * s)))
        ta = texto([("AREIA", BG)], int(24 * max(s, 0.7)), "ExtraBold", 0.12); img.alpha_composite(ta, (int(w - ta.width - 26 * s), int(yw - 40 * s)))
    return img, (xc, yc, yw)

# ---------------------------------------------------------------------------
# vista de cima da praia (areia em cima, mar embaixo; ondas sobem para a areia)
# ---------------------------------------------------------------------------
def praia_cima(w, h, t, modo, deriva=0.0):
    img = cartao(w, h); d = ImageDraw.Draw(img)
    mar = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dm = ImageDraw.Draw(mar)
    ya = int(h * 0.2)
    for y in range(ya, h, 4):
        dm.rectangle([0, y, w, y + 4], fill=mistura(TEAL, BG2, (y - ya) / (h - ya)) + (255,))
    dm.rectangle([0, 0, w, ya], fill=CREAM + (255,))
    for k in range(5):   # linhas de onda
        y = ya + 40 + ((k * 130 - t * 55) % 650)
        if y > h - 10: continue
        mex = {"maral": 1.0, "terral": 0.0, "lateral": 0.4}[modo]
        pts = [(x, y + mex * (9 * math.sin(x / 23 + t * 6 + k) + 6 * math.sin(x / 11 - t * 8))) for x in range(0, w + 1, 8)]
        dm.line(pts, fill=FG + (int(120 + 100 * (1 - (y - ya) / (h - ya))),), width=5 if modo == "terral" else 4)
        if modo == "lateral":
            for x in range(20, w, 60):
                dm.line([(x, y + 14), (x + 18, y + 2)], fill=FG + (90,), width=2)
    for x in range(0, w, 6):   # espuma na beira
        dm.ellipse([x - 4, ya - 2 + 5 * math.sin(x / 17 + t * 3), x + 4, ya + 10 + 5 * math.sin(x / 17 + t * 3)], fill=FG + (200,))
    mar.alpha_composite(texto([("AREIA", BG)], 26, "ExtraBold", 0.12), (24, 18))
    mar.alpha_composite(texto([("MAR", MUTED)], 26, "ExtraBold", 0.12), (24, h - 50))
    img.alpha_composite(recorta(mar)); d = ImageDraw.Draw(img)
    ang = {"maral": -90, "terral": 90, "lateral": 0}[modo]
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a)
    for k in range(12):   # setas de vento
        f = (t * 0.6 + k * 0.29) % 1
        cx = 120 + (k % 4) * 250; cy = ya + 110 + (k // 4) * 160
        x = cx + ux * 140 * (f - 0.5); y = cy + uy * 140 * (f - 0.5)
        al = int(230 * math.sin(math.pi * f))
        seta(d, x - ux * 50, y - uy * 50, x + ux * 50, y + uy * 50, FG + (al,), 6, 24)
    if modo == "lateral":   # pico, surfista derivando e correnteza
        px = w * 0.3; py = ya + 230
        d.line([(px, ya + 10), (px, py - 40)], fill=ACCENT + (180,), width=3)
        img.alpha_composite(rotulo("PICO", 22, ON_ACCENT, ACCENT + (255,)), (int(px - 34), int(ya + 14)))
        sx = px + deriva * 420
        d.ellipse([px - 16, py - 16, px + 16, py + 16], outline=ACCENT + (200,), width=3)
        d.ellipse([sx - 14, py - 14, sx + 14, py + 14], fill=ACCENT + (255,), outline=FG + (255,), width=3)
        if deriva > 0.05:
            seta(d, px + 24, py + 40, sx + 10, py + 40, INFO + (255,), 6, 22)
            img.alpha_composite(rotulo("correnteza lateral", 24, ON_ACCENT, INFO + (255,)), (int(px + 20), int(py + 60)))
    return img

# ---------------------------------------------------------------------------
# barras comparativas
# ---------------------------------------------------------------------------
BARRAS = {"maral": (0.2, 0.4, 0.4), "terral": (0.9, 0.75, 0.15), "lateral": (0.55, 0.65, 0.85)}

def cartao_barras(vals, ant, u):
    img = cartao(1000, 230); d = ImageDraw.Draw(img)
    k = u * u * (3 - 2 * u)
    for i, (nm, cor) in enumerate([("ORGANIZAÇÃO DA ONDA", ACCENT), ("FACILIDADE NO DROP", INFO), ("CORRENTEZA LATERAL", BAR)]):
        y = 28 + i * 66
        img.alpha_composite(texto([(nm, FG)], 26, "ExtraBold", 0.06), (30, y))
        x0 = 420
        d.rounded_rectangle([x0, y + 2, 970, y + 30], radius=14, fill=BG + (255,), outline=LINE + (255,), width=2)
        v = ant[i] + (vals[i] - ant[i]) * k
        if v > 0.02: d.rounded_rectangle([x0 + 3, y + 5, x0 + 3 + (544) * v, y + 27], radius=11, fill=cor + (255,))
    return img

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
PX, PY, PW, PH = 40, 420, 1000, 700

def cena_gancho(base, lt, t, hook):
    for j, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [250, 345, 470])):
        st = 0.05 + j * 0.25; v = (lt - st) / 0.25
        if v <= 0: continue
        tam = 112 if dest else 80
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if dest else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(v * 2), esc=(1.3 - 0.3 * eback(v)) if dest else (0.9 + 0.1 * eback(v)))
    k = eo((lt - 0.15) / 0.35)
    if k > 0:
        c = cartao(700, 110, ACCENT, SURFACE + (240,))
        c.alpha_composite(texto([("PREVISÃO", MUTED)], 24, "ExtraBold", 0.12), (30, 16))
        c.alpha_composite(texto([("Vento TERRAL", FG)], 46, "ExtraBold"), (30, 44))
        c.alpha_composite(icone("check", 70), (600, 20))
        cola(base, c, 190, 560, k)
    pn, _ = onda_lado(PW, 640, t, "terral_forte" if lt > 1.2 else "terral", vento=1.0)
    cola(base, pn, PX, 720, clamp((lt - 0.2) / 0.3))
    if lt > 1.5:
        kk = (lt - 1.5) / 0.25
        centro(base, rotulo("nem sempre salva", 40, ON_ACCENT, ERRO + (255,)), 720 + 120, alpha=clamp(kk * 2), esc=1.4 - 0.4 * eback(kk), cx=640)

def cena_regra(base, lt, t):
    peca(base, lt, "REGRA DE OURO")
    titulo(base, lt, [("O vento fica. ", FG), ("A praia gira.", ACCENT)], y=290, tam=74)
    # rotação em paradas: maral → lateral → terral → lateral
    seg = 1.15; i = int(lt / seg); u = clamp((lt - i * seg - 0.65) / 0.45)
    th = 180 + 90 * (min(i, 3) + (u * u * (3 - 2 * u) if i < 3 else 0))
    S = 760
    disco = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dd = ImageDraw.Draw(disco)
    dd.rectangle([0, 0, S, S // 2], fill=CREAM + (255,))
    for y in range(S // 2, S, 4): dd.rectangle([0, y, S, y + 4], fill=mistura(TEAL, BG2, (y - S / 2) / (S / 2)) + (255,))
    for k in range(4):
        y = S // 2 + 50 + ((k * 90 - t * 40) % 360)
        dd.line([(0, y), (S, y)], fill=FG + (150,), width=4)
    for x in range(0, S, 6):
        dd.ellipse([x - 4, S // 2 - 4, x + 4, S // 2 + 8], fill=FG + (210,))
    disco.alpha_composite(texto([("AREIA", BG)], 34, "ExtraBold", 0.14), (S // 2 - 70, S // 2 - 120))
    disco.alpha_composite(texto([("MAR", FG)], 34, "ExtraBold", 0.14), (S // 2 - 45, S // 2 + 80))
    rot = disco.rotate(th, resample=Image.BICUBIC)
    m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).ellipse([0, 0, S - 1, S - 1], fill=255)
    rot.putalpha(ImageChops.darker(rot.getchannel("A"), m))
    cx, cy = 540, 870
    cola(base, rot, cx - S / 2, cy - S / 2, clamp(lt / 0.3))
    d = ImageDraw.Draw(base)
    d.ellipse([cx - S / 2, cy - S / 2, cx + S / 2, cy + S / 2], outline=LINE + (255,), width=4)
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(cam)
    for k in range(9):   # vento fixo de norte (setas para baixo)
        f = (t * 0.7 + k * 0.31) % 1
        x = 260 + (k % 3) * 280; y = cy - 300 + (k // 3) * 220 + 120 * (f - 0.5)
        al = int(235 * math.sin(math.pi * f))
        seta(dc, x, y - 55, x, y + 55, ACCENT + (al,), 8, 30)
    base.alpha_composite(cam)
    # classificação: normal para o mar gira com a praia; vento soprando para baixo
    n_y = math.cos(math.radians(th))
    nome, cor = ("TERRAL", ACCENT) if n_y > 0.7 else (("MARAL", ERRO) if n_y < -0.7 else ("LATERAL", BAR))
    centro(base, pilula(nome, 56, cor + (255,), ON_ACCENT, padx=34, pady=16), 1340, alpha=clamp(lt / 0.3))
    centro(base, rotulo("vento de NORTE fixo  ↓", 28, ON_ACCENT, ACCENT + (255,)), 470, alpha=clamp((lt - 0.2) / 0.3))

def cabeca_vento(base, lt, i, nome, sub):
    peca(base, lt, f"{i + 1}/3 · VENTO")
    titulo(base, lt, nome, y=275, tam=110, cor=ACCENT)
    centro(base, texto([(sub, MUTED)], 40, "SemiBold"), 362, alpha=clamp((lt - 0.15) / 0.3))

def barras(base, lt, nome):
    i = TL.VENTOS.index(nome)
    ant = BARRAS[TL.VENTOS[i - 1]] if i > 0 else (0, 0, 0)
    cola(base, cartao_barras(BARRAS[nome], ant, clamp((lt - 0.4) / 0.8)), 40, 1250, clamp((lt - 0.3) / 0.3))

def troca(lt, t_troca, dur=0.3):
    return clamp((lt - t_troca) / dur)

def cena_maral(base, lt, t):
    cabeca_vento(base, lt, 0, "MARAL", "do mar → pra terra")
    k = troca(lt, 4.2)
    if k < 1:
        pn, (xc, yc, yw) = onda_lado(PW, PH, t, "maral")
        cola(base, pn, PX, PY, (1 - k) * clamp(lt / 0.3))
        if lt > 1.0:
            a = clamp((lt - 1.0) / 0.3) * (1 - k)
            cola(base, rotulo("vento nas costas da onda", 26, FG), PX + 40, PY + 30, a)
            cola(base, rotulo("crista desmancha cedo", 26, ON_ACCENT, ERRO + (255,)), PX + xc - 40, PY + yc - 90, clamp((lt - 2.2) / 0.3) * (1 - k))
            cola(base, rotulo("chop: mar mexido", 26, FG), PX + 40, PY + PH - 100, clamp((lt - 2.8) / 0.3) * (1 - k))
    if k > 0:
        cola(base, praia_cima(PW, PH, t, "maral"), PX, PY, k)
        cola(base, rotulo("vista de cima: vento entrando do mar", 26, FG), PX + 30, PY + PH - 110, k)
    selo(base, lt, 1.2, "Empurra e bagunça a onda.", 1180, ERRO)
    barras(base, lt, "maral")
    carimbo(base, lt, 3.6, "x", 950, 400, 90)

def cena_terral(base, lt, t):
    cabeca_vento(base, lt, 1, "TERRAL", "da terra → pro mar")
    k = troca(lt, 4.4)
    if k < 1:
        pn, (xc, yc, yw) = onda_lado(PW, PH, t, "terral")
        cola(base, pn, PX, PY, (1 - k) * clamp(lt / 0.3))
        if lt > 1.0:
            a = clamp((lt - 1.0) / 0.3) * (1 - k)
            cola(base, rotulo("vento de frente na face", 26, FG), PX + PW - 380, PY + 30, a)
            cola(base, rotulo("segura o lip no alto", 26, ON_ACCENT, ACCENT + (255,)), PX + xc + 60, PY + yc - 80, clamp((lt - 2.0) / 0.3) * (1 - k))
            cola(base, rotulo("face lisa e aberta", 26, FG), PX + xc + 120, PY + yc + 70, clamp((lt - 2.6) / 0.3) * (1 - k))
        selo(base, lt, 1.2, "Penteia e segura a onda.", 1180)
    if k > 0:   # micro-alerta: fraco/moderado × forte demais
        for j, (modo, tit, sub, cor, tipo) in enumerate([("terral", "FRACO / MODERADO", "= sonho", ACCENT, "check"),
                                                          ("terral_forte", "FORTE DEMAIS", "= spray no rosto", ERRO, "x")]):
            pn, _ = onda_lado(490, PH, t, modo, rotulos=False)
            pn.alpha_composite(pilula(tit, 24, cor + (255,), ON_ACCENT, padx=14, pady=8), (18, 18))
            tl = texto([(sub, FG)], 34, "ExtraBold"); pn.alpha_composite(tl, (20, 74))
            cola(base, pn, PX + j * 510, PY, k)
            carimbo(base, lt, 4.7 + 0.4 * j, tipo, PX + j * 510 + 430, PY + 90, 70)
        selo(base, lt, 4.8, "Forte demais: segura você na remada.", 1180, ERRO)
    barras(base, lt, "terral")

def cena_lateral(base, lt, t):
    cabeca_vento(base, lt, 2, "LATERAL", "paralelo à areia")
    k = troca(lt, 4.6)
    if k < 1:
        cola(base, praia_cima(PW, PH, t, "lateral", deriva=eo((lt - 1.2) / 2.6)), PX, PY, (1 - k) * clamp(lt / 0.3))
        selo(base, lt, 1.0, "Textura cruzada + deriva do pico", 1180, BAR)
    if k > 0:
        pn, (xc, yc, yw) = onda_lado(PW, PH, t, "lateral_terral")
        cola(base, pn, PX, PY, k)
        cola(base, rotulo("lateral-terral: vento de lado, saindo da terra", 26, FG), PX + 30, PY + 30, k)
        cola(base, rotulo("parede segura, sem spray na cara", 26, ON_ACCENT, ACCENT + (255,)), PX + 220, PY + yc - 90, clamp((lt - 5.6) / 0.3))
        selo(base, lt, 5.2, "O plano B mais subestimado", 1180)
    barras(base, lt, "lateral")

VEREDITO = [(0.3, "1", "IDEAL", "Mar liso ou terral fraco a moderado", "clássico do amanhecer", ACCENT),
            (2.3, "2", "SALVA MUITA QUEDA", "Lateral fraco / lateral-terral", "ainda tem parede e menos briga no drop", INFO),
            (3.8, "3", "O QUE MAIS ATRAPALHA", "Maral forte · terral forte demais", "bagunça a onda · segura na remada", ERRO)]

def cena_veredito(base, lt, t):
    peca(base, lt, "VEREDITO")
    titulo(base, lt, [("Qual vento ", FG), ("salva o surf?", ACCENT)], y=290, tam=80)
    for j, (st, n, cab, tit, sub, cor) in enumerate(VEREDITO):
        k = (lt - st) / 0.3
        if k <= 0: continue
        c = cartao(1000, 240, cor, SURFACE + (235,), larg=4)
        dc = ImageDraw.Draw(c)
        dc.ellipse([30, 70, 130, 170], fill=cor + (255,))
        tn = texto([(n, ON_ACCENT)], 64, "ExtraBold"); c.alpha_composite(tn, (80 - tn.width // 2, 82))
        c.alpha_composite(texto([(cab, cor)], 28, "ExtraBold", 0.1), (164, 38))
        tt = texto([(tit, FG)], 44, "ExtraBold", -0.01)
        if tt.width > 800: tt = texto([(tit, FG)], 38, "ExtraBold", -0.01)
        c.alpha_composite(tt, (164, 82))
        c.alpha_composite(texto([(sub, MUTED)], 30, "SemiBold"), (166, 158))
        cola(base, c, 40 + (1 - eo(k)) * 300, 420 + j * 270, clamp(k * 2))
    k = (lt - 5.0) / 0.3
    if k > 0:
        centro(base, texto([("O segredo é", FG)], 46, "ExtraBold"), 1270, alpha=clamp(k * 2))
        partes = [("direção", ACCENT), (" + ", MUTED), ("intensidade", INFO), (" + ", MUTED), ("canto da praia", BAR)]
        centro(base, texto(partes, 50, "ExtraBold", -0.01), 1340, alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))

# litoral recortado: vento de SUL (soprando para o norte); terra a oeste, dois costões
TERRA_LIT = [(0, 0), (620, 0), (650, 130), (610, 230), (420, 252), (290, 282), (226, 340), (220, 440), (250, 520),
             (600, 556), (700, 600), (722, 700), (650, 770), (400, 790), (380, 900), (0, 900)]
PRAIAS_LIT = [("MARAL", ERRO, [(590, 236), (440, 252)], (450, 304), "aberta pro sul"),
              ("LATERAL", BAR, [(234, 345), (230, 450)], (330, 392), "virada pro leste"),
              ("TERRAL", ACCENT, [(290, 524), (590, 554)], (450, 470), "atrás do costão")]

def mapa_costa(w, h, terra, t, vento_ang, praias, n_setas=12):
    img = cartao(w, h); cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for y in range(0, h, 4): d.rectangle([0, y, w, y + 4], fill=mistura(TEAL, BG2, y / h * 0.3) + (255,))
    d.polygon(terra, fill=TERRA + (255,))
    for yy in range(0, h, 26):   # hachura discreta na terra
        d.line([(0, yy), (w, yy + 60)], fill=BG + (60,), width=2)
    sea = Image.new("L", (w, h), 255); ImageDraw.Draw(sea).polygon(terra, fill=0)
    agua = Image.new("RGBA", (w, h), (0, 0, 0, 0)); da = ImageDraw.Draw(agua)
    for y in range(0, h, 4): da.rectangle([0, y, w, y + 4], fill=mistura(TEAL, BG2, y / h * 0.3) + (255,))
    agua.putalpha(sea); cam.alpha_composite(agua); d = ImageDraw.Draw(cam)
    d.line(terra + terra[:1], fill=EDGE + (255,), width=4)
    for seg in praias: d.line(seg, fill=CREAM + (255,), width=20, joint="curve")
    img.alpha_composite(recorta(cam)); d = ImageDraw.Draw(img)
    a = math.radians(vento_ang); ux, uy = math.cos(a), math.sin(a)
    for k in range(n_setas):
        f = (t * 0.55 + k * 0.23) % 1
        cx = 140 + (k % 4) * 240; cy = 110 + (k // 4) * (h - 200) / max(1, (n_setas // 4 - 1))
        x = cx + ux * 150 * (f - 0.5); y = cy + uy * 150 * (f - 0.5)
        al = int(210 * math.sin(math.pi * f))
        seta(d, x - ux * 50, y - uy * 50, x + ux * 50, y + uy * 50, FG + (al,), 6, 24)
    return img

def bussola(base, x, y, txt, ang_vento, alpha=1.0):
    cam = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.ellipse([20, 20, 200, 200], fill=BG2 + (230,), outline=LINE + (255,), width=3)
    tn = texto([("N", FG)], 30, "ExtraBold"); cam.alpha_composite(tn, (110 - tn.width // 2, 26))
    a = math.radians(ang_vento)
    seta(d, 110 - 55 * math.cos(a), 118 - 55 * math.sin(a), 110 + 55 * math.cos(a), 118 + 55 * math.sin(a), ACCENT + (255,), 8, 30)
    cola(base, cam, x, y, alpha)
    centro(base, rotulo(txt, 22, ON_ACCENT, ACCENT + (255,)), y + 238, cx=x + 110, alpha=alpha)

def cena_litoral(base, lt, t):
    peca(base, lt, "DICA RELÂMPAGO")
    titulo(base, lt, "Litoral recortado", y=290, tam=86)
    mp = mapa_costa(1000, 900, TERRA_LIT, t, -90, [p[2] for p in PRAIAS_LIT])
    mp.alpha_composite(texto([("TERRA", MUTED)], 26, "ExtraBold", 0.14), (60, 440))
    mp.alpha_composite(texto([("MAR", FG)], 26, "ExtraBold", 0.14), (840, 760))
    cola(base, mp, 40, 400, clamp(lt / 0.3))
    for j, (nome, cor, seg, (lx, ly), dica) in enumerate(PRAIAS_LIT):
        k = (lt - 1.0 - 0.7 * j) / 0.3
        if k <= 0: continue
        centro(base, pilula(nome, 30, cor + (255,), ON_ACCENT, padx=18, pady=9), 400 + ly, cx=40 + lx + 60, alpha=clamp(k * 2), esc=1.3 - 0.3 * eback(k))
        centro(base, texto([(dica, FG)], 22, "Bold"), 400 + ly + 40, cx=40 + lx + 60, alpha=clamp(k * 2))
    bussola(base, 800, 420, "vento de SUL", -90, clamp((lt - 0.3) / 0.3))
    k = (lt - 3.4) / 0.3
    if k > 0:
        centro(base, rotulo("Mesmo vento, ondas totalmente diferentes.", 36, ON_ACCENT, FG + (255,)), 1340, alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))
    centro(base, texto([("esquema de praias vizinhas com costão", MUTED)], 24, "SemiBold", 0.04), 1410, alpha=clamp(lt / 0.3) * 0.85)

# desafio da península: vento de NORTE soprando para o sul
TERRA_PEN = [(0, 0), (170, 0), (170, 380), (700, 380), (760, 420), (792, 540), (760, 660), (700, 700), (170, 700), (170, 1000), (0, 1000)]
PRAIAS_PEN = {"A": ([(300, 386), (620, 386)], (460, 320), "A = MARAL", ERRO, "face norte"),
              "B": ([(786, 480), (786, 600)], (870, 540), "B = LATERAL", BAR, "face leste"),
              "C": ([(300, 694), (620, 694)], (460, 760), "C = TERRAL", ACCENT, "face sul")}

def cena_desafio(base, lt, t):
    peca(base, lt, "DESAFIO DA PENÍNSULA")
    titulo(base, lt, "Vento de norte:", y=280, tam=78)
    titulo(base, max(0, lt - 0.1), [("onde tá o terral?", ACCENT)], y=365, tam=78)
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    oy = 420
    mp = mapa_costa(1000, 1000, TERRA_PEN, t, 90, [p[0] for p in PRAIAS_PEN.values()], n_setas=16)
    mp.alpha_composite(texto([("TERRA", MUTED)], 26, "ExtraBold", 0.14), (30, 520))
    mp.alpha_composite(texto([("MAR", FG)], 26, "ExtraBold", 0.14), (460, 140))
    mp.alpha_composite(texto([("MAR", FG)], 26, "ExtraBold", 0.14), (460, 900))
    cola(base, mp, 40, oy, clamp(lt / 0.3))
    bussola(base, 800, oy + 20, "vento N → S", 90, clamp((lt - 0.3) / 0.3))
    for j, (letra, (seg, (x, y), rot, cor, face)) in enumerate(PRAIAS_PEN.items()):
        k = (lt - 0.8 - 0.25 * j) / 0.3
        if k <= 0: continue
        certo = letra == "C"
        cc = Image.new("RGBA", (100, 100), (0, 0, 0, 0)); dc = ImageDraw.Draw(cc)
        fundo_c = (cor if rev else FG)
        dc.ellipse([4, 4, 95, 95], fill=fundo_c + (255,), outline=BG + (255,), width=4)
        tl = texto([(letra, ON_ACCENT)], 54, "ExtraBold"); cc.alpha_composite(tl, (50 - tl.width // 2, 12))
        esc = (1.25 + 0.06 * math.sin(t * 6)) if (rev and certo) else 1.0
        cola(base, cc, 40 + x - 50, oy + y - 50, clamp(k * 2) * (1 if not rev or certo else 0.8), esc)
        if not rev:
            centro(base, rotulo(face, 22, FG), oy + y + (68 if letra != "A" else -70), cx=40 + x, alpha=clamp(k * 2))
        else:
            kk = (lt - a1 - 0.25 * (0 if certo else 1)) / 0.3
            dy = {"A": -78, "B": 82, "C": 82}[letra]
            centro(base, pilula(rot, 30, cor + (255,), ON_ACCENT, padx=18, pady=10), oy + y + dy, cx=40 + x - (40 if letra == "B" else 0),
                   alpha=clamp(kk * 2), esc=(1.3 - 0.3 * eback(kk)))
    if rev:
        carimbo(base, lt, a1, "check", 40 + 460 + 90, oy + 760, 70)
    if a0 <= lt < a1:
        n = 3 - int(lt - a0); u = (lt - a0) % 1
        cam = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([8, 8, 252, 252], fill=BG2 + (240,), outline=LINE + (255,), width=10)
        d.arc([8, 8, 252, 252], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=10)
        ti = texto([(str(n), FG)], 130, "ExtraBold"); cam.alpha_composite(ti, ((260 - ti.width) // 2, (260 - ti.height) // 2 - 8))
        centro(base, cam, oy + 870, cx=860, esc=1.1 - 0.1 * eo(u / 0.25))
        centro(base, rotulo("Crava nos comentários!", 34, ON_ACCENT, ACCENT + (255,)), oy + 1050)
    if rev:
        centro(base, rotulo("C: o vento sai da terra pro mar", 34, ON_ACCENT, ACCENT + (255,)), oy + 1050, alpha=clamp((lt - a1 - 0.5) / 0.3))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(60), 240, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto("Salva esse vídeo", 80, "ExtraBold", -0.02), 400, alpha=clamp(ap(0.25) * 2))
    centro(base, texto([("pra não desistir da queda", ACCENT)], 54, "ExtraBold", -0.02), 488, alpha=clamp(ap(0.4) * 2))
    centro(base, texto([("só pelo nome do vento.", ACCENT)], 54, "ExtraBold", -0.02), 552, alpha=clamp(ap(0.5) * 2))
    k = ap(3.5)
    if k > 0:
        centro(base, texto([("Qual vento mais aparece no seu pico?", FG)], 44, "ExtraBold", -0.01), 680, alpha=clamp(k * 2))
        for j, (nm, cor, cx) in enumerate([("MARAL", ERRO, 230), ("TERRAL", ACCENT, 540), ("LATERAL", BAR, 850)]):
            centro(base, pilula(nm, 34, cor + (255,), ON_ACCENT, padx=24, pady=14), 770, cx=cx,
                   alpha=clamp((k - 0.25 * j) * 2), esc=0.8 + 0.2 * eback(k - 0.25 * j))
        centro(base, texto([("comenta aí", MUTED)], 32, "Bold"), 845, alpha=clamp((k - 0.8) * 2))
    k = ap(5.4)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 42, FG + (255,), ON_ACCENT, padx=40, pady=20), 970, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("pra ler o mar antes de sair de casa", MUTED)], 32, "SemiBold"), 1055, alpha=clamp((k - 0.3) * 2))
    pn, _ = onda_lado(1000, 330, t, "terral", vento=0.6, rotulos=False)
    cola(base, pn, 40, 1130, clamp(lt / 0.4))
    centro(base, texto([("O mar não para.", ACCENT)], 46, "ExtraBold", -0.01), 1530, alpha=clamp(ap(6.6) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1620 + i * 50); centro(base, img, 1620 + i * 50)

CENAS_FN = {"regra": cena_regra, "maral": cena_maral, "terral": cena_terral, "lateral": cena_lateral,
            "veredito": cena_veredito, "litoral": cena_litoral, "desafio": cena_desafio, "cta": cena_cta}

def render_quadro(fi, hook, com_legenda):
    cenas = TL.cenas(hook)
    t = fi / FPS
    c = next(c for c in reversed(cenas) if c["inicio"] <= t + 1e-6)
    lt = t - c["inicio"]; cid = c["id"]
    base = FUNDO.copy()
    if cid == "gancho": cena_gancho(base, lt, t, hook)
    else: CENAS_FN[cid](base, lt, t)
    if com_legenda: legenda(base, c["falas"], lt)
    img = base.convert("RGB")
    if lt * FPS < 2 and cid != "gancho":
        img = Image.blend(img, Image.new("RGB", (W, H), FG), 0.1 * (1 - lt * FPS / 2))
    if cid == "gancho" and 0 <= (lt - 0.55) * FPS < 7:
        k = 1 - (lt - 0.55) * FPS / 7; dx = int(9 * k * math.sin(fi * 2.3)); dy = int(9 * k * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    return img

def _trab(args):
    fi, hook, leg = args
    return render_quadro(fi, hook, leg).tobytes()

def capa(saida):
    base = FUNDO.copy()
    for j, (modo, nome, cor) in enumerate([("maral", "MARAL", ERRO), ("terral", "TERRAL", ACCENT), ("lateral_terral", "LATERAL", BAR)]):
        pn, _ = onda_lado(1000, 300, 0.8, modo, rotulos=False)
        pn.alpha_composite(pilula(nome, 30, cor + (255,), ON_ACCENT, padx=18, pady=10), (24, 20))
        cola(base, pn, 40, 720 + j * 320)
    centro(base, pilula("VENTO NA PREVISÃO", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 330)
    centro(base, texto("Maral, terral", 104, "ExtraBold", -0.02), 470)
    centro(base, texto([("ou lateral?", ACCENT)], 104, "ExtraBold", -0.02), 590)
    centro(base, assinatura(44), 1720)
    base.convert("RGB").save(saida)
    print(saida)

def _encode(saida, frames_iter, nf, rot):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    for i, b in enumerate(frames_iter):
        p.stdin.write(b)
        if i % 300 == 0: print(f"  {rot}: quadro {i}/{nf}", file=sys.stderr)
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
            final = os.path.join(saida_dir, f"banzeiro_ventos_gancho-{hook}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", so_video, "-i", trilha, "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
            with open(os.path.join(saida_dir, f"legendas_gancho-{hook}.srt"), "w") as f: f.write(TL.srt(hook))
            for x in (gan, lista, so_video, trilha): os.remove(x)
            print(final)
    os.remove(corpo)

def renderiza_cena(cid, hook, saida_dir):
    c = next(c for c in TL.cenas(hook) if c["id"] == cid)
    a, b = int(round(c["inicio"] * FPS)), int(round((c["inicio"] + c["dur"]) * FPS))
    saida = os.path.join(saida_dir, f"cena_{cid}.mp4")
    with Pool(os.cpu_count()) as pool:
        _encode(saida, pool.imap(_trab, [(fi, hook, False) for fi in range(a, b)], chunksize=4), b - a, cid)
    print(saida)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gancho", default=TL.HOOK_PRINCIPAL, choices=list(TL.HOOKS))
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--legendas", action="store_true")
    ap.add_argument("--capa", action="store_true")
    ap.add_argument("--cena", choices=["gancho"] + [c[0] for c in TL.CENAS])
    ap.add_argument("--quadros", nargs="*", type=float)
    ap.add_argument("--saida", default=os.path.join(PASTA, "out"))
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    if a.capa:
        capa(os.path.join(a.saida, "capa_ventos.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.gancho, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), a.gancho, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(list(TL.HOOKS) if a.todos else [a.gancho], a.legendas, a.saida)
