"""Renderiza o Reels "Pipeline x Backdoor" do Banzeiro (1080x1920, 30 fps).

Uso:
    python3 render.py                 # gancho principal (C, gancho quente da WSL)
    python3 render.py --gancho A      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 1.0 12 44   # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional (placeholders), lida de midia/:
    midia/locucao/<cena>.wav   locução de cada cena: gancho, revelacao, pipeline, backdoor,
                               comparativo, dica, desafio, cta (gancho_A.wav / gancho_B.wav
                               para os ganchos alternativos). Também aceita .mp3 e .m4a.
    midia/cenas/<cena>.mp4     vídeo de fundo de uma cena (fica escurecido atrás dos gráficos)

O diagrama mostra a bancada vista de cima, com o MAR EMBAIXO e a AREIA EM CIMA:
quem assiste está "atrás" do surfista que rema em direção à praia, então a esquerda
do surfista é a esquerda da tela (Pipeline) e a direita é a direita da tela (Backdoor).
"""
import argparse, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageChops, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "comum"))
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))  # de novo: marca.py também define AQUI

PIPE = ACCENT   # Pipeline = acento da marca
BACK = INFO     # Backdoor = azul de informação da marca

# ---------------------------------------------------------------------------
# diagrama da bancada (vista de cima)
# ---------------------------------------------------------------------------
DW, DH = 960, 880
PICO = (480, 430)
ORLA = 150   # linha da areia

def orla_y(x):
    return ORLA + 10 * math.sin(x / 90) + 6 * math.sin(x / 37 + 1)

def _rumo(graus_de_onde_vem):
    """vetor na tela apontando DE ONDE o swell vem. Tela para cima = sudeste (135°),
    porque quem olha está no mar, de frente para a areia de Ehukai."""
    rel = math.radians(graus_de_onde_vem - 135)
    return math.sin(rel), -math.cos(rel)

SWELLS = {
    "W": {"rotulo": "SWELL W / WNW", "graus": 281, "cor": PIPE},
    "N": {"rotulo": "SWELL N / NNW", "graus": 349, "cor": BACK},
    "NW": {"rotulo": "SWELL NW (MISTO)", "graus": 315, "cor": FG},
}

def _fundo_diagrama():
    def des(d, ss, img):
        s = ss
        # mar: mais claro perto da areia
        for y in range(DH * s):
            k = y / (DH * s)
            c = (int(40 - 22 * k), int(98 - 44 * k), int(110 - 40 * k))
            d.line([(0, y), (DW * s, y)], fill=c + (255,))
        # areia
        pts = [(x * s, orla_y(x) * s) for x in range(0, DW + 1, 8)]
        d.polygon([(0, 0), (DW * s, 0)] + pts[::-1], fill=CREAM + (255,))
        d.line(pts, fill=FG + (255,), width=5 * s)
        # bancada de coral: mancha irregular com textura
        bl = []
        for a in range(0, 360, 6):
            r = math.radians(a)
            rx, ry = 270 + 30 * math.sin(3 * r + 0.5), 105 + 18 * math.sin(5 * r)
            bl.append(((PICO[0] + rx * math.cos(r)) * s, (PICO[1] - 70 + ry * math.sin(r)) * s))
        d.polygon(bl, fill=(58, 104, 112, 255))
        import random
        rnd = random.Random(4)
        for _ in range(230):
            a = rnd.uniform(0, 2 * math.pi); u = rnd.random() ** 0.6
            x = PICO[0] + 250 * u * math.cos(a); y = PICO[1] - 70 + 95 * u * math.sin(a)
            r = rnd.uniform(3, 9)
            d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(84, 130, 136, 200))
        d.line(bl + [bl[0]], fill=BAR + (160,), width=3 * s)
    img = suave(des, DW, DH, 2)
    m = Image.new("L", (DW, DH), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, DW - 1, DH - 1], radius=36, fill=255)
    img.putalpha(m)
    img.alpha_composite(texto([("AREIA · EHUKAI BEACH PARK", ON_ACCENT)], 26, "ExtraBold", 0.1), (34, 38))
    img.alpha_composite(texto([("BANCADA DE CORAL", MUTED)], 22, "Bold", 0.12), (PICO[0] - 120, PICO[1] - 210))
    return img

FUNDO_DIAG = _fundo_diagrama()
MASCARA_MAR = Image.new("L", (DW, DH), 0)
ImageDraw.Draw(MASCARA_MAR).polygon([(x, orla_y(x) + 4) for x in range(0, DW + 1, 8)] + [(DW, DH), (0, DH)], fill=255)
MASCARA_MAR = ImageChops.multiply(MASCARA_MAR, FUNDO_DIAG.getchannel("A"))

