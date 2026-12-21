"""Renderiza o Reels promocional "Banzeiro Surf em SC" (1080x1920, 30 fps, 34 s).

Uso:
    python3 render.py                 # gancho principal (A, dor de perder viagem)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 1 8 20      # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia (placeholders), lida de midia/:
    midia/tela.mp4             gravação de tela do site no celular (vertical). Os trechos
                               usados estão em timeline.TRECHOS. Sem ela, o celular mostra
                               um aviso no lugar da tela.
    midia/locucao/<cena>.wav   locução por cena (gancho, dor, mapa, melhor_pico, sete_dias,
                               satelite, interacao, cta; gancho_B.wav / gancho_C.wav).
    midia/cenas/<cena>.mp4     vídeo de fundo opcional de uma cena.

As 22 praias do mapa são lidas do próprio site (../../index.html), com as coordenadas reais.
"""
import argparse, math, os, re, subprocess, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site
OK = (120, 210, 150)     # ponto "ao vivo" já usado no primeiro Reels

# ---------------------------------------------------------------------------
# praias reais do site
# ---------------------------------------------------------------------------
def praias_do_site():
    s = open(os.path.join(PASTA, "..", "..", "index.html"), encoding="utf-8").read()
    i = s.index("const SPOTS"); j = s.index("];", i)
    return [dict(nome=n, regiao=r, lat=float(a), lon=float(o)) for n, r, a, o in
            re.findall(r"name: '([^']+)'.*?region: '([^']+)', lat: (-?[\d.]+), lon: (-?[\d.]+)", s[i:j])]

PRAIAS = sorted(praias_do_site(), key=lambda p: -p["lat"])  # norte -> sul
REGIOES = {"litoral-norte": "LITORAL NORTE", "costa-esmeralda": "COSTA ESMERALDA",
           "grande-florianopolis": "GRANDE FLORIPA", "litoral-sul": "LITORAL SUL"}

# ---------------------------------------------------------------------------
# mapa minimalista do litoral catarinense (contorno estilizado, praias nas coordenadas reais)
# ---------------------------------------------------------------------------
LAT0, LAT1 = -25.90, -28.45
LON0, LON1 = -48.95, -48.25
MW, MH = 760, 1040
EXAGERO_X = 1.9  # o litoral é estreito: o mapa estica a largura para caber as praias

def proj(lat, lon):
    y = (LAT0 - lat) / (LAT0 - LAT1) * MH
    cx = (LON0 + LON1) / 2
    x = MW / 2 + (lon - cx) * math.cos(math.radians(27)) * (MH / (LAT0 - LAT1)) * EXAGERO_X
    return x, y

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

def _mapa_base():
    def des(d, ss, _):
        cont = [proj(a, o) for a, o in CONTINENTE]
        terra = [(0, 0)] + cont + [(0, MH)]
        d.polygon([(x * ss, y * ss) for x, y in terra], fill=SURFACE + (255,))
        d.line([(x * ss, y * ss) for x, y in cont], fill=EDGE + (255,), width=4 * ss, joint="curve")
        ilha = [proj(a, o) for a, o in ILHA]
        d.polygon([(x * ss, y * ss) for x, y in ilha], fill=SURFACE + (255,), outline=EDGE + (255,))
        d.line([(x * ss, y * ss) for x, y in ilha + [ilha[0]]], fill=EDGE + (255,), width=4 * ss, joint="curve")
    return suave(des, MW, MH, 2)

MAPA_BASE = _mapa_base()
POS_REGIAO = {"litoral-norte": -26.45, "costa-esmeralda": -27.16, "grande-florianopolis": -27.60, "litoral-sul": -28.12}

