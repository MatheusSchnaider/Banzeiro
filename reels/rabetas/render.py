"""Renderiza o Reels "Rabetas: Squash, Swallow, Round e Pin" (1080x1920, 30 fps, 59 s).

A mesma silhueta de prancha (vista de baixo, bico para cima) troca só a rabeta com morph
suave. Contorno-fantasma da Squash como referência, fluxo de água (solta seco nos cantos ×
abraça a curva), arco na onda, barras comparativas (a área é calculada da geometria
esquemática), dica, desafio com 3·2·1 e CTA.

Uso:
    python3 render.py                 # gancho principal (A)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos (o corpo é renderizado uma vez só)
    python3 render.py --cena round    # um estado isolado: gancho, regra, squash, swallow, round,
                                      # pin, dica, desafio, cta
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 5 20  # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional: midia/locucao/<cena>.wav (gancho, regra, squash, ..., cta; gancho_B.wav ...).
"""
import argparse, math, os, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageChops

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site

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

def tracejada(d, pts, cor, larg=4, traco=18, vao=12, fase=0.0):
    """linha tracejada ao longo de uma polilinha; 'fase' desloca os traços (animação)."""
    per = traco + vao; s0 = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L == 0: continue
        a = 0.0
        while a < L:
            q = (s0 + a + fase) % per
            if q < traco:
                b = min(L, a + traco - q)
                d.line([(x0 + (x1 - x0) * a / L, y0 + (y1 - y0) * a / L), (x0 + (x1 - x0) * b / L, y0 + (y1 - y0) * b / L)], fill=cor, width=larg)
                a = b
            else:
                a += per - q
        s0 += L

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

# ---------------------------------------------------------------------------
# geometria das rabetas (metade direita, unidades: meia-largura máxima = 260)
# y = 0 no ponto mais largo; y cresce para a rabeta. Esquema, não é medida real.
# ---------------------------------------------------------------------------
N = 200

def _trilho(y_fim, w_fim, p, n=40):
    ys = np.linspace(0, y_fim, n)
    return np.stack([260 - (260 - w_fim) * (ys / y_fim) ** p, ys], 1)

def _arco(cx, cy, rx, ry, a0, a1, n=24, pot=1.0):
    th = np.linspace(a0, a1, n)
    c = np.cos(th); x = cx + rx * np.sign(c) * np.abs(c) ** pot
    return np.stack([x, cy + ry * np.sin(th)], 1)

