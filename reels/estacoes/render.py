"""Renderiza o Reels "Por que no verão tem menos onda" (1080x1920, 30 fps, 67 s).

Mapa animado do Atlântico Sul (contorno real Natural Earth, dados/america_sul.json) em modo
inverno (ciclones extratropicais girando no sentido horário, frentes frias, swell S/SE de
período longo) e modo verão (faixa de tempestades recuada e Alta Subtropical do Atlântico
Sul girando no sentido anti-horário, bloqueando frentes e mantendo vento E/NE). Também:
motor do clima (contraste térmico), perfil de período e energia, quebra de mito, quiz e CTA.

Uso:
    python3 render.py                 # gancho principal (A)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos (o corpo é renderizado uma vez só)
    python3 render.py --cena mapa_inv # só uma cena (camada isolada): gancho, origem, termo_inv,
                                      # mapa_inv, termo_ver, mapa_ver, periodo, mito, desafio, cta
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 5 20  # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional: midia/locucao/<cena>.wav (gancho, origem, termo_inv, ..., cta; gancho_B.wav ...).
"""
import argparse, json, math, os, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageChops

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site
NOTA = "Esquema simplificado · faixas típicas aproximadas"

def mistura(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

# ---------------------------------------------------------------------------
# utilidades de tela
# ---------------------------------------------------------------------------
def rotulo(txt, tam=30, cor=FG, fundo=BG2 + (215,), peso="ExtraBold"):
    t = texto([(txt, cor)], tam, peso, 0.02)
    img = Image.new("RGBA", (t.width + 24, t.height + 6), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=12, fill=fundo)
    img.alpha_composite(t, (12, 3))
    return img

def seta(d, x0, y0, x1, y1, cor, larg=6, ponta=22):
    d.line([(x0, y0), (x1, y1)], fill=cor, width=larg)
    a = math.atan2(y1 - y0, x1 - x0)
    d.polygon([(x1 + ponta * 0.4 * math.cos(a), y1 + ponta * 0.4 * math.sin(a)),
               (x1 - ponta * math.cos(a - 0.5), y1 - ponta * math.sin(a - 0.5)),
               (x1 - ponta * math.cos(a + 0.5), y1 - ponta * math.sin(a + 0.5))], fill=cor)

def ponta_seta(d, x, y, ang, cor, ponta=20):
    d.polygon([(x + ponta * 0.5 * math.cos(ang), y + ponta * 0.5 * math.sin(ang)),
               (x - ponta * math.cos(ang - 0.55), y - ponta * math.sin(ang - 0.55)),
               (x - ponta * math.cos(ang + 0.55), y - ponta * math.sin(ang + 0.55))], fill=cor)

_CH = {}
def chip(valor, rot, cor=ACCENT):
    k = (valor, rot, cor)
    if k in _CH: return _CH[k]
    v = texto([(valor, cor)], 50, "ExtraBold", -0.01)
    r = texto([(rot, FG)], 28, "Bold")
    w = max(v.width, r.width) + 76; h = v.height + r.height + 22
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=BG2 + (235,), outline=LINE + (255,), width=3)
    d.rounded_rectangle([0, 16, 8, h - 16], radius=4, fill=cor + (255,))
    img.alpha_composite(v, (34, 5)); img.alpha_composite(r, (36, v.height + 3))
    _CH[k] = img
    return img