def mapa(t_local, acende=1.0, rotulos=1.0, destaque=None):
    """acende: 0..1 fração das praias acesas (norte -> sul)."""
    img = MAPA_BASE.copy()
    cam = Image.new("RGBA", (MW * 2, MH * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    n = len(PRAIAS)
    for i, p in enumerate(PRAIAS):
        x, y = proj(p["lat"], p["lon"])
        u = (acende * n - i) / 1.0
        if u <= 0:
            d.ellipse([(x - 6) * 2, (y - 6) * 2, (x + 6) * 2, (y + 6) * 2], fill=LINE + (255,))
            continue
        e = eback(clamp(u)); r = 11 * e
        on = destaque is None or p["regiao"] in destaque
        cor = ACCENT if on else EDGE
        if on:
            rr = 11 + 14 * (0.5 + 0.5 * math.sin(t_local * 5 + i))
            d.ellipse([(x - rr) * 2, (y - rr) * 2, (x + rr) * 2, (y + rr) * 2], fill=cor + (50,))
        d.ellipse([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], fill=cor + (255,), outline=BG + (255,), width=4)
    img.alpha_composite(cam.resize((MW, MH), Image.LANCZOS))
    if rotulos > 0:
        for rid, lat in POS_REGIAO.items():
            on = destaque is None or rid in destaque
            ti = texto([(REGIOES[rid], FG if on else MUTED)], 30, "ExtraBold", 0.08)
            x, y = proj(lat, -48.80)
            cola(img, ti, 20, y - ti.height / 2, rotulos * (1 if on else 0.5))
    return img

# ---------------------------------------------------------------------------
# celular com a gravação de tela
# ---------------------------------------------------------------------------
SW_, SH_ = 560, 1212
BZ, RAD = 12, 56
PX = (W - (SW_ + 2 * BZ)) // 2
PY = 560
_masc = Image.new("L", (SW_, SH_), 0)
ImageDraw.Draw(_masc).rounded_rectangle([0, 0, SW_ - 1, SH_ - 1], radius=RAD - BZ, fill=255)
_moldura = Image.new("RGBA", (SW_ + 2 * BZ, SH_ + 2 * BZ), (0, 0, 0, 0))
ImageDraw.Draw(_moldura).rounded_rectangle([0, 0, SW_ + 2 * BZ - 1, SH_ + 2 * BZ - 1], radius=RAD, fill=(6, 18, 25, 255),
                                           outline=EDGE + (255,), width=3)
_sombra = Image.new("RGBA", (SW_ + 2 * BZ + 200, SH_ + 2 * BZ + 200), (0, 0, 0, 0))
ImageDraw.Draw(_sombra).rounded_rectangle([100, 120, SW_ + 2 * BZ + 100, SH_ + 2 * BZ + 100], radius=RAD, fill=(0, 0, 0, 150))
_sombra = _sombra.filter(ImageFilter.GaussianBlur(40))
TELA = os.path.join(PASTA, "midia", "tela.mp4")
CACHE = os.path.join(PASTA, "out", "_cache")

def prepara_trechos():
    if not os.path.exists(TELA): return
    for nome, (a, b, vel) in TL.TRECHOS.items():
        pasta = os.path.join(CACHE, f"{nome}_{a}_{b}_{vel}")
        if os.path.isdir(pasta) and os.listdir(pasta): continue
        os.makedirs(pasta, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", TELA, "-vf",
                        f"setpts=(PTS-STARTPTS)/{vel},fps={FPS},scale={SW_}:{SH_}:flags=lanczos",
                        "-q:v", "2", os.path.join(pasta, "%04d.jpg")], check=True)

@lru_cache(maxsize=64)
def _quadro_trecho(nome, k):
    a, b, vel = TL.TRECHOS[nome]
    pasta = os.path.join(CACHE, f"{nome}_{a}_{b}_{vel}")
    arqs = sorted(os.listdir(pasta))
    return Image.open(os.path.join(pasta, arqs[min(k, len(arqs) - 1)])).convert("RGBA")

def _tela_vazia():
    img = Image.new("RGBA", (SW_, SH_), CREAM + (255,))
    for i, ln in enumerate(["coloque a gravação", "de tela do site em", "midia/tela.mp4"]):
        t = texto([(ln, ON_ACCENT)], 34, "Bold"); img.alpha_composite(t, ((SW_ - t.width) // 2, 520 + i * 50))
    return img

def celular(nome, lt):
    if os.path.exists(TELA):
        sc = _quadro_trecho(nome, int(lt * FPS)).copy()
        d = ImageDraw.Draw(sc)  # esconde a barra de status (indicador de gravação)
        d.rectangle([0, 0, SW_, 54], fill=CREAM + (255,))
        d.rounded_rectangle([SW_ / 2 - 80, 12, SW_ / 2 + 80, 44], radius=16, fill=(6, 18, 25, 255))
    else:
        sc = _tela_vazia()
    sc.putalpha(_masc)
    img = _moldura.copy(); img.alpha_composite(sc, (BZ, BZ))
    return img

def cola_celular(base, nome, lt, entra=False):
    img = celular(nome, lt)
    pop = 0.975 + 0.025 * eo(lt / 0.25)
    dy = 900 * (1 - eo(lt / 0.45)) if entra else 0
    cola(base, _sombra, PX - 100, PY - 100 + dy, 0.9, pop)
    cola(base, img, PX, PY + dy, 1.0, pop)

def selo_demo(base, y=PY + SH_ - 30):
    p = pilula("DEMONSTRAÇÃO DA INTERFACE", 20, BG + (225,), MUTED, padx=18, pady=8, track=0.1)
    centro(base, p, y)

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def mar_mexido(base, t, forca=1.0):
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    import random
    for k in range(70):
        rnd = random.Random(k * 7 + int(t * 12))
        x = rnd.uniform(-60, W); y = 980 + k * 13 + rnd.uniform(-10, 10)
        comp = rnd.uniform(60, 180); amp = rnd.uniform(6, 22)
        pts = [(x + comp * j / 12, y + amp * math.sin(j / 12 * math.pi * 2 + rnd.uniform(0, 6))) for j in range(13)]
        cor = [TEAL, BAR, EDGE, ERRO][k % 4]
        d.line(pts, fill=cor + (int((90 if cor != ERRO else 120) * forca),), width=5)
    base.alpha_composite(cam)

def cena_gancho(base, lt, t, hook):
    imp = TL.IMPACTO_GANCHO
    mar_mexido(base, t, 0.4 + 0.6 * clamp((lt - imp) / 0.2))
    h = TL.HOOKS[hook]
    centro(base, pilula("SURF EM SANTA CATARINA", 28, BG + (230,), ACCENT, borda=ACCENT + (160,)), 330, alpha=clamp(lt / 0.25))
    for i, ((txt, dest), y) in enumerate(zip(h["linhas"], [500, 640, 820])):
        st = imp + 0.08 + i * 0.3
        u = (lt - st) / 0.28
        if u <= 0: continue
        cor = ERRO if dest and hook == "A" else (ACCENT if dest else FG)
        tam = 150 if dest else 96
        img = texto([(txt, cor)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, cor)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        tre = (8 * math.sin(lt * 40) * (1 - clamp((lt - st) / 0.5))) if dest else 0
        centro(base, img, y, alpha=clamp(u * 2), esc=(1.35 - 0.35 * eback(u)) if dest else (0.9 + 0.1 * eback(u)), dx=tre)

def cartao_comp(rotulo, cor, linhas, marca_ok, u):
    w, h = 900, 300
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=30, fill=SURFACE + (255,), outline=cor + (255,), width=4)
    p = pilula(rotulo, 30, cor + (255,), ON_ACCENT, padx=24, pady=12)
    img.alpha_composite(p, (36, 34))
    for i, ln in enumerate(linhas):
        img.alpha_composite(texto([(ln, FG if i == 0 else MUTED)], 46 if i == 0 else 36, "ExtraBold" if i == 0 else "SemiBold"), (36, 120 + i * 70))
    # ícone: X para o chute, ✓ para os dados (desenhado, sem emoji)
    k = eback(u)
    if k > 0:
        cx, cy, r = w - 110, h / 2, 62 * k
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor + (255,))
        if marca_ok:
            d.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.35), (cx + r * 0.5, cy - r * 0.35)], fill=ON_ACCENT + (255,), width=int(12 * k), joint="curve")
        else:
            for s in (1, -1):
                d.line([(cx - r * 0.38, cy - s * r * 0.38), (cx + r * 0.38, cy + s * r * 0.38)], fill=ON_ACCENT + (255,), width=int(12 * k))
    return img

