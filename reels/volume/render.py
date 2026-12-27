"""Renderiza o Reels "Volume da prancha (litragem)" (1080x1920, 30 fps, 59 s).

Corte lateral na linha d'água com o bonequinho remando: a mesma cena com pouco volume
(senta fundo), equilibrado e muito volume (boia alto), mais um mini patinho (duck-dive)
em cada faixa, medidor de litros com ~L/kg (referência ~75 kg) e barras comparativas.
Depois: distribuição da espuma (duas pranchas de 30 L em corte transversal), convite
para o site (banzeirosurf.com: olhar o mar antes de escolher a prancha) e CTA.

Uso:
    python3 render.py                 # gancho principal (A)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos (o corpo é renderizado uma vez só)
    python3 render.py --cena alto     # uma cena isolada
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 5 20  # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional: midia/locucao/<cena>.wav (gancho, volume, pouco, medio, alto, espuma,
site, cta; gancho_B.wav ...).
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

def mistura(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

def virgula(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")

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

def peca(base, lt, txt, y=175):
    centro(base, pilula(txt, 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), y, alpha=clamp(lt / 0.25))

def titulo(base, lt, txt, y=275, tam=96, cor=FG):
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
        d.ellipse([0, 0, s - 1, s - 1], fill=(ERRO if tipo == "x" else ACCENT) + (255,))
        lw = int(s * 0.11)
        if tipo == "x":
            for a in (1, -1):
                d.line([(s * 0.32, s * (0.5 - 0.18 * a)), (s * 0.68, s * (0.5 + 0.18 * a))], fill=ON_ACCENT + (255,), width=lw)
        else:
            d.line([(s * 0.27, s * 0.52), (s * 0.44, s * 0.68), (s * 0.74, s * 0.34)], fill=ON_ACCENT + (255,), width=lw, joint="curve")
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def carimbo(base, lt, st, tipo, cx, cy, tam=90):
    k = (lt - st) / 0.25
    if k > 0: centro(base, icone(tipo, tam), cy, alpha=clamp(k * 2), esc=1.5 - 0.5 * eback(k), cx=cx)

def selo(base, lt, st, txt, y, cor=ACCENT, cor_txt=ON_ACCENT, tam=36, fim=None):
    k = (lt - st) / 0.3
    if k <= 0: return
    a = clamp(k * 2) * (1 if fim is None else clamp((fim - lt) / 0.25))
    centro(base, rotulo(txt, tam, cor_txt, cor + (255,)), y, alpha=a, esc=0.85 + 0.15 * eback(k))

# ---------------------------------------------------------------------------
# linha d'água (corte lateral): prancha com espessura, bonequinho remando
# k: 0 = pouco volume (afunda), 0.5 = equilibrado, 1 = muito volume (boia alto)
# ---------------------------------------------------------------------------
def esp(k):      # espessura máxima da prancha (px, escala 1)
    return 30 + 30 * k

def afundado(k):  # fração da espessura abaixo da linha d'água (>1: deck lavado)
    return 1.28 - 0.95 * k

def prancha_pts(x0, L, yb, T, s):
    """retorna (deck, fundo) como listas de pontos; bico à direita com rocker."""
    deck, fundo = [], []
    for i in range(41):
        u = i / 40
        x = x0 + L * u
        rk = 46 * s * max(0, (u - 0.72) / 0.28) ** 2.2 + 10 * s * max(0, (0.12 - u) / 0.12) ** 2
        th = T * (math.sin(math.pi * min(1, max(0, u * 0.94 + 0.03))) ** 0.55)
        fundo.append((x, yb - rk)); deck.append((x, yb - rk - th))
    return deck, fundo

def linha_dagua(w, h, t, k, remando=True, rotulos=True, empuxo=True, suor=None, rapidez=None):
    s = w / 1000
    z = max(s * 1.45, 0.9)     # escala do boneco e da prancha
    img = cartao(w, h)
    cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = h * 0.56
    T = esp(k) * z
    L = min(600 * z, w * 0.84); x0 = w * 0.5 - L / 2
    bob = 3 * z * math.sin(t * 2.6)
    yb = yw + T * afundado(k) + bob          # fundo da prancha no meio
    deck, fundo = prancha_pts(x0, L, yb, T, z)
    # céu levemente mais claro
    for y in range(0, int(yw), 6): d.rectangle([0, y, w, y + 6], fill=mistura(BG2, SURFACE, 0.25 * y / yw) + (255,))
    # bonequinho deitado (atrás da água)
    def dk(u): i = int(u * 40); return deck[min(40, max(0, i))]
    corp = FG + (255,); lw = max(3, int(13 * z))
    pe = dk(0.08); quad = dk(0.34); omb = dk(0.6)
    d.line([(pe[0], pe[1] - 8 * z), (quad[0], quad[1] - 13 * z), (omb[0], omb[1] - 17 * z)], fill=corp, width=lw, joint="curve")
    cx, cy = omb[0] + 26 * z, omb[1] - 32 * z
    r = 20 * z
    vel = 6.5 if rapidez is None else rapidez
    if remando:
        for fase, al in ((0, 255), (math.pi, 150)):
            a = t * vel + fase
            hx, hy = omb[0] + 10 * z + 52 * z * math.cos(a), omb[1] + 6 * z + 46 * z * math.sin(a)
            d.line([(omb[0], omb[1] - 16 * z), (hx, hy)], fill=FG + (al,), width=max(3, int(10 * z)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=corp)
    d.ellipse([cx + 6 * z, cy - 6 * z, cx + 12 * z, cy], fill=BG + (255,))
    if suor:
        for j, (dx, dy) in enumerate([(-26, -18), (22, -24), (-32, 2)]):
            f = (t * 2.2 + j * 0.33) % 1
            x, y = cx + dx * z * (1 + f * 0.6), cy + dy * z - f * 12 * z
            d.ellipse([x - 5 * z, y - 5 * z, x + 5 * z, y + 6 * z], fill=INFO + (int(255 * (1 - f)),))
    # prancha
    d.polygon(deck + fundo[::-1], fill=CREAM + (255,))
    d.line(deck, fill=ACCENT + (255,), width=max(2, int(4 * z)))
    d.line([(x0 + L * 0.06, (deck[2][1] + fundo[2][1]) / 2)] + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(deck[3:37], fundo[3:37])],
           fill=EDGE + (160,), width=max(1, int(2 * z)))   # longarina
    # água por cima (tinge o que está submerso)
    sup = [(x, yw + 3 * s * math.sin(x / (40 * s) + t * 3) + 2 * s * math.sin(x / (17 * s) - t * 4.4)) for x in range(-6, w + 7, 6)]
    agua = Image.new("RGBA", (w, h), (0, 0, 0, 0)); da = ImageDraw.Draw(agua)
    da.polygon(sup + [(w + 6, h), (-6, h)], fill=TEAL + (175,))
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dg = ImageDraw.Draw(grad)
    for y in range(int(yw), h, 6): dg.rectangle([0, y, w, y + 6], fill=BG2 + (int(min(150, (y - yw) * 0.9)),))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon(sup + [(w + 6, h), (-6, h)], fill=255)
    grad.putalpha(ImageChops.darker(grad.getchannel("A"), m)); agua.alpha_composite(grad)
    cam.alpha_composite(agua); d = ImageDraw.Draw(cam)
    d.line(sup, fill=FG + (230,), width=max(2, int(4 * s)))
    if afundado(k) > 1.0:   # deck lavado: espuma sobre a prancha
        for j in range(14):
            x = x0 + L * (0.12 + 0.05 * j); y = yw - 2 * s + 3 * s * math.sin(t * 5 + j)
            rr = (4 + j % 3) * s
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=FG + (190,))
    # rastro da remada
    if remando:
        n = int(3 + 9 * k)
        for j in range(n):
            f = (t * (0.6 + 0.9 * k) + j / n) % 1
            x = x0 - 10 * s - f * 300 * s; y = yw + (6 + (j % 3) * 7) * s
            d.line([(x, y), (x - (30 + 40 * k) * s, y)], fill=FG + (int(170 * (1 - f)),), width=max(2, int(3 * s)))
    # empuxo
    if empuxo:
        na = 5
        comp = (34 + 70 * k) * s
        for j in range(na):
            x = x0 + L * (0.15 + 0.17 * j)
            ybase = fundo[int((0.15 + 0.17 * j) * 40)][1] + 14 * s
            ph = (t * 1.2 + j * 0.2) % 1
            al = int(200 * (0.6 + 0.4 * math.sin(ph * math.pi * 2)))
            seta(d, x, ybase + comp + 10 * s, x, ybase + 4 * s, INFO + (al,), max(3, int(7 * s)), int(22 * s))
    if rotulos:
        tl = texto([("linha d'água", FG)], int(24 * max(s, 0.75)), "Bold", 0.04)
        cam.alpha_composite(tl, (int(w - tl.width - 22 * s), int(yw + 14 * s)))
    img.alpha_composite(recorta(cam))
    return img, (yw, x0, L, deck, fundo)

# ---------------------------------------------------------------------------
# patinho (duck-dive): a espuma passa; quanto menos volume, mais fundo a prancha vai
# ---------------------------------------------------------------------------
CICLO_PAT = 3.0

def patinho(w, h, t, k, rot=True):
    s = w / 1000
    img = cartao(w, h)
    cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = h * 0.3
    for y in range(int(yw), h, 4): d.rectangle([0, y, w, y + 4], fill=mistura(TEAL, BG2, (y - yw) / (h - yw) * 0.8) + (255,))
    f = (t % CICLO_PAT) / CICLO_PAT
    prof_max = (h - yw) * (0.72 - 0.56 * k)   # pouco volume afunda mais
    mergulho = math.sin(math.pi * clamp((f - 0.12) / 0.62)) ** 0.8
    yb = yw + 14 * s + prof_max * mergulho
    xf = w * (1.15 - 1.45 * f)                 # frente da espuma (vai da direita pra esquerda)
    prof_esp = (h - yw) * 0.36
    acerto = prof_max < prof_esp * 0.95
    recuo = 0.0
    if acerto and xf < w * 0.6: recuo = min(1, (w * 0.6 - xf) / (w * 0.4)) * 110 * s
    bx = w * 0.42 - recuo
    # prancha + bonequinho (silhueta)
    L, T = 300 * s, (12 + 10 * k) * s
    ang = -0.35 * math.cos(math.pi * clamp((f - 0.12) / 0.62)) * (1 if 0.12 < f < 0.74 else 0)
    pts = []
    for i in range(21):
        u = i / 20; x = -L / 2 + L * u; y = -T * math.sin(math.pi * u) ** 0.6
        pts.append((x, y))
    pts += [(x, 0) for x, _ in pts[::-1]]
    ca, sa = math.cos(ang), math.sin(ang)
    P = [(bx + x * ca - y * sa, yb + x * sa + y * ca) for x, y in pts]
    d.polygon(P, fill=CREAM + (255,))
    hx, hy = bx + 40 * s * ca + 34 * s * sa, yb + 40 * s * sa - 34 * s * ca
    d.line([(bx - 90 * s * ca, yb - 90 * s * sa - 16 * s), (hx, hy)], fill=FG + (255,), width=max(3, int(10 * s)))
    d.ellipse([hx - 14 * s, hy - 14 * s, hx + 14 * s, hy + 14 * s], fill=FG + (255,))
    # espuma (turbilhão) por cima
    esp_l = Image.new("RGBA", (w, h), (0, 0, 0, 0)); de = ImageDraw.Draw(esp_l)
    for j in range(70):
        u = (j * 0.618) % 1; v = (j * 0.371) % 1
        x = xf + u * 360 * s + 10 * s * math.sin(t * 7 + j)
        y = yw - 26 * s + v * (prof_esp + 26 * s) * (1 - 0.55 * u)
        rr = (16 - 8 * v) * s
        de.ellipse([x - rr, y - rr, x + rr, y + rr], fill=FG + (int(215 - 110 * v),))
    cam.alpha_composite(esp_l); d = ImageDraw.Draw(cam)
    # bolhas subindo da prancha
    for j in range(10):
        g = (t * 0.9 + j * 0.1) % 1
        x = bx - 120 * s + j * 26 * s + 6 * s * math.sin(t * 5 + j)
        y = yb - g * (yb - yw)
        rr = (3 + j % 3) * s
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=FG + (int(200 * (1 - g)),), width=2)
    d.line([(0, yw), (w, yw)], fill=FG + (200,), width=max(2, int(3 * s)))
    img.alpha_composite(recorta(cam))
    if rot:
        img.alpha_composite(texto([("PATINHO (duck-dive)", MUTED)], int(22 * max(s, 0.9)), "ExtraBold", 0.1), (int(22 * s), 16))
        if f > 0.45:
            ok = not acerto
            r = rotulo("passa por baixo" if ok else "a espuma te pega", 26, ON_ACCENT, (ACCENT if ok else ERRO) + (255,))
            img.alpha_composite(r, (w - r.width - 22, 14))
    return img

# ---------------------------------------------------------------------------
# medidor de litros e barras
# ---------------------------------------------------------------------------
LMIN, LMAX = 24, 44

def medidor(base, faixa, ant, u, y=405, alpha=1.0):
    """faixa: (lmin, lmax) atual; ant: faixa anterior; u: 0..1 transição."""
    k = u * u * (3 - 2 * u)
    a = ant[0] + (faixa[0] - ant[0]) * k; b = ant[1] + (faixa[1] - ant[1]) * k
    img = Image.new("RGBA", (1000, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    x0, x1, yb = 40, 960, 70
    X = lambda l: x0 + (x1 - x0) * (l - LMIN) / (LMAX - LMIN)
    d.rounded_rectangle([x0, yb - 10, x1, yb + 10], radius=10, fill=BG2 + (255,), outline=LINE + (255,), width=2)
    for l in range(LMIN, LMAX + 1, 2):
        d.line([(X(l), yb + 14), (X(l), yb + (24 if l % 4 == 0 else 18))], fill=MUTED + (200,), width=2)
        if l % 4 == 0:
            tn = texto([(str(l), MUTED)], 20, "Bold"); img.alpha_composite(tn, (int(X(l) - tn.width / 2), yb + 28))
    d.rounded_rectangle([X(a), yb - 14, X(b), yb + 14], radius=14, fill=ACCENT + (255,))
    mais = "+" if faixa[1] >= 42 and k > 0.9 else ""
    tl = texto([(f"~{round(a)}–{round(b)}{mais} L", FG)], 40, "ExtraBold", -0.01)
    lk = texto([(f"~{virgula(a / TL.PESO_REF)}–{virgula(b / TL.PESO_REF)}{mais} L/kg", INFO)], 28, "ExtraBold")
    cxm = clamp((X(a) + X(b)) / 2, 260, 740)
    img.alpha_composite(tl, (int(cxm - (tl.width + lk.width + 20) / 2), 2))
    img.alpha_composite(lk, (int(cxm - (tl.width + lk.width + 20) / 2 + tl.width + 20), 12))
    cola(base, img, 40, y, alpha)

BARRAS_N = [("REMADA", ACCENT), ("PATINHO", INFO), ("CONTROLE NA CAVADA", BAR), ("ESTABILIDADE", CREAM)]

def cartao_barras(vals, ant, u):
    img = cartao(1000, 250); d = ImageDraw.Draw(img)
    k = u * u * (3 - 2 * u)
    for i, (nm, cor) in enumerate(BARRAS_N):
        y = 24 + i * 56
        img.alpha_composite(texto([(nm, FG)], 26, "ExtraBold", 0.06), (30, y))
        x0 = 420
        d.rounded_rectangle([x0, y + 2, 970, y + 30], radius=14, fill=BG + (255,), outline=LINE + (255,), width=2)
        v = ant[i] + (vals[i] - ant[i]) * k
        if v > 0.02: d.rounded_rectangle([x0 + 3, y + 5, x0 + 3 + 544 * v, y + 27], radius=11, fill=cor + (255,))
    return img

def nota_ref(base, alpha, y=1810):
    centro(base, texto([("ref. surfista ~75 kg · faixas aproximadas: mudam com nível, preparo, idade e onda", MUTED)], 22, "SemiBold", 0.02), y, alpha=alpha * 0.9)

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    for j, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [250, 345, 470])):
        st = 0.05 + j * 0.25; v = (lt - st) / 0.25
        if v <= 0: continue
        tam = 112 if dest else 84
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if dest else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(v * 2), esc=(1.3 - 0.3 * eback(v)) if dest else (0.9 + 0.1 * eback(v)))
    # afundando (litragem de pró) × deslizando alto (quebra no 1,5 s)
    if lt < 1.5:
        k = -0.25 * eo(lt / 1.2)
        pn, _ = linha_dagua(1000, 640, t, k, suor=True, rapidez=11)
        cola(base, pn, 40, 620, clamp(lt / 0.2))
        centro(base, rotulo("litragem de pró: ~24 L", 34, ON_ACCENT, ERRO + (255,)), 690, alpha=clamp((lt - 0.2) / 0.2))
    else:
        u = (lt - 1.5)
        for j, (kk, txt, cor, tipo) in enumerate([(-0.25, "afunda", ERRO, "x"), (0.85, "desliza", ACCENT, "check")]):
            pn, _ = linha_dagua(490, 640, t, kk, suor=(j == 0), rapidez=11 if j == 0 else 5, rotulos=False, empuxo=False)
            pn.alpha_composite(pilula(txt, 30, cor + (255,), ON_ACCENT, padx=18, pady=10), (20, 20))
            cola(base, pn, 40 + j * 510, 620 + (1 - eo(u / 0.25)) * 60 * (1 if j else -1), clamp(u / 0.15))
            carimbo(base, lt, 1.7 + 0.2 * j, tipo, 40 + j * 510 + 430, 680, 70)
    centro(base, texto([("volume errado trava o surf inteiro", MUTED)], 34, "Bold"), 1320, alpha=clamp((lt - 1.8) / 0.3))

def cena_volume(base, lt, t):
    peca(base, lt, "O QUE É LITRAGEM")
    titulo(base, lt, [("Litros = ", FG), ("flutuação", ACCENT)], y=275, tam=96)
    ch = ["comprimento", "largura", "espessura", "curvas"]
    xs = [170, 400, 640, 880]
    for j, (c, x) in enumerate(zip(ch, xs)):
        kk = (lt - 0.3 - 0.15 * j) / 0.3
        if kk > 0: centro(base, pilula(c, 26, SURFACE + (255,), FG, padx=16, pady=8, borda=LINE + (255,)), 380, cx=x, alpha=clamp(kk * 2), esc=0.8 + 0.2 * eback(kk))
    for j, x in enumerate(xs[:-1]):
        if lt > 0.6 + 0.15 * j: centro(base, texto([("×", MUTED)], 30, "ExtraBold"), 380, cx=(x + xs[j + 1]) / 2 + 2)
    kk = (lt - 1.2) / 0.3
    if kk > 0: centro(base, texto([("= o espaço total que a prancha ocupa", FG)], 34, "Bold"), 448, alpha=clamp(kk * 2))
    # volume oscilando: afunda ↔ boia
    osc = 0.5 + 0.5 * math.sin((lt - 2.0) * 2.0) if lt > 2.0 else 0.5
    pn, (yw, x0, L, deck, fundo) = linha_dagua(1000, 640, t, osc, remando=False)
    cola(base, pn, 40, 520, clamp(lt / 0.3))
    ltr = 24 + 20 * osc
    centro(base, pilula(f"~{round(ltr)} L", 44, ACCENT + (255,), ON_ACCENT, padx=24, pady=10), 600, cx=540, alpha=clamp(lt / 0.3))
    for j, (txt, cor, cx, ativo) in enumerate([("− litros = afunda mais", ERRO, 290, osc < 0.4), ("+ litros = boia mais alto", INFO, 790, osc > 0.6)]):
        kk = (lt - 2.2 - 0.3 * j) / 0.3
        if kk > 0:
            centro(base, rotulo(txt, 32, ON_ACCENT, cor + (255,)), 1210, cx=cx, alpha=clamp(kk * 2) * (1 if ativo else 0.4),
                   esc=1.06 if ativo else 0.94)
    centro(base, texto([("setas = empuxo (a água empurrando a prancha pra cima)", MUTED)], 26, "SemiBold"), 1280, alpha=clamp((lt - 1.5) / 0.3))
    nota_ref(base, clamp((lt - 0.5) / 0.3), y=1340)

def cena_faixa(base, lt, t, nome):
    F = TL.FAIXAS[nome]; i = TL.ORDEM.index(nome)
    peca(base, lt, f"{i + 1}/3 · FAIXA DE VOLUME")
    titulo(base, lt, F["nome"], y=265, tam=100, cor=ACCENT)
    centro(base, texto([(F["sub"], MUTED)], 36, "SemiBold"), 345, alpha=clamp((lt - 0.15) / 0.3))
    ant = TL.FAIXAS[TL.ORDEM[i - 1]] if i else F
    medidor(base, (F["lmin"], F["lmax"]), (ant["lmin"], ant["lmax"]) if i else (F["lmin"], F["lmax"]), clamp((lt - 0.2) / 0.8), y=395, alpha=clamp(lt / 0.3))
    kk = F["k"] if i == 0 else ant["k"] + (F["k"] - ant["k"]) * eo(clamp((lt - 0.2) / 0.8))
    pn, (yw, x0, L, deck, fundo) = linha_dagua(1000, 470, t, kk, suor=(nome == "pouco" and lt > 4.0),
                                              rapidez={"pouco": 10, "medio": 7, "alto": 5}[nome])
    cola(base, pn, 40, 560, clamp(lt / 0.3))
    pat = patinho(1000, 270, max(0, lt - 0.6), kk)
    cola(base, pat, 40, 1050, clamp((lt - 0.5) / 0.3))
    vals = F["barras"]; vant = ant["barras"] if i else (0, 0, 0, 0)
    cola(base, cartao_barras(vals, vant, clamp((lt - 0.5) / 0.8)), 40, 1340, clamp((lt - 0.4) / 0.3))
    # selos por faixa
    if nome == "pouco":
        selo(base, lt, 1.2, "senta fundo · crava a borda", 610, ACCENT, tam=30, fim=4.0)
        selo(base, lt, 4.0, "O preço: remada pesada, entra tarde", 610, ERRO, tam=30)
    elif nome == "medio":
        selo(base, lt, 1.2, "equilíbrio na linha d'água", 610, ACCENT, tam=30, fim=3.0)
        selo(base, lt, 3.0, "entra bem · embalo · fura sem sofrer", 610, ACCENT, tam=30)
    else:
        selo(base, lt, 1.2, "boia alto · rema fácil · entra cedo", 610, ACCENT, tam=30, fim=4.4)
        selo(base, lt, 4.4, "O preço: patinho difícil, borda quica", 610, ERRO, tam=30)
        selo(base, lt, 5.8, "mid-length / longboard: ~45–90+ L", 1000, SURFACE, FG, tam=26, fim=7.8)
    nota_ref(base, clamp((lt - 0.4) / 0.3), y=1625)

# distribuição da espuma: corte transversal (de borda a borda)
def secao(w, h, tipo, t, k_rev):
    img = cartao(w, h); d = ImageDraw.Draw(img)
    cx, yb = w / 2, h * 0.7
    larg = w * 0.84
    pts_top, pts_bot = [], []
    for i in range(61):
        u = i / 60; x = cx - larg / 2 + larg * u; v = abs(2 * u - 1)
        if tipo == "peito":   # domo no meio, borda fina
            th = 150 * (1 - v ** 2) ** 1.4 + 14 * (1 - v ** 8)
        else:                 # espuma espalhada, borda grossa (boxy)
            th = 108 * (1 - v ** 6) ** 0.9 + 6
        pts_top.append((x, yb - th)); pts_bot.append((x, yb + 10 * (1 - v ** 2)))
    d.polygon(pts_top + pts_bot[::-1], fill=CREAM + (255,), outline=ACCENT + (255,))
    d.line(pts_top, fill=ACCENT + (255,), width=4)
    # destaque de onde a espuma está
    hl = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dh = ImageDraw.Draw(hl)
    pul = 0.6 + 0.4 * math.sin(t * 4)
    if tipo == "peito":
        dh.ellipse([cx - 110, yb - 150, cx + 110, yb + 4], fill=ACCENT + (int(110 * pul * k_rev),))
    else:
        for sx in (-1, 1):
            dh.ellipse([cx + sx * larg * 0.39 - 55, yb - 115, cx + sx * larg * 0.39 + 55, yb + 6], fill=INFO + (int(120 * pul * k_rev),))
    msk = Image.new("L", (w, h), 0); ImageDraw.Draw(msk).polygon(pts_top + pts_bot[::-1], fill=255)
    hl.putalpha(ImageChops.darker(hl.getchannel("A"), msk)); img.alpha_composite(hl)
    d = ImageDraw.Draw(img)
    # setas para a borda
    by = pts_top[3][1]
    seta(d, w * 0.2, h * 0.2, cx - larg / 2 + 14, by - 8, FG + (220,), 4, 18)
    tb = texto([("borda fina" if tipo == "peito" else "borda grossa", FG)], 26, "ExtraBold")
    img.alpha_composite(tb, (int(w * 0.08), int(h * 0.2 - 44)))
    img.alpha_composite(pilula("30 L", 40, ACCENT + (255,), ON_ACCENT, padx=22, pady=10), (int(w / 2 - 64), int(h * 0.76)))
    return img

def cena_espuma(base, lt, t):
    peca(base, lt, "DICA RELÂMPAGO · DISTRIBUIÇÃO")
    titulo(base, lt, [("Onde a ", FG), ("espuma", ACCENT), (" fica", FG)], y=275, tam=94)
    centro(base, texto([("corte transversal, de borda a borda", MUTED)], 30, "SemiBold"), 352, alpha=clamp((lt - 0.2) / 0.3))
    kr = clamp((lt - 1.4) / 0.5)
    for j, (tipo, tit, linhas, cor) in enumerate([
            ("peito", "ESPUMA NO PEITO", ["rema bem", "e crava a borda fácil"], ACCENT),
            ("borda", "ESPUMA NAS BORDAS", ["boia muito de lado,", "mais força pra cavar"], INFO)]):
        kk = (lt - 0.3 - 0.3 * j) / 0.35
        if kk <= 0: continue
        sc = secao(490, 420, tipo, t, kr)
        x = 40 + j * 510
        cola(base, sc, x + (1 - eo(kk)) * (-80 if j == 0 else 80), 420, clamp(kk * 2))
        k2 = (lt - 1.6 - 0.5 * j) / 0.3
        if k2 > 0:
            centro(base, pilula(tit, 26, cor + (255,), ON_ACCENT, padx=16, pady=8), 880, cx=x + 245, alpha=clamp(k2 * 2))
            for m, ln in enumerate(linhas):
                centro(base, texto([(ln, FG)], 32, "Bold"), 940 + m * 44, cx=x + 245, alpha=clamp(k2 * 2))
    k3 = (lt - 3.4) / 0.3
    if k3 > 0:
        centro(base, rotulo("Mesma litragem, prancha completamente diferente.", 34, ON_ACCENT, FG + (255,)), 1110, alpha=clamp(k3 * 2), esc=0.85 + 0.15 * eback(k3))
    k4 = (lt - 4.6) / 0.3
    if k4 > 0:
        partes = [("volume", ACCENT), (" + ", MUTED), ("distribuição", INFO), (" + ", MUTED), ("rocker", BAR), (" + ", MUTED), ("formato", FG)]
        centro(base, texto(partes, 44, "ExtraBold", -0.01), 1210, alpha=clamp(k4 * 2))
        centro(base, texto([("é isso que define a sensação na água", MUTED)], 30, "SemiBold"), 1268, alpha=clamp(k4 * 2))

def onda_card(w, h, t, grande, titulo_txt, sub):
    img = cartao(w, h); cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = h * 0.72
    xc = w * 0.5 + 8 * math.sin(t * 0.8)
    A, wb, wf = (180, 120, 50) if grande else (60, 170, 150)
    sup = [(x, yw - A * math.exp(-((x - xc) / (wb if x < xc else wf)) ** 2)) for x in range(-6, w + 7, 4)]
    d.polygon(sup + [(w + 6, h), (-6, h)], fill=TEAL + (230,))
    d.line(sup, fill=FG + (255,), width=4)
    if grande:
        yc = yw - A
        lab = [(xc - 4, yc + 2), (xc + 34, yc - 4), (xc + 64, yc + 22), (xc + 72, yc + 70)]
        d.line(lab, fill=TEAL + (255,), width=26, joint="curve"); d.line(lab, fill=FG + (255,), width=5, joint="curve")
    else:
        for j in range(12):
            x = xc + 20 + j * 12; y = yw - A * math.exp(-((x - xc) / wf) ** 2) - 4
            d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=FG + (200,))
    img.alpha_composite(recorta(cam))
    img.alpha_composite(pilula(titulo_txt, 30, SURFACE + (255,), FG, padx=18, pady=8, borda=LINE + (255,)), (20, 20))
    for m, ln in enumerate(sub):
        img.alpha_composite(texto([(ln, FG if m == 0 else MUTED)], 30 if m == 0 else 24, "ExtraBold" if m == 0 else "SemiBold"), (24, 84 + m * 40))
    return img

DIAS = [(1.8, "HOJE", "0,6 m", "7 s", "terral fraco", "mar pequeno e fraco", "dia de mais litros", INFO),
        (4.6, "SÁBADO", "1,8 m", "13 s", "terral fraco", "mar grande e cavado", "dia de menos litros", ACCENT)]

def navegador(lt, t):
    """card de navegador com o endereço sendo digitado e o card de previsão do dia."""
    w, h = 880, 760
    img = cartao(w, h, LINE, BG2 + (245,), raio=40, larg=4); d = ImageDraw.Draw(img)
    for j, c in enumerate([ERRO, ACCENT, BAR]): d.ellipse([34 + j * 34, 32, 56 + j * 34, 54], fill=c + (255,))
    d.rounded_rectangle([150, 22, w - 30, 66], radius=22, fill=BG + (255,), outline=LINE + (255,), width=2)
    a0, a1 = TL.DIGITA
    n = int(len(TL.URL) * clamp((lt - a0) / (a1 - a0)))
    txt = TL.URL[:n] + ("|" if lt < a1 + 0.4 and int(t * 3) % 2 == 0 else "")
    img.alpha_composite(texto([(txt or " ", FG)], 28, "Bold"), (176, 28))
    d.line([(0, 90), (w, 90)], fill=LINE + (255,), width=2)
    if lt < a1 + 0.1:
        return img
    img.alpha_composite(assinatura(34), (34, 112))
    atual = [x for x in DIAS if x[0] <= lt]
    dia = atual[-1] if atual else DIAS[0]
    st, nome, alt, per, vento, mar, litros, cor = dia
    k = eo((lt - st) / 0.35) if atual else eo((lt - a1) / 0.4)
    card = cartao(w - 68, 520, cor, SURFACE + (240,), raio=28, larg=3)
    card.alpha_composite(texto([("SEU PICO · " + nome, MUTED)], 26, "ExtraBold", 0.1), (30, 26))
    for m, (rot_, val) in enumerate([("ONDAS", alt), ("PERÍODO", per), ("VENTO", vento)]):
        x = 30 + m * 268
        card.alpha_composite(texto([(rot_, MUTED)], 22, "ExtraBold", 0.12), (x, 84))
        card.alpha_composite(texto([(val, FG)], 54 if m < 2 else 36, "ExtraBold", -0.02), (x, 116 if m < 2 else 128))
    dc = ImageDraw.Draw(card)   # mini gráfico de ondas (barras por hora)
    base_h = 0.6 if nome == "HOJE" else 1.8
    for b in range(16):
        v = base_h * (0.8 + 0.25 * math.sin(b * 0.55 + (0 if nome == "HOJE" else 1.3)))
        bh = 150 * v / 2.2
        dc.rounded_rectangle([30 + b * 49, 400 - bh, 30 + b * 49 + 34, 400], radius=8, fill=(cor if b == 6 else BAR) + (255,))
    card.alpha_composite(texto([("altura ao longo do dia", MUTED)], 22, "SemiBold"), (30, 420))
    card.alpha_composite(texto([(mar, FG)], 30, "ExtraBold"), (30, 460))
    cola(img, card, 34, 196 + (1 - k) * 30, k)
    return img

def cena_site(base, lt, t):
    peca(base, lt, "ANTES DE ESCOLHER A PRANCHA")
    titulo(base, lt, [("Primeiro, ", FG), ("olha o mar", ACCENT)], y=275, tam=92)
    cola(base, navegador(lt, t), 100, 380, clamp(lt / 0.3), esc=1.0)
    # leitura do dia → faixa de litros (lição do vídeo, não recurso do site)
    for st, nome, alt, per, vento, mar, litros, cor in DIAS:
        if st <= lt < st + 2.8 or (st == DIAS[-1][0] and lt >= st):
            k = (lt - st - 0.5) / 0.3
            if k > 0:
                txt = f"{alt} · {per}  →  {litros}"
                centro(base, rotulo(txt, 38, ON_ACCENT, cor + (255,)), 1210, alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))
    k = (lt - 6.2) / 0.3
    if k > 0:
        centro(base, pilula("banzeirosurf.com  ·  LINK NA BIO", 36, FG + (255,), ON_ACCENT, padx=36, pady=18), 1320,
               alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("previsão de ondas, período, vento e maré do seu pico", MUTED)], 28, "SemiBold"), 1400, alpha=clamp((k - 0.3) * 2))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(60), 240, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto("Salva esse vídeo", 84, "ExtraBold", -0.02), 400, alpha=clamp(ap(0.25) * 2))
    centro(base, texto([("pra não errar na próxima prancha.", ACCENT)], 52, "ExtraBold", -0.02), 490, alpha=clamp(ap(0.4) * 2))
    k = ap(3.1)
    if k > 0:
        centro(base, texto([("Comenta: seu peso + litros da sua mágica", FG)], 42, "ExtraBold", -0.01), 620, alpha=clamp(k * 2))
        centro(base, pilula("ex.: 75 kg · 31 L", 36, SURFACE + (255,), FG, padx=24, pady=12, borda=ACCENT + (255,)), 705, alpha=clamp((k - 0.3) * 2), esc=0.8 + 0.2 * eback(k - 0.3))
    k = ap(5.6)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 42, FG + (255,), ON_ACCENT, padx=40, pady=20), 830, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("guia de equipamento e leitura de mar", MUTED)], 32, "SemiBold"), 915, alpha=clamp((k - 0.3) * 2))
    pn, _ = linha_dagua(1000, 420, t, 0.5, rotulos=False, empuxo=False)
    cola(base, pn, 40, 1000, clamp(lt / 0.4))
    centro(base, texto([("Volume certo, surf solto.", ACCENT)], 46, "ExtraBold", -0.01), 1500, alpha=clamp(ap(7.0) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1700 + i * 50); centro(base, img, 1700 + i * 50)

CENAS_FN = {"volume": cena_volume, "pouco": lambda b, lt, t: cena_faixa(b, lt, t, "pouco"),
            "medio": lambda b, lt, t: cena_faixa(b, lt, t, "medio"), "alto": lambda b, lt, t: cena_faixa(b, lt, t, "alto"),
            "espuma": cena_espuma, "site": cena_site, "cta": cena_cta}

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
    if cid == "gancho" and 0 <= (lt - 1.5) * FPS < 7:   # tranco na quebra
        k = 1 - (lt - 1.5) * FPS / 7; dx = int(10 * k * math.sin(fi * 2.3)); dy = int(10 * k * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    return img

def _trab(args):
    fi, hook, leg = args
    return render_quadro(fi, hook, leg).tobytes()

def capa(saida):
    base = FUNDO.copy()
    for j, (k, txt, cor) in enumerate([(-0.1, "~27 L · afunda", ERRO), (0.5, "~31 L · equilibra", ACCENT), (1.0, "~38 L · boia", INFO)]):
        pn, _ = linha_dagua(1000, 300, 0.4 + j, k, rotulos=False, empuxo=True)
        pn.alpha_composite(pilula(txt, 30, cor + (255,), ON_ACCENT, padx=18, pady=10), (24, 20))
        cola(base, pn, 40, 700 + j * 320)
    centro(base, pilula("VOLUME DA PRANCHA", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 320)
    centro(base, texto("Quantos litros", 108, "ExtraBold", -0.02), 460)
    centro(base, texto([("você precisa?", ACCENT)], 108, "ExtraBold", -0.02), 580)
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
            final = os.path.join(saida_dir, f"banzeiro_volume_gancho-{hook}.mp4")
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
        capa(os.path.join(a.saida, "capa_volume.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.gancho, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), a.gancho, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(list(TL.HOOKS) if a.todos else [a.gancho], a.legendas, a.saida)
