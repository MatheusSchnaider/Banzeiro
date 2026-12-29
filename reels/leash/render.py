"""Renderiza o Reels "Tipos de leash (cordinha)" (1080x1920, 30 fps, 59 s).

Gancho do estilingue (leash curto: a prancha volta no rosto), os 3 fatores, espessura
(corte transversal da corda em escala + arrasto na água + barras Arrasto · Resistência ·
Leveza) para Comp, Regular e Grosso, comprimento em 3 faixas (curto × na medida × longo),
onde prende (tornozelo × panturrilha) + anatomia (destorcedor, protetor de rabeta,
checagem), desafio A/B/C com 3·2·1 e CTA.

Uso:
    python3 render.py                 # vídeo completo
    python3 render.py --cena grosso   # uma cena isolada
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 5 20  # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional: midia/locucao/<cena>.wav (gancho, fatores, comp, regular, grosso,
comprimento, fixacao, desafio, cta).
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
CORDA = INFO             # cor da cordinha (uretano)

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
    d.polygon([(x1 + ponta * 0.5 * math.cos(a), y1 + ponta * 0.5 * math.sin(a)),
               (x1 - ponta * math.cos(a - 0.55), y1 - ponta * math.sin(a - 0.55)),
               (x1 - ponta * math.cos(a + 0.55), y1 - ponta * math.sin(a + 0.55))], fill=cor)

def tracejado_circ(d, cx, cy, r, cor, larg=3, n=48):
    for i in range(0, n, 2):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.line([(cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))], fill=cor, width=larg)

def peca(base, lt, txt, y=175):
    centro(base, pilula(txt, 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), y, alpha=clamp(lt / 0.25))

def titulo(base, lt, txt, y=265, tam=96, cor=FG):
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
        d.ellipse([0, 0, s - 1, s - 1], fill=(ERRO if tipo in ("x", "!") else ACCENT) + (255,))
        lw = int(s * 0.11)
        if tipo == "x":
            for a in (1, -1):
                d.line([(s * 0.32, s * (0.5 - 0.18 * a)), (s * 0.68, s * (0.5 + 0.18 * a))], fill=ON_ACCENT + (255,), width=lw)
        elif tipo == "!":
            d.line([(s * 0.5, s * 0.22), (s * 0.5, s * 0.6)], fill=ON_ACCENT + (255,), width=lw)
            d.ellipse([s * 0.44, s * 0.7, s * 0.56, s * 0.82], fill=ON_ACCENT + (255,))
        else:
            d.line([(s * 0.27, s * 0.52), (s * 0.44, s * 0.68), (s * 0.74, s * 0.34)], fill=ON_ACCENT + (255,), width=lw, joint="curve")
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def carimbo(base, lt, st, tipo, cx, cy, tam=90):
    k = (lt - st) / 0.25
    if k > 0: centro(base, icone(tipo, tam), cy, alpha=clamp(k * 2), esc=1.5 - 0.5 * eback(k), cx=cx)

def selo(base, lt, st, txt, y, cor=ACCENT, cor_txt=ON_ACCENT, tam=34, fim=None, cx=W / 2):
    k = (lt - st) / 0.3
    if k <= 0: return
    a = clamp(k * 2) * (1 if fim is None else clamp((fim - lt) / 0.25))
    centro(base, rotulo(txt, tam, cor_txt, cor + (255,)), y, alpha=a, esc=0.85 + 0.15 * eback(k), cx=cx)

def cartao_barras(nomes, vals, ant, u):
    img = cartao(1000, 40 + 56 * len(nomes)); d = ImageDraw.Draw(img)
    k = u * u * (3 - 2 * u)
    for i, (nm, cor) in enumerate(nomes):
        y = 22 + i * 56
        img.alpha_composite(texto([(nm, FG)], 26, "ExtraBold", 0.06), (30, y))
        x0 = 400
        d.rounded_rectangle([x0, y + 2, 970, y + 30], radius=14, fill=BG + (255,), outline=LINE + (255,), width=2)
        v = ant[i] + (vals[i] - ant[i]) * k
        if v > 0.02: d.rounded_rectangle([x0 + 3, y + 5, x0 + 3 + 564 * v, y + 27], radius=11, fill=cor + (255,))
    return img

# ---------------------------------------------------------------------------
# peças desenhadas: prancha de lado, cordinha, surfista na água
# ---------------------------------------------------------------------------
def prancha_lado(d, xr, y, L, cor=CREAM, ang=0.0, esp=12):
    """prancha com a rabeta em xr (esquerda) e bico à direita; devolve o ponto do plug."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(25):
        u = i / 24
        x = L * u; yy = -esp * math.sin(math.pi * min(1, u * 0.95 + 0.03)) ** 0.6 - 10 * max(0, (u - 0.8) / 0.2) ** 2
        pts.append((x, yy))
    for i in range(24, -1, -1):
        u = i / 24
        pts.append((L * u, -10 * max(0, (u - 0.8) / 0.2) ** 2))
    P = [(xr + x * ca - yy * sa, y + x * sa + yy * ca) for x, yy in pts]
    d.polygon(P, fill=cor + (255,))
    qx, qy = 0.06 * L, 0   # quilha
    Q = [(qx, 0), (qx + 0.07 * L, 0), (qx + 0.02 * L, 0.09 * L)]
    d.polygon([(xr + x * ca - yy * sa, y + x * sa + yy * ca) for x, yy in Q], fill=EDGE + (255,))
    return (xr + 4 * ca, y + 4 * sa - esp * 0.5)