def _bez(p0, c, p1, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1])

ROTA = {
    "pipe": (PICO, (300, 470), (110, 300)),   # esquerda do surfista = esquerda da tela
    "back": (PICO, (620, 465), (760, 360)),   # direita do surfista = direita da tela, mais curta
}

def _seta(d, a, b, cor, larg, cab=None):
    d.line([a, b], fill=cor, width=larg)
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); cab = cab or larg * 2.6
    p1 = (b[0] + cab * math.cos(ang), b[1] + cab * math.sin(ang))
    p2 = (b[0] + cab * 0.9 * math.cos(ang + 2.4), b[1] + cab * 0.9 * math.sin(ang + 2.4))
    p3 = (b[0] + cab * 0.9 * math.cos(ang - 2.4), b[1] + cab * 0.9 * math.sin(ang - 2.4))
    d.polygon([p1, p2, p3], fill=cor)

def diagrama(t, swell=None, swell_a=0.0, pipe=0.0, back=0.0, perspectiva=1.0,
             pulso=0.0, closeout=0.0, otw=0.5, rotulos=1.0, esc=1.0, seta_voce=True):
    """devolve a imagem RGBA do diagrama (DW x DH * esc)."""
    img = FUNDO_DIAG.copy()
    s = 2
    cam = Image.new("RGBA", (DW * s, DH * s), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    # linhas de ondulação chegando
    if swell and swell_a > 0:
        sw = SWELLS[swell]; fx, fy = _rumo(sw["graus"])
        tx, ty = -fx, -fy        # direção de deslocamento
        px, py = -ty, tx         # ao longo da crista
        esp = 70; fase = (t * 60) % esp
        cor = sw["cor"]
        for k in range(-12, 13):
            dist = k * esp + fase
            cx, cy = PICO[0] - tx * dist, PICO[1] + 40 - ty * dist
            a = (cx - px * 700, cy - py * 700); b = (cx + px * 700, cy + py * 700)
            d.line([(a[0] * s, a[1] * s), (b[0] * s, b[1] * s)], fill=cor + (int(70 * swell_a),), width=4 * s)
    lin = Image.new("RGBA", cam.size, (0, 0, 0, 0)); lin.alpha_composite(cam)
    lin.putalpha(ImageChops.multiply(lin.getchannel("A"), MASCARA_MAR.resize(cam.size)))
    cam = lin; d = ImageDraw.Draw(cam)
    # seta grande do swell
    if swell and swell_a > 0:
        sw = SWELLS[swell]; fx, fy = _rumo(sw["graus"])
        a = (PICO[0] + fx * 380, PICO[1] + fy * 380); b = (PICO[0] + fx * 140, PICO[1] + fy * 140)
        u = eo(swell_a)
        b2 = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        _seta(d, (a[0] * s, a[1] * s), (b2[0] * s, b2[1] * s), sw["cor"] + (int(255 * swell_a),), 14 * s)
    # rotas das ondas a partir do pico
    for nome, prog, cor in (("pipe", pipe, PIPE), ("back", back, BACK)):
        if prog <= 0: continue
        p0, c, p1 = ROTA[nome]
        n = max(2, int(40 * prog))
        pts = [_bez(p0, c, p1, prog * j / (n - 1)) for j in range(n)]
        pts2 = [(x * s, y * s) for x, y in pts]
        d.line(pts2, fill=cor + (70,), width=46 * s, joint="curve")
        d.line(pts2, fill=cor + (255,), width=14 * s, joint="curve")
        if prog > 0.05:
            _seta(d, pts2[-2], pts2[-1], cor + (255,), 14 * s, 40 * s)
    # closeout no fim de Backdoor
    if closeout > 0:
        x, y = ROTA["back"][2]; r = 30 + 30 * eo(closeout)
        for k in range(8):
            a = k * math.pi / 4 + 0.3
            d.line([((x + 18 * math.cos(a)) * s, (y + 18 * math.sin(a)) * s),
                    ((x + r * math.cos(a)) * s, (y + r * math.sin(a)) * s)], fill=BACK + (int(255 * closeout),), width=7 * s)
    # pico
    r = 16 + 6 * pulso * (0.5 + 0.5 * math.sin(t * 6))
    d.ellipse([(PICO[0] - r) * s, (PICO[1] - r) * s, (PICO[0] + r) * s, (PICO[1] + r) * s], fill=FG + (255,), outline=BG + (255,), width=4 * s)
    if pulso > 0:
        u = (t * 0.9) % 1; rr = 20 + 60 * u
        d.ellipse([(PICO[0] - rr) * s, (PICO[1] - rr) * s, (PICO[0] + rr) * s, (PICO[1] + rr) * s], outline=FG + (int(200 * (1 - u) * pulso),), width=4 * s)
    # perspectiva do surfista (sempre visível para evitar inversão)
    if perspectiva > 0 and seta_voce:
        a = int(255 * perspectiva)
        _seta(d, (480 * s, 860 * s), (480 * s, 760 * s), FG + (a,), 8 * s, 26 * s)
    cam = cam.resize((DW, DH), Image.LANCZOS)
    img.alpha_composite(cam)
    if perspectiva > 0:
        if seta_voce:
            v = texto([("VOCÊ, VINDO DO MAR", FG)], 22, "ExtraBold", 0.1)
            cola(img, v, 480 - v.width / 2, 684, perspectiva)
        cola(img, texto([("← SUA ESQUERDA", FG)], 26, "ExtraBold", 0.06), 40, 812, perspectiva)
        e = texto([("SUA DIREITA →", FG)], 26, "ExtraBold", 0.06)
        cola(img, e, DW - 40 - e.width, 812, perspectiva)
    cola(img, texto([("PICO", FG)], 24, "ExtraBold", 0.12), PICO[0] + 26, PICO[1] - 6, rotulos)
    o = texto([("OFF THE WALL →", MUTED)], 22, "ExtraBold", 0.1)
    cola(img, o, DW - o.width - 30, 175, otw)
    if pipe > 0.6:
        cola(img, texto([("PIPELINE", PIPE)], 34, "ExtraBold", 0.04), 40, 240, clamp((pipe - 0.6) / 0.3) * rotulos)
        cola(img, texto([("esquerda", FG)], 28, "Bold"), 40, 280, clamp((pipe - 0.6) / 0.3) * rotulos)
    if back > 0.6:
        b1 = texto([("BACKDOOR", BACK)], 34, "ExtraBold", 0.04); b2 = texto([("direita", FG)], 28, "Bold")
        cola(img, b1, DW - 40 - b1.width, 250, clamp((back - 0.6) / 0.3) * rotulos)
        cola(img, b2, DW - 40 - b2.width, 290, clamp((back - 0.6) / 0.3) * rotulos)
    if swell and swell_a > 0.3 and esc == 1.0:
        sw = SWELLS[swell]
        p = pilula(sw["rotulo"], 26, sw["cor"] + (255,), ON_ACCENT, padx=20, pady=10)
        fx, _ = _rumo(sw["graus"])
        x = 40 if fx < -0.2 else (DW - 40 - p.width if fx > 0.2 else DW / 2 + 30)
        cola(img, p, x, 690, clamp((swell_a - 0.3) / 0.3))
    if abs(esc - 1) > 1e-3:
        img = img.resize((int(DW * esc), int(DH * esc)), Image.LANCZOS)
    return img

def bussola(tam=100):
    def des(d, ss, _):
        c = tam * ss / 2; r = c - 4 * ss
        d.ellipse([c - r, c - r, c + r, c + r], fill=BG + (230,), outline=EDGE + (255,), width=3 * ss)
        fx, fy = _rumo(0)
        d.line([(c, c), (c + fx * r * 0.75, c + fy * r * 0.75)], fill=FG + (255,), width=5 * ss)
        d.line([(c, c), (c - fx * r * 0.6, c - fy * r * 0.6)], fill=EDGE + (255,), width=4 * ss)
    img = suave(des, tam, tam)
    fx, fy = _rumo(0)
    n = texto([("N", FG)], 22, "ExtraBold")
    cola(img, n, tam / 2 + fx * tam * 0.18 - n.width / 2 - 14, tam / 2 + fy * tam * 0.18 - n.height / 2 + 6)
    return img
BUSSOLA = bussola()

DIAG_X = (W - DW) // 2

def cola_diagrama(base, img, y, alpha=1.0, com_bussola=True):
    cola(base, img, (W - img.width) / 2, y, alpha)
    if com_bussola and img.width == DW:
        cola(base, BUSSOLA, DIAG_X + DW - BUSSOLA.width - 22, y + 20, alpha)

# ---------------------------------------------------------------------------
# corte lateral da bancada rasa (dica)
# ---------------------------------------------------------------------------
def corte_raso(t, w=920, h=560):
    def des(d, ss, _):
        s = ss
        d.rounded_rectangle([0, 0, w * s, h * s], radius=30 * s, fill=SURFACE + (255,))
        sup = 300
        # água
        agua = [(0, sup)]
        for x in range(0, w + 1, 6):
            u = (x - 520 - 6 * math.sin(t * 2)) / 120
            y = sup - 190 * math.exp(-u * u) if x < 560 else sup - 190 * math.exp(-u * u * 3)
            agua.append((x, y))
        agua += [(w, h), (0, h)]
        d.polygon([(x * s, y * s) for x, y in agua], fill=(40, 98, 110, 255))
        # lábio jogando para a frente (para a praia, à direita)
        cx, cy, r = 600, 200, 95
        lip = [(cx + r * math.cos(a) * 1.15, cy - r * math.sin(a)) for a in [math.pi * (0.95 - 0.9 * j / 30) for j in range(31)]]
        d.line([(x * s, y * s) for x, y in lip], fill=(40, 98, 110, 255), width=70 * s, joint="curve")
        d.line([(x * s, y * s) for x, y in lip], fill=BAR + (255,), width=4 * s, joint="curve")
        # fundo: fundo fundo à esquerda, coral raso à direita
        fundo = [(0, h - 40)]
        import random
        rnd = random.Random(7)
        for x in range(0, w + 1, 14):
            base_y = (h - 40) - (h - 40 - 372) * clamp((x - 260) / 220)
            fundo.append((x, base_y + rnd.uniform(-14, 14) * clamp((x - 300) / 200)))
        fundo += [(w, h), (0, h)]
        d.polygon([(x * s, y * s) for x, y in fundo], fill=(76, 117, 133, 255))
        for _ in range(60):
            x = rnd.uniform(420, w - 20); y = rnd.uniform(380, h - 20); r = rnd.uniform(4, 11)
            d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(58, 90, 100, 255))
        # marcação de pouca água
        x = 700
        _seta(d, (x * s, 340 * s), (x * s, 316 * s), INFO + (255,), 5 * s, 16 * s)
        _seta(d, (x * s, 345 * s), (x * s, 366 * s), INFO + (255,), 5 * s, 16 * s)
    img = suave(des, w, h, 2)
    img.alpha_composite(texto([("RASO", INFO)], 30, "ExtraBold", 0.1), (730, 322))
    img.alpha_composite(texto([("CORAL VULCÂNICO", FG)], 26, "ExtraBold", 0.1), (560, h - 70))
    img.alpha_composite(texto([("ONDA →", MUTED)], 24, "ExtraBold", 0.1), (40, 40))
    img.alpha_composite(texto([("PRAIA →", MUTED)], 24, "ExtraBold", 0.1), (w - 160, 40))
    return img