def cola_chip(base, lt, st, valor, rot, x, y, cor=ACCENT):
    k = (lt - st) / 0.3
    if k <= 0: return
    c = chip(valor, rot, cor)
    cola(base, c, x, y, clamp(k * 2), 0.8 + 0.2 * eback(k))
    u = ((lt - st) % 1.4) / 1.4   # pulso de radar no canto do card
    cam = Image.new("RGBA", (90, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(cam); r = 8 + 30 * u
    d.ellipse([45 - r, 45 - r, 45 + r, 45 + r], outline=INFO + (int(200 * (1 - u)),), width=3)
    d.ellipse([39, 39, 51, 51], fill=INFO + (255,))
    cola(base, cam, x + c.width - 62, y - 28, clamp(k * 2))

def titulo(base, lt, txt, y=318, tam=62, cor=FG):
    a = clamp(lt / 0.25)
    ti = texto([(txt, cor)] if isinstance(txt, str) else txt, tam, "ExtraBold", -0.02)
    while ti.width > 1000:
        tam -= 4; ti = texto([(txt, cor)] if isinstance(txt, str) else txt, tam, "ExtraBold", -0.02)
    centro(base, ti, y, alpha=a, esc=0.92 + 0.08 * eback(lt / 0.3), dx=-50 * (1 - eo(lt / 0.3)))

def peca(base, lt, txt, y=175):
    centro(base, pilula(txt, 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), y, alpha=clamp(lt / 0.25))

def nota(base, alpha=1.0, txt=NOTA, y=1548):
    centro(base, texto([(txt, MUTED)], 24, "SemiBold", 0.04), y, alpha=alpha * 0.85)

# ícones próprios (sem emoji)
_IC = {}
def floco(tam, cor=INFO):
    k = ("floco", tam, cor)
    if k in _IC: return _IC[k]
    def des(d, ss, _):
        s = tam * ss; c = s / 2; lw = max(2, int(s * 0.09))
        for i in range(3):
            a = math.pi / 3 * i
            dx, dy = math.cos(a) * s * 0.44, math.sin(a) * s * 0.44
            d.line([(c - dx, c - dy), (c + dx, c + dy)], fill=cor + (255,), width=lw)
            for sg in (1, -1):
                bx, by = c + sg * dx * 0.62, c + sg * dy * 0.62
                for b in (0.7, -0.7):
                    aa = a + b + (0 if sg > 0 else math.pi)
                    d.line([(bx, by), (bx + math.cos(aa) * s * 0.16, by + math.sin(aa) * s * 0.16)], fill=cor + (255,), width=lw)
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def sol(tam, cor=ACCENT):
    k = ("sol", tam, cor)
    if k in _IC: return _IC[k]
    def des(d, ss, _):
        s = tam * ss; c = s / 2
        d.ellipse([c - s * 0.24, c - s * 0.24, c + s * 0.24, c + s * 0.24], fill=cor + (255,))
        for i in range(8):
            a = math.pi / 4 * i
            d.line([(c + math.cos(a) * s * 0.33, c + math.sin(a) * s * 0.33), (c + math.cos(a) * s * 0.47, c + math.sin(a) * s * 0.47)],
                   fill=cor + (255,), width=max(2, int(s * 0.08)))
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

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

# ---------------------------------------------------------------------------
# indicador do topo: alternador INVERNO / VERÃO + barra "Força da fábrica de ondas"
# ---------------------------------------------------------------------------
def indicador(base, pos, forca, alpha=1.0, y=150):
    """pos: 0 = inverno, 1 = verão (contínuo para o deslize)."""
    if alpha <= 0.01: return
    w, h = 560, 68
    cam = Image.new("RGBA", (w, h + 70), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=34, fill=BG2 + (235,), outline=LINE + (255,), width=2)
    kx = 4 + (w / 2 - 4) * pos
    cor_k = mistura(INFO, ACCENT, pos)
    d.rounded_rectangle([kx, 4, kx + w / 2 - 4, h - 5], radius=30, fill=cor_k + (255,))
    for i, (txt, ic) in enumerate((("INVERNO", floco(34, ON_ACCENT if pos < 0.5 else MUTED)),
                                   ("VERÃO", sol(36, ON_ACCENT if pos >= 0.5 else MUTED)))):
        ativo = (i == 0) == (pos < 0.5)
        t = texto([(txt, ON_ACCENT if ativo else MUTED)], 28, "ExtraBold", 0.08)
        x0 = i * w / 2 + (w / 2 - t.width - 44) / 2
        cam.alpha_composite(ic, (int(x0), (h - ic.height) // 2))
        cam.alpha_composite(t, (int(x0 + 44), (h - t.height) // 2))
    lab = texto([("FÁBRICA DE ONDAS", MUTED)], 20, "ExtraBold", 0.1)
    cam.alpha_composite(lab, (8, h + 22))
    bx0 = lab.width + 26; bx1 = w - 8
    d.rounded_rectangle([bx0, h + 22, bx1, h + 44], radius=11, fill=BG2 + (255,), outline=LINE + (255,), width=2)
    f = clamp(forca)
    if f > 0.02:
        d.rounded_rectangle([bx0 + 3, h + 25, bx0 + 3 + (bx1 - bx0 - 6) * f, h + 41], radius=8, fill=cor_k + (255,))
    centro(base, cam, y + (h + 70) / 2 - 34, alpha=alpha)

# ---------------------------------------------------------------------------
# mapa do Atlântico Sul
# ---------------------------------------------------------------------------
GEO = json.load(open(os.path.join(PASTA, "dados", "america_sul.json")))["paises"]
COS_REF = math.cos(math.radians(35))

def _costa_sul_sudeste():
    """trecho do litoral brasileiro de Chuí (RS) até o RJ, em ordem ao longo do anel."""
    melhor = []
    for anel in GEO["Brazil"]:
        atual = []
        for lon, lat in anel + anel[:1]:
            if -33.8 <= lat <= -21.5 and lon > -53.6: atual.append((lon, lat))
            else:
                if len(atual) > len(melhor): melhor = atual
                atual = []
        if len(atual) > len(melhor): melhor = atual
    return melhor

COSTA_SSE = _costa_sul_sudeste()

class Mapa:
    def __init__(s, x0, y0, w, lon0, lon1, lat0, lat1, rotulos=True, raio=36):
        s.x0, s.y0, s.w = x0, y0, w
        s.lon0, s.lat0 = lon0, lat0
        s.kx = w / (lon1 - lon0); s.ky = s.kx / COS_REF
        s.h = int((lat0 - lat1) * s.ky)
        s.raio, s.rotulos = raio, rotulos
        s.mascara = Image.new("L", (w, s.h), 0)
        ImageDraw.Draw(s.mascara).rounded_rectangle([0, 0, w - 1, s.h - 1], radius=raio, fill=255)
        s._base = None; s._mar = None

    def p(s, lon, lat):   # local
        return ((lon - s.lon0) * s.kx, (s.lat0 - lat) * s.ky)

    def g(s, lon, lat):   # tela
        x, y = s.p(lon, lat); return (x + s.x0, y + s.y0)

    def mar(s):
        if s._mar is None:
            m = Image.new("L", (s.w, s.h), 255); d = ImageDraw.Draw(m)
            for nome, aneis in GEO.items():
                for anel in aneis: d.polygon([s.p(lon, lat) for lon, lat in anel], fill=0)
            s._mar = m
        return s._mar

    def base(s):
        if s._base is not None: return s._base
        img = Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        topo, fundo = mistura(BG, TEAL, 0.32), BG2
        for y in range(0, s.h, 3):
            d.rectangle([0, y, s.w, y + 3], fill=mistura(topo, fundo, y / s.h) + (255,))
        gr = Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0)); dg = ImageDraw.Draw(gr)
        for lon in range(-180, 181, 10):
            x, _ = s.p(lon, 0)
            if 0 < x < s.w: dg.line([(x, 0), (x, s.h)], fill=LINE + (90,), width=1)
        for lat in range(-90, 31, 10):
            _, y = s.p(0, lat)
            if 0 < y < s.h: dg.line([(0, y), (s.w, y)], fill=LINE + (90,), width=1)
        img.alpha_composite(gr)
        for nome, aneis in GEO.items():
            cor = mistura(SURFACE, LINE, 0.55) if nome == "Brazil" else SURFACE
            if nome == "Antarctica": cor = mistura(FG, BAR, 0.25)
            for anel in aneis:
                pts = [s.p(lon, lat) for lon, lat in anel]
                d.polygon(pts, fill=cor + (255,))
                d.line(pts + pts[:1], fill=EDGE + (255,), width=2)
        d.line([s.p(*q) for q in COSTA_SSE], fill=ACCENT + (255,), width=max(3, int(s.kx / 3)), joint="curve")
        img.putalpha(ImageChops.darker(img.getchannel("A"), s.mascara))
        s._base = img
        return img

    def cola_base(s, base, alpha=1.0):
        cola(base, s.base(), s.x0, s.y0, alpha)
        if s.rotulos and alpha > 0.02:
            cola(base, texto([("BRASIL", FG)], 30, "ExtraBold", 0.18), *s.g(-55, -11), alpha * 0.9)
            cola(base, texto([("ATLÂNTICO SUL", MUTED)], 26, "ExtraBold", 0.22), *s.g(-33, -40), alpha * 0.8)
            cola(base, rotulo("ANTÁRTIDA", 22, FG), *s.g(-74, -66.5), alpha)
            cola(base, rotulo("Sul / Sudeste", 22, ON_ACCENT, ACCENT + (255,)), *s.g(-60, -30.5), alpha)

    def camada(s):
        return Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0))

    def cola_camada(s, base, cam, alpha=1.0, so_mar=False):
        m = s.mascara if not so_mar else ImageChops.darker(s.mascara, s.mar())
        cam.putalpha(ImageChops.multiply(cam.getchannel("A"), m))
        cola(base, cam, s.x0, s.y0, alpha)

# ---- camadas do mapa (coordenadas locais) ----------------------------------
def faixa_tempestades(d, m, lat_c, alpha, t):
    if alpha <= 0.01: return
    larg = 7.0
    topo = [(x, m.p(0, lat_c + larg)[1] + 10 * math.sin(x / 90 + t * 0.8)) for x in range(-10, m.w + 11, 12)]
    base_ = [(x, m.p(0, lat_c - larg)[1] + 10 * math.sin(x / 70 - t * 0.6)) for x in range(m.w + 10, -11, -12)]
    d.polygon(topo + base_, fill=INFO + (int(48 * alpha),))
    d.line(topo, fill=INFO + (int(150 * alpha),), width=3)
    d.line(base_, fill=INFO + (int(110 * alpha),), width=2)

def giro(d, cx, cy, rx, ry, t, sentido, cor, alpha, larg=6, n=3, espiral=0.0, vel=1.2):
    """arcos girando: sentido +1 = horário na tela (ciclone no Hemisfério Sul), -1 = anti-horário."""
    for i in range(n):
        for camada in range(2):
            r = 0.55 + 0.4 * camada
            th0 = sentido * vel * t + 2 * math.pi * i / n + camada * 0.9
            pts = []
            for j in range(22):
                u = j / 21
                th = th0 + sentido * u * 1.5
                rr = r * (1 + espiral * (0.5 - u))   # espiral>0: fecha para o centro (ciclone)
                pts.append((cx + rx * rr * math.cos(th), cy + ry * rr * math.sin(th)))
            d.line(pts, fill=cor + (int(alpha * (230 if camada else 170)),), width=larg, joint="curve")
            (xa, ya), (xb, yb) = pts[-2], pts[-1]
            ponta_seta(d, xb, yb, math.atan2(yb - ya, xb - xa), cor + (int(alpha * 255),), 18 + larg)

def ciclone(base, m, cam, lon, lat, raio_graus, t, alpha=1.0, escala=1.0, rotulo_txt=True):
    if alpha <= 0.01: return
    d = ImageDraw.Draw(cam)
    cx, cy = m.p(lon, lat)
    rx, ry = raio_graus * m.kx * escala, raio_graus * m.ky * escala * 0.9
    for k in range(6, 0, -1):
        d.ellipse([cx - rx * k / 6, cy - ry * k / 6, cx + rx * k / 6, cy + ry * k / 6], fill=INFO + (int(alpha * 14),))
    giro(d, cx, cy, rx, ry, t, +1, FG, alpha, larg=max(3, int(5 * m.kx / 14)), espiral=0.5, vel=1.6)
    gx, gy = m.g(lon, lat)
    centro(base, texto([("B", INFO)], int(46 * m.kx / 14), "ExtraBold"), gy, alpha=alpha, cx=gx, esc=escala)

def alta(base, m, cam, lon, lat, raio_graus, t, alpha=1.0, escala=1.0):
    if alpha <= 0.01: return
    d = ImageDraw.Draw(cam)
    cx, cy = m.p(lon, lat)
    rx, ry = raio_graus * m.kx * escala, raio_graus * m.ky * escala * 0.85
    for k in range(8, 0, -1):
        d.ellipse([cx - rx * k / 8, cy - ry * k / 8, cx + rx * k / 8, cy + ry * k / 8], fill=ACCENT + (int(alpha * 12),))
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=ACCENT + (int(alpha * 200),), width=3)
    giro(d, cx, cy, rx * 0.95, ry * 0.95, t, -1, ACCENT, alpha, larg=max(3, int(6 * m.kx / 14)), espiral=-0.3, vel=0.8)
    gx, gy = m.g(lon, lat)
    centro(base, texto([("A", ACCENT)], int(56 * m.kx / 14), "ExtraBold"), gy, alpha=alpha, cx=gx, esc=escala)

def frente_fria(d, m, pts_ll, alpha, cor=INFO):
    """linha com triângulos virados para onde a frente avança (norte/leste)."""
    if alpha <= 0.01: return
    pts = [m.p(lon, lat) for lon, lat in pts_ll]
    d.line(pts, fill=cor + (int(255 * alpha),), width=5, joint="curve")
    acum = 0.0; passo = 30
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L == 0: continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = uy, -ux
        if ny > 0 or (abs(ny) < 0.2 and nx < 0): nx, ny = -nx, -ny
        pos = (passo - acum % passo) % passo
        while pos < L:
            bx, by = x0 + ux * pos, y0 + uy * pos
            d.polygon([(bx - ux * 9, by - uy * 9), (bx + ux * 9, by + uy * 9), (bx + nx * 15, by + ny * 15)], fill=cor + (int(255 * alpha),))
            pos += passo
        acum += L

def curva_frente(lon_c, lat_c, comprimento=16, curva=0.25):
    """frente fria em arco saindo do ciclone para noroeste/oeste."""
    return [(lon_c - comprimento * u, lat_c + comprimento * 0.55 * u - curva * comprimento * u * u) for u in [i / 12 for i in range(13)]]

def setas_vento(d, m, pontos, ang_graus, t, cor, alpha, comp=46, larg=5):
    """setas que escorrem na direção para onde o vento sopra (ângulo de tela, 0 = leste, 90 = sul)."""
    if alpha <= 0.01: return
    a = math.radians(ang_graus); ux, uy = math.cos(a), math.sin(a)
    for i, (lon, lat) in enumerate(pontos):
        x, y = m.p(lon, lat)
        f = (t * 0.9 + i * 0.37) % 1
        x += ux * 34 * f; y += uy * 34 * f
        al = alpha * math.sin(math.pi * f)
        seta(d, x - ux * comp / 2, y - uy * comp / 2, x + ux * comp / 2, y + uy * comp / 2, cor + (int(255 * al),), larg, 18)

def ondulacao(d, m, origem, rumo_graus, t, esp, vel, abertura, cor, alpha, larg=4, rmax=None, n=8):
    """frentes de onda em arco saindo de 'origem' rumo a 'rumo_graus' (ângulo de tela)."""
    if alpha <= 0.01: return
    ox, oy = m.p(*origem)
    rmax = rmax or 900
    for k in range(n):
        r = (t * vel + k * esp) % (n * esp)
        if r < 20 or r > rmax: continue
        f = 1 - r / rmax
        a0, a1 = rumo_graus - abertura * (0.6 + 0.4 * r / rmax), rumo_graus + abertura * (0.6 + 0.4 * r / rmax)
        d.arc([ox - r, oy - r * 0.92, ox + r, oy + r * 0.92], a0, a1, fill=cor + (int(255 * alpha * min(1, f * 1.6) * min(1, r / 60)),), width=larg)

MAPA = Mapa(40, 370, 1000, -80, -10, -6, -72)
P_SC = (-48.3, -27.6)

# ---------------------------------------------------------------------------
# perfis laterais
# ---------------------------------------------------------------------------
def perfil(x, t, A, L, c, picado=0.0):
    k = 2 * math.pi / L
    y = A * math.sin(k * (x - c * t))
    if picado:
        y += picado * A * (0.45 * math.sin(2.3 * k * x - 1.7 * k * c * t + 1.0) + 0.3 * math.sin(3.7 * k * x + 1.3 * k * c * t + 2.0))
    return y

def painel(w, h, cor_topo=None, raio=32):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=raio, fill=BG2 + (230,), outline=LINE + (255,), width=3)
    if cor_topo:
        gr = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dg = ImageDraw.Draw(gr)
        for y in range(0, h // 2, 4): dg.rectangle([0, y, w, y + 4], fill=cor_topo + (int(46 * (1 - y / (h / 2))),))
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, w - 4, h - 4], radius=raio - 3, fill=255)
        gr.putalpha(ImageChops.darker(gr.getchannel("A"), m)); img.alpha_composite(gr)
    return img