def corda_pts(p0, p1, comp, t, modo="solta", n=40, amp=1.0):
    """pontos da cordinha de p0 a p1. comp = comprimento real (px). modo: solta | mola | reta."""
    x0, y0 = p0; x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    out = []
    folga = max(0.0, comp - dist)
    for i in range(n + 1):
        u = i / n
        x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
        if modo == "mola":
            a = 9 * amp * math.sin(u * math.pi * 18)
            nx, ny = -(y1 - y0) / max(dist, 1), (x1 - x0) / max(dist, 1)
            x += nx * a; y += ny * a
        elif modo == "solta" and folga > 0:
            sag = 0.55 * folga * math.sin(math.pi * u)
            y += sag + 6 * math.sin(u * 9 + t * 3) * math.sin(math.pi * u)
        out.append((x, y))
    return out

def desenha_corda(d, pts, larg, cor=CORDA):
    d.line(pts, fill=BG + (255,), width=larg + 4, joint="curve")
    d.line(pts, fill=cor + (255,), width=larg, joint="curve")

def surfista_agua(d, x, y, t, s=1.0, susto=False):
    """cabeça e ombros acima da linha d'água em (x, y); devolve o tornozelo (embaixo d'água)."""
    bob = 3 * math.sin(t * 2.4)
    hx, hy = x, y - 30 * s + bob
    d.line([(x - 26 * s, y + 6 * s), (x + 26 * s, y + 4 * s)], fill=FG + (255,), width=int(12 * s))
    d.ellipse([hx - 20 * s, hy - 20 * s, hx + 20 * s, hy + 20 * s], fill=FG + (255,))
    d.ellipse([hx + 4 * s, hy - 7 * s, hx + 10 * s, hy - 1 * s], fill=BG + (255,))
    if susto:
        d.ellipse([hx + 2 * s, hy + 6 * s, hx + 12 * s, hy + 14 * s], fill=BG + (255,))
    return (x + 10 * s, y + 90 * s)