def _reamostra(pts, n=N):
    seg = np.hypot(*np.diff(pts, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    alvo = np.linspace(0, s[-1], n)
    return np.stack([np.interp(alvo, s, pts[:, 0]), np.interp(alvo, s, pts[:, 1])], 1), s

TOPO = np.array([[205.0, -420], [240, -260], [256, -110]])

def _forma(nome):
    if nome == "squash":
        partes = [_trilho(560, 150, 1.8), _arco(116, 560, 34, 34, 0, math.pi / 2), np.array([[100, 594], [0, 594]])]
        solta = 2
    elif nome == "swallow":
        partes = [_trilho(585, 146, 1.8), np.array([[144, 600], [136, 612], [122, 617]]), np.array([[95, 602], [0, 556]])]
        solta = 2
    elif nome == "round":
        partes = [_trilho(480, 168, 1.8), _arco(0, 480, 168, 185, 0, math.pi / 2, 30)]
        solta = None
    else:  # pin
        partes = [_trilho(400, 172, 1.5), _arco(0, 400, 172, 350, 0, math.pi / 2, 34, pot=1.35)]
        solta = None
    pts = np.concatenate([TOPO] + partes)
    pts, s = _reamostra(pts)
    if solta is None: idx = N - 1
    else:
        ate = np.concatenate([TOPO] + partes[:solta])
        L = np.sum(np.hypot(*np.diff(ate, axis=0).T))
        idx = int(round(L / s[-1] * (N - 1)))
    return pts, idx

FORMAS = {k: _forma(k) for k in TL.ORDEM}

def contorno(nome_a, nome_b=None, u=1.0):
    a = FORMAS[nome_a][0]
    if nome_b is None or u >= 1: return FORMAS[nome_b or nome_a][0] if nome_b else a
    b = FORMAS[nome_b][0]
    k = u * u * (3 - 2 * u)
    return a + (b - a) * k

TRECHO = 260   # trecho final comparado, a partir da ponta de cada rabeta

def y_area(nome):
    return float(FORMAS[nome][0][:, 1].max()) - TRECHO

def area_rabeta(nome):
    """área (esquemática) dos últimos TRECHO da rabeta, relativa à Squash."""
    def a(n):
        p = FORMAS[n][0]; p = p[p[:, 1] >= y_area(n)]
        return float(np.trapezoid(p[:, 0], p[:, 1])) if hasattr(np, "trapezoid") else float(np.trapz(p[:, 0], p[:, 1]))
    return abs(a(nome)) / abs(a("squash"))

AREA = {k: area_rabeta(k) for k in TL.ORDEM}

INFO_R = {
    "squash": dict(nome="SQUASH", sub="a faz-tudo", barras=(0.8, 0.55, 0.5),
                   forte="batidas e rasgadas · resposta rápida", limite="onda pesada e cavada: pode soltar demais",
                   fluxo="a água solta seco nos cantos"),
    "swallow": dict(nome="SWALLOW", sub="duas mini rabetas em uma", barras=(0.82, 0.6, 0.58),
                    forte="velocidade em onda pequena ou cheia", limite="duas pontas = dois pivôs na troca de borda",
                    fluxo="duas pontas: dois pontos de soltura"),
    "round": dict(nome="ROUND", sub="fluidez sem canto", barras=(0.55, 0.72, 0.88),
                  forte="transições suaves · arcos longos", limite="Round Pin: puxa ainda mais pro controle",
                  fluxo="a água contorna a curva sem travar"),
    "pin": dict(nome="PIN", sub="pegada máxima", barras=(0.3, 0.95, 0.72),
                forte="onda grande, rápida e tubular", limite="onda pequena e fraca: fica presa",
                fluxo="afunda e crava: a água abraça até o bico"),
}

def tela(pts, cx, y0, esc):
    return [(cx + x * esc, y0 + y * esc) for x, y in pts]

def poligono(pts, cx, y0, esc):
    dir_ = tela(pts, cx, y0, esc)
    esq = [(2 * cx - x, y) for x, y in reversed(dir_)]
    return dir_ + esq

def desenha_prancha(cam, pts, cx, y0, esc, y_area=None, alpha_area=0.0, fantasma=None, alpha=1.0):
    d = ImageDraw.Draw(cam)
    pol = poligono(pts, cx, y0, esc)
    d.polygon(pol, fill=CREAM + (int(255 * alpha),))
    if alpha_area > 0.01 and y_area is not None:
        ar = Image.new("RGBA", cam.size, (0, 0, 0, 0)); da = ImageDraw.Draw(ar)
        da.polygon(pol, fill=ACCENT + (int(150 * alpha_area * alpha),))
        m = Image.new("L", cam.size, 0); ImageDraw.Draw(m).rectangle([0, y0 + y_area * esc, cam.size[0], cam.size[1]], fill=255)
        ar.putalpha(ImageChops.darker(ar.getchannel("A"), m)); cam.alpha_composite(ar)
    yb = max(y for _, y in pol)
    d.line([(cx, min(y for _, y in pol)), (cx, yb - 6)], fill=EDGE + (int(255 * alpha),), width=max(2, int(3 * esc)))
    d.line(pol + pol[:1], fill=FG + (int(255 * alpha),), width=max(2, int(5 * esc)), joint="curve")
    if fantasma is not None:
        fp = poligono(fantasma, cx, y0, esc)
        tracejada(d, fp + fp[:1], MUTED + (int(220 * alpha),), max(2, int(4 * esc)), 14, 10)

def normais(p):
    t = np.gradient(p, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1)
    return n / np.maximum(1e-6, np.hypot(n[:, 0], n[:, 1]))[:, None]

def fluxo(cam, nome, cx, y0, esc, t, alpha, y_inicio=-200):
    """linhas de água: descem pelo trilho; soltam seco nos cantos ou abraçam a curva."""
    if alpha <= 0.01: return
    d = ImageDraw.Draw(cam)
    pts, idx = FORMAS[nome]
    p = np.array(tela(pts, cx, y0, esc)); nr = normais(p)
    i0 = int(np.searchsorted(pts[:, 1], y_inicio))
    for k, off in enumerate((18, 44, 74)):
        o = p + nr * off
        curva = [tuple(q) for q in o[i0:idx + 1]]
        x_end, y_end = curva[-1]
        if nome in ("squash", "swallow"):
            cauda = [(x_end + 6 * (k + 1) * s, y_end + 230 * s) for s in np.linspace(0.05, 1, 8)]
        else:
            cauda = [(cx + (x_end - cx) * (1 - s) * 0.4, y_end + 200 * s) for s in np.linspace(0.05, 1, 8)]
        linha = curva + cauda
        for lado in (1, -1):
            pl = [(cx + lado * (x - cx), y) for x, y in linha]
            tracejada(d, pl, INFO + (int(230 * alpha),), 4, 26, 16, fase=-t * 120 - k * 9)
            (xa, ya), (xb, yb) = pl[-2], pl[-1]
            ponta_seta(d, xb, yb, math.atan2(yb - ya, xb - xa), INFO + (int(230 * alpha),), 16)
    if nome in ("squash", "swallow"):   # redemoinhos atrás dos cantos
        yb = max(q[1] for q in p) + 30
        for j, dx in enumerate((-0.5, 0.0, 0.5) if nome == "squash" else (-0.55, 0.55)):
            x = cx + dx * 110 * esc; r = 16 + 4 * math.sin(t * 3 + j)
            a0 = (t * 300 + j * 90) % 360
            d.arc([x - r, yb + 10 - r, x + r, yb + 10 + r], a0, a0 + 260, fill=INFO + (int(200 * alpha),), width=3)

# ---------------------------------------------------------------------------
# arco na onda (cartão)
# ---------------------------------------------------------------------------
AW, AH = 390, 380

def caminho_arco(nome):
    if nome == "squash": pts = [(26, 300), (150, 120), (232, 300), (362, 110)]; return pts, True
    if nome == "swallow": pts = [(26, 280), (104, 140), (170, 270), (236, 140), (300, 270), (364, 150)]; return pts, True
    if nome == "round":
        return [(26 + 340 * u, 150 + 150 * math.sin(math.pi * u) - 40 * u) for u in np.linspace(0, 1, 40)], False
    return [(20 + 350 * u, 200 - 30 * u - 12 * math.sin(math.pi * u)) for u in np.linspace(0, 1, 40)], False

def cartao_arco(nome, f, t):
    img = cartao(AW, AH); d = ImageDraw.Draw(img)
    face = Image.new("RGBA", (AW, AH), (0, 0, 0, 0)); df = ImageDraw.Draw(face)
    for y in range(70, AH, 4):
        df.rectangle([0, y, AW, y + 4], fill=mistura_(TEAL, BG2, (y - 70) / (AH - 70)) + (230,))
    m = Image.new("L", (AW, AH), 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, AW - 4, AH - 4], radius=27, fill=255)
    face.putalpha(ImageChops.darker(face.getchannel("A"), m)); img.alpha_composite(face)
    crista = [(x, 70 + 6 * math.sin(x / 30 + t * 2)) for x in range(0, AW + 1, 10)]
    d.line(crista, fill=FG + (255,), width=4)
    if nome == "pin":   # lábio do tubo
        d.arc([150, 30, 420, 280], 180, 285, fill=FG + (255,), width=10)
        d.text((10, 10), "", fill=FG)
    pts, quebrado = caminho_arco(nome)
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg); alvo = total * clamp(f)
    feito = [pts[0]]; acum = 0
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if acum + L <= alvo: feito.append(b); acum += L
        else:
            u = (alvo - acum) / L; feito.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); break
    if len(feito) > 1:
        d.line(feito, fill=FG + (110,), width=16, joint=None if quebrado else "curve")
        d.line(feito, fill=ACCENT + (255,), width=7, joint=None if quebrado else "curve")
        x, y = feito[-1]
        d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=FG + (255,), outline=ACCENT + (255,), width=4)
        if quebrado:
            for q in pts[1:-1]:
                if alvo >= sum(seg[:pts.index(q)]):
                    d.ellipse([q[0] - 9, q[1] - 9, q[0] + 9, q[1] + 9], outline=FG + (255,), width=3)
    lab = {"squash": "pivô seco · curva curta", "swallow": "pivôs rápidos e vivos", "round": "arco longo e redondo",
           "pin": "linha firme na parede"}[nome]
    img.alpha_composite(texto([("ARCO NA ONDA", MUTED)], 22, "ExtraBold", 0.1), (22, 18))
    lb = rotulo(lab, 24, ON_ACCENT, ACCENT + (255,)); img.alpha_composite(lb, ((AW - lb.width) // 2, AH - 52))
    return img

def mistura_(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

def cartao_barras(vals, valores_ant, u):
    img = cartao(AW, 330); d = ImageDraw.Draw(img)
    nomes = ["ÁREA (esquema)", "SUSTENTAÇÃO", "PEGADA / CONTROLE", "FLUIDEZ NO ARCO"]
    k = u * u * (3 - 2 * u)
    for i, (nm, v, v0) in enumerate(zip(nomes, vals, valores_ant)):
        y = 24 + i * 76
        img.alpha_composite(texto([(nm, MUTED if i == 0 else FG)], 22, "ExtraBold", 0.08), (24, y))
        d.rounded_rectangle([24, y + 34, AW - 24, y + 56], radius=11, fill=BG + (255,), outline=LINE + (255,), width=2)
        vv = v0 + (v - v0) * k
        cor = BAR if i == 0 else (ACCENT if i == 1 else (INFO if i == 2 else TEAL))
        if vv > 0.02: d.rounded_rectangle([27, y + 37, 27 + (AW - 54) * min(1, vv), y + 53], radius=8, fill=cor + (255,))
    return img

def valores(nome):
    s, p, f = INFO_R[nome]["barras"]
    return (AREA[nome], s, p, f)

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    passo = 0.62
    k = lt / passo; i = int(k) % 4; u = clamp((k - int(k)) / 0.3)
    a, b = TL.ORDEM[(i - 1) % 4], TL.ORDEM[i]
    pts = contorno(a, b, u) if lt > 0.3 else FORMAS["squash"][0]
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    esc = 1.3 + 0.05 * math.sin(t * 2)
    desenha_prancha(cam, pts, 540, 700, esc, 400, 0.6)
    m = Image.linear_gradient("L").resize((W, 260))
    a_ = cam.getchannel("A"); fundo = Image.new("L", (W, 260), 0)
    a_.paste(Image.composite(a_.crop((0, 560, W, 820)), fundo, m), (0, 560)); a_.paste(0, (0, 0, W, 560)); cam.putalpha(a_)
    base.alpha_composite(cam)
    for j, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [250, 345, 470])):
        st = 0.05 + j * 0.25; v = (lt - st) / 0.25
        if v <= 0: continue
        tam = 112 if dest else 80
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if dest else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(v * 2), esc=(1.3 - 0.3 * eback(v)) if dest else (0.9 + 0.1 * eback(v)))
    # nomes piscando
    linha = Image.new("RGBA", (1000, 70), (0, 0, 0, 0)); x = 0
    pecas = []
    for j, nm in enumerate(TL.ORDEM):
        ativo = j == i and lt > 0.3
        pecas.append(pilula(INFO_R[nm]["nome"], 26, (ACCENT if ativo else BG2) + (255 if ativo else 220,), ON_ACCENT if ativo else MUTED, padx=18, pady=10))
    larg = sum(p.width for p in pecas) + 16 * 3; x = (1000 - larg) // 2
    for p in pecas: linha.alpha_composite(p, (x, (70 - p.height) // 2)); x += p.width + 16
    centro(base, linha, 1700, alpha=clamp((lt - 0.2) / 0.2))

def cena_regra(base, lt, t):
    peca(base, lt, "REGRA DE OURO")
    titulo(base, lt, [("Área", ACCENT), (" × ", MUTED), ("curva", INFO)], y=290, tam=96)
    for i, (nome, cx, st, sinal, l1, l2, cor) in enumerate([
            ("squash", 290, 0.3, "+ ÁREA", "mais sustentação", "e soltura", ACCENT),
            ("pin", 790, 3.0, "− ÁREA", "mais pegada", "e controle", INFO)]):
        k = eo((lt - st) / 0.4)
        if k <= 0: continue
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        desenha_prancha(cam, FORMAS[nome][0], cx, 690, 0.62, y_area(nome), 0.4 + 0.5 * (0.5 + 0.5 * math.sin(t * 4)), alpha=k)
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([0, 430, W, H], fill=255)
        cam.putalpha(ImageChops.darker(cam.getchannel("A"), m))
        base.alpha_composite(cam)
        centro(base, pilula(sinal, 40, cor + (255,), ON_ACCENT, padx=26, pady=12), 1260, cx=cx, alpha=k, esc=0.8 + 0.2 * eback((lt - st) / 0.4))
        centro(base, texto([(l1, FG)], 40, "ExtraBold"), 1340, cx=cx, alpha=clamp((lt - st - 0.2) / 0.3))
        centro(base, texto([(l2, FG)], 40, "ExtraBold"), 1392, cx=cx, alpha=clamp((lt - st - 0.2) / 0.3))
    centro(base, rotulo("área marcada = trecho final da rabeta", 24, MUTED), 400, alpha=clamp((lt - 0.6) / 0.3))
    # régua soltura ↔ pegada
    k = clamp((lt - 1.0) / 0.3)
    if k > 0:
        cam = Image.new("RGBA", (W, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        x0, x1 = 140, 940
        for x in range(x0, x1, 4):
            d.rectangle([x, 50, x + 4, 72], fill=mistura_(ACCENT, INFO, (x - x0) / (x1 - x0)) + (255,))
        pos = 0.15 if lt < 3.0 else 0.15 + 0.7 * eo((lt - 3.0) / 0.8)
        kx = x0 + (x1 - x0) * pos
        d.ellipse([kx - 22, 39, kx + 22, 83], fill=FG + (255,), outline=BG + (255,), width=4)
        cam.alpha_composite(texto([("SOLTURA", ACCENT)], 24, "ExtraBold", 0.1), (x0, 6))
        tp = texto([("PEGADA", INFO)], 24, "ExtraBold", 0.1); cam.alpha_composite(tp, (x1 - tp.width, 6))
        cola(base, cam, 0, 1460, k)

def cena_rabeta(base, lt, t, nome):
    i = TL.ORDEM.index(nome); info = INFO_R[nome]
    peca(base, lt, f"{i + 1}/4 · RABETA")
    titulo(base, lt, info["nome"], y=275, tam=104, cor=ACCENT)
    centro(base, texto([(info["sub"], MUTED)], 40, "SemiBold"), 360, alpha=clamp((lt - 0.15) / 0.3))
    ant = TL.ORDEM[i - 1] if i > 0 else "squash"
    u = clamp((lt - 0.15) / 0.6)
    pts = contorno(ant, nome, u) if i > 0 else FORMAS["squash"][0]
    # painel da prancha
    pn = cartao(580, 900); cola(base, pn, 40, 410)
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fant = FORMAS["squash"][0] if nome != "squash" else None
    desenha_prancha(cam, pts, 330, 500, 0.85, y_area(nome), clamp((lt - 0.8) / 0.4) * 0.8, fant)
    fluxo(cam, nome, 330, 500, 0.85, t, clamp((lt - 0.9) / 0.5))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([43, 413, 617, 1307], radius=27, fill=255)
    cam.putalpha(ImageChops.darker(cam.getchannel("A"), m)); base.alpha_composite(cam)
    if fant is not None and lt > 0.8:
        cola(base, rotulo("- - referência: Squash", 22, MUTED), 60, 430, clamp((lt - 0.8) / 0.3))
    if lt > 1.2:
        centro(base, rotulo(info["fluxo"], 24, ON_ACCENT, INFO + (255,)), 1265, cx=330, alpha=clamp((lt - 1.2) / 0.3))
    # coluna direita: arco na onda + barras
    ka = clamp((lt - 0.4) / 0.3)
    cola(base, cartao_arco(nome, (lt - 1.6) / 2.4, t), 650, 410, ka)
    vals = valores(nome); v0 = valores(ant) if i > 0 else (0, 0, 0, 0)
    cola(base, cartao_barras(vals, v0, clamp((lt - 0.5) / 0.8)), 650, 810, clamp((lt - 0.3) / 0.3))
    cola(base, texto([("relativo, esquemático", MUTED)], 20, "SemiBold", 0.04), 660, 1150, clamp((lt - 0.6) / 0.3) * 0.8)
    # rodapé: ponto forte e limite
    for j, (txt, cor, st) in enumerate([(info["forte"], ACCENT, 2.2), (info["limite"], ERRO if "presa" in info["limite"] or "soltar" in info["limite"] else BAR, 4.2)]):
        k = (lt - st) / 0.3
        if k <= 0: continue
        cab = ("FORTE", "LIMITE" if cor == ERRO else "DETALHE")[j]
        cam2 = Image.new("RGBA", (1000, 80), (0, 0, 0, 0)); d = ImageDraw.Draw(cam2)
        d.rounded_rectangle([0, 0, 999, 79], radius=40, fill=BG2 + (235,), outline=cor + (255,), width=3)
        pc = pilula(cab, 24, cor + (255,), ON_ACCENT, padx=16, pady=8); cam2.alpha_composite(pc, (16, (80 - pc.height) // 2))
        tt = texto([(txt, FG)], 32, "Bold")
        if tt.width > 1000 - pc.width - 60: tt = texto([(txt, FG)], 28, "Bold")
        cam2.alpha_composite(tt, (pc.width + 34, (80 - tt.height) // 2))
        cola(base, cam2, 40 + (1 - eo(k)) * 200, 1340 + j * 100, clamp(k * 2))

def icone_dica(tipo, tam=130):
    k = ("dica", tipo, tam)
    if k in _IC: return _IC[k]
    def des(d, ss, _):
        s = tam * ss; lw = int(5 * ss)
        if tipo == "largura":
            d.ellipse([s * 0.34, s * 0.06, s * 0.66, s * 0.94], fill=CREAM + (255,), outline=FG + (255,), width=lw)
            seta(d, s * 0.5, s * 0.5, s * 0.96, s * 0.5, ACCENT + (255,), lw, s * 0.12)
            seta(d, s * 0.5, s * 0.5, s * 0.04, s * 0.5, ACCENT + (255,), lw, s * 0.12)
        elif tipo == "volume":
            d.polygon([(s * 0.04, s * 0.5), (s * 0.3, s * 0.36), (s * 0.8, s * 0.36), (s * 0.96, s * 0.46), (s * 0.9, s * 0.6),
                       (s * 0.3, s * 0.64)], fill=CREAM + (255,), outline=FG + (255,))
            seta(d, s * 0.55, s * 0.5, s * 0.55, s * 0.14, ACCENT + (255,), lw, s * 0.12)
            seta(d, s * 0.55, s * 0.5, s * 0.55, s * 0.86, ACCENT + (255,), lw, s * 0.12)
        else:
            for j, (x, h) in enumerate([(0.22, 0.5), (0.5, 0.62), (0.78, 0.5)]):
                d.polygon([(s * (x - 0.1), s * 0.85), (s * (x + 0.08), s * 0.85), (s * (x + 0.05), s * (0.85 - h * 0.6)),
                           (s * (x - 0.03), s * (0.85 - h))], fill=(ACCENT if j == 1 else FG) + (255,))
            d.line([(s * 0.04, s * 0.86), (s * 0.96, s * 0.86)], fill=FG + (255,), width=lw)
    _IC[k] = suave(des, tam, tam)
    return _IC[k]

def cena_dica(base, lt, t):
    peca(base, lt, "DICA RELÂMPAGO")
    titulo(base, lt, "A rabeta não", y=290, tam=88)
    titulo(base, max(0, lt - 0.08), [("trabalha sozinha", ACCENT)], y=385, tam=88)
    for j, (tipo, nome, st) in enumerate([("largura", "LARGURA", 1.4), ("volume", "VOLUME", 1.9), ("quilhas", "QUILHAS", 2.4)]):
        k = (lt - st) / 0.3
        if k <= 0: continue
        c = cartao(310, 330, ACCENT)
        c.alpha_composite(icone_dica(tipo, 170), (70, 40))
        tn = texto([(nome, FG)], 38, "ExtraBold", 0.06); c.alpha_composite(tn, ((310 - tn.width) // 2, 250))
        cola(base, c, 40 + j * 345, 500, clamp(k * 2), 0.8 + 0.2 * eback(k))
    # exemplo: mesma Squash, prancha mais estreita
    k = clamp((lt - 0.6) / 0.3)
    if k > 0:
        estr = 0.25 * eo((lt - 1.0) / 1.2)
        pts = FORMAS["squash"][0].copy(); pts[:, 0] *= (1 - estr)
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        desenha_prancha(cam, pts, 300, 1120, 0.48, None, 0, FORMAS["squash"][0], k)
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([0, 900, W, 1500], fill=255)
        cam.putalpha(ImageChops.darker(cam.getchannel("A"), m)); base.alpha_composite(cam)
        cola(base, texto([("Mesma Squash,", FG)], 40, "ExtraBold"), 520, 1040, k)
        cola(base, texto([("prancha mais estreita", ACCENT)], 40, "ExtraBold"), 520, 1092, k)
        cola(base, texto([("= mais controle", INFO)], 40, "ExtraBold"), 520, 1144, clamp((lt - 1.6) / 0.3))

def onda_lateral(w, h, tipo, t):
    img = cartao(w, h); d = ImageDraw.Draw(img)
    agua = Image.new("RGBA", (w, h), (0, 0, 0, 0)); da = ImageDraw.Draw(agua)
    base_y = h - 120
    if tipo == "cheia":
        pts = [(x, base_y - 120 * math.exp(-((x - w * 0.55 - 10 * math.sin(t)) / 150) ** 2)) for x in range(-5, w + 6, 6)]
        da.polygon(pts + [(w + 5, h), (-5, h)], fill=TEAL + (220,))
        d_l = pts
    else:
        cx = w * 0.58
        face = [(x, base_y - 300 * math.exp(-((x - cx) / 120) ** 2) if x < cx else base_y - 300 * math.exp(-((x - cx) / 60) ** 2)) for x in range(-5, w + 6, 6)]
        da.polygon(face + [(w + 5, h), (-5, h)], fill=TEAL + (220,))
        topo = (cx, base_y - 300)
        labio = [topo, (cx + 60, base_y - 300), (cx + 110, base_y - 250), (cx + 120, base_y - 190), (cx + 100, base_y - 160)]
        da.line(labio, fill=TEAL + (255,), width=34, joint="curve")
        d_l = face
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, w - 4, h - 4], radius=27, fill=255)
    agua.putalpha(ImageChops.darker(agua.getchannel("A"), m)); img.alpha_composite(agua)
    d.line([(x, y) for x, y in d_l if 3 < x < w - 3], fill=FG + (255,), width=4)
    if tipo != "cheia":
        cx = w * 0.58; byy = base_y
        d.line([(cx, byy - 300), (cx + 60, byy - 300), (cx + 110, byy - 250), (cx + 120, byy - 190), (cx + 100, byy - 160)], fill=FG + (255,), width=5, joint="curve")
    return img

def mini_rabeta(nome, esc=0.24):
    pts = FORMAS[nome][0]
    cam = Image.new("RGBA", (int(560 * esc) + 20, int(800 * esc)), (0, 0, 0, 0))
    desenha_prancha(cam, pts, cam.width / 2, -60 * esc + 40, esc, y_area(nome), 0.7)
    return cam

def cena_desafio(base, lt, t):
    peca(base, lt, "DESAFIO")
    titulo(base, lt, "Qual rabeta você", y=280, tam=80)
    titulo(base, max(0, lt - 0.1), [("coloca em cada mar?", ACCENT)], y=370, tam=80)
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    for j, (tipo, nome, sub, x) in enumerate([("cheia", "MAR 1", "0,8 m cheia / gorda", 40), ("cavada", "MAR 2", "2,5 m cavada e tubular", 550)]):
        k = clamp((lt - 0.4 - 0.2 * j) / 0.3)
        if k <= 0: continue
        c = onda_lateral(490, 520, tipo, t)
        c.alpha_composite(pilula(nome, 30, FG + (255,), ON_ACCENT, padx=18, pady=10), (20, 20))
        tl = texto([(sub, FG)], 28, "ExtraBold"); c.alpha_composite(tl, ((490 - tl.width) // 2, 460))
        cola(base, c, x, 470, k, 0.9 + 0.1 * eback((lt - 0.4 - 0.2 * j) / 0.3))
        if rev:
            kk = (lt - a1) / 0.3
            resp = ["swallow", "squash"] if j == 0 else ["pin"]
            cam = Image.new("RGBA", (490, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
            d.rounded_rectangle([0, 0, 489, 299], radius=30, fill=SURFACE + (240,), outline=ACCENT + (255,), width=4)
            for q, nm in enumerate(resp):
                mr = mini_rabeta(nm)
                xx = 245 - (len(resp) * 220) // 2 + q * 220 + (220 - mr.width) // 2
                cam.alpha_composite(mr, (int(xx), 20))
                tn = texto([(INFO_R[nm]["nome"], ACCENT)], 28, "ExtraBold", 0.04)
                cam.alpha_composite(tn, (int(xx + mr.width / 2 - tn.width / 2), 232))
            if j == 0:
                ou = texto([("ou", MUTED)], 28, "ExtraBold"); cam.alpha_composite(ou, (245 - ou.width // 2, 236))
            cola(base, cam, x, 1010, clamp(kk * 2), 0.85 + 0.15 * eback(kk))
            centro(base, icone("check", 80), 500, cx=x + 440, alpha=clamp(kk * 2), esc=1.4 - 0.4 * eback(kk))
    if a0 <= lt < a1:
        n = 3 - int(lt - a0); u = (lt - a0) % 1
        cam = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([10, 10, 290, 290], fill=BG2 + (235,), outline=LINE + (255,), width=12)
        d.arc([10, 10, 290, 290], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=12)
        ti = texto([(str(n), FG)], 150, "ExtraBold"); cam.alpha_composite(ti, ((300 - ti.width) // 2, (300 - ti.height) // 2 - 8))
        centro(base, cam, 1200, esc=(1.12 - 0.12 * eo(u / 0.25)) * 0.9)
        centro(base, rotulo("Crava nos comentários!", 34, ON_ACCENT, ACCENT + (255,)), 1400)
    if rev:
        centro(base, rotulo("Round / Round Pin também seguram bem no intermediário e no pesado", 24, MUTED), 1360,
               alpha=clamp((lt - a1 - 0.6) / 0.3))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(60), 240, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto("Salva esse vídeo", 80, "ExtraBold", -0.02), 400, alpha=clamp(ap(0.25) * 2))
    centro(base, texto([("pra acertar na próxima prancha.", ACCENT)], 54, "ExtraBold", -0.02), 490, alpha=clamp(ap(0.4) * 2))
    k = ap(2.8)
    if k > 0:
        centro(base, texto([("Qual rabeta tá na sua mágica?", FG)], 50, "ExtraBold", -0.01), 620, alpha=clamp(k * 2))
        for j, nm in enumerate(TL.ORDEM):
            kk = k - 0.2 * j
            if kk <= 0: continue
            c = cartao(230, 300, ACCENT if int(t * 1.2) % 4 == j else LINE)
            mr = mini_rabeta(nm, 0.26); c.alpha_composite(mr, ((230 - mr.width) // 2, 14))
            tn = texto([(INFO_R[nm]["nome"], FG)], 30, "ExtraBold", 0.06); c.alpha_composite(tn, ((230 - tn.width) // 2, 248))
            cola(base, c, 40 + j * 257, 680, clamp(kk * 2), 0.8 + 0.2 * eback(kk))
        centro(base, texto([("comenta aí", MUTED)], 32, "Bold"), 1020, alpha=clamp((k - 0.8) * 2))
    k = ap(5.2)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 42, FG + (255,), ON_ACCENT, padx=40, pady=20), 1140, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("equipamento e leitura de mar", MUTED)], 32, "SemiBold"), 1225, alpha=clamp((k - 0.3) * 2))
    ondas_rodape(base, t, 1.0, 1380)
    centro(base, texto([("O mar não para.", ACCENT)], 46, "ExtraBold", -0.01), 1330, alpha=clamp(ap(6.4) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1620 + i * 50); centro(base, img, 1620 + i * 50)

CENAS_FN = {"regra": cena_regra, "dica": cena_dica, "desafio": cena_desafio, "cta": cena_cta}
for _n in TL.ORDEM: CENAS_FN[_n] = (lambda nome: (lambda b, lt, t: cena_rabeta(b, lt, t, nome)))(_n)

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
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for j, nm in enumerate(TL.ORDEM):
        desenha_prancha(cam, FORMAS[nm][0], 165 + j * 250, 900, 0.42, y_area(nm), 0.7)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([0, 760, W, H], fill=255)
    cam.putalpha(ImageChops.darker(cam.getchannel("A"), m)); base.alpha_composite(cam)
    for j, nm in enumerate(TL.ORDEM):
        centro(base, texto([(INFO_R[nm]["nome"], ACCENT)], 34, "ExtraBold", 0.06), 1290, cx=165 + j * 250)
    centro(base, pilula("SQUASH · SWALLOW · ROUND · PIN", 28, BG + (230,), ACCENT, borda=ACCENT + (160,)), 330)
    centro(base, texto("A rabeta", 120, "ExtraBold", -0.02), 470)
    centro(base, texto([("muda tudo", ACCENT)], 120, "ExtraBold", -0.02), 600)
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
            final = os.path.join(saida_dir, f"banzeiro_rabetas_gancho-{hook}.mp4")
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
        capa(os.path.join(a.saida, "capa_rabetas.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.gancho, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), a.gancho, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(list(TL.HOOKS) if a.todos else [a.gancho], a.legendas, a.saida)