# ---------------------------------------------------------------------------
# blocos de texto e medidores
# ---------------------------------------------------------------------------
def cabecalho(base, lt, selo, cor_selo, titulo, sub):
    u = lt / 0.3
    centro(base, pilula(selo, 28, cor_selo + (255,), ON_ACCENT, padx=26), 262, alpha=clamp(u * 2), esc=0.8 + 0.2 * eback(u))
    tit = texto([(titulo, FG)], 116, "ExtraBold", -0.01)
    centro(base, tit, 360, alpha=clamp((lt - 0.08) / 0.2), dx=-90 * (1 - eo((lt - 0.08) / 0.3)))
    if sub:
        centro(base, texto([(sub, MUTED)], 38, "SemiBold"), 445, alpha=clamp((lt - 0.25) / 0.25))

METRICAS = ["Comprimento do tubo", "Velocidade", "Risco de closeout"]

def medidores(base, notas, lt, cor, st0=3.0, y0=1418):
    for i, (nome, n) in enumerate(zip(METRICAS, notas)):
        st = st0 + 0.25 * i
        a = clamp((lt - st) / 0.2)
        if a <= 0: continue
        y = y0 + i * 66
        cola(base, texto([(nome, FG)], 36, "SemiBold"), 120, y - 25, a)
        cam = Image.new("RGBA", (420, 34), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        for k in range(5):
            x = k * 82; cheio = lt > st + 0.12 + k * 0.07 and k < n
            d.rounded_rectangle([x, 4, x + 72, 30], radius=13, fill=(cor if cheio else LINE) + (255,))
        cola(base, cam, 560, y - 12, a)

def chamada(base, txt, cor, x, y, lt, st):
    u = (lt - st) / 0.3
    if u <= 0: return
    p = pilula(txt, 26, cor + (255,), ON_ACCENT, padx=20, pady=10)
    cola(base, p, x - p.width / 2, y, clamp(u * 2), 0.7 + 0.3 * eback(u))

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    imp = TL.IMPACTO_GANCHO
    k = (lt - imp)
    z = 1.0 + 0.12 * eo(lt / imp)
    dg = diagrama(t, pipe=eo(k / 0.5) if k > 0 else 0, back=eo(k / 0.4) if k > 0 else 0,
                  perspectiva=0, pulso=1.0, otw=0, rotulos=0, esc=z)
    cola(base, dg, (W - dg.width) / 2, 1000 - (dg.height - DH) / 2, 1.0)
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(scrim)
    for y in range(0, 1150): sd.line([(0, y), (W, y)], fill=BG + (int(240 * clamp(1 - max(0, y - 850) / 300)),))
    base.alpha_composite(scrim)
    h = TL.HOOKS[hook]
    centro(base, pilula(h["selo"], 28, BG + (230,), ACCENT, borda=ACCENT + (160,)), 300, alpha=clamp(lt / 0.25))
    ys = [470, 640, 810]
    for i, ((txt, dest), y) in enumerate(zip(h["linhas"], ys)):
        st = imp + 0.08 + i * 0.3
        u = (lt - st) / 0.28
        if u <= 0: continue
        tam = 200 if dest else 100
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if dest else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(u * 2), esc=(1.35 - 0.35 * eback(u)) if dest else (0.9 + 0.1 * eback(u)))