def cena_dor(base, lt, t):
    ondas_rodape(base, t, 0.6, 1700)
    centro(base, texto([("Em SC o mar ", FG), ("muda rápido", ACCENT)], 84, "ExtraBold", -0.02), 300,
           alpha=clamp(lt / 0.25), esc=0.9 + 0.1 * eback(lt / 0.3))
    centro(base, texto([("Cada praia é voltada pra um lado,", MUTED)], 38, "SemiBold"), 395, alpha=clamp((lt - 0.25) / 0.3))
    centro(base, texto([("e vento e swell viram o mar em poucas horas.", MUTED)], 38, "SemiBold"), 443, alpha=clamp((lt - 0.35) / 0.3))
    u1 = (lt - 0.9) / 0.35
    if u1 > 0:
        c = cartao_comp("NO CHUTE", ERRO, ["Estrada, gasolina e tempo", "pra chegar e o mar tá ruim"], False, (lt - 1.3) / 0.35)
        tre = 10 * math.sin(lt * 45) * clamp(1 - (lt - 1.3) / 0.4) if lt > 1.3 else 0
        centro(base, c, 720, alpha=clamp(u1 * 2), dx=-500 * (1 - eo(u1)) + tre)
    u2 = (lt - 1.9) / 0.35
    if u2 > 0:
        c = cartao_comp("COM DADOS", ACCENT, ["Confere antes de sair", "e escolhe o pico em segundos"], True, (lt - 2.3) / 0.35)
        centro(base, c, 1060, alpha=clamp(u2 * 2), dx=500 * (1 - eo(u2)))

