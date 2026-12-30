"""Renderiza o Reels promocional "A batalha das 6h da manhã" (1080x1920, 30 fps, 50 s).

Tela dividida em duas faixas sincronizadas: TIME CHUTE (cima: grupo do WhatsApp, estrada
no escuro, mar mexido) × TIME BANZEIRO (baixo: abre o site, hora a hora, satélite, drop
liso), com relógio digital no centro (05:45 → 07:10), barras de Paciência/Energia e o
medidor de Chance de Onda Boa. Depois: pausa interativa "Você cairia onde?" com 3·2·1,
placar final e CTA com banzeirosurf.com.

As telas do site são simulação ilustrativa da interface (não é previsão real de hoje).
Só recursos reais: 22 praias de SC (coordenadas tiradas do index.html do site), picos
perto de você, dados atualizados a cada hora, 7 dias + melhor dia, hora a hora e satélite.

Uso:
    python3 render.py                 # vídeo completo
    python3 render.py --cena round2   # uma cena isolada
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 5 20  # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional: midia/locucao/<cena>.wav (gancho, round1, round2, round3, pausa, placar, cta).
"""
import argparse, math, os, re, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageChops

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site

def mistura(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

def lerp_keys(keys, t):
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            u = (t - a) / (b - a); u = u * u * (3 - 2 * u)
            return va + (vb - va) * u
    return keys[-1][1] if t > keys[-1][0] else keys[0][1]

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
    d.polygon([(x1 + ponta * 0.5 * math.cos(a), y1 + ponta * 0.5 * math.sin(a)),
               (x1 - ponta * math.cos(a - 0.55), y1 - ponta * math.sin(a - 0.55)),
               (x1 - ponta * math.cos(a + 0.55), y1 - ponta * math.sin(a + 0.55))], fill=cor)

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
        d.ellipse([0, 0, s - 1, s - 1], fill=(ERRO if tipo == "x" else ACCENT) + (255,))
        lw = int(s * 0.11)
        if tipo == "x":
            for a in (1, -1):
                d.line([(s * 0.32, s * (0.5 - 0.18 * a)), (s * 0.68, s * (0.5 + 0.18 * a))], fill=ON_ACCENT + (255,), width=lw)
        else:
            d.line([(s * 0.27, s * 0.52), (s * 0.44, s * 0.68), (s * 0.74, s * 0.34)], fill=ON_ACCENT + (255,), width=lw, joint="curve")
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def carimbo_em(img, lt, st, tipo, cx, cy, tam=90):
    k = (lt - st) / 0.25
    if k > 0: centro(img, icone(tipo, tam), cy, alpha=clamp(k * 2), esc=1.5 - 0.5 * eback(k), cx=cx)

# ---------------------------------------------------------------------------
# praias reais do site (index.html) e mapa minimalista do litoral catarinense
# ---------------------------------------------------------------------------
def praias_do_site():
    s = open(os.path.join(PASTA, "..", "..", "index.html"), encoding="utf-8").read()
    i = s.index("const SPOTS"); j = s.index("];", i)
    return [dict(nome=n, lat=float(a), lon=float(o)) for n, a, o in
            re.findall(r"name: '([^']+)'.*?lat: (-?[\d.]+), lon: (-?[\d.]+)", s[i:j])]

PRAIAS = sorted(praias_do_site(), key=lambda p: -p["lat"])
LAT0, LAT1 = -25.90, -28.45
LON0, LON1 = -48.95, -48.25
CONTINENTE = [(-25.90, -48.60), (-26.03, -48.615), (-26.07, -48.614), (-26.17, -48.59), (-26.20, -48.53),
              (-26.235, -48.508), (-26.29, -48.544), (-26.40, -48.60), (-26.553, -48.661), (-26.677, -48.696),
              (-26.76, -48.67), (-26.842, -48.638), (-26.949, -48.636), (-27.02, -48.61), (-27.10, -48.57),
              (-27.157, -48.492), (-27.177, -48.507), (-27.22, -48.55), (-27.28, -48.59), (-27.38, -48.60),
              (-27.50, -48.63), (-27.62, -48.64), (-27.75, -48.63), (-27.907, -48.597), (-27.953, -48.632),
              (-28.040, -48.616), (-28.078, -48.635), (-28.130, -48.649), (-28.20, -48.66), (-28.280, -48.698),
              (-28.36, -48.74), (-28.45, -48.78)]
ILHA = [(-27.38, -48.42), (-27.42, -48.385), (-27.458, -48.368), (-27.524, -48.410), (-27.603, -48.430),
        (-27.634, -48.447), (-27.686, -48.473), (-27.76, -48.50), (-27.83, -48.545), (-27.80, -48.565),
        (-27.70, -48.56), (-27.60, -48.55), (-27.50, -48.54), (-27.43, -48.50), (-27.39, -48.46)]

def proj(lat, lon, mw, mh):
    y = (LAT0 - lat) / (LAT0 - LAT1) * mh
    cx = (LON0 + LON1) / 2
    x = mw / 2 + (lon - cx) * math.cos(math.radians(27)) * (mh / (LAT0 - LAT1)) * 1.9
    return x, y

_MAPAS = {}
def mapa_base(mw, mh):
    if (mw, mh) in _MAPAS: return _MAPAS[(mw, mh)]
    def des(d, ss, _):
        cont = [proj(a, o, mw, mh) for a, o in CONTINENTE]
        d.polygon([(x * ss, y * ss) for x, y in [(0, 0)] + cont + [(0, mh)]], fill=SURFACE + (255,))
        d.line([(x * ss, y * ss) for x, y in cont], fill=EDGE + (255,), width=3 * ss, joint="curve")
        ilha = [proj(a, o, mw, mh) for a, o in ILHA]
        d.polygon([(x * ss, y * ss) for x, y in ilha], fill=SURFACE + (255,))
        d.line([(x * ss, y * ss) for x, y in ilha + [ilha[0]]], fill=EDGE + (255,), width=3 * ss, joint="curve")
    _MAPAS[(mw, mh)] = suave(des, mw, mh, 2)
    return _MAPAS[(mw, mh)]

def mapa_sc(mw, mh, t, acende=1.0, destaque=None, r=7):
    img = mapa_base(mw, mh).copy(); d = ImageDraw.Draw(img)
    n = len(PRAIAS)
    for i, p in enumerate(PRAIAS):
        if i / n > acende: break
        x, y = proj(p["lat"], p["lon"], mw, mh)
        pul = 0.5 + 0.5 * math.sin(t * 4 + i * 0.7)
        cor = ACCENT if destaque is None or i in destaque else BAR
        d.ellipse([x - r - 6 * pul, y - r - 6 * pul, x + r + 6 * pul, y + r + 6 * pul], outline=cor + (int(150 * (1 - pul)),), width=2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=cor + (255,), outline=BG + (255,), width=2)
    return img

# ---------------------------------------------------------------------------
# bonequinho (vista de frente)
# ---------------------------------------------------------------------------
def boneco(d, x, y, t, s=1.0, humor="neutro", braco="baixo", cor_cam=SURFACE, bocejo=0.0):
    """(x, y) = pés. humor: neutro | feliz | triste | susto | sono."""
    sw = 2 * math.sin(t * 2.2)
    hx, hy = x + sw * 0.4, y - 150 * s
    corp = FG + (255,)
    d.line([(x - 20 * s, y), (x - 8 * s, y - 60 * s)], fill=corp, width=int(13 * s))
    d.line([(x + 20 * s, y), (x + 8 * s, y - 60 * s)], fill=corp, width=int(13 * s))
    d.rounded_rectangle([x - 30 * s, y - 118 * s, x + 30 * s, y - 52 * s], radius=int(18 * s), fill=cor_cam + (255,), outline=corp, width=int(4 * s))
    if braco == "celular":
        d.line([(x - 26 * s, y - 104 * s), (x - 10 * s, y - 84 * s), (x + 8 * s, y - 96 * s)], fill=corp, width=int(11 * s), joint="curve")
        d.line([(x + 26 * s, y - 104 * s), (x + 22 * s, y - 92 * s)], fill=corp, width=int(11 * s))
        d.rounded_rectangle([x - 2 * s, y - 122 * s, x + 26 * s, y - 88 * s], radius=int(5 * s), fill=BG + (255,), outline=INFO + (255,), width=int(3 * s))
    elif braco == "cima":
        a = 0.3 * math.sin(t * 8)
        d.line([(x - 26 * s, y - 104 * s), (x - 50 * s, y - (150 + 10 * a) * s)], fill=corp, width=int(11 * s))
        d.line([(x + 26 * s, y - 104 * s), (x + 50 * s, y - (150 - 10 * a) * s)], fill=corp, width=int(11 * s))
    elif braco == "cabeca":
        d.line([(x - 26 * s, y - 104 * s), (x - 40 * s, y - 150 * s)], fill=corp, width=int(11 * s))
        d.line([(x + 26 * s, y - 104 * s), (x + 40 * s, y - 150 * s)], fill=corp, width=int(11 * s))
    else:
        d.line([(x - 28 * s, y - 108 * s), (x - 40 * s, y - 62 * s)], fill=corp, width=int(11 * s))
        d.line([(x + 28 * s, y - 108 * s), (x + 40 * s, y - 62 * s)], fill=corp, width=int(11 * s))
    r = 34 * s
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=corp)
    olho = BG + (255,)
    if humor == "sono":
        for ox in (-12, 12): d.line([(hx + (ox - 7) * s, hy - 4 * s), (hx + (ox + 7) * s, hy - 4 * s)], fill=olho, width=int(4 * s))
    else:
        for ox in (-12, 12):
            rr = (7 if humor == "susto" else 5) * s
            d.ellipse([hx + ox * s - rr, hy - 8 * s - rr, hx + ox * s + rr, hy - 8 * s + rr], fill=olho)
    if bocejo > 0.05 or humor == "susto":
        bo = max(bocejo, 0.7 if humor == "susto" else 0)
        d.ellipse([hx - 9 * s, hy + 6 * s, hx + 9 * s, hy + (8 + 16 * bo) * s], fill=olho)
    elif humor == "feliz":
        d.arc([hx - 14 * s, hy + 0 * s, hx + 14 * s, hy + 20 * s], 10, 170, fill=olho, width=int(4 * s))
    elif humor == "triste":
        d.arc([hx - 13 * s, hy + 10 * s, hx + 13 * s, hy + 26 * s], 195, 345, fill=olho, width=int(4 * s))
        f = (t * 1.5) % 1
        d.ellipse([hx + 30 * s, hy - 20 * s + f * 30 * s, hx + 40 * s, hy - 6 * s + f * 30 * s], fill=INFO + (int(255 * (1 - f)),))
    else:
        d.line([(hx - 9 * s, hy + 13 * s), (hx + 9 * s, hy + 13 * s)], fill=olho, width=int(4 * s))
    return (hx, hy)