def cena_revelacao(base, lt, t):
    ondas_rodape(base, t, 0.5, 1700)
    centro(base, texto([("É o ", FG), ("MESMO", ACCENT), (" pico", FG)], 104, "ExtraBold", -0.02), 300,
           alpha=clamp(lt / 0.25), esc=0.9 + 0.1 * eback(lt / 0.35))
    centro(base, texto([("Banzai Pipeline · Ehukai Beach Park", MUTED)], 38, "SemiBold"), 395, alpha=clamp((lt - 0.3) / 0.3))
    ab = clamp((lt - 0.2) / 0.4)
    prog = eo((lt - 2.5) / 0.9)
    cola_diagrama(base, diagrama(t, pipe=prog, back=prog, pulso=1.0, perspectiva=clamp((lt - 0.8) / 0.4), otw=clamp((lt - 2.8) / 0.4)), 460, ab)
    centro(base, texto([("Muda o lado em que a onda quebra", FG)], 44, "Bold"), 1410, alpha=clamp((lt - 2.6) / 0.3))
    centro(base, texto([("e o ângulo do swell.", ACCENT)], 44, "Bold"), 1468, alpha=clamp((lt - 2.8) / 0.3))

def cena_onda(base, lt, t, qual):
    ondas_rodape(base, t, 0.5, 1700)
    if qual == "pipe":
        cabecalho(base, lt, "A ESQUERDA", PIPE, "PIPELINE", "o tubo clássico da bancada")
        dg = diagrama(t, swell="W", swell_a=clamp((lt - 0.6) / 0.6), pipe=eo((lt - 1.0) / 1.6),
                      pulso=0.6, otw=0.35)
        cola_diagrama(base, dg, 490)
        chamada(base, "TUBO LONGO, FUNDO E ABERTO", PIPE, DIAG_X + 280, 490 + 500, lt, 2.0)
        medidores(base, [5, 3, 2], lt, PIPE, 3.0)
    else:
        cabecalho(base, lt, "A DIREITA", BACK, "BACKDOOR", "a “porta dos fundos” da onda")
        dg = diagrama(t, swell="N", swell_a=clamp((lt - 0.6) / 0.6), back=eo((lt - 1.0) / 1.2),
                      pulso=0.6, otw=clamp(0.35 + (lt - 1.6) / 0.4), closeout=clamp((lt - 4.6) / 0.4))
        cola_diagrama(base, dg, 490)
        chamada(base, "CURTO, RÁPIDO E APERTADO", BACK, DIAG_X + 640, 490 + 500, lt, 3.6)
        chamada(base, "CLOSEOUT", BACK, DIAG_X + 760, 490 + 410, lt, 4.8)
        medidores(base, [2, 5, 5], lt, BACK, 3.0)