def mar_lateral(img, y_agua, t, A, L, c, picado=0.0, espuma=False, cor=TEAL):
    w, h = img.size; d = ImageDraw.Draw(img)
    pts = [(x, y_agua - perfil(x, t, A, L, c, picado)) for x in range(-6, w + 7, 6)]
    agua = Image.new("RGBA", (w, h), (0, 0, 0, 0)); da = ImageDraw.Draw(agua)
    da.polygon(pts + [(w + 6, h), (-6, h)], fill=cor + (200,))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, w - 4, h - 4], radius=29, fill=255)
    agua.putalpha(ImageChops.darker(agua.getchannel("A"), m)); img.alpha_composite(agua)
    d.line([(x, y) for x, y in pts if 3 < x < w - 3], fill=FG + (255,), width=4, joint="curve")
    return pts

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    for i, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [250, 345, 470])):
        st = 0.05 + i * 0.25; u = (lt - st) / 0.25
        if u <= 0: continue
        tam = 112 if dest else 80
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if dest else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(u * 2), esc=(1.3 - 0.3 * eback(u)) if dest else (0.9 + 0.1 * eback(u)))
    murcha = 1 - 0.55 * eo((lt - 1.2) / 1.0)
    for i, (y, nome, ic, cor) in enumerate([(600, "VERÃO", sol(54), ACCENT), (1050, "INVERNO", floco(52), INFO)]):
        k = eo((lt - 0.1 - 0.12 * i) / 0.4)
        if k <= 0: continue
        pn = painel(1000, 420, cor)
        if i == 0:
            mar_lateral(pn, 250, t, 11 * murcha, 120, 70, picado=0.9)
            cola(pn, rotulo("mar pequeno e mexido", 26, FG), 600, 330)
            if lt > 1.3:
                cam = Image.new("RGBA", (1000, 420), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
                seta(dd, 920, 160, 920, 230, FG + (int(220 * clamp((lt - 1.3) / 0.3)),), 6, 22); pn.alpha_composite(cam)
        else:
            mar_lateral(pn, 250, t, 62, 430, 150)
            cola(pn, rotulo("linhas fortes e organizadas", 26, FG), 520, 340)
        pn.alpha_composite(ic, (30, 26))
        pn.alpha_composite(texto([(nome, cor)], 40, "ExtraBold", 0.1), (100, 30))
        cola(base, pn, 40 + (1 - k) * (-1100 if i == 0 else 1100), y)
    k = (lt - 0.7) / 0.3
    if k > 0:
        centro(base, pilula("MESMO MAR · OUTRA ESTAÇÃO", 28, ACCENT + (255,), ON_ACCENT, padx=26, pady=12), 1045,
               alpha=clamp(k * 2), esc=1.3 - 0.3 * eback(k))

def cena_origem(base, lt, t):
    peca(base, lt, "DE ONDE VÊM AS ONDAS")
    titulo(base, lt, [("A onda nasce no ", FG), ("vento", ACCENT)], y=270, tam=74)
    centro(base, texto([("não na praia", MUTED)], 40, "SemiBold"), 345, alpha=clamp((lt - 0.2) / 0.3))
    T_MAPA = 2.7
    if lt < T_MAPA + 0.3:
        a = 1 - clamp((lt - T_MAPA) / 0.3)
        pn = painel(1000, 760)
        cresce = 0.35 + 0.65 * eo(lt / 2.4)
        w = 1000; d = ImageDraw.Draw(pn)
        pts = [(x, 430 - (8 + 70 * (max(0, x) / w) ** 1.3 * cresce) * math.sin(2 * math.pi / (110 + 260 * (max(0, x) / w)) * (x - 160 * t)))
               for x in range(-6, w + 7, 6)]
        agua = Image.new("RGBA", (w, 760), (0, 0, 0, 0))
        ImageDraw.Draw(agua).polygon(pts + [(w + 6, 760), (-6, 760)], fill=TEAL + (200,))
        mm = Image.new("L", (w, 760), 0); ImageDraw.Draw(mm).rounded_rectangle([3, 3, w - 4, 756], radius=29, fill=255)
        agua.putalpha(ImageChops.darker(agua.getchannel("A"), mm)); pn.alpha_composite(agua)
        d.line([(x, y) for x, y in pts if 3 < x < w - 3], fill=FG + (255,), width=4)
        for j in range(9):   # rajadas de vento
            f = (t * 0.8 + j * 0.13) % 1
            x = -150 + 1250 * f; y = 160 + (j * 37) % 200
            d.line([(x, y), (x + 140, y)], fill=FG + (int(200 * math.sin(math.pi * f)),), width=4)
            seta(d, x + 100, y, x + 150, y, FG + (int(200 * math.sin(math.pi * f)),), 4, 16)
        pn.alpha_composite(rotulo("VENTO FORTE", 30, ON_ACCENT, FG + (255,)), (40, 40))
        dia = 1 + min(2, int(lt / 0.8))
        pn.alpha_composite(rotulo(f"DIA {dia}", 30, ON_ACCENT, ACCENT + (255,)), (w - 170, 40))
        d.line([(60, 640), (60, 670), (940, 670), (940, 640)], fill=ACCENT + (255,), width=4)
        tl = texto([("PISTA DE VENTO (fetch)", ACCENT)], 32, "ExtraBold", 0.06)
        pn.alpha_composite(tl, ((w - tl.width) // 2, 682))
        cola(base, pn, 40, 420, a * clamp(lt / 0.25))
    if lt > T_MAPA:
        a = clamp((lt - T_MAPA) / 0.3); dt = lt - T_MAPA
        m = MAPA; m.cola_base(base, a)
        cam = m.camada(); d = ImageDraw.Draw(cam)
        fx, fy = m.p(-44, -48)
        d.ellipse([fx - 150, fy - 70, fx + 150, fy + 70], fill=ACCENT + (40,), outline=ACCENT + (200,), width=3)
        setas_vento(d, m, [(-50, -47), (-46, -49), (-42, -47), (-38, -49), (-48, -50), (-40, -45)], -62, t, FG, a)
        m.cola_camada(base, cam, a)
        sw = m.camada()
        ondulacao(ImageDraw.Draw(sw), m, (-44, -48), -112, dt, 70, 130, 22, FG, a * clamp((dt - 0.4) / 0.4), larg=5, rmax=520)
        m.cola_camada(base, sw, a, so_mar=True)
        cola(base, rotulo("pista de vento (fetch)", 26, ON_ACCENT, ACCENT + (255,)), *(lambda q: (q[0] - 60, q[1] + 80))(m.g(-44, -48)), a)
        if dt > 1.2:
            cola(base, rotulo("a onda viaja dias até a praia", 28, FG), 560, 760, clamp((dt - 1.2) / 0.3))
        nota(base, a)

def termometro(cam, x, y, h, nivel, cor):
    d = ImageDraw.Draw(cam)
    d.rounded_rectangle([x - 30, y, x + 30, y + h], radius=30, fill=BG + (255,), outline=EDGE + (255,), width=4)
    d.ellipse([x - 56, y + h - 30, x + 56, y + h + 82], fill=cor + (255,), outline=EDGE + (255,), width=4)
    topo = y + h - (h - 40) * nivel
    d.rounded_rectangle([x - 16, topo, x + 16, y + h + 20], radius=16, fill=cor + (255,))
    for k in range(1, 9):
        yy = y + 30 + (h - 60) * k / 9
        d.line([(x + 34, yy), (x + 50, yy)], fill=EDGE + (255,), width=3)
    return topo

def turbina(base, cx, cy, ang, vel_rel, alpha=1.0, r=120):
    cam = Image.new("RGBA", (2 * r + 80, 2 * r + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(cam); c = r + 40
    d.ellipse([c - r - 18, c - r - 18, c + r + 18, c + r + 18], outline=LINE + (255,), width=4)
    for i in range(3):
        a = ang + 2 * math.pi * i / 3
        pts = [(c + 18 * math.cos(a + 1.6), c + 18 * math.sin(a + 1.6)),
               (c + r * math.cos(a + 0.18), c + r * math.sin(a + 0.18)),
               (c + r * 0.92 * math.cos(a - 0.22), c + r * 0.92 * math.sin(a - 0.22)),
               (c + 18 * math.cos(a - 1.6), c + 18 * math.sin(a - 1.6))]
        d.polygon(pts, fill=FG + (255,))
    if vel_rel > 0.5:   # rastro de giro
        for k in range(3):
            a0 = math.degrees(ang) + 120 * k
            d.arc([c - r - 8, c - r - 8, c + r + 8, c + r + 8], a0 - 70 * vel_rel, a0, fill=INFO + (int(200 * vel_rel),), width=6)
    d.ellipse([c - 22, c - 22, c + 22, c + 22], fill=ACCENT + (255,))
    cola(base, cam, cx - c, cy - c, alpha)

def _angulo(lt, w0, w1, st, dur):
    n = 60; s = 0.0
    for i in range(n):
        u = lt * (i + 0.5) / n
        s += (w0 + (w1 - w0) * eo((u - st) / dur)) * lt / n
    return s

def cena_termo(base, lt, t, inverno):
    pos = 0.0 if inverno else 1.0
    forca = (0.5 + 0.42 * eo((lt - 0.3) / 1.2)) if inverno else (0.95 - 0.63 * eo((lt - 0.3) / 1.4))
    indicador(base, pos if inverno else eo(lt / 0.6), forca, clamp(lt / 0.25))
    titulo(base, lt, "O motor do clima", y=330, tam=66)
    k = eo((lt - 0.3) / 1.3)
    frio = (0.35 - 0.25 * k) if inverno else (0.1 + 0.25 * k)
    quente = 0.86
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for i, (x0, cor) in enumerate([(40, INFO), (550, ACCENT)]):
        d.rounded_rectangle([x0, 420, x0 + 490, 1210], radius=34, fill=BG2 + (225,), outline=LINE + (255,), width=3)
    t_frio = termometro(cam, 285, 560, 460, frio, INFO)
    t_quente = termometro(cam, 795, 560, 460, quente, ACCENT)
    for yy in (t_frio, t_quente):
        x = 330
        while x < 750:
            d.line([(x, yy), (x + 16, yy)], fill=MUTED + (220,), width=3); x += 28
    d.line([(540, t_quente + 6), (540, t_frio - 6)], fill=ACCENT + (255,), width=6)
    ponta_seta(d, 540, t_quente + 2, -math.pi / 2, ACCENT + (255,), 22); ponta_seta(d, 540, t_frio - 2, math.pi / 2, ACCENT + (255,), 22)
    base.alpha_composite(cam)
    centro(base, floco(70), 490, cx=285); centro(base, sol(74), 490, cx=795)
    centro(base, texto([("FRIO POLAR", INFO)], 34, "ExtraBold", 0.06), 1160, cx=285)
    centro(base, texto([("CALOR TROPICAL", ACCENT)], 34, "ExtraBold", 0.06), 1160, cx=795)
    centro(base, texto([("Antártida", MUTED)], 26, "SemiBold"), 1112, cx=285)
    centro(base, texto([("trópicos", MUTED)], 26, "SemiBold"), 1112, cx=795)
    alto = (frio < 0.22)
    centro(base, rotulo("CONTRASTE " + ("ALTO" if alto else "BAIXO"), 30, ON_ACCENT, (ACCENT if alto else BAR) + (255,)),
           (t_frio + t_quente) / 2, cx=540)
    w0, w1 = (2.0, 11.0) if inverno else (11.0, 2.2)
    ang = _angulo(lt, w0, w1, 0.3, 1.3)
    vel = (w0 + (w1 - w0) * eo((lt - 0.3) / 1.3)) / 11
    turbina(base, 300, 1390, ang, vel, clamp((lt - 0.2) / 0.3))
    k2 = clamp((lt - 0.4) / 0.3)
    cola(base, texto([("MOTOR DAS", MUTED)], 28, "ExtraBold", 0.1), 470, 1320, k2)
    cola(base, texto([("TEMPESTADES", FG)], 44, "ExtraBold", 0.04), 470, 1352, k2)
    cola(base, rotulo("gira forte" if vel > 0.6 else "gira fraco", 30, ON_ACCENT, (INFO if vel > 0.6 else BAR) + (255,)), 470, 1418, k2)

def cena_mapa_inv(base, lt, t):
    indicador(base, 0.0, 0.95, clamp(lt / 0.25))
    titulo(base, lt, [("Inverno: ", INFO), ("fábrica no máximo", FG)], y=318, tam=60)
    m = MAPA; m.cola_base(base)
    cam = m.camada(); d = ImageDraw.Draw(cam)
    faixa_tempestades(d, m, -45, clamp(lt / 0.4), t)
    # frente fria subindo pela costa
    avanço = 6 + 9 * eo((lt - 1.0) / 4.0)
    frente_fria(d, m, curva_frente(-40, -46 + avanço, 18, 0.2), clamp((lt - 1.0) / 0.4))
    setas_vento(d, m, [(-55, -46), (-53, -42), (-51, -38), (-56, -40), (-52, -44)], -80, t, FG, clamp((lt - 2.6) / 0.4))
    m.cola_camada(base, cam)
    sw = m.camada()
    ondulacao(ImageDraw.Draw(sw), m, (-48, -44), -100, max(0, lt - 3.4), 62, 90, 24, FG, clamp((lt - 3.4) / 0.4), larg=6, rmax=420)
    m.cola_camada(base, sw, so_mar=True)
    c2 = m.camada()
    ciclone(base, m, c2, -42, -45, 7.5, t, clamp((lt - 0.4) / 0.4), escala=0.6 + 0.4 * eback((lt - 0.4) / 0.5))
    m.cola_camada(base, c2)
    gx, gy = m.g(-42, -45)
    if lt > 0.9:
        a = clamp((lt - 0.9) / 0.3)
        cola(base, rotulo("CICLONE EXTRATROPICAL", 28, ON_ACCENT, INFO + (255,)), gx - 20, gy + 120, a)
        cola(base, rotulo("gira no sentido horário", 24, FG), gx - 20, gy + 166, a)
    if lt > 1.4:
        cola(base, rotulo("frente fria subindo", 24, INFO), *(lambda q: (q[0] - 40, q[1] - 70))(m.g(-52, -38 + avanço * 0.5)), clamp((lt - 1.4) / 0.3))
    if lt > 2.8:
        cola(base, rotulo("vento S/SW", 24, FG), *(lambda q: (q[0] - 190, q[1]))(m.g(-56, -43)), clamp((lt - 2.8) / 0.3))
    cola_chip(base, lt, 3.8, "Swell S/SE", "chega organizado", 650, 560, INFO)
    cola_chip(base, lt, 4.6, "~12–16+ s", "período longo", 650, 730, INFO)
    nota(base)

def cena_mapa_ver(base, lt, t):
    indicador(base, 1.0, 0.28, clamp(lt / 0.25))
    titulo(base, lt, [("Verão: ", ACCENT), ("fábrica longe e fraca", FG)], y=318, tam=60)
    m = MAPA; m.cola_base(base)
    cam = m.camada(); d = ImageDraw.Draw(cam)
    lat_f = -45 - 17 * eo((lt - 0.3) / 1.6)
    faixa_tempestades(d, m, lat_f, 1.0, t)
    # frente fria vindo de sudoeste e travando no bloqueio
    av = 7 * eo((lt - 2.6) / 1.4)
    trava = clamp((lt - 4.0) / 0.6)
    frente_fria(d, m, curva_frente(-44 + 6 * trava, -54 + av, 15, 0.25), clamp((lt - 2.6) / 0.4) * (1 - 0.5 * trava))
    setas_vento(d, m, [(-41, -21), (-44, -24.5), (-46, -27.5), (-47, -31), (-49, -34), (-38, -23), (-42, -28), (-44, -32)],
                180 + 38, t, FG, clamp((lt - 4.8) / 0.4), comp=50)
    m.cola_camada(base, cam)
    sw = m.camada()
    ondulacao(ImageDraw.Draw(sw), m, (-36, -22), 160, max(0, lt - 5.2), 28, 60, 30, FG, 0.8 * clamp((lt - 5.2) / 0.4), larg=3, rmax=200, n=7)
    m.cola_camada(base, sw, so_mar=True)
    c2 = m.camada()
    ciclone(base, m, c2, -38 + 4 * math.sin(t * 0.2), lat_f - 1, 4.5, t, 0.6, escala=0.8)
    alta(base, m, c2, -26, -30, 13, t, clamp((lt - 1.0) / 0.5), escala=0.5 + 0.5 * eback((lt - 1.0) / 0.7))
    m.cola_camada(base, c2)
    if lt > 0.5:
        cola(base, rotulo("tempestades recuam ao sul", 24, INFO), *(lambda q: (q[0], q[1] - 54))(m.g(-74, lat_f + 7)), clamp((lt - 0.5) / 0.3))
    if lt > 1.6:
        a = clamp((lt - 1.6) / 0.3)
        gx, gy = m.g(-26, -30)
        centro(base, rotulo("ASAS · Alta Subtropical do Atlântico Sul", 26, ON_ACCENT, ACCENT + (255,)), gy + 200, cx=gx - 60, alpha=a)
        centro(base, rotulo("gira no sentido anti-horário", 24, FG), gy + 244, cx=gx - 60, alpha=a)
    if lt > 4.1:
        a = clamp((lt - 4.1) / 0.3)
        bx, by = m.g(-62, -48)
        cola(base, icone("x", 56), bx - 28, by - 28, a)
        cola(base, rotulo("BLOQUEIO: frente segurada", 24, ON_ACCENT, ERRO + (255,)), bx + 40, by - 18, a)
    if lt > 5.0:
        cola(base, rotulo("vento E/NE na costa", 24, FG), *(lambda q: (q[0] - 30, q[1] - 60))(m.g(-40, -18)), clamp((lt - 5.0) / 0.3))
    cola_chip(base, lt, 5.6, "Vaga ~6–10 s", "onda de vento", 640, 1150, ACCENT)
    nota(base, txt="Vento NE: o efeito depende do ângulo de cada praia")

def cena_periodo(base, lt, t):
    peca(base, lt, "SWELL × VAGA")
    titulo(base, lt, "A diferença na água", y=270, tam=66)
    foco = clamp((lt - 4.8) / 0.4)   # 0 = inverno em destaque, 1 = verão
    for i, (y, nome, cor, ic, A, L, c, pic, val, sub, ener) in enumerate([
            (360, "INVERNO · SWELL ~12–16+ s", INFO, floco(44), 46, 520, 130, 0.0, "~200–400 m entre cristas", "energia até mais fundo", 0.92),
            (930, "VERÃO · VAGA ~6–10 s", ACCENT, sol(46), 22, 160, 70, 0.8, "~55–155 m entre cristas", "energia só perto da superfície", 0.3)]):
        k = eo((lt - 0.1 - 0.15 * i) / 0.4)
        if k <= 0: continue
        dest = (1 - foco) if i == 0 else foco
        pn = painel(1000, 540, cor)
        ya = 170
        mar_lateral(pn, ya, t, A, L, c, pic)
        d = ImageDraw.Draw(pn)
        kk = 2 * math.pi / L
        for xc in range(80, 1000, 120):   # órbitas: a energia some com a profundidade
            for prof in (30, 90, 160, 240, 320):
                r = A * math.exp(-math.pi * prof / L) * 0.9
                if r < 1.5: continue
                cy = ya + prof
                d.ellipse([xc - r, cy - r, xc + r, cy + r], outline=FG + (int(150 * (0.4 + 0.6 * dest)),), width=2)
                ph = kk * (xc - c * t)
                d.ellipse([xc + r * math.sin(ph) - 5, cy - r * math.cos(ph) - 5, xc + r * math.sin(ph) + 5, cy - r * math.cos(ph) + 5],
                          fill=cor + (255,))
        pn.alpha_composite(ic, (28, 24))
        pn.alpha_composite(texto([(nome, cor)], 34, "ExtraBold", 0.04), (88, 30))
        pn.alpha_composite(rotulo(val, 24, FG), (28, 470))
        pn.alpha_composite(rotulo(sub, 24, FG), (1000 - rotulo(sub, 24).width - 28, 470))
        lab = texto([("ENERGIA", MUTED)], 22, "ExtraBold", 0.1)
        pn.alpha_composite(lab, (560, 32))
        d.rounded_rectangle([680, 34, 960, 58], radius=12, fill=BG + (255,), outline=LINE + (255,), width=2)
        f = ener * eo((lt - (0.4 if i == 0 else 4.9)) / 0.8)
        if f > 0.02: d.rounded_rectangle([683, 37, 683 + 274 * f, 55], radius=9, fill=cor + (255,))
        if dest < 0.99:
            pn.alpha_composite(Image.new("RGBA", pn.size, BG + (int(120 * (1 - dest)),)))
        cola(base, pn, 40 + (1 - k) * (-1100 if i == 0 else 1100), y)
    nota(base, txt="Distância entre cristas: teoria de águas profundas (aprox.)", y=1500)

MITO_CARDS = [(1.5, "swell", "Swell de leste / nordeste", "ainda encaixa em vários cantos"),
              (2.5, "frente", "Frente fria rápida", "também traz onda boa no verão"),
              (3.5, "cedo", "Cair bem cedo", "antes do vento da tarde apertar")]

def icone_mito(tipo, tam=110):
    k = ("mito", tipo, tam)
    if k in _IC: return _IC[k]
    def des(d, ss, _):
        s = tam * ss
        d.ellipse([0, 0, s - 1, s - 1], fill=SURFACE + (255,), outline=ACCENT + (255,), width=int(4 * ss))
        lw = int(s * 0.06)
        if tipo == "swell":
            for j in range(3):
                y = s * (0.38 + 0.14 * j)
                d.arc([s * 0.2, y - s * 0.1, s * 0.5, y + s * 0.1], 180, 360, fill=FG + (255,), width=lw)
                d.arc([s * 0.5, y - s * 0.1, s * 0.8, y + s * 0.1], 0, 180, fill=FG + (255,), width=lw)
            seta(d, s * 0.82, s * 0.2, s * 0.6, s * 0.34, ACCENT + (255,), lw, s * 0.12)
        elif tipo == "frente":
            d.line([(s * 0.18, s * 0.62), (s * 0.82, s * 0.38)], fill=INFO + (255,), width=lw)
            for u in (0.3, 0.5, 0.7):
                x, y = s * (0.18 + 0.64 * u), s * (0.62 - 0.24 * u)
                d.polygon([(x - s * 0.06, y + s * 0.02), (x + s * 0.06, y - s * 0.02), (x + s * 0.03, y - s * 0.14)], fill=INFO + (255,))
        else:
            d.arc([s * 0.22, s * 0.42, s * 0.78, s * 0.98], 180, 360, fill=ACCENT + (255,), width=lw)
            d.line([(s * 0.16, s * 0.7), (s * 0.84, s * 0.7)], fill=FG + (255,), width=lw)
            for a in (-150, -120, -90, -60, -30):
                r = math.radians(a)
                d.line([(s * 0.5 + math.cos(r) * s * 0.34, s * 0.7 + math.sin(r) * s * 0.34),
                        (s * 0.5 + math.cos(r) * s * 0.44, s * 0.7 + math.sin(r) * s * 0.44)], fill=ACCENT + (255,), width=lw)
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def cena_mito(base, lt, t):
    indicador(base, 1.0, 0.4, clamp(lt / 0.25))
    titulo(base, lt, [("Verão ", FG), ("ainda dá surf!", ACCENT)], y=330, tam=78)
    # o mito riscado
    k = (lt - 0.2) / 0.3
    if k > 0:
        mt = rotulo("\"No verão não tem onda\"", 40, MUTED, BG2 + (230,), "Bold")
        cam = Image.new("RGBA", mt.size, (0, 0, 0, 0)); cam.alpha_composite(mt)
        r = clamp((lt - 0.6) / 0.3)
        if r > 0: ImageDraw.Draw(cam).line([(8, mt.height / 2), (8 + (mt.width - 16) * r, mt.height / 2)], fill=ERRO + (255,), width=6)
        centro(base, cam, 460, alpha=clamp(k * 2))
        if lt > 0.9:
            centro(base, pilula("MITO", 34, ERRO + (255,), ON_ACCENT, padx=24, pady=10), 460, cx=920,
                   alpha=clamp((lt - 0.9) / 0.2), esc=1.5 - 0.5 * eback((lt - 0.9) / 0.25))
    for i, (st, tipo, tit, sub) in enumerate(MITO_CARDS):
        k = (lt - st) / 0.3
        if k <= 0: continue
        cam = Image.new("RGBA", (1000, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.rounded_rectangle([0, 0, 999, 219], radius=34, fill=SURFACE + (235,), outline=ACCENT + (255,), width=3)
        cam.alpha_composite(icone_mito(tipo, 140), (36, 40))
        cam.alpha_composite(texto([(str(i + 1), ACCENT)], 40, "ExtraBold"), (950 - 20, 18))
        cam.alpha_composite(texto([(tit, FG)], 46, "ExtraBold", -0.01), (210, 52))
        cam.alpha_composite(texto([(sub, MUTED)], 32, "SemiBold"), (212, 120))
        cola(base, cam, 40 + (1 - eo(k)) * 300, 580 + i * 260, clamp(k * 2))

def mini_mapa(base, m, cenario, t, alpha, dest):
    m.cola_base(base, alpha)
    cam = m.camada(); d = ImageDraw.Draw(cam)
    if cenario == "A":
        ondulacao(d, m, (-48, -44), -100, t, 60, 80, 26, FG, alpha, larg=4, rmax=260)
        m.cola_camada(base, cam, 1.0, so_mar=True)
        c2 = m.camada(); ciclone(base, m, c2, -43, -44, 6.5, t, alpha); m.cola_camada(base, c2, 1.0)
    else:
        setas_vento(d, m, [(-41, -21), (-44, -25), (-46, -28.5), (-48, -32), (-39, -26), (-43, -30)], 218, t, FG, alpha, comp=36, larg=4)
        m.cola_camada(base, cam, 1.0)
        c2 = m.camada(); alta(base, m, c2, -32, -30, 9, t, alpha); m.cola_camada(base, c2, 1.0)
    if dest < 1:
        sombra = Image.new("RGBA", (m.w, m.h), BG + (int(150 * (1 - dest)),)); sombra.putalpha(ImageChops.multiply(sombra.getchannel("A"), m.mascara))
        cola(base, sombra, m.x0, m.y0, alpha)

MINI = {"A": Mapa(40, 560, 490, -64, -28, -14, -52, rotulos=False, raio=30),
        "B": Mapa(550, 560, 490, -64, -28, -14, -52, rotulos=False, raio=30)}

def cena_desafio(base, lt, t):
    peca(base, lt, "DESAFIO")
    titulo(base, lt, "Qual cenário manda o swell", y=280, tam=60)
    titulo(base, max(0, lt - 0.1), [("de maior período", ACCENT), (" pro litoral?", FG)], y=360, tam=60)
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    for i, (letra, txt) in enumerate([("A", "ciclone forte perto da costa"), ("B", "alta (ASAS) + vento NE")]):
        m = MINI[letra]
        k = clamp((lt - 0.5 - 0.2 * i) / 0.3)
        if k <= 0: continue
        certo = letra == "A"
        dest = 1.0 if not rev or certo else 0.25
        mini_mapa(base, m, letra, t, k, dest)
        cam = Image.new("RGBA", (m.w, m.h), (0, 0, 0, 0))
        ImageDraw.Draw(cam).rounded_rectangle([0, 0, m.w - 1, m.h - 1], radius=30,
                                               outline=((ACCENT if certo else ERRO) if rev else LINE) + (255,), width=6 if rev else 3)
        cola(base, cam, m.x0, m.y0, k)
        circ = Image.new("RGBA", (96, 96), (0, 0, 0, 0)); dd = ImageDraw.Draw(circ)
        dd.ellipse([3, 3, 92, 92], fill=(ACCENT if rev and certo else FG) + (255,))
        tl = texto([(letra, ON_ACCENT)], 52, "ExtraBold"); circ.alpha_composite(tl, (48 - tl.width // 2, 10))
        cola(base, circ, m.x0 + 20, m.y0 + 20, k, 1.15 if rev and certo else 1.0)
        centro(base, rotulo(txt, 26, FG), m.y0 + m.h + 36, cx=m.x0 + m.w / 2, alpha=k * (1 if not rev or certo else 0.5))
        if rev:
            centro(base, icone("check" if certo else "x", 90), m.y0 + 80, cx=m.x0 + m.w - 80, alpha=clamp((lt - a1) / 0.2),
                   esc=1.4 - 0.4 * eback((lt - a1) / 0.25))
    if a0 <= lt < a1:
        n = 3 - int(lt - a0); u = (lt - a0) % 1
        cam = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([10, 10, 290, 290], fill=BG2 + (235,), outline=LINE + (255,), width=12)
        d.arc([10, 10, 290, 290], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=12)
        ti = texto([(str(n), FG)], 150, "ExtraBold"); cam.alpha_composite(ti, ((300 - ti.width) // 2, (300 - ti.height) // 2 - 8))
        centro(base, cam, 1450, esc=(1.12 - 0.12 * eo(u / 0.25)) * 0.85)
        centro(base, rotulo("Crava nos comentários!", 34, ON_ACCENT, ACCENT + (255,)), 1625)
    if rev:
        k = (lt - a1 - 0.2) / 0.3
        centro(base, rotulo("Mais frio lá embaixo = mais ciclone = mais swell!", 32, ON_ACCENT, ACCENT + (255,)), 1340,
               alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(60), 240, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    k = ap(0.15)
    if k > 0:   # resumo visual
        cam = Image.new("RGBA", (1000, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        for i, (ic, tit, sub, cor) in enumerate([(floco(46), "INVERNO", "ciclone perto → swell longo", INFO),
                                                 (sol(48), "VERÃO", "ASAS → vento NE, vaga curta", ACCENT)]):
            x0 = i * 510
            d.rounded_rectangle([x0, 0, x0 + 489, 199], radius=30, fill=BG2 + (235,), outline=cor + (255,), width=3)
            cam.alpha_composite(ic, (x0 + 26, 28))
            cam.alpha_composite(texto([(tit, cor)], 38, "ExtraBold", 0.08), (x0 + 88, 30))
            for j, ln in enumerate(quebra(sub, 30, "Bold", 440)[:2]):
                cam.alpha_composite(texto([(ln, FG)], 30, "Bold"), (x0 + 28, 100 + j * 40))
        centro(base, cam, 440, alpha=clamp(k * 2), esc=0.9 + 0.1 * eback(k))
    centro(base, texto("Salva e manda pro amigo", 62, "ExtraBold", -0.02), 630, alpha=clamp(ap(0.35) * 2))
    centro(base, texto([("que reclama do verão flat!", ACCENT)], 58, "ExtraBold", -0.02), 705, alpha=clamp(ap(0.5) * 2))
    k = ap(3.5)
    if k > 0:
        centro(base, texto([("Você prefere...", FG)], 46, "ExtraBold", -0.01), 830, alpha=clamp(k * 2))
        for i, (txt, cor, cx) in enumerate([("VERÃO · ÁGUA QUENTE", ACCENT, 290), ("INVERNO · ONDA GRANDE", INFO, 790)]):
            centro(base, pilula(txt, 28, cor + (255,), ON_ACCENT, padx=22, pady=14), 920, cx=cx,
                   alpha=clamp((k - 0.3 * i) * 2), esc=0.8 + 0.2 * eback(k - 0.3 * i))
        centro(base, texto([("comenta aí", MUTED)], 32, "Bold"), 990, alpha=clamp((k - 0.5) * 2))
    k = ap(5.3)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 42, FG + (255,), ON_ACCENT, padx=40, pady=20), 1110, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("pra acompanhar cada swell", MUTED)], 32, "SemiBold"), 1195, alpha=clamp((k - 0.3) * 2))
    ondas_rodape(base, t, 1.0, 1330)
    centro(base, texto([("O mar não para.", ACCENT)], 46, "ExtraBold", -0.01), 1290, alpha=clamp(ap(6.4) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1620 + i * 50); centro(base, img, 1620 + i * 50)

CENAS_FN = {"origem": cena_origem, "termo_inv": lambda b, lt, t: cena_termo(b, lt, t, True),
            "mapa_inv": cena_mapa_inv, "termo_ver": lambda b, lt, t: cena_termo(b, lt, t, False),
            "mapa_ver": cena_mapa_ver, "periodo": cena_periodo, "mito": cena_mito, "desafio": cena_desafio, "cta": cena_cta}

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
    if cid == "gancho" and 0 <= (lt - 0.55) * FPS < 7:   # tranco no MURCHOU / destaque
        k = 1 - (lt - 0.55) * FPS / 7; dx = int(9 * k * math.sin(fi * 2.3)); dy = int(9 * k * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    return img

def _trab(args):
    fi, hook, leg = args
    return render_quadro(fi, hook, leg).tobytes()

def capa(saida):
    base = FUNDO.copy()
    for i, (y, nome, ic, cor) in enumerate([(820, "VERÃO", sol(54), ACCENT), (1180, "INVERNO", floco(52), INFO)]):
        pn = painel(1000, 330, cor)
        if i == 0: mar_lateral(pn, 200, 0.7, 8, 120, 70, picado=0.9)
        else: mar_lateral(pn, 200, 0.7, 60, 430, 150)
        pn.alpha_composite(ic, (30, 26)); pn.alpha_composite(texto([(nome, cor)], 40, "ExtraBold", 0.1), (100, 30))
        cola(base, pn, 40, y)
    centro(base, pilula("VERÃO × INVERNO", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 330)
    centro(base, texto("Por que o verão", 100, "ExtraBold", -0.02), 470)
    centro(base, texto([("tem menos onda?", ACCENT)], 100, "ExtraBold", -0.02), 585)
    centro(base, pilula("MESMO MAR · OUTRA ESTAÇÃO", 28, ACCENT + (255,), ON_ACCENT, padx=26, pady=12), 1165)
    centro(base, assinatura(44), 1640)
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
            final = os.path.join(saida_dir, f"banzeiro_estacoes_gancho-{hook}.mp4")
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
        capa(os.path.join(a.saida, "capa_estacoes.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.gancho, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), a.gancho, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(list(TL.HOOKS) if a.todos else [a.gancho], a.legendas, a.saida)