# ---------------------------------------------------------------------------
# faixas (1000 x 600): cenários de cada time
# ---------------------------------------------------------------------------
FW, FH = 1000, 560
CHUTE, BANZ = "chute", "banzeiro"

def fundo_faixa(time):
    img = cartao(FW, FH, ERRO if time == CHUTE else ACCENT, BG2 + (240,), raio=34, larg=4)
    return img

def quarto(img, t, lt, time):
    d = ImageDraw.Draw(img)
    # janela escura com lua, prancha na parede, cama
    d.rounded_rectangle([620, 90, 840, 290], radius=10, fill=BG + (255,), outline=LINE + (255,), width=5)
    d.line([(730, 90), (730, 290)], fill=LINE + (255,), width=4); d.line([(620, 190), (840, 190)], fill=LINE + (255,), width=4)
    d.ellipse([660, 120, 700, 160], fill=CREAM + (200,))
    d.rounded_rectangle([880, 90, 940, 500], radius=30, fill=CREAM + (255,))
    d.line([(910, 110), (910, 480)], fill=EDGE + (200,), width=3)
    d.rounded_rectangle([120, 430, 560, 500], radius=16, fill=SURFACE + (255,), outline=LINE + (255,), width=3)
    # despertador vibrando
    vib = 6 * math.sin(lt * 70) if (lt % 1.0) < 0.6 else 0
    ax, ay = 470 + vib, 390
    d.ellipse([ax - 40, ay - 40, ax + 40, ay + 40], fill=FG + (255,), outline=BG + (255,), width=4)
    d.line([(ax, ay), (ax, ay - 24)], fill=BG + (255,), width=5); d.line([(ax, ay), (ax + 18, ay)], fill=BG + (255,), width=5)
    for sx in (-1, 1):
        d.ellipse([ax + sx * 34 - 14, ay - 50, ax + sx * 34 + 14, ay - 22], fill=ACCENT + (255,))
    if (lt % 1.0) < 0.6:
        for k in range(3):
            d.arc([ax - 60 - 14 * k, ay - 60 - 14 * k, ax + 60 + 14 * k, ay + 60 + 14 * k], -60, -20, fill=ACCENT + (200,), width=4)
            d.arc([ax - 60 - 14 * k, ay - 60 - 14 * k, ax + 60 + 14 * k, ay + 60 + 14 * k], 200, 240, fill=ACCENT + (200,), width=4)
    boneco(d, 270, 450, t, 1.1, "sono", "cima" if time == BANZ else "baixo", bocejo=0.5 + 0.5 * math.sin(lt * 3))