def legenda_card(base, lt, titulo, sub, cor=ACCENT, y=300):
    centro(base, texto([(titulo, FG)], 76, "ExtraBold", -0.02), y, alpha=clamp(lt / 0.2), dx=-80 * (1 - eo(lt / 0.3)))
    if sub:
        centro(base, texto([(sub, cor)], 40, "Bold"), y + 88, alpha=clamp((lt - 0.15) / 0.25))

def cena_mapa(base, lt, t):
    ondas_rodape(base, t, 0.5, 1720)
    n = int(round(22 * eo(clamp((lt - 0.2) / 1.9))))
    centro(base, texto([(f"{n} ", ACCENT), ("praias de SC", FG)], 92, "ExtraBold", -0.02), 290, alpha=clamp(lt / 0.2))
    centro(base, texto([("do Litoral Norte ao Sul, num lugar só", MUTED)], 40, "SemiBold"), 385, alpha=clamp((lt - 0.2) / 0.3))
    m = mapa(t, acende=clamp((lt - 0.2) / 1.9), rotulos=clamp((lt - 0.6) / 0.4))
    cola(base, m, (W - MW) / 2 + 20, 460, clamp(lt / 0.3))

RECURSOS = {
    "melhor_pico": ("Melhor pico perto de você", "bate o olho e vê onde encaixa", None),
    "sete_dias": ("7 dias e o melhor dia", "nota de 0 a 10 pra planejar a queda", "MELHOR DIA"),
    "hora_a_hora": ("Hora a hora", "atualizado a cada hora", "ATUALIZADO A CADA HORA"),
    "satelite": ("O pico no satélite", "entende a praia antes de sair de casa", None),
}