def agua(w, h, yw, t, alpha=200):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    sup = [(x, yw + 3 * math.sin(x / 40 + t * 3) + 2 * math.sin(x / 17 - t * 4.4)) for x in range(-6, w + 7, 6)]
    d.polygon(sup + [(w + 6, h), (-6, h)], fill=TEAL + (alpha,))
    for y in range(int(yw), h, 6):
        d.rectangle([0, y, w, y + 6], fill=BG2 + (int(min(110, (y - yw) * 0.7)),))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon(sup + [(w + 6, h), (-6, h)], fill=255)
    img.putalpha(ImageChops.darker(img.getchannel("A"), m))
    ImageDraw.Draw(img).line(sup, fill=FG + (220,), width=4)
    return img

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    H_ = TL.HOOKS[hook]
    for j, (txt, _) in enumerate(H_["linhas"]):
        st = 0.05 + j * 0.2; v = (lt - st) / 0.25
        if v > 0: centro(base, texto([(txt, FG)], 80, "ExtraBold", -0.02), 230 + j * 95, alpha=clamp(v * 2), esc=0.9 + 0.1 * eback(v))
    # cena do estilingue
    w, h = 1000, 700
    pn = cartao(w, h); cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = 430
    # crista da onda à esquerda
    crista = [(x, yw - 170 * math.exp(-((x - 120) / (140 if x < 120 else 90)) ** 2)) for x in range(-6, w + 7, 6)]
    d.polygon(crista + [(w + 6, h), (-6, h)], fill=TEAL + (120,))
    # trajetórias: surfista cai (gira) perto de x 360; prancha voa até x 720 e volta no estilingue
    k1 = eo(clamp(lt / 0.8))
    sx, sy = 260 + 110 * k1, 240 + 165 * k1 * k1
    if lt < 0.9:
        bx = 300 + 420 * eo(clamp(lt / 0.9)); by = 300 - 60 * math.sin(math.pi * clamp(lt / 0.9)); ang = -0.3 + 0.5 * clamp(lt / 0.9)
    elif lt < 1.45:
        u = clamp((lt - 0.9) / 0.55) ** 2.2
        bx = 720 - 280 * u; by = 300 + 85 * u; ang = 0.2 - 0.4 * u
    else:
        u = clamp((lt - 1.45) / 0.6)
        bx = 430 + 60 * eo(u) + 10 * math.sin(lt * 20) * (1 - u); by = 390 + 20 * eo(u); ang = -0.3 + 0.3 * eo(u)
    # surfista
    rot = 1.4 * k1
    cx_, cy_ = sx, sy
    def P(px, py):
        return (cx_ + px * math.cos(rot) - py * math.sin(rot), cy_ + px * math.sin(rot) + py * math.cos(rot))
    d.line([P(-10, 40), P(0, 0), P(14, 42)], fill=FG + (255,), width=12, joint="curve")
    d.line([P(0, 0), P(0, -46)], fill=FG + (255,), width=12)
    d.line([P(0, -36), P(-30, -60)], fill=FG + (255,), width=9); d.line([P(0, -36), P(32, -58)], fill=FG + (255,), width=9)
    hx, hy = P(0, -70)
    d.ellipse([hx - 20, hy - 20, hx + 20, hy + 20], fill=FG + (255,))
    tornozelo = P(14, 42)
    plug = prancha_lado(d, bx, by, 230, ang=ang, esp=14)
    curta = 230 * 0.85
    modo = "mola" if lt > 0.75 and lt < 1.5 else "solta"
    desenha_corda(d, corda_pts(tornozelo, plug, curta, t, modo, amp=1.4 - min(1, max(0, lt - 0.75) * 2)), 7)
    pn.alpha_composite(recorta(cam)); pn.alpha_composite(recorta(agua(w, h, yw, t, 170)))
    if lt >= 1.45:   # impacto
        k = (lt - 1.45) / 0.35
        fl = Image.new("RGBA", (w, h), (0, 0, 0, 0)); df = ImageDraw.Draw(fl)
        r = 40 + 160 * eo(clamp(k))
        df.ellipse([hx - r, hy - r, hx + r, hy + r], outline=ERRO + (int(255 * clamp(1 - k)),), width=10)
        pn.alpha_composite(fl)
        pn.alpha_composite(rotulo("leash curto demais = estilingue", 30, ON_ACCENT, ERRO + (255,)), (w - 520, 30))
    cola(base, pn, 40, 430, clamp(lt / 0.2))
    if lt >= 1.45:
        carimbo(base, lt, 1.45, "!", 40 + hx + 50, 430 + hy - 70, 90)
        for j, ln in enumerate(H_["alerta"]):
            v = (lt - 1.5 - 0.15 * j) / 0.25
            if v > 0:
                tam = 62 if j == 0 else 76
                img = texto([(ln, FG if j == 0 else ACCENT)], tam, "ExtraBold", -0.02)
                if img.width > 1000: img = texto([(ln, FG if j == 0 else ACCENT)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
                centro(base, img, 1215 + j * 90, alpha=clamp(v * 2), esc=1.25 - 0.25 * eback(v))
    if 1.45 <= lt < 1.6:   # flash
        fl = Image.new("RGBA", (W, H), ERRO + (int(90 * (1 - (lt - 1.45) / 0.15)),)); base.alpha_composite(fl)

def icone_fator(tipo, tam=150):
    def des(d, ss, _):
        s = tam * ss; c = s / 2
        if tipo == "espessura":
            for r, al in ((0.42, 255), (0.3, 120)):
                d.ellipse([c - s * r, c - s * r, c + s * r, c + s * r], outline=CORDA + (al,), width=int(s * 0.06))
            d.ellipse([c - s * 0.18, c - s * 0.18, c + s * 0.18, c + s * 0.18], fill=CORDA + (255,))
        elif tipo == "comprimento":
            d.line([(s * 0.1, c), (s * 0.9, c)], fill=ACCENT + (255,), width=int(s * 0.06))
            for x in (0.1, 0.9):
                d.line([(s * x, c - s * 0.16), (s * x, c + s * 0.16)], fill=ACCENT + (255,), width=int(s * 0.06))
            for x in range(3, 9):
                d.line([(s * x / 10, c - s * 0.07), (s * x / 10, c)], fill=ACCENT + (255,), width=int(s * 0.03))
        else:   # tornozeleira
            d.line([(s * 0.38, s * 0.05), (s * 0.4, s * 0.72), (s * 0.82, s * 0.78)], fill=FG + (255,), width=int(s * 0.14), joint="curve")
            d.rounded_rectangle([s * 0.24, s * 0.5, s * 0.56, s * 0.64], radius=int(s * 0.04), fill=ACCENT + (255,))
    return suave(des, tam, tam)

def cena_fatores(base, lt, t):
    peca(base, lt, "O QUE MUDA TUDO")
    titulo(base, lt, [("3 fatores ", FG), ("do leash", ACCENT)], y=275, tam=96)
    for j, (n, nome, tipo, cor) in enumerate([("1", "Espessura", "espessura", CORDA), ("2", "Comprimento", "comprimento", ACCENT), ("3", "Onde prende", "prende", FG)]):
        st = 0.3 + 0.55 * j; k = (lt - st) / 0.3
        if k <= 0: continue
        c = cartao(1000, 250, cor, SURFACE + (235,), larg=4)
        c.alpha_composite(icone_fator(tipo), (40, 50))
        tn = texto([(n, cor)], 110, "ExtraBold"); c.alpha_composite(tn, (230, 50))
        c.alpha_composite(texto([(nome, FG)], 72, "ExtraBold", -0.02), (330, 82))
        cola(base, c, 40 + (1 - eo(k)) * 200, 420 + j * 290, clamp(k * 2))

# espessura -----------------------------------------------------------------

def zoom_corte(lt, t, nome):
    w, h = 1000, 420
    img = cartao(w, h); d = ImageDraw.Draw(img)
    i = TL.ORDEM_ESP.index(nome)
    mm_ant = TL.ESPESSURAS[TL.ORDEM_ESP[i - 1]]["mm"] if i else TL.ESPESSURAS[nome]["mm"]
    mm = mm_ant + (TL.ESPESSURAS[nome]["mm"] - mm_ant) * eo(clamp((lt - 0.2) / 0.6))
    cx, cy = 260, 200
    for outro in TL.ORDEM_ESP:   # referências tracejadas
        r = TL.ESPESSURAS[outro]["mm"] * 16
        tracejado_circ(d, cx, cy, r, MUTED + (150,), 3)
    r = mm * 16
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CORDA + (255,), outline=FG + (255,), width=4)
    d.ellipse([cx - r * 0.5 - r * 0.15, cy - r * 0.55, cx - r * 0.15, cy - r * 0.1], fill=FG + (90,))   # brilho
    tl = texto([(TL.ESPESSURAS[nome]["rot"], FG)], 40, "ExtraBold")
    img.alpha_composite(tl, (cx - tl.width // 2, h - 66))
    img.alpha_composite(texto([("ZOOM NO CORTE DA CORDA", MUTED)], 22, "ExtraBold", 0.1), (24, 18))
    # régua com os três em escala real relativa
    for j, outro in enumerate(TL.ORDEM_ESP):
        E = TL.ESPESSURAS[outro]; ativo = outro == nome
        x = 600 + j * 135; y = 190
        rr = E["mm"] * 4.2
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(CORDA if ativo else SURFACE) + (255,), outline=(FG if ativo else LINE) + (255,), width=3)
        nm = {"comp": "COMP", "regular": "REGULAR", "grosso": "GROSSO"}[outro]
        t1 = texto([(nm, FG if ativo else MUTED)], 22, "ExtraBold", 0.06); img.alpha_composite(t1, (x - t1.width // 2, 260))
        t2 = texto([(E["rot"].replace(" mm", ""), FG if ativo else MUTED)], 22, "Bold"); img.alpha_composite(t2, (x - t2.width // 2, 292))
    img.alpha_composite(texto([("mm de diâmetro (aprox.)", MUTED)], 22, "SemiBold"), (640, 336))
    return img

def arrasto(lt, t, nome):
    """prancha remando na superfície, leash arrastando atrás dentro d'água."""
    w, h = 1000, 380
    img = cartao(w, h); cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = 160
    E = TL.ESPESSURAS[nome]; larg = int(E["mm"] * 1.6)
    bx = 420 + 6 * math.sin(t * 2)
    plug = prancha_lado(d, bx, yw + 4, 380, esp=16)
    estoura = nome == "comp" and lt >= 3.6
    tensao = nome == "comp" and 2.9 <= lt < 3.6
    # cordinha arrastando: sai do plug e desce pra trás
    pts = []
    for i in range(31):
        u = i / 30
        x = plug[0] - u * 320; y = plug[1] + 10 + 120 * u ** 1.4 + 6 * math.sin(u * 8 - t * 6) * u
        pts.append((x, y))
    if estoura:
        k = clamp((lt - 3.6) / 0.6)
        desenha_corda(d, pts[:12], larg); desenha_corda(d, [(x - 60 * k, y + 40 * k) for x, y in pts[16:]], larg)
        bx0, by0 = pts[14]
        for j in range(8):
            a = j * math.pi / 4; rr = 14 + 50 * eo(k)
            d.line([(bx0 + 8 * math.cos(a), by0 + 8 * math.sin(a)), (bx0 + rr * math.cos(a), by0 + rr * math.sin(a))], fill=ERRO + (int(255 * (1 - k)),), width=4)
    else:
        if tensao:
            pts = [(x + 3 * math.sin(t * 60 + i), y) for i, (x, y) in enumerate(pts)]
        desenha_corda(d, pts, larg, ERRO if tensao else CORDA)
    # linhas de arrasto (proporcionais à espessura)
    n = int(4 + 22 * E["barras"][0])
    for j in range(n):
        f = (t * 1.3 + j / n) % 1
        u = (j * 0.37) % 1
        x0, y0 = pts[int(u * 30)]
        x = x0 - f * 160; y = y0 + (j % 3 - 1) * 10
        d.line([(x, y), (x - 40, y)], fill=FG + (int(180 * (1 - f)),), width=3)
        if j % 3 == 0:
            rr = 3 + (j % 4)
            d.ellipse([x - rr, y - 14 - f * 20 - rr, x + rr, y - 14 - f * 20 + rr], outline=FG + (int(200 * (1 - f)),), width=2)
    img.alpha_composite(recorta(cam)); img.alpha_composite(recorta(agua(w, h, yw, t, 150)))
    dd = ImageDraw.Draw(img)
    comp_seta = 60 + 160 * E["barras"][0]
    seta(dd, 150 + comp_seta, 70, 150, 70, ERRO + (230,), 6, 22)
    img.alpha_composite(texto([("arrasto", FG)], 24, "ExtraBold"), (150, 22))
    img.alpha_composite(texto([("ARRASTO NA ÁGUA", MUTED)], 22, "ExtraBold", 0.1), (w - 270, 18))
    return img

BARRAS_ESP = [("ARRASTO", ERRO), ("RESISTÊNCIA", ACCENT), ("LEVEZA", CORDA)]

def cena_espessura(base, lt, t, nome):
    E = TL.ESPESSURAS[nome]; i = TL.ORDEM_ESP.index(nome)
    peca(base, lt, f"ESPESSURA · {i + 1}/3")
    titulo(base, lt, E["nome"], y=262, tam=92, cor=ACCENT)
    centro(base, texto([(E["uso"], MUTED)], 34, "SemiBold"), 342, alpha=clamp((lt - 0.15) / 0.3))
    cola(base, zoom_corte(lt, t, nome), 40, 400, clamp(lt / 0.3))
    cola(base, arrasto(lt, t, nome), 40, 840, clamp((lt - 0.2) / 0.3))
    ant = TL.ESPESSURAS[TL.ORDEM_ESP[i - 1]]["barras"] if i else (0, 0, 0)
    cola(base, cartao_barras(BARRAS_ESP, E["barras"], ant, clamp((lt - 0.4) / 0.8)), 40, 1240, clamp((lt - 0.3) / 0.3))
    if nome == "comp":
        selo(base, lt, 0.9, "quase não segura água · prancha solta", 1470, ACCENT, tam=30, fim=2.9)
        selo(base, lt, 2.9, "LIMITE: estoura mais fácil no caldo pesado", 1470, ERRO, tam=30)
    elif nome == "regular":
        selo(base, lt, 0.9, "equilíbrio clássico: aguenta quase tudo", 1470, ACCENT, tam=30, fim=3.0)
        selo(base, lt, 3.0, "sem frear demais a prancha", 1470, ACCENT, tam=30)
        carimbo(base, lt, 2.0, "check", 950, 440, 80)
    else:
        selo(base, lt, 0.9, "segura série pesada e puxão violento", 1470, ACCENT, tam=30, fim=3.0)
        selo(base, lt, 3.0, "LIMITE: mais arrasto, pesa na remada no mar pequeno", 1470, ERRO, tam=28)

# comprimento ----------------------------------------------------------------
PE = 40   # px por pé
FAIXAS_C = [("curto", "CURTO DEMAIS", "leash 4' numa 6'0\"", ERRO, "x", 5.2),
            ("ideal", "NA MEDIDA", "6'0\" → leash 6'", ACCENT, "check", 1.6),
            ("longo", "LONGO DEMAIS", "leash 9' numa 6'0\"", ERRO, "x", 7.6)]

def faixa_comp(tipo, t, w=1000, h=300):
    img = cartao(w, h); cam = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    yw = 150
    sx = 170
    L = 6 * PE
    anchor_y = yw + 4
    if tipo == "curto":
        f = (t % 2.4) / 2.4
        # jogada pela espuma e volta no estilingue
        if f < 0.35: tail = sx + 60 + 300 * eo(f / 0.35)
        elif f < 0.55: tail = sx + 360 - 330 * ((f - 0.35) / 0.2) ** 2
        else: tail = sx + 30 + 40 * eo((f - 0.55) / 0.45)
        modo = "mola" if 0.3 < f < 0.55 else "solta"
        susto = 0.45 < f < 0.75
        plug = prancha_lado(d, tail, anchor_y, L, ang=-0.12 if 0.35 < f < 0.55 else 0)
        tz = surfista_agua(d, sx, yw, t, 1.0, susto=susto)
        desenha_corda(d, corda_pts(tz, plug, 4 * PE, t, modo), 6)
        if 0.5 < f < 0.65:
            dd = d; r = 30 + 200 * (f - 0.5)
            dd.ellipse([sx - r, yw - 30 - r, sx + r, yw - 30 + r], outline=ERRO + (int(255 * (0.65 - f) / 0.15),), width=6)
    elif tipo == "ideal":
        tail = sx + 6 * PE * 0.92 + 8 * math.sin(t * 1.5)
        plug = prancha_lado(d, tail, anchor_y, L)
        tz = surfista_agua(d, sx, yw, t)
        desenha_corda(d, corda_pts(tz, plug, 6 * PE, t, "solta"), 6)
        # cotas
        d.line([(tail, 60), (tail + L, 60)], fill=ACCENT + (255,), width=3)
        for x in (tail, tail + L): d.line([(x, 50), (x, 70)], fill=ACCENT + (255,), width=3)
        d.line([(sx, 270), (tail, 270)], fill=CORDA + (255,), width=3)
        for x in (sx, tail): d.line([(x, 260), (x, 280)], fill=CORDA + (255,), width=3)
    else:
        tail = sx + 300 + 10 * math.sin(t * 1.2)
        plug = prancha_lado(d, tail, anchor_y, L)
        tz = surfista_agua(d, sx, yw, t)
        pts = corda_pts(tz, plug, 9 * PE, t, "solta")
        # enrosca: laço perto do pé
        laco = [(tz[0] + 40 + 26 * math.cos(a), tz[1] + 10 + 18 * math.sin(a)) for a in [i * 0.3 for i in range(22)]]
        desenha_corda(d, [tz] + laco + pts[6:], 6)
        # outro surfista no pico, alcançado
        surfista_agua(d, w - 80, yw, t + 1, 0.9, susto=True)
    img.alpha_composite(recorta(cam)); img.alpha_composite(recorta(agua(w, h, yw, t, 150)))
    return img

def cena_comprimento(base, lt, t):
    peca(base, lt, "COMPRIMENTO")
    titulo(base, lt, [("Leash ≈ ", FG), ("tamanho da prancha", ACCENT)], y=262, tam=84)
    centro(base, texto([("onda grande e pesada: pode subir um pouco pra ganhar distância", MUTED)], 28, "SemiBold"), 340, alpha=clamp((lt - 0.4) / 0.3))
    for j, (tipo, tit, sub, cor, ic, st) in enumerate(FAIXAS_C):
        y = 400 + j * 360
        ap = clamp((lt - 0.2 - 0.25 * j) / 0.3)
        ativo = lt >= st
        pn = faixa_comp(tipo, t if ativo else 0.0)
        if not ativo:
            pn.putalpha(pn.getchannel("A").point(lambda v: int(v * 0.4)))
        cola(base, pn, 40, y, ap)
        pl = pilula(tit, 28, (cor if ativo else SURFACE) + (255,), ON_ACCENT if ativo else MUTED, padx=16, pady=8)
        cola(base, pl, 64, y + 20, ap)
        if ativo:
            cola(base, texto([(sub, FG)], 28, "ExtraBold"), 64 + pl.width + 16, y + 26, clamp((lt - st) / 0.3))
            carimbo(base, lt, st + 0.2, ic, 990, y + 40, 70)
    if lt >= 7.6:
        selo(base, lt, 8.2, "sobra corda: arrasta, enrosca no pé, alcança o vizinho", 1480, ERRO, tam=28)
    elif lt >= 5.2:
        selo(base, lt, 5.6, "puxa a prancha de volta em você na queda", 1480, ERRO, tam=30)
    else:
        selo(base, lt, 2.0, "distância segura sem sobrar corda", 1480, ACCENT, tam=30)

# onde prende + anatomia --------------------------------------------------------
def perna(tipo, t, w=490, h=520):
    img = cartao(w, h); d = ImageDraw.Draw(img)
    # perna de lado: coxa, joelho, canela, pé
    cx = w * 0.45
    joelho = (cx + 20, 190); quadril = (cx - 10, 40); tor = (cx, 400); pe = (cx + 110, 430)
    d.line([quadril, joelho, tor], fill=FG + (255,), width=46, joint="curve")
    d.line([tor, pe], fill=FG + (255,), width=36)
    d.ellipse([tor[0] - 24, tor[1] - 24, tor[0] + 24, tor[1] + 24], fill=FG + (255,))
    if tipo == "tornozelo":
        y0 = 360; cord_from = (cx - 26, 380)
    else:
        y0 = 230; cord_from = (cx - 22, 250)
    d.rounded_rectangle([cx - 34, y0, cx + 38, y0 + 46], radius=12, fill=ACCENT + (255,), outline=BG + (255,), width=3)
    d.line([(cx - 34, y0 + 23), (cx + 38, y0 + 23)], fill=ON_ACCENT + (120,), width=2)
    pts = [cord_from] + [(cord_from[0] - 40 - 60 * u, cord_from[1] + 40 + 70 * u * u + 6 * math.sin(u * 6 + t * 3)) for u in [i / 12 for i in range(13)]]
    desenha_corda(d, pts, 7)
    d.line([(0, 460), (w, 460)], fill=LINE + (255,), width=3)   # deck da prancha
    return img

def anatomia(lt, t, w=1000, h=360):
    img = cartao(w, h); d = ImageDraw.Draw(img)
    y = 170
    # tornozeleira
    d.rounded_rectangle([40, y - 40, 170, y + 40], radius=18, fill=ACCENT + (255,))
    d.line([(60, y), (150, y)], fill=ON_ACCENT + (130,), width=3)
    # destorcedores
    sw = [(200, y), (760, y)]
    pts = [(x, y + 18 * math.sin((x - 230) / 530 * math.pi) * 0.8 + 3 * math.sin(x / 30 + t * 3)) for x in range(230, 740, 8)]
    desenha_corda(d, pts, 9)
    d.line([(170, y), (200, y)], fill=EDGE + (255,), width=8); d.line([(740, y), (760, y)], fill=EDGE + (255,), width=8)
    for k_, (x, yy) in enumerate(sw):
        ang = t * 4 * (1 if k_ else -1)
        d.ellipse([x - 22, yy - 22, x + 22, yy + 22], fill=EDGE + (255,), outline=FG + (255,), width=3)
        d.line([(x - 14 * math.cos(ang), yy - 14 * math.sin(ang)), (x + 14 * math.cos(ang), yy + 14 * math.sin(ang))], fill=FG + (255,), width=4)
    # protetor de rabeta (fita larga) + plug na prancha
    d.rounded_rectangle([782, y - 16, 900, y + 16], radius=8, fill=ACCENT + (255,))
    d.polygon([(900, y - 70), (990, y - 70), (990, y + 70), (900, y + 70)], fill=CREAM + (255,))
    d.ellipse([916, y - 12, 940, y + 12], fill=EDGE + (255,))
    tp = texto([("prancha", BG)], 18, "ExtraBold"); img.alpha_composite(tp, (945 - tp.width // 2, int(y + 44)))
    img.alpha_composite(texto([("ANATOMIA", MUTED)], 22, "ExtraBold", 0.1), (24, 18))
    return img, [(200, y), (840, y), (480, y)]

def cena_fixacao(base, lt, t):
    peca(base, lt, "ONDE PRENDE + DETALHES")
    titulo(base, lt, [("Tornozelo ", FG), ("ou panturrilha?", ACCENT)], y=262, tam=86)
    for j, (tipo, tit, sub) in enumerate([("tornozelo", "PRANCHINHA", "no tornozelo"), ("panturrilha", "LONGBOARD", "panturrilha / abaixo do joelho")]):
        k = (lt - 0.3 - 0.4 * j) / 0.3
        if k <= 0: continue
        pn = perna(tipo, t)
        pn.alpha_composite(pilula(tit, 26, ACCENT + (255,), ON_ACCENT, padx=14, pady=8), (20, 20))
        tl = texto([(sub, FG)], 26, "ExtraBold"); pn.alpha_composite(tl, (20, 476))
        cola(base, pn, 40 + j * 510, 380, clamp(k * 2))
    selo(base, lt, 1.6, "longboard: anda até o bico sem pisar na corda", 935, SURFACE, FG, tam=28)
    k = (lt - 3.2) / 0.3
    if k > 0:
        an, pos = anatomia(lt, t)
        cola(base, an, 40, 1000, clamp(k * 2))
        itens = [(3.5, "DESTORCEDOR DUPLO", "evita o nó no pé", 0), (4.3, "PROTETOR DE RABETA", "salva a borda no tranco", 1),
                 (5.1, "CHECA ANTES DE ENTRAR", "corte de quilha e sol ressecando", 2)]
        for st, tit, sub, i in itens:
            kk = (lt - st) / 0.3
            if kk <= 0: continue
            x, y = pos[i]
            yy = 1000 + (70 if i != 2 else 280)
            cx_ = 40 + x if i != 2 else 540
            centro(base, pilula(tit, 24, (ACCENT if i < 2 else INFO) + (255,), ON_ACCENT, padx=14, pady=7), yy, cx=min(max(cx_, 230), 740),
                   alpha=clamp(kk * 2), esc=1.3 - 0.3 * eback(kk))
            centro(base, texto([(sub, FG)], 24, "Bold"), yy + 40, cx=min(max(cx_, 230), 740), alpha=clamp(kk * 2))
        selo(base, lt, 5.8, "onda grande: modelos com alça de soltura rápida", 1415, SURFACE, FG, tam=26)

# desafio --------------------------------------------------------------------
OPCOES = [("A", "Comp 6'", "~5 mm", "fino: estoura no caldo"),
          ("B", "Reforçado 6'–6'6\"", "~7–8 mm", ""),
          ("C", "Curto 5'", "~5 mm", "curto e fino: estilingue")]

def cena_desafio(base, lt, t):
    peca(base, lt, "DESAFIO")
    titulo(base, lt, [("Qual leash segura ", FG)], y=262, tam=80)
    titulo(base, max(0, lt - 0.1), [("sem virar perigo?", ACCENT)], y=348, tam=80)
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    # cenário
    k = (lt - 0.2) / 0.3
    if k > 0:
        c = cartao(1000, 200, LINE, SURFACE + (235,))
        cam = Image.new("RGBA", (360, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        yw = 170; xc = 200
        sup = [(x, yw - 120 * math.exp(-((x - xc) / (90 if x < xc else 40)) ** 2)) for x in range(-6, 367, 4)]
        d.polygon(sup + [(366, 200), (-6, 200)], fill=TEAL + (255,)); d.line(sup, fill=FG + (255,), width=4)
        lab = [(xc - 4, yw - 120), (xc + 30, yw - 124), (xc + 52, yw - 100), (xc + 56, yw - 60)]
        d.line(lab, fill=TEAL + (255,), width=20, joint="curve"); d.line(lab, fill=FG + (255,), width=4, joint="curve")
        c.alpha_composite(recorta(cam, 26), (0, 0))
        c.alpha_composite(texto([("Prancha 6'2\"", FG)], 52, "ExtraBold"), (390, 40))
        c.alpha_composite(texto([("mar forte e pesado · ~2 m", ACCENT)], 36, "ExtraBold"), (390, 112))
        cola(base, c, 40, 410, clamp(k * 2))
    for j, (letra, nome, mm, motivo) in enumerate(OPCOES):
        kk = (lt - 0.8 - 0.25 * j) / 0.3
        if kk <= 0: continue
        certo = letra == "B"
        borda = (ACCENT if certo else LINE) if rev else LINE
        c = cartao(1000, 150, borda, (SURFACE if (rev and certo) else BG2) + (235,), larg=4 if rev and certo else 3)
        dc = ImageDraw.Draw(c)
        dc.ellipse([24, 25, 124, 125], fill=((ACCENT if certo else ERRO) if rev else FG) + (255,))
        tl = texto([(letra, ON_ACCENT)], 60, "ExtraBold"); c.alpha_composite(tl, (74 - tl.width // 2, 34))
        c.alpha_composite(texto([(nome, FG)], 48, "ExtraBold", -0.01), (156, 26))
        c.alpha_composite(texto([(mm, MUTED)], 32, "Bold"), (158, 90))
        if rev and not certo:
            c.alpha_composite(texto([(motivo, ERRO)], 28, "ExtraBold"), (520, 96))
        a = clamp(kk * 2) * (0.6 if rev and not certo else 1)
        esc = (1.03 + 0.01 * math.sin(t * 6)) if rev and certo else 1.0
        cola(base, c, 40, 650 + j * 175, a, esc)
        if rev:
            carimbo(base, lt, a1 + (0 if certo else 0.3), "check" if certo else "x", 960, 650 + j * 175 + 40, 64)
    if a0 <= lt < a1:
        n = 3 - int(lt - a0); u = (lt - a0) % 1
        cam = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([8, 8, 212, 212], fill=BG2 + (240,), outline=LINE + (255,), width=10)
        d.arc([8, 8, 212, 212], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=10)
        ti = texto([(str(n), FG)], 110, "ExtraBold"); cam.alpha_composite(ti, ((220 - ti.width) // 2, (220 - ti.height) // 2 - 8))
        centro(base, cam, 1300, esc=1.1 - 0.1 * eo(u / 0.25))
        centro(base, rotulo("Crava nos comentários!", 36, ON_ACCENT, ACCENT + (255,)), 1460)
    if rev:
        k = (lt - a1 - 0.5) / 0.3
        if k > 0:
            centro(base, texto([("Mais espessura + tamanho certo", FG)], 46, "ExtraBold"), 1250, alpha=clamp(k * 2))
            centro(base, texto([("= aguenta a série sem voltar em você.", ACCENT)], 42, "ExtraBold"), 1315, alpha=clamp(k * 2))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(60), 240, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto("Salva esse vídeo", 84, "ExtraBold", -0.02), 400, alpha=clamp(ap(0.25) * 2))
    centro(base, texto([("pra checar seu leash", ACCENT)], 56, "ExtraBold", -0.02), 490, alpha=clamp(ap(0.4) * 2))
    centro(base, texto([("antes da próxima queda.", ACCENT)], 56, "ExtraBold", -0.02), 556, alpha=clamp(ap(0.5) * 2))
    k = ap(2.6)
    if k > 0:
        for j, (txt, cor) in enumerate([("espessura", CORDA), ("comprimento", ACCENT), ("onde prende", FG)]):
            centro(base, pilula(txt, 30, cor + (255,), ON_ACCENT, padx=20, pady=10), 670, cx=210 + j * 330,
                   alpha=clamp((k - 0.2 * j) * 2), esc=0.8 + 0.2 * eback(k - 0.2 * j))
    k = ap(4.2)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 42, FG + (255,), ON_ACCENT, padx=40, pady=20), 800, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("pra não cair em furada", MUTED)], 34, "SemiBold"), 885, alpha=clamp((k - 0.3) * 2))
    an, _ = anatomia(lt, t)
    cola(base, an, 40, 980, clamp(lt / 0.4))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1700 + i * 50); centro(base, img, 1700 + i * 50)

CENAS_FN = {"fatores": cena_fatores,
            "comp": lambda b, lt, t: cena_espessura(b, lt, t, "comp"),
            "regular": lambda b, lt, t: cena_espessura(b, lt, t, "regular"),
            "grosso": lambda b, lt, t: cena_espessura(b, lt, t, "grosso"),
            "comprimento": cena_comprimento, "fixacao": cena_fixacao, "desafio": cena_desafio, "cta": cena_cta}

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
    if cid == "gancho" and 0 <= (lt - 1.45) * FPS < 8:   # tranco no impacto
        k = 1 - (lt - 1.45) * FPS / 8; dx = int(12 * k * math.sin(fi * 2.3)); dy = int(12 * k * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    return img

def _trab(args):
    fi, hook, leg = args
    return render_quadro(fi, hook, leg).tobytes()

def capa(saida):
    base = FUNDO.copy()
    centro(base, pilula("CORDINHA DO SURF", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 330)
    centro(base, texto("Qual leash", 116, "ExtraBold", -0.02), 470)
    centro(base, texto([("você usa?", ACCENT)], 116, "ExtraBold", -0.02), 595)
    cam = Image.new("RGBA", (W, 500), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for j, nome in enumerate(TL.ORDEM_ESP):
        E = TL.ESPESSURAS[nome]; x = 220 + j * 320; r = E["mm"] * 15
        d.ellipse([x - r, 220 - r, x + r, 220 + r], fill=CORDA + (255,), outline=FG + (255,), width=5)
        t1 = texto([({"comp": "COMP", "regular": "REGULAR", "grosso": "GROSSO"}[nome], FG)], 40, "ExtraBold"); cam.alpha_composite(t1, (x - t1.width // 2, 380))
        t2 = texto([(E["rot"], MUTED)], 30, "Bold"); cam.alpha_composite(t2, (x - t2.width // 2, 432))
    base.alpha_composite(cam, (0, 760))
    an, _ = anatomia(0, 0.5)
    cola(base, an, 40, 1290)
    centro(base, assinatura(44), 1760)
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
    final = os.path.join(saida_dir, "banzeiro_leash.mp4")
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
        capa(os.path.join(a.saida, "capa_leash.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), TL.HOOK_PRINCIPAL, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(a.legendas, a.saida)