def bolha_chat(txt, cor=SURFACE):
    tl = texto([(txt, FG)], 30, "Bold")
    img = Image.new("RGBA", (tl.width + 40, tl.height + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, img.width - 1, img.height - 8], radius=20, fill=cor + (255,))
    d.polygon([(20, img.height - 10), (38, img.height - 10), (14, img.height)], fill=cor + (255,))
    img.alpha_composite(tl, (20, 8))
    return img

def tela_site(w, h, modo, lt, t):
    """mockup do site (simulação ilustrativa). modo: mapa | perto | dias | hora | satelite"""
    img = cartao(w, h, INFO, BG + (255,), raio=26, larg=4); d = ImageDraw.Draw(img)
    d.rounded_rectangle([16, 14, w - 16, 54], radius=18, fill=BG2 + (255,))
    img.alpha_composite(texto([(TL.URL, FG)], 22, "Bold"), (34, 20))
    y0 = 70
    if modo == "mapa":
        mp = mapa_sc(int(h * 0.62), h - y0 - 60, t, acende=clamp(lt / 0.8) * 1.01, r=6)
        img.alpha_composite(mp, ((w - mp.width) // 2, y0))
        tx = texto([("22 praias de SC", ACCENT)], 30, "ExtraBold"); img.alpha_composite(tx, ((w - tx.width) // 2, h - 50))
    elif modo == "perto":
        img.alpha_composite(texto([("Perto de você", ACCENT)], 30, "ExtraBold"), (26, y0))
        for i, (nome, km) in enumerate([("Pico A", "4 km"), ("Pico B", "9 km"), ("Pico C", "15 km")]):
            k = clamp((lt - 0.15 * i) / 0.3)
            yy = y0 + 54 + i * 78
            cola(img, cartao(w - 52, 66, ACCENT if i == 0 else LINE, SURFACE + (255,), raio=14, larg=2), 26, yy, k)
            if k > 0:
                img.alpha_composite(texto([(nome, FG)], 28, "ExtraBold"), (50, yy + 14))
                img.alpha_composite(texto([(km, MUTED)], 24, "Bold"), (w - 120, yy + 18))
    elif modo == "dias":
        img.alpha_composite(texto([("Próximos 7 dias", ACCENT)], 30, "ExtraBold"), (26, y0))
        notas = [4, 5, 8, 6, 3, 5, 7]
        bw = (w - 60) / 7
        for i, nt in enumerate(notas):
            k = eo(clamp((lt - 0.06 * i) / 0.4))
            bh = (h - y0 - 150) * nt / 10 * k
            x = 30 + i * bw
            d.rounded_rectangle([x + 6, h - 70 - bh, x + bw - 6, h - 70], radius=8, fill=(ACCENT if nt == 8 else BAR) + (255,))
            tl = texto([("SDTQQSS"[i], MUTED)], 22, "ExtraBold"); img.alpha_composite(tl, (int(x + bw / 2 - tl.width / 2), h - 60))
            if nt == 8 and k > 0.9:
                tm = texto([("melhor dia", ON_ACCENT)], 18, "ExtraBold")
                pl = Image.new("RGBA", (tm.width + 14, tm.height + 6), ACCENT + (255,)); pl.alpha_composite(tm, (7, 3))
                img.alpha_composite(pl, (int(x + bw / 2 - pl.width / 2), int(h - 108 - bh)))
        img.alpha_composite(texto([("nota de 0 a 10 por dia", MUTED)], 20, "SemiBold"), (26, y0 + 40))
    elif modo == "hora":
        img.alpha_composite(texto([("Hora a hora", ACCENT)], 30, "ExtraBold"), (26, y0))
        img.alpha_composite(texto([("atualizado a cada hora", MUTED)], 20, "SemiBold"), (26, y0 + 40))
        n = 12; bw = (w - 60) / n
        for i in range(n):
            v = 0.45 + 0.35 * math.sin(i * 0.5 + 0.8)
            k = eo(clamp((lt - 0.04 * i) / 0.4))
            bh = (h - y0 - 170) * v * k
            x = 30 + i * bw
            janela = i in (2, 3)
            d.rounded_rectangle([x + 4, h - 70 - bh, x + bw - 4, h - 70], radius=6, fill=(ACCENT if janela else BAR) + (255,))
            if i % 3 == 0:
                tl = texto([(f"{5 + i:02d}h", MUTED)], 18, "Bold"); img.alpha_composite(tl, (int(x), h - 58))
    else:   # satelite
        cam = Image.new("RGBA", (w - 32, h - y0 - 20), (0, 0, 0, 0)); dc = ImageDraw.Draw(cam)
        cw, ch = cam.size
        for y in range(0, ch, 4): dc.rectangle([0, y, cw, y + 4], fill=mistura(TEAL, BG, 0.35 + 0.3 * y / ch) + (255,))
        dc.polygon([(0, 0), (cw, 0), (cw, ch * 0.28), (cw * 0.7, ch * 0.34), (cw * 0.35, ch * 0.3), (0, ch * 0.38)], fill=mistura(SURFACE, BG, 0.3) + (255,))
        dc.line([(0, ch * 0.38), (cw * 0.35, ch * 0.3), (cw * 0.7, ch * 0.34), (cw, ch * 0.28)], fill=CREAM + (255,), width=10)
        # bancada desenhada (formatinho)
        bx, by = cw * 0.62, ch * 0.55
        dc.ellipse([bx - 70, by - 26, bx + 70, by + 26], fill=mistura(TEAL, CREAM, 0.35) + (170,))
        for k in range(4):
            yy = ch * 0.95 - ((k * 0.22 + t * 0.12) % 0.9) * ch * 0.6
            dc.arc([bx - 240, yy - 40, bx + 240, yy + 60], 200, 340, fill=FG + (150,), width=3)
        pul = 0.5 + 0.5 * math.sin(t * 5)
        dc.ellipse([bx - 16 - 10 * pul, by - 16 - 10 * pul, bx + 16 + 10 * pul, by + 16 + 10 * pul], outline=ACCENT + (200,), width=3)
        dc.ellipse([bx - 12, by - 12, bx + 12, by + 12], fill=ACCENT + (255,), outline=BG + (255,), width=3)
        img.alpha_composite(recorta(cam, 18), (16, y0))
        img.alpha_composite(rotulo("o pico no satélite", 22, ON_ACCENT, ACCENT + (255,)), (30, y0 + 14))
    return img

def estrada(img, t, lt):
    d = ImageDraw.Draw(img)
    d.rectangle([4, 360, FW - 4, 520], fill=BG + (255,))
    for k in range(8):
        x = (k * 160 - lt * 420) % 1120 - 60
        d.rectangle([x, 436, x + 80, 446], fill=CREAM + (200,))
    for k in range(3):   # trânsito
        x = 120 + k * 280 + 8 * math.sin(lt * 3 + k)
        d.rounded_rectangle([x, 300, x + 150, 350], radius=14, fill=EDGE + (255,))
        d.ellipse([x + 116, 314, x + 140, 334], fill=ERRO + (230,))
    bob = 6 * math.sin(lt * 14)
    cx = 560
    d.rounded_rectangle([cx, 380 + bob, cx + 220, 460 + bob], radius=22, fill=ACCENT + (255,))
    d.rounded_rectangle([cx + 40, 346 + bob, cx + 170, 392 + bob], radius=16, fill=ACCENT + (255,))
    d.rounded_rectangle([cx + 10, 322 + bob, cx + 220, 340 + bob], radius=9, fill=CREAM + (255,))   # prancha no teto
    for wx in (cx + 50, cx + 180):
        d.ellipse([wx - 24, 440 + bob, wx + 24, 488 + bob], fill=BG2 + (255,), outline=FG + (255,), width=5)
    d.ellipse([cx + 80, 356 + bob, cx + 112, 388 + bob], fill=FG + (255,))
    # placa errada
    d.rectangle([140, 150, 150, 300], fill=EDGE + (255,))
    d.rounded_rectangle([60, 100, 330, 170], radius=10, fill=SURFACE + (255,), outline=FG + (255,), width=3)
    img.alpha_composite(texto([("← praia? ou →", FG)], 30, "ExtraBold"), (82, 116))
    # combustível / tempo caindo
    v = clamp(1 - lt / 9)
    img.alpha_composite(texto([("COMBUSTÍVEL", MUTED)], 20, "ExtraBold", 0.1), (700, 120))
    d.rounded_rectangle([700, 150, 940, 176], radius=12, fill=BG + (255,), outline=LINE + (255,), width=2)
    d.rounded_rectangle([703, 153, 703 + 234 * v, 173], radius=10, fill=(ERRO if v < 0.4 else ACCENT) + (255,))
    img.alpha_composite(texto([("TEMPO PERDIDO", MUTED)], 20, "ExtraBold", 0.1), (700, 196))
    img.alpha_composite(texto([(f"+{int(lt * 3.3)} min", ERRO)], 34, "ExtraBold"), (700, 222))

def mar(img, t, bom, w=FW, h=FH, y_ar=400):
    """praia vista da areia: ondas ao fundo; bom = linhas limpas; senão mexido/fechando."""
    d = ImageDraw.Draw(img)
    cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dc = ImageDraw.Draw(cam)
    for y in range(140, y_ar, 4): dc.rectangle([0, y, w, y + 4], fill=mistura(TEAL, BG2, (y - 140) / (y_ar - 140) * 0.4) + (255,))
    dc.rectangle([0, y_ar, w, h], fill=CREAM + (255,))
    for k in range(5):
        f = ((k * 0.2 + t * 0.12) % 1)
        y = 160 + f * (y_ar - 170)
        if bom:
            dc.line([(0, y), (w, y)], fill=FG + (int(120 + 120 * f),), width=int(3 + 5 * f))
        else:
            pts = [(x, y + 14 * math.sin(x / 31 + t * 7 + k) + 9 * math.sin(x / 13 - t * 9)) for x in range(0, w + 1, 10)]
            dc.line(pts, fill=FG + (int(120 + 120 * f),), width=4)
            for x in range(20, w, 70):
                yy = y + 12 * math.sin(x / 31 + t * 7 + k)
                dc.ellipse([x - 12, yy - 8, x + 12, yy + 8], fill=FG + (int(200 * f),))
    if not bom:   # vento bagunçando
        for k in range(7):
            f = (t * 0.8 + k * 0.15) % 1
            x = -100 + f * (w + 200); y = 170 + (k * 37) % 200
            seta(dc, x, y, x + 90, y + 10, FG + (int(200 * math.sin(math.pi * f)),), 5, 18)
    img.alpha_composite(recorta(cam, 34))

def onda_drop(img, t, lt):
    """corte lateral: parede lisa e o bonequinho dropando."""
    cam = Image.new("RGBA", (FW, FH), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = 440; xc = 520 + 10 * math.sin(t)
    sup = [(x, yw - 250 * math.exp(-((x - xc) / (280 if x < xc else 120)) ** 2)) for x in range(-6, FW + 7, 5)]
    d.polygon(sup + [(FW + 6, FH), (-6, FH)], fill=TEAL + (240,))
    d.line(sup, fill=FG + (255,), width=5)
    lab = [(xc - 6, yw - 250), (xc + 50, yw - 258), (xc + 100, yw - 210), (xc + 112, yw - 140)]
    d.line(lab, fill=TEAL + (255,), width=40, joint="curve"); d.line(lab, fill=FG + (255,), width=6, joint="curve")
    # surfista descendo a parede
    u = (lt * 0.35) % 1
    x = xc - 60 - 160 * u; y = yw - 250 * math.exp(-((x - xc) / 280) ** 2) + 10
    ang = -0.5
    d.line([(x - 60, y + 26), (x + 60, y - 6)], fill=CREAM + (255,), width=12)
    d.line([(x - 22, y + 8), (x - 6, y - 40), (x + 22, y + 2)], fill=FG + (255,), width=10, joint="curve")
    d.line([(x - 6, y - 40), (x - 2, y - 76)], fill=FG + (255,), width=10)
    d.line([(x - 4, y - 64), (x - 46, y - 72)], fill=FG + (255,), width=8); d.line([(x - 4, y - 64), (x + 40, y - 52)], fill=FG + (255,), width=8)
    d.ellipse([x - 20, y - 112, x + 16, y - 76], fill=FG + (255,))
    for k in range(6):   # spray do rail
        f = (t * 2 + k / 6) % 1
        d.ellipse([x + 60 + 30 * f - 4, y - 6 - 30 * f - 4, x + 64 + 30 * f, y - 2 - 30 * f], fill=FG + (int(220 * (1 - f)),))
    img.alpha_composite(recorta(cam, 34))

def micro_barras(img, time, t):
    """Paciência/Energia (os dois) + Chance de Onda Boa (Banzeiro)."""
    if time == CHUTE:
        v = lerp_keys([(0, 0.9), (3, 0.9), (10, 0.75), (19, 0.4), (21, 0.4), (24, 0.06)], t)
        itens = [("PACIÊNCIA / ENERGIA", v, ERRO if v < 0.4 else ACCENT)]
    else:
        v = lerp_keys([(0, 0.85), (10, 0.9), (19, 0.92), (24, 1.0)], t)
        c = lerp_keys([(0, 0.15), (3, 0.15), (9, 0.62), (17, 0.86), (24, 0.98)], t)
        itens = [("PACIÊNCIA / ENERGIA", v, ACCENT), ("CHANCE DE ONDA BOA", c, INFO)]
    d = ImageDraw.Draw(img)
    for i, (nm, val, cor) in enumerate(itens):
        x0, y0 = FW - 300, 22 + i * 50
        img.alpha_composite(texto([(nm, MUTED)], 17, "ExtraBold", 0.08), (x0, y0))
        d.rounded_rectangle([x0, y0 + 22, x0 + 270, y0 + 38], radius=8, fill=BG + (255,), outline=LINE + (255,), width=2)
        if val > 0.02: d.rounded_rectangle([x0 + 2, y0 + 24, x0 + 2 + 266 * val, y0 + 36], radius=6, fill=cor + (255,))

def etiqueta_time(img, time):
    cor = ERRO if time == CHUTE else ACCENT
    img.alpha_composite(pilula("TIME CHUTE" if time == CHUTE else "TIME BANZEIRO", 26, cor + (255,), ON_ACCENT, padx=18, pady=9), (24, 22))

def faixa(time, cid, lt, t):
    img = fundo_faixa(time)
    if cid == "gancho":
        quarto(img, t, lt, time)
    elif cid == "round1":
        d = ImageDraw.Draw(img)
        if time == CHUTE:
            hx, hy = boneco(d, 200, 520, t, 1.2, "neutro" if lt < 3.2 else "susto", "celular")
            msgs = [(0.4, "Acho que tá bom!", 340, 120), (1.3, "Meu primo falou que deu onda ontem!", 330, 230),
                    (2.2, "Bora? Vai que tá clássico", 380, 340)]
            for st, txt, x, y in msgs:
                k = (lt - st) / 0.25
                if k > 0: cola(img, bolha_chat(txt, SURFACE if st != 1.3 else EDGE), x, y + (1 - eo(k)) * 30, clamp(k * 2), 0.85 + 0.15 * eback(k))
            if lt > 3.2:
                k = (lt - 3.2) / 0.3
                centro(img, texto([("?", ACCENT)], 220, "ExtraBold"), hy - 170 + 6 * math.sin(t * 5), alpha=clamp(k * 2), esc=0.6 + 0.4 * eback(k), cx=hx + 10)
        else:
            boneco(d, 170, 520, t, 1.2, "feliz" if lt > 2.0 else "neutro", "celular")
            modos = [(0.0, "mapa"), (2.2, "perto"), (4.4, "dias")]
            st, modo = [m for m in modos if m[0] <= lt][-1]
            k = eo(clamp((lt - st) / 0.25))
            tela = tela_site(560, 440, modo, lt - st, t)
            cola(img, tela, 380 + (1 - k) * 60, 96, k)
            chip = {"mapa": "22 praias de SC", "perto": "melhor pico perto de você", "dias": "7 dias + melhor dia"}[modo]
            cola(img, rotulo(chip, 26, ON_ACCENT, ACCENT + (255,)), 30, 90, k)
    elif cid == "round2":
        if time == CHUTE:
            estrada(img, t, lt)
        else:
            d = ImageDraw.Draw(img)
            modo = "hora" if lt < 4.2 else "satelite"
            st = 0 if modo == "hora" else 4.2
            k = eo(clamp((lt - st) / 0.25))
            cola(img, tela_site(600, 440, modo, lt - st, t), 360 + (1 - k) * 60, 100, k, esc=0.94 + 0.06 * k)
            chip = "hora a hora · atualizado a cada hora" if modo == "hora" else "o pico no satélite"
            cola(img, rotulo(chip, 24, ON_ACCENT, ACCENT + (255,)), 30, 90, k)
            if lt > 6.4:   # sai tranquilo pro canto certo
                u = eo(clamp((lt - 6.4) / 2.0))
                cx = 60 + 220 * u
                d.rounded_rectangle([cx, 450, cx + 200, 520], radius=20, fill=ACCENT + (255,))
                d.rounded_rectangle([cx + 10, 398, cx + 200, 416], radius=9, fill=CREAM + (255,))
                d.rounded_rectangle([cx + 40, 418, cx + 160, 456], radius=14, fill=ACCENT + (255,))
                for wx in (cx + 45, cx + 160): d.ellipse([wx - 22, 500, wx + 22, 544], fill=BG2 + (255,), outline=FG + (255,), width=5)
                carimbo_em(img, lt, 7.2, "check", cx + 250, 470, 70)
            else:
                boneco(d, 170, 520, t, 1.2, "feliz", "celular")
    elif cid == "round3":
        d = ImageDraw.Draw(img)
        if time == CHUTE:
            mar(img, t, False)
            d = ImageDraw.Draw(img)
            cai = eo(clamp((lt - 1.4) / 0.4))
            boneco(d, 300, 530 + 10 * cai, t, 1.15 * (1 - 0.15 * cai), "susto" if lt < 1.6 else "triste", "cabeca" if lt < 1.6 else "baixo")
            carimbo_em(img, lt, 2.2, "x", 900, 520, 90)
            if lt > 0.6: cola(img, rotulo("onda torta · vento · espuma fechando", 24, ON_ACCENT, ERRO + (255,)), 330, 470, clamp((lt - 0.6) / 0.3))
        else:
            onda_drop(img, t, lt)
            carimbo_em(img, lt, 4.4, "check", 900, 520, 90)
            if lt > 4.2:
                k = (lt - 4.2) / 0.3
                cola(img, rotulo("+ pontos · parede lisa", 26, ON_ACCENT, ACCENT + (255,)), 470, 480, clamp(k * 2))
    etiqueta_time(img, time)
    micro_barras(img, time, {"gancho": 0, "round1": 3, "round2": 10, "round3": 19}[cid] + lt)
    return img

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
Y_CIMA, Y_BAIXO, Y_RELOGIO = 240, 930, 865

def relogio_central(base, t, pisca=False, y=Y_RELOGIO):
    txt = TL.relogio(t)
    al = 0.35 if pisca and int(t * 4) % 2 else 1.0
    tl = texto([(txt, ACCENT)], 64, "ExtraBold", 0.04)
    img = Image.new("RGBA", (tl.width + 80, tl.height + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=26, fill=BG + (255,), outline=ACCENT + (255,), width=4)
    tl2 = texto([(txt, ACCENT)], 64, "ExtraBold", 0.04); tl2.putalpha(tl2.getchannel("A").point(lambda v: int(v * al)))
    img.alpha_composite(tl2, (40, 10))
    centro(base, img, y)

def split(base, cid, lt, t):
    cola(base, faixa(CHUTE, cid, lt, t), 40, Y_CIMA, clamp(lt / 0.2) if cid == "gancho" else 1)
    cola(base, faixa(BANZ, cid, lt, t), 40, Y_BAIXO, clamp(lt / 0.2) if cid == "gancho" else 1)
    relogio_central(base, t, pisca=(cid == "gancho"))

def topo(base, lt, txt, cor=FG):
    centro(base, texto([(txt, cor)], 44, "ExtraBold", -0.01), 175, alpha=clamp(lt / 0.25))

def cena_gancho(base, lt, t, hook):
    split(base, "gancho", lt, t)
    topo(base, lt, "A batalha das 6h da manhã", MUTED)
    # texto grande do gancho sobre a divisão
    k0 = clamp((lt - 0.1) / 0.2)
    if k0 > 0:
        fundo = Image.new("RGBA", (W, 520), (0, 0, 0, 0)); df = ImageDraw.Draw(fundo)
        df.rounded_rectangle([30, 0, W - 30, 520], radius=36, fill=BG + (232,), outline=ACCENT + (180,), width=4)
        cola(base, fundo, 0, 680, k0)
    for j, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [770, 880, 1030])):
        st = 0.15 + j * 0.45; v = (lt - st) / 0.25
        if v <= 0: continue
        tam = 96 if dest else 66
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 980: img = texto([(txt, ACCENT if dest else FG)], int(tam * 980 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(v * 2), esc=(1.3 - 0.3 * eback(v)) if dest else (0.9 + 0.1 * eback(v)))
    if lt > 1.1:
        relogio_central(base, t, pisca=True, y=1140)

def cena_round(base, lt, t, cid, nome):
    split(base, cid, lt, t)
    topo(base, lt, nome, FG)

ROUND_TIT = {"round1": "ROUND 1 · decidir onde cair", "round2": "ROUND 2 · a estrada e a janela", "round3": "ROUND 3 · o plot twist na areia"}

def cena_pausa(base, lt, t):
    centro(base, pilula("PAUSA · VOCÊ CAIRIA ONDE?", 28, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.1), 175, alpha=clamp(lt / 0.25))
    ti = texto([("Sábado de manhã em SC:", FG)], 64, "ExtraBold", -0.02)
    centro(base, ti, 265, alpha=clamp(lt / 0.25))
    centro(base, texto([("qual lado você escolhe?", ACCENT)], 64, "ExtraBold", -0.02), 340, alpha=clamp((lt - 0.1) / 0.25))
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    # mapa de SC com os 2 picos
    mw, mh = 380, 900
    i1 = next(i for i, p in enumerate(PRAIAS) if p["lat"] < -27.4)   # ilustrativo: dois pontos da Grande Florianópolis
    i2 = i1 + 3
    mp = mapa_sc(mw, mh, t, destaque=[i1, i2], r=6)
    d = ImageDraw.Draw(mp)
    for n, i in (("1", i1), ("2", i2)):
        x, y = proj(PRAIAS[i]["lat"], PRAIAS[i]["lon"], mw, mh)
        cor = (ACCENT if n == "2" else ERRO) if rev else FG
        d.ellipse([x + 10, y - 22, x + 54, y + 22], fill=cor + (255,), outline=BG + (255,), width=3)
        tn = texto([(n, ON_ACCENT)], 30, "ExtraBold"); mp.alpha_composite(tn, (int(x + 32 - tn.width / 2), int(y - 18)))
    pn = cartao(1000, 940, LINE, BG2 + (235,))
    pn.alpha_composite(mp, (10, 20))
    cola(base, pn, 40, 410, clamp(lt / 0.3))
    for j, (n, txt1, txt2, cor, bom) in enumerate([("PICO 1", "vento bagunçando a parede", "janela curta", ERRO, False),
                                                   ("PICO 2", "swell alinhado", "melhor horário da manhã", ACCENT, True)]):
        k = (lt - 0.6 - 0.35 * j) / 0.3
        if k <= 0: continue
        certo = bom
        c = cartao(570, 400, (cor if rev else LINE), (SURFACE if rev and certo else BG2) + (245,), larg=5 if rev and certo else 3)
        dc = ImageDraw.Draw(c)
        c.alpha_composite(pilula(n, 30, ((cor if rev else FG)) + (255,), ON_ACCENT, padx=18, pady=8), (24, 22))
        c.alpha_composite(texto([("07:00", FG)], 60, "ExtraBold"), (380, 18))
        # ícone
        if bom:
            for q in range(3):
                dc.line([(40, 150 + q * 34), (300, 150 + q * 34)], fill=FG + (230,), width=6)
            c.alpha_composite(rotulo("satélite", 22, ON_ACCENT, INFO + (255,)), (330, 150))
        else:
            for q in range(3):
                pts = [(40 + x, 150 + q * 34 + 10 * math.sin(x / 18 + t * 6 + q)) for x in range(0, 260, 8)]
                dc.line(pts, fill=FG + (230,), width=5)
            seta(dc, 330, 175, 420, 160, FG + (230,), 6, 22)
        c.alpha_composite(texto([(txt1, FG)], 34, "ExtraBold"), (24, 270))
        c.alpha_composite(texto([(txt2, MUTED)], 30, "SemiBold"), (24, 320))
        alpha = clamp(k * 2) * (0.55 if rev and not certo else 1)
        cola(base, c, 450, 440 + j * 440, alpha, (1.03 + 0.01 * math.sin(t * 6)) if rev and certo else 1.0)
        if rev:
            carimbo_em(base, lt, a1 + (0 if certo else 0.25), "check" if certo else "x", 980, 470 + j * 440, 70)
    if a0 <= lt < a1:
        n = 3 - int(lt - a0); u = (lt - a0) % 1
        cam = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([8, 8, 212, 212], fill=BG2 + (245,), outline=LINE + (255,), width=10)
        d.arc([8, 8, 212, 212], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=10)
        ti = texto([(str(n), FG)], 110, "ExtraBold"); cam.alpha_composite(ti, ((220 - ti.width) // 2, (220 - ti.height) // 2 - 8))
        centro(base, cam, 1440, esc=1.1 - 0.1 * eo(u / 0.25))
        centro(base, rotulo("Crava nos comentários!", 36, ON_ACCENT, ACCENT + (255,)), 1590)
    if rev:
        k = (lt - a1 - 0.4) / 0.3
        if k > 0:
            centro(base, rotulo("No Banzeiro você descobre antes de ligar o carro.", 34, ON_ACCENT, FG + (255,)), 1430, alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))
    centro(base, texto([("simulação ilustrativa", MUTED)], 22, "SemiBold", 0.04), 1520 if not (a0 <= lt < a1) else 1650, alpha=0.8 * clamp(lt / 0.3))

def cena_placar(base, lt, t):
    centro(base, pilula("PLACAR FINAL · 07:10", 30, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.1), 175, alpha=clamp(lt / 0.25))
    for j, (tit, cor, itens, tipo) in enumerate([("TIME CHUTE", ERRO, ["Trânsito perdido", "Mar mexido", "0 ondas boas"], "x"),
                                                 ("TIME BANZEIRO", ACCENT, ["Decisão em segundos", "Janela limpa", "Queda salva"], "check")]):
        x = 40 + j * 510
        k = (lt - 0.15 - 0.15 * j) / 0.3
        if k <= 0: continue
        c = cartao(490, 900, cor, SURFACE + (235,), larg=5)
        c.alpha_composite(pilula(tit, 30, cor + (255,), ON_ACCENT, padx=18, pady=10), (24, 26))
        cola(base, c, x, 300, clamp(k * 2))
        d = ImageDraw.Draw(base)
        hx = x + 245
        img_b = Image.new("RGBA", (490, 320), (0, 0, 0, 0)); db = ImageDraw.Draw(img_b)
        boneco(db, 245, 300, t, 1.3, "triste" if j == 0 else "feliz", "baixo" if j == 0 else "cima")
        cola(base, img_b, x, 380, clamp(k * 2))
        for i, it in enumerate(itens):
            st = 0.5 + 0.45 * i + 0.2 * j
            kk = (lt - st) / 0.22
            if kk <= 0: continue
            yy = 760 + i * 130
            centro(base, icone(tipo, 64), yy, cx=x + 60, alpha=clamp(kk * 2), esc=1.5 - 0.5 * eback(kk))
            tl = texto([(it, FG)], 38 if len(it) < 16 else 32, "ExtraBold")
            cola(base, tl, x + 106, yy - tl.height / 2, clamp(kk * 2), 1.2 - 0.2 * eback(kk))
    k = (lt - 2.4) / 0.3
    if k > 0:
        centro(base, texto([("E o seu pico agora?", FG)], 54, "ExtraBold"), 1290, alpha=clamp(k * 2))
        centro(base, texto([("Tá bom ou só espuma?", ACCENT)], 54, "ExtraBold"), 1360, alpha=clamp((k - 0.3) * 2))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(60), 220, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto("Para de perder", 78, "ExtraBold", -0.02), 360, alpha=clamp(ap(0.2) * 2))
    centro(base, texto([("queda no chute.", ACCENT)], 78, "ExtraBold", -0.02), 450, alpha=clamp(ap(0.35) * 2))
    mp = mapa_sc(220, 460, t, acende=clamp(ap(0.6, 1.2)), r=5)
    cola(base, mp, 150, 545, clamp(ap(0.5) * 2))
    k = ap(1.2)
    if k > 0:
        centro(base, texto([("22 praias de SC", FG)], 52, "ExtraBold"), 640, cx=700, alpha=clamp(k * 2))
        for i, ln in enumerate(["melhor pico perto de você", "7 dias + melhor dia", "hora a hora · satélite", "atualizado a cada hora"]):
            centro(base, texto([(ln, MUTED)], 30, "Bold"), 710 + i * 48, cx=700, alpha=clamp((k - 0.2 * i - 0.3) * 2))
    k = ap(3.0)
    if k > 0:
        pul = 1 + 0.04 * math.sin(lt * 7)
        centro(base, pilula(TL.URL, 56, FG + (255,), ON_ACCENT, padx=44, pady=20), 1090, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, pilula("TESTA O SEU PICO", 44, ACCENT + (255,), ON_ACCENT, padx=44, pady=22), 1215, alpha=clamp((k - 0.3) * 2), esc=pul)
        if lt > 3.6: anel_toque(base, 760, 1225, (lt - 3.6) % 1.4)
        centro(base, texto([("LINK NA BIO", FG)], 40, "ExtraBold", 0.12), 1315, alpha=clamp((k - 0.5) * 2))
    k = ap(5.4)
    if k > 0:
        centro(base, texto([("manda pro amigo do", MUTED)], 38, "Bold"), 1405, alpha=clamp(k * 2))
        centro(base, pilula("TIME CHUTE", 36, ERRO + (255,), ON_ACCENT, padx=24, pady=12), 1470, alpha=clamp(k * 2), esc=0.8 + 0.2 * eback(k))
    centro(base, texto([("@banzeirosurf", FG)], 34, "ExtraBold"), 1555, alpha=clamp(ap(6.5) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 34, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 34, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (215,))
        centro(base, fundo, 1700 + i * 48); centro(base, img, 1700 + i * 48)

CENAS_FN = {"round1": lambda b, lt, t: cena_round(b, lt, t, "round1", ROUND_TIT["round1"]),
            "round2": lambda b, lt, t: cena_round(b, lt, t, "round2", ROUND_TIT["round2"]),
            "round3": lambda b, lt, t: cena_round(b, lt, t, "round3", ROUND_TIT["round3"]),
            "pausa": cena_pausa, "placar": cena_placar, "cta": cena_cta}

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
    if cid == "gancho" and 0 <= (lt - 1.05) * FPS < 6:
        k = 1 - (lt - 1.05) * FPS / 6; dx = int(9 * k * math.sin(fi * 2.3)); dy = int(9 * k * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    return img

def _trab(args):
    fi, hook, leg = args
    return render_quadro(fi, hook, leg).tobytes()

def capa(saida):
    base = FUNDO.copy()
    a = fundo_faixa(CHUTE); mar(a, 1.0, False); etiqueta_time(a, CHUTE)
    boneco(ImageDraw.Draw(a), 300, 570, 1.0, 1.15, "triste")
    a.alpha_composite(icone("x", 90), (880, 470))
    b = fundo_faixa(BANZ); onda_drop(b, 1.0, 1.0); etiqueta_time(b, BANZ)
    b.alpha_composite(icone("check", 90), (880, 470))
    cola(base, a, 40, 470); cola(base, b, 40, 1150)
    centro(base, texto("Time Chute ou", 96, "ExtraBold", -0.02), 230)
    centro(base, texto([("Time Banzeiro?", ACCENT)], 96, "ExtraBold", -0.02), 340)
    relogio_central(base, 6.0, y=1110)
    centro(base, assinatura(40), 1820)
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

def renderiza(com_legenda, saida_dir):
    os.makedirs(saida_dir, exist_ok=True)
    hook = TL.HOOK_PRINCIPAL
    nf = int(round(TL.duracao_total() * FPS))
    so_video = os.path.join(saida_dir, "_video.mp4")
    with Pool(os.cpu_count()) as pool:
        _encode(so_video, pool.imap(_trab, [(fi, hook, com_legenda) for fi in range(nf)], chunksize=8), nf, "vídeo")
    trilha = os.path.join(saida_dir, "_audio.wav")
    audio.monta(hook, trilha)
    final = os.path.join(saida_dir, "banzeiro_duelo.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", so_video, "-i", trilha, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
    with open(os.path.join(saida_dir, "legendas.srt"), "w") as f: f.write(TL.srt(hook))
    for x in (so_video, trilha): os.remove(x)
    print(final)

def renderiza_cena(cid, saida_dir):
    c = next(c for c in TL.cenas() if c["id"] == cid)
    a, b = int(round(c["inicio"] * FPS)), int(round((c["inicio"] + c["dur"]) * FPS))
    saida = os.path.join(saida_dir, f"cena_{cid}.mp4")
    with Pool(os.cpu_count()) as pool:
        _encode(saida, pool.imap(_trab, [(fi, TL.HOOK_PRINCIPAL, False) for fi in range(a, b)], chunksize=4), b - a, cid)
    print(saida)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--legendas", action="store_true")
    ap.add_argument("--capa", action="store_true")
    ap.add_argument("--cena", choices=["gancho"] + [c[0] for c in TL.CENAS])
    ap.add_argument("--quadros", nargs="*", type=float)
    ap.add_argument("--saida", default=os.path.join(PASTA, "out"))
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    if a.capa:
        capa(os.path.join(a.saida, "capa_duelo.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), TL.HOOK_PRINCIPAL, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(a.legendas, a.saida)