def cena_recurso(base, lt, t, nome, primeira):
    ondas_rodape(base, t, 0.4, 1720)
    tit, sub, chip = RECURSOS[nome]
    legenda_card(base, lt, tit, sub, y=310)
    cola_celular(base, nome, lt, entra=primeira)
    selo_demo(base)
    if chip:
        k = (lt - 0.25) / 0.3
        if k > 0:
            p = pilula(chip, 26, ACCENT + (255,), ON_ACCENT, padx=22, pady=11)
            cola(base, p, PX + SW_ + 2 * BZ - p.width + 40, PY + 140, clamp(k * 2), 0.7 + 0.3 * eback(k))
            if nome == "hora_a_hora":
                pulso = 0.5 + 0.5 * math.sin(t * 7)
                cam = Image.new("RGBA", (60, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(cam); r = 9 + 5 * pulso
                d.ellipse([30 - r, 30 - r, 30 + r, 30 + r], fill=OK + (90,)); d.ellipse([22, 22, 38, 38], fill=OK + (255,))
                cola(base, cam, PX + SW_ + 2 * BZ - p.width + 40 - 52, PY + 140 + p.height / 2 - 30, clamp(k * 2))

OPCOES = [("LITORAL NORTE", ("litoral-norte", "costa-esmeralda")), ("GRANDE FLORIPA", ("grande-florianopolis",)),
          ("LITORAL SUL", ("litoral-sul",))]

def cena_interacao(base, lt, t):
    ondas_rodape(base, t, 0.5, 1720)
    centro(base, texto([("Onde você mais", FG)], 92, "ExtraBold", -0.02), 300, alpha=clamp(lt / 0.2), esc=0.9 + 0.1 * eback(lt / 0.3))
    centro(base, texto([("cai em ", FG), ("SC", ACCENT), ("?", FG)], 92, "ExtraBold", -0.02), 405, alpha=clamp((lt - 0.1) / 0.2),
           esc=0.9 + 0.1 * eback((lt - 0.1) / 0.3))
    # mapa pequeno à esquerda acendendo a região da vez
    vez = min(2, int(max(0, lt - 0.6) / 0.6)) if lt < 2.4 else None
    dest = OPCOES[vez][1] if vez is not None else None
    m = mapa(t, acende=1.0, rotulos=0, destaque=dest).resize((int(MW * 0.62), int(MH * 0.62)), Image.LANCZOS)
    cola(base, m, -40, 520, clamp((lt - 0.2) / 0.3))
    for i, (txt, _) in enumerate(OPCOES):
        st = 0.6 + 0.6 * i
        k = (lt - st) / 0.3
        if k <= 0: continue
        ativo = (vez == i) or lt >= 2.4
        p = pilula(txt, 38, (ACCENT if ativo else SURFACE) + (255,), ON_ACCENT if ativo else FG, padx=34, pady=22,
                   borda=None if ativo else EDGE + (255,))
        cola(base, p, 470, 640 + i * 150, clamp(k * 2), (0.7 + 0.3 * eback(k)) * (1.06 if vez == i else 1.0))
    if lt >= 2.8:
        k = (lt - 2.8) / 0.35
        pul = 1 + 0.04 * math.sin((lt - 2.8) * 6)
        centro(base, texto([("Comenta seu pico!", ACCENT)], 72, "ExtraBold", -0.02), 1240, alpha=clamp(k * 2),
               esc=(0.8 + 0.2 * eback(k)) * pul)
        a = clamp((lt - 3.3) / 0.3)
        centro(base, texto([("Manda aí", MUTED)], 44, "Bold"), 1340, alpha=a)
        cam = Image.new("RGBA", (60, 80), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        yy = 8 + 10 * (0.5 + 0.5 * math.sin(lt * 6))
        d.line([(30, yy), (30, yy + 40)], fill=MUTED + (255,), width=6)
        d.polygon([(14, yy + 34), (46, yy + 34), (30, yy + 58)], fill=MUTED + (255,))
        centro(base, cam, 1420, alpha=a)

def balao(txt):
    t = texto([(txt, ON_ACCENT)], 44, "ExtraBold", -0.01)
    w, h = t.width + 70, t.height + 44
    img = Image.new("RGBA", (w, h + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=36, fill=FG + (255,))
    d.polygon([(60, h - 4), (110, h - 4), (56, h + 28)], fill=FG + (255,))
    img.alpha_composite(t, (35, 18))
    return img

def cena_cta(base, lt, t):
    ondas_rodape(base, t, 1.0, 1660)
    ap = lambda st, d=0.3: (lt - st) / d
    a = ap(0.05)
    centro(base, assinatura(70), 290, alpha=clamp(a * 2), esc=0.85 + 0.15 * eback(a))
    centro(base, texto([("Confere o mar", FG)], 90, "ExtraBold", -0.02), 480, alpha=clamp(ap(0.3) * 2))
    centro(base, texto([("antes de sair.", ACCENT)], 90, "ExtraBold", -0.02), 580, alpha=clamp(ap(0.45) * 2), esc=0.88 + 0.12 * eback(ap(0.45)))
    b = ap(0.8)
    bt = texto([("banzeirosurf.com.br", ON_ACCENT)], 58, "ExtraBold", -0.01)
    bw, bh = bt.width + 120, 126
    btn = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(btn).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=bh // 2, fill=ACCENT + (255,))
    btn.alpha_composite(bt, ((bw - bt.width) // 2, (bh - bt.height) // 2 - 3))
    resp = 1 + 0.03 * math.sin((lt - 0.8) * 5.5) if lt > 1.4 else 1.0
    centro(base, btn, 740, alpha=clamp(b * 2), esc=(0.6 + 0.4 * eback(b)) * resp)
    if lt > 1.5: anel_toque(base, W / 2 + bw / 2 - 80, 760, lt - 1.5)
    centro(base, pilula("LINK NA BIO", 28, SURFACE + (255,), FG, borda=EDGE + (255,)), 855, alpha=clamp(ap(1.3) * 2))
    k = ap(3.5)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 36, FG + (255,), ON_ACCENT, padx=34, pady=18), 990, alpha=clamp(k * 2),
               esc=0.7 + 0.3 * eback(k))
    k = ap(4.8)
    if k > 0:
        centro(base, texto([("Manda pro parceiro que sempre pergunta", MUTED)], 38, "SemiBold"), 1120, alpha=clamp(k * 2))
        centro(base, balao("como tá o mar?"), 1220, alpha=clamp((k - 0.4) * 2), esc=0.6 + 0.4 * eback(k - 0.4), dx=20)
    centro(base, texto([("O mar não para.", ACCENT)], 52, "ExtraBold", -0.01), 1420, alpha=clamp(ap(7.0) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1590 + i * 50); centro(base, img, 1590 + i * 50)

PRIMEIRO_RECURSO = "melhor_pico"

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
    elif cid == "dor": cena_dor(base, lt, t)
    elif cid == "mapa": cena_mapa(base, lt, t)
    elif cid in RECURSOS: cena_recurso(base, lt, t, cid, cid == PRIMEIRO_RECURSO)
    elif cid == "interacao": cena_interacao(base, lt, t)
    elif cid == "cta": cena_cta(base, lt, t)
    if com_legenda:
        falas = c["falas"] or next(x for x in reversed(cenas) if x["inicio"] < c["inicio"] and x["falas"])["falas"]
        legenda(base, falas, lt if c["falas"] else 99)
    flash = tremor = 0.0
    if cid == "gancho":
        k = (lt - TL.IMPACTO_GANCHO) * FPS
        if 0 <= k < 5: flash = 0.6 * (1 - k / 5)
        if 0 <= k < 10: tremor = 18 * (1 - k / 10)
    elif lt * FPS < 2 and cid not in ("sete_dias", "hora_a_hora", "satelite"):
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
    centro(base, pilula("SURF EM SANTA CATARINA", 30, BG + (230,), ACCENT, borda=ACCENT + (160,)), 380)
    centro(base, texto([("Onde cair ", FG), ("hoje", ACCENT), ("?", FG)], 120, "ExtraBold", -0.02), 510)
    centro(base, texto([("22 praias de SC num lugar só", MUTED)], 46, "Bold"), 620)
    m = mapa(1.0, acende=1.0, rotulos=1.0).resize((int(MW * 0.82), int(MH * 0.82)), Image.LANCZOS)
    cola(base, m, (W - m.width) / 2 + 20, 680)
    centro(base, assinatura(44), 1580)
    base.convert("RGB").save(saida)
    print(saida)

def renderiza(hook, com_legenda, saida_dir):
    prepara_trechos()
    cenas = TL.cenas(hook)
    nf = int(round(TL.duracao_total(hook) * FPS))
    fundos = {}
    for c in cenas:
        p = os.path.join(PASTA, "midia", "cenas", c["id"] + ".mp4")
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
    final = os.path.join(saida_dir, f"banzeiro_promo_sc_gancho-{hook}.mp4")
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
    ap.add_argument("--saida", default=os.path.join(PASTA, "out"))
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    if a.capa:
        capa(os.path.join(a.saida, "capa_promo_sc.png")); sys.exit()
    if a.quadros:
        prepara_trechos()
        cenas = TL.cenas(a.gancho)
        for ts in a.quadros:
            render_quadro(int(ts * FPS), a.gancho, cenas, {}, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    for h in (TL.HOOKS if a.todos else [a.gancho]):
        renderiza(h, a.legendas, a.saida)