LINHAS_COMP = [
    ("Direção", "Esquerda", "Direita"),
    ("Melhor swell", "W / WNW", "N / NNW"),
    ("Comprimento do tubo", 5, 2),
    ("Velocidade / pressão", 3, 5),
    ("Seção final", "Mais aberta", "Fecha rápido"),
]

def _barra(n, cor):
    cam = Image.new("RGBA", (5 * 62, 26), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for k in range(5):
        d.rounded_rectangle([k * 62, 2, k * 62 + 52, 24], radius=11, fill=(cor if k < n else LINE) + (255,))
    return cam

def cena_comparativo(base, lt, t):
    ondas_rodape(base, t, 0.5, 1700)
    wsl = TL.COMPARATIVO_WSL
    sai = clamp((lt - (wsl - 0.3)) / 0.3)
    if sai < 1:
        a0 = 1 - sai; dy = -60 * sai
        centro(base, texto([("Lado a lado", FG)], 96, "ExtraBold", -0.02), 290 + dy, alpha=clamp(lt / 0.25) * a0)
        for j, (nome, cor) in enumerate((("PIPELINE", PIPE), ("BACKDOOR", BACK))):
            centro(base, texto([(nome, cor)], 44, "ExtraBold", 0.04), 420 + dy, alpha=clamp((lt - 0.15) / 0.25) * a0, cx=310 + 460 * j)
        for i, (rot, a, b) in enumerate(LINHAS_COMP):
            u = (lt - 0.3 - 0.22 * i) / 0.3
            if u <= 0: continue
            y = 490 + i * 162 + dy
            card = Image.new("RGBA", (920, 144), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
            d.rounded_rectangle([0, 0, 919, 143], radius=26, fill=SURFACE + (255,), outline=LINE + (255,), width=3)
            d.line([(460, 56), (460, 124)], fill=LINE + (255,), width=3)
            r = texto([(rot.upper(), MUTED)], 22, "ExtraBold", 0.1); card.alpha_composite(r, ((920 - r.width) // 2, 12))
            for j, (v, cor) in enumerate(((a, PIPE), (b, BACK))):
                img = _barra(v, cor) if isinstance(v, int) else texto([(v, cor)], 46, "ExtraBold", -0.01)
                card.alpha_composite(img, (int(230 + 460 * j - img.width / 2), int(96 - img.height / 2)))
            cola(base, card, 80, y, clamp(u * 2) * a0, 0.92 + 0.08 * eback(u))
    if lt >= wsl - 0.2:
        k = lt - wsl
        centro(base, pilula("NA BATERIA DA WSL", 28, FG + (255,), ON_ACCENT, padx=26), 262, alpha=clamp((k + 0.2) / 0.3))
        centro(base, texto([("Swell misto: os dois lados ligam", FG)], 58, "ExtraBold", -0.02), 360, alpha=clamp(k / 0.3))
        dg = diagrama(t, swell="NW", swell_a=clamp(k / 0.5), pipe=eo((k - 0.4) / 1.6), back=eo((k - 0.4) / 0.9),
                      pulso=1.0, otw=0.35, seta_voce=False)
        cola_diagrama(base, dg, 440, clamp((k + 0.2) / 0.4))
        chamada(base, "TUBO LONGO", PIPE, DIAG_X + 280, 440 + 480, lt, wsl + 1.4)
        chamada(base, "TIRO CURTO", BACK, DIAG_X + 680, 440 + 480, lt, wsl + 1.1)
        centro(base, texto([("Decisão em segundos.", ACCENT)], 52, "ExtraBold"), 1400, alpha=clamp((k - 1.8) / 0.3))

def cena_dica(base, lt, t):
    ondas_rodape(base, t, 0.5, 1700)
    u = lt / 0.25
    p = pilula("DICA RELÂMPAGO", 30, ACCENT + (255,), ON_ACCENT, padx=70)
    centro(base, p, 262, alpha=clamp(u * 2), esc=0.7 + 0.3 * eback(u))
    cola(base, raio(34), W / 2 - p.width / 2 + 24, 262 - 17, clamp(u * 2))
    for i, ln in enumerate(["As duas quebram sobre", "coral vulcânico raso"]):
        centro(base, texto([(ln, FG if i == 0 else ACCENT)], 70, "ExtraBold", -0.02), 370 + i * 86, alpha=clamp((lt - 0.2 - 0.12 * i) / 0.25))
    centro(base, corte_raso(t), 870, alpha=clamp((lt - 0.5) / 0.4))
    centro(base, texto([("Por isso estão entre as ondas mais", MUTED)], 38, "SemiBold"), 1215, alpha=clamp((lt - 1.4) / 0.3))
    centro(base, texto([("pesadas e técnicas do planeta.", MUTED)], 38, "SemiBold"), 1265, alpha=clamp((lt - 1.5) / 0.3))
    centro(base, texto([("Erro de leitura não perdoa.", FG)], 56, "ExtraBold", -0.01), 1390, alpha=clamp((lt - 3.3) / 0.3),
           esc=0.9 + 0.1 * eback((lt - 3.3) / 0.35))

def cena_desafio(base, lt, t):
    ondas_rodape(base, t, 0.4, 1700)
    u = lt / 0.25
    centro(base, pilula("DESAFIO", 30, ACCENT + (255,), ON_ACCENT, padx=36), 262, alpha=clamp(u * 2), esc=0.7 + 0.3 * eback(u))
    for i, ln in enumerate(["Pra qual lado do pico", "você rema em cada swell?"]):
        centro(base, texto([(ln, FG)], 68, "ExtraBold", -0.02), 360 + i * 80, alpha=clamp((lt - 0.12 - 0.1 * i) / 0.25))
    rev = lt - TL.DESAFIO_REVELA
    for i, (sw, cx, nome, resp, cor, rota) in enumerate([("W", 290, "CENÁRIO 1", "PIPELINE · esquerda", PIPE, "pipe"),
                                                          ("N", 790, "CENÁRIO 2", "BACKDOOR · direita", BACK, "back")]):
        k = (lt - 0.4 - 0.2 * i) / 0.35
        if k <= 0: continue
        prog = eo((rev - 0.1 * i) / 0.8) if rev > 0 else 0
        dg = diagrama(t, swell=sw, swell_a=1.0, pipe=prog if rota == "pipe" else 0, back=prog if rota == "back" else 0,
                      perspectiva=1.0, pulso=0.5, otw=0, rotulos=0, esc=0.49)
        card = Image.new("RGBA", (488, 580), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
        d.rounded_rectangle([0, 0, 487, 579], radius=28, fill=SURFACE + (255,), outline=LINE + (255,), width=3)
        n = texto([(nome, ACCENT)], 28, "ExtraBold", 0.12); card.alpha_composite(n, ((488 - n.width) // 2, 20))
        card.alpha_composite(dg, ((488 - dg.width) // 2, 70))
        p = pilula(SWELLS[sw]["rotulo"], 26, SWELLS[sw]["cor"] + (255,), ON_ACCENT, padx=20, pady=10)
        card.alpha_composite(p, ((488 - p.width) // 2, 70 + dg.height + 22))
        centro(base, card, 830, alpha=clamp(k * 2), cx=cx, dx=(-1 if i == 0 else 1) * 300 * (1 - eo(k)))
        if rev > 0:
            r = texto([(f"{i + 1} → ", FG), (resp, cor)], 38, "ExtraBold")
            centro(base, r, 1170, alpha=clamp((rev - 0.4 - 0.15 * i) / 0.3), cx=cx, esc=0.8 + 0.2 * eback((rev - 0.4 - 0.15 * i) / 0.3))
    c0 = TL.DESAFIO_CONTAGEM
    if c0 <= lt < TL.DESAFIO_REVELA:
        n = 3 - int(lt - c0); frac = (lt - c0) % 1
        cam = Image.new("RGBA", (280, 280), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([20, 20, 260, 260], fill=SURFACE + (255,), outline=LINE + (255,), width=10)
        d.arc([20, 20, 260, 260], -90, -90 + 360 * (1 - frac), fill=ACCENT + (255,), width=14)
        centro(base, cam, 1340)
        centro(base, texto([(str(n), FG)], 140, "ExtraBold"), 1328, esc=1.25 - 0.25 * eback(frac / 0.25))
        centro(base, texto([("Crava nos comentários!", ACCENT)], 46, "ExtraBold"), 1535, alpha=clamp((lt - c0) / 0.3))
    elif lt >= TL.DESAFIO_REVELA:
        centro(base, texto([("Acertou? Conta aí embaixo.", MUTED)], 40, "SemiBold"), 1300, alpha=clamp((rev - 1.0) / 0.3))

def cena_cta(base, lt, t):
    ondas_rodape(base, t, 1.0, 1660)
    ap = lambda st, d=0.3: (lt - st) / d
    a = ap(0.05)
    centro(base, assinatura(70), 300, alpha=clamp(a * 2), esc=0.85 + 0.15 * eback(a))
    centro(base, texto([("Salva pra assistir", FG)], 80, "ExtraBold", -0.02), 500, alpha=clamp(ap(0.4) * 2))
    centro(base, texto([("a WSL ", FG), ("lendo o pico.", ACCENT)], 80, "ExtraBold", -0.02), 590, alpha=clamp(ap(0.6) * 2),
           esc=0.88 + 0.12 * eback(ap(0.6)))
    centro(base, texto([("Time Pipe ou time Backdoor?", FG)], 50, "Bold"), 760, alpha=clamp(ap(3.2) * 2))
    for j, (txt, cor, st) in enumerate((("← TIME PIPE", PIPE, 3.4), ("TIME BACKDOOR →", BACK, 3.55))):
        k = ap(st)
        if k <= 0: continue
        p = pilula(txt, 34, cor + (255,), ON_ACCENT, padx=30, pady=18)
        centro(base, p, 880, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k), cx=300 + 480 * j)
    centro(base, texto([("Comenta aí embaixo", MUTED)], 40, "SemiBold"), 985, alpha=clamp(ap(3.9) * 2))
    b = ap(6.4)
    if b > 0:
        bt = texto([("SEGUE @banzeirosurf", ON_ACCENT)], 52, "ExtraBold", 0.01)
        bw, bh = bt.width + 120, 120
        btn = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(btn).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=bh // 2, fill=ACCENT + (255,))
        btn.alpha_composite(bt, ((bw - bt.width) // 2, (bh - bt.height) // 2 - 3))
        resp = 1 + 0.03 * math.sin((lt - 6.4) * 5.5) if lt > 7.0 else 1.0
        centro(base, btn, 1170, alpha=clamp(b * 2), esc=(0.6 + 0.4 * eback(b)) * resp)
        if lt > 7.1: anel_toque(base, W / 2 + bw / 2 - 80, 1190, lt - 7.1)
        centro(base, texto([("Leitura de pico e conteúdo de surf", MUTED)], 38, "SemiBold"), 1290, alpha=clamp(ap(6.8) * 2))
    centro(base, texto([("O mar não para.", ACCENT)], 52, "ExtraBold", -0.01), 1430, alpha=clamp(ap(8.0) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    linhas = quebra(atual[-1], 36, "SemiBold", 900)
    for i, ln in enumerate(linhas[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1590 + i * 50); centro(base, img, 1590 + i * 50)

def render_quadro(fi, hook, cenas, fundos, com_legenda):
    t = fi / FPS
    c = next(c for c in reversed(cenas) if c["inicio"] <= t + 1e-6)
    lt = t - c["inicio"]; cid = c["id"]
    base = FUNDO.copy()
    fb = fundos.get(cid)
    if fb is not None:
        q = fb.quadro()
        if q is not None:
            base.alpha_composite(q); base.alpha_composite(Image.new("RGBA", (W, H), BG + (205,)))
    if cid == "gancho": cena_gancho(base, lt, t, hook)
    elif cid == "revelacao": cena_revelacao(base, lt, t)
    elif cid == "pipeline": cena_onda(base, lt, t, "pipe")
    elif cid == "backdoor": cena_onda(base, lt, t, "back")
    elif cid == "comparativo": cena_comparativo(base, lt, t)
    elif cid == "dica": cena_dica(base, lt, t)
    elif cid == "desafio": cena_desafio(base, lt, t)
    elif cid == "cta": cena_cta(base, lt, t)
    if com_legenda: legenda(base, c["falas"], lt)
    flash = tremor = 0.0
    if cid == "gancho":
        k = (lt - TL.IMPACTO_GANCHO) * FPS
        if 0 <= k < 5: flash = 0.7 * (1 - k / 5)
        if 0 <= k < 10: tremor = 20 * (1 - k / 10)
    elif lt * FPS < 2:
        flash = 0.12 * (1 - lt * FPS / 2)
    img = base.convert("RGB")
    if tremor:
        dx = int(tremor * math.sin(fi * 2.3)); dy = int(tremor * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    if flash:
        img = Image.blend(img, Image.new("RGB", (W, H), FG), flash)
    return img

def capa(saida):
    base = FUNDO.copy()
    ondas_rodape(base, 0.8, 1.0, 1660)
    centro(base, pilula("NORTH SHORE · OAHU", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 380)
    centro(base, texto([("PIPE", PIPE), (" × ", FG), ("BACKDOOR", BACK)], 120, "ExtraBold", -0.02), 520)
    centro(base, texto([("Qual a diferença?", FG)], 92, "ExtraBold", -0.02), 650)
    dg = diagrama(1.3, swell=None, pipe=1.0, back=1.0, perspectiva=1.0, pulso=0.0, otw=1.0, esc=0.82)
    cola(base, dg, (W - dg.width) / 2, 760)
    centro(base, assinatura(44), 1560)
    base.convert("RGB").save(saida)
    print(saida)

def renderiza(hook, com_legenda, saida_dir):
    cenas = TL.cenas(hook)
    nf = int(round(TL.duracao_total(hook) * FPS))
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
    final = os.path.join(saida_dir, f"banzeiro_pipe_backdoor_gancho-{hook}.mp4")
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
    ap.add_argument("--capa", action="store_true")
    ap.add_argument("--quadros", nargs="*", type=float)
    ap.add_argument("--saida", default=os.path.join(AQUI, "out"))
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    if a.capa:
        capa(os.path.join(a.saida, "capa_pipe_backdoor.png")); sys.exit()
    if a.quadros:
        cenas = TL.cenas(a.gancho)
        for ts in a.quadros:
            render_quadro(int(ts * FPS), a.gancho, cenas, {}, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    for h in (TL.HOOKS if a.todos else [a.gancho]):
        renderiza(h, a.legendas, a.saida)
