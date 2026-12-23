"""Renderiza o Reels "Erro de posicionamento no mar cheio" (1080x1920, 30 fps, 59 s).

Um bonequinho surfista comete os dois erros clássicos do mar cheio (sentar fundo demais e
fugir pro ombro), se reposiciona e dropa certo. Alterna corte lateral, vista de cima,
tela dividida e quiz.

Uso:
    python3 render.py                 # gancho principal (A)
    python3 render.py --gancho B      # outro gancho (A, B ou C)
    python3 render.py --todos         # os três ganchos (o corpo é renderizado uma vez só)
    python3 render.py --cena erro1    # só uma cena, como clipe de replay (mare, erro1, erro2,
                                      # certo, split, desafio, cta, gancho)
    python3 render.py --capa          # só a capa (thumbnail) em PNG
    python3 render.py --quadros 1 8 20      # só quadros de prévia (PNG)
    python3 render.py --legendas      # queima a narração como legenda

Mídia opcional, lida de midia/:
    midia/locucao/<cena>.wav   locução por cena (gancho, mare, erro1, erro2, certo, split,
                               desafio, cta; gancho_B.wav / gancho_C.wav).
    midia/cenas/<cena>.mp4     vídeo de fundo opcional de uma cena.
"""
import argparse, math, os, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "..", "comum"))
sys.path.insert(0, PASTA)
from marca import *  # noqa: E402,F401  identidade Banzeiro
import timeline as TL  # noqa: E402
import audio  # noqa: E402

ERRO = (245, 154, 142)   # --error do tema escuro do site
AREIA = CREAM

# ---------------------------------------------------------------------------
# utilidades de tela
# ---------------------------------------------------------------------------
def topo(base, lt, peca, titulo, sub=None, y=290):
    a = clamp(lt / 0.25)
    centro(base, pilula(peca, 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=a)
    tam = 84
    ti = texto(titulo, tam, "ExtraBold", -0.02)
    while ti.width > 1000: tam -= 4; ti = texto(titulo, tam, "ExtraBold", -0.02)
    centro(base, ti, y, alpha=a, esc=0.92 + 0.08 * eback(lt / 0.3), dx=-60 * (1 - eo(lt / 0.3)))
    if sub:
        centro(base, texto([(sub, MUTED)], 38, "SemiBold"), y + 80, alpha=clamp((lt - 0.15) / 0.3))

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

def pontilhada(d, pts, cor, larg=5, traco=16, vao=12, fase=0.0):
    """linha tracejada animada ao longo de uma polilinha."""
    acum = -fase
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L == 0: continue
        s = acum % (traco + vao) if acum > 0 else (acum % (traco + vao))
        pos = -s
        while pos < L:
            a, b = max(0, pos), min(L, pos + traco)
            if b > a:
                d.line([(x0 + (x1 - x0) * a / L, y0 + (y1 - y0) * a / L), (x0 + (x1 - x0) * b / L, y0 + (y1 - y0) * b / L)], fill=cor, width=larg)
            pos += traco + vao
        acum += L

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

def carimbo(base, lt, st, tipo, txt, cx, cy, tam=120):
    """ícone de erro/acerto que entra com pulo e o selo do texto embaixo."""
    k = (lt - st) / 0.25
    if k <= 0: return
    centro(base, icone(tipo, tam), cy, alpha=clamp(k * 2), esc=1.5 - 0.5 * eback(k), cx=cx)
    if txt:
        cor = ERRO if tipo == "x" else ACCENT
        centro(base, rotulo(txt, 34, ON_ACCENT, cor + (255,)), cy + tam / 2 + 42, alpha=clamp((k - 0.3) * 2), cx=cx,
               esc=0.85 + 0.15 * eback(k - 0.3))

def medidor(base, valor, alpha=1.0, y=1505):
    """barra "chance de drop" (qualitativa: baixa / média / alta)."""
    if alpha <= 0.01: return
    w = 620; x0 = (W - w) // 2 + 70
    cam = Image.new("RGBA", (W, 80), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    lab = texto([("CHANCE DE DROP", MUTED)], 22, "ExtraBold", 0.1)
    cam.alpha_composite(lab, (x0 - lab.width - 24, 26))
    d.rounded_rectangle([x0, 24, x0 + w, 52], radius=14, fill=BG2 + (255,), outline=LINE + (255,), width=2)
    v = clamp(valor)
    cor = ERRO if v < 0.4 else (BAR if v < 0.7 else ACCENT)
    if v > 0.02: d.rounded_rectangle([x0 + 4, 28, x0 + 4 + (w - 8) * v, 48], radius=10, fill=cor + (255,))
    pal = "BAIXA" if v < 0.4 else ("MÉDIA" if v < 0.7 else "ALTA")
    cam.alpha_composite(texto([(pal, cor)], 22, "ExtraBold", 0.1), (x0 + w + 18, 26))
    cola(base, cam, 0, y - 40, alpha)

# ---------------------------------------------------------------------------
# o bonequinho (vista lateral): prancha horizontal, bico para a direita (para a praia)
# ---------------------------------------------------------------------------
BW, BH = 280, 260
BC = (140, 170)   # centro da prancha no quadro do boneco

def boneco_lado(estado, t, olhar_tras=False, suor=False, braco_vel=9.0, feliz=None):
    def des(d, ss, _):
        S = lambda x, y: (x * ss, y * ss)
        cor = FG + (255,); lw = int(10 * ss)
        # prancha
        d.polygon([S(66, 166), S(196, 163), S(222, 170), S(196, 178), S(66, 176), S(60, 171)], fill=ACCENT + (255,))
        d.line([S(70, 171), S(200, 170)], fill=ON_ACCENT + (90,), width=int(2 * ss))
        def cabeca(cx, cy, r=16):
            d.ellipse([S(cx - r, cy - r), S(cx + r, cy + r)], fill=cor)
            ox = -6 if olhar_tras else 6
            d.ellipse([S(cx + ox - 3, cy - 5), S(cx + ox + 3, cy + 1)], fill=BG + (255,))
            d.ellipse([S(cx + ox + (-9 if olhar_tras else 5) - 2, cy - 5), S(cx + ox + (-9 if olhar_tras else 5) + 4, cy + 1)], fill=BG + (255,))
            alegre = (not suor) if feliz is None else feliz
            mx = cx + (-5 if olhar_tras else 5)
            if alegre:
                d.arc([S(mx - 6, cy + 1), S(mx + 6, cy + 10)], 10, 170, fill=BG + (255,), width=int(2.5 * ss))
            else:
                d.arc([S(mx - 6, cy + 5), S(mx + 6, cy + 14)], 190, 350, fill=BG + (255,), width=int(2.5 * ss))
            if suor:
                for k, (dx, dy) in enumerate([(-22, -14), (20, -20), (-26, 4)]):
                    f = (t * 2.2 + k * 0.33) % 1
                    x, y = cx + dx * (1 + f * 0.6), cy + dy - f * 10
                    d.ellipse([S(x - 4, y - 4), S(x + 4, y + 5)], fill=INFO + (int(255 * (1 - f)),))
        if estado == "sentado":
            bal = 3 * math.sin(t * 3)
            d.line([S(132, 160), S(150, 184 + bal), S(144, 206 + bal)], fill=cor, width=lw, joint="curve")  # perna (na água)
            d.line([S(132, 160), S(134, 112)], fill=cor, width=lw)
            d.line([S(134, 120), S(156, 146)], fill=cor, width=int(8 * ss))
            cabeca(135, 94)
        elif estado == "remando":
            d.line([S(70, 158), S(110, 156), S(158, 150)], fill=cor, width=lw, joint="curve")
            for fase, alfa in ((0, 255), (math.pi, 140)):
                a = t * braco_vel + fase
                hx, hy = 158 + 30 * math.cos(a), 168 + 22 * math.sin(a)
                d.line([S(158, 150), S(hx, hy)], fill=FG + (alfa,), width=int(8 * ss))
            cabeca(176, 136, 15)
        elif estado in ("empe", "comemora"):
            d.line([S(100, 163), S(112, 136), S(130, 120)], fill=cor, width=lw, joint="curve")
            d.line([S(168, 163), S(156, 136), S(130, 120)], fill=cor, width=lw, joint="curve")
            d.line([S(130, 120), S(140, 86)], fill=cor, width=lw)
            if estado == "comemora":
                d.line([S(138, 94), S(160, 54)], fill=cor, width=int(8 * ss))
                d.line([S(138, 94), S(104, 104)], fill=cor, width=int(8 * ss))
            else:
                d.line([S(138, 94), S(100, 100)], fill=cor, width=int(8 * ss))
                d.line([S(138, 94), S(184, 98)], fill=cor, width=int(8 * ss))
            cabeca(146, 66)
    return suave(des, BW, BH, 2)

def cola_boneco(base, img, x, y, ang_graus, esc=1.0, alpha=1.0):
    """coloca o boneco com o centro da prancha em (x, y), inclinado pela superfície."""
    im = img.rotate(-ang_graus, resample=Image.BICUBIC, center=BC)
    if esc != 1.0:
        im = im.resize((int(BW * esc), int(BH * esc)), Image.BICUBIC)
    cola(base, im, x - BC[0] * esc, y - BC[1] * esc, alpha)

# ---------------------------------------------------------------------------
# corte lateral: quadro próprio de 1080x700, praia à direita
# ---------------------------------------------------------------------------
LW_, LH_ = 1080, 700
NIVEL_CHEIO, NIVEL_NORMAL = 300, 362

def fundo_y(x):
    return 690 if x < 280 else 690 - (x - 280) * 0.62

def inclinacao(xc, nivel):
    """0 = onda gorda (não sente o fundo); 1 = rampa armada/quebrando. Depende da coluna d'água."""
    prof = fundo_y(xc) - nivel
    return clamp((250 - prof) / 170)

def x_quebra(nivel):
    # onde a inclinação chega a 1
    return 280 + (690 - (nivel + 80)) / 0.62

def vel_onda(x, nivel):
    """água rasa: a onda desacelera conforme a profundidade (px/s no quadro do corte)."""
    return 110 + 0.5 * max(20, fundo_y(x) - nivel)

def pos_onda(dt, nivel, x0=-180):
    x = x0; passo = 1 / 120
    n = int(max(0, dt) / passo)
    for _ in range(n): x += vel_onda(x, nivel) * passo
    return x + vel_onda(x, nivel) * (max(0, dt) - n * passo)

GANHO = [1.0]   # o gancho exagera a onda (efeito elevador)

def superficie(x, xc, nivel, t):
    k = inclinacao(xc, nivel)
    A = (30 + 92 * k) * GANHO[0]
    xb = x_quebra(nivel)
    if xc > xb: A *= math.exp(-(xc - xb) / 140)
    wb, wf = 240, 220 - 165 * k
    w = wb if x < xc else wf
    return nivel - A * math.exp(-((x - xc) / w) ** 2) + 4 * math.sin(x / 45 - t * 2.2)

def inclin_sup(x, xc, nivel, t):
    return math.degrees(math.atan2(superficie(x + 6, xc, nivel, t) - superficie(x - 6, xc, nivel, t), 12))

def cena_lateral(t, xc, nivel, bonecos=(), rampa_marca=False, fantasma=None):
    """bonecos: [(img, x, ajuste_angulo, alpha)]. Devolve RGBA LW_ x LH_."""
    img = Image.new("RGBA", (LW_, LH_), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    xs = list(range(-10, LW_ + 11, 6))
    sup = [(x, superficie(x, xc, nivel, t)) for x in xs]
    d.polygon(sup + [(LW_ + 10, LH_), (-10, LH_)], fill=TEAL + (215,))
    # degradê de profundidade na água
    grad = Image.new("RGBA", (LW_, LH_), (0, 0, 0, 0)); dg = ImageDraw.Draw(grad)
    for y in range(int(nivel), LH_, 8):
        dg.rectangle([0, y, LW_, y + 8], fill=BG2 + (int(min(110, (y - nivel) * 0.3)),))
    m = Image.new("L", (LW_, LH_), 0); ImageDraw.Draw(m).polygon(sup + [(LW_ + 10, LH_), (-10, LH_)], fill=255)
    grad.putalpha(ImageChopsMin(grad.getchannel("A"), m)); img.alpha_composite(grad)
    k = inclinacao(xc, nivel); xb = x_quebra(nivel)
    fundo = [(x, fundo_y(x)) for x in range(-10, LW_ + 11, 10)]
    d.polygon(fundo + [(LW_ + 10, LH_ + 10), (-10, LH_ + 10)], fill=AREIA + (255,))
    d.line(fundo, fill=EDGE + (255,), width=3)
    d.line(sup, fill=FG + (255,), width=5, joint="curve")
    if xc > xb - 40:  # espuma de quem está quebrando
        f = clamp((xc - xb + 40) / 120)
        for i in range(26):
            px = xc + 30 - (i * 23) % 230
            if px > LW_ or px < 0: continue
            py = superficie(px, xc, nivel, t) - 4 - 8 * math.sin(i * 1.7 + t * 9)
            r = 5 + (i % 4) * 2
            d.ellipse([px - r, py - r, px + r, py + r], fill=FG + (int(220 * f),))
    for b in bonecos:
        bi, bx, ajuste, al = b
        by = superficie(bx, xc, nivel, t)
        cola_boneco(img, bi, bx, by - 8, inclin_sup(bx, xc, nivel, t) + ajuste, 1.0, al)
    a = img.getchannel("A")
    a.paste(Image.composite(Image.new("L", (LW_, 140), 0), a.crop((0, LH_ - 140, LW_, LH_)), _FADE), (0, LH_ - 140))
    img.putalpha(a)
    return img

_FADE = Image.linear_gradient("L").resize((LW_, 140))   # 0 em cima → 255 embaixo: some no rodapé

def cola_lateral(base, cam, y=760, alpha=1.0):
    cola(base, cam, 0, y, alpha)

# ---------------------------------------------------------------------------
# vista de cima: praia em cima, ondas subindo; pico no centro
# ---------------------------------------------------------------------------
PICO_X = 540

class Cima:
    def __init__(self, y0):
        self.y0 = y0
        self.areia = (y0, y0 + 120)
        self.agua = (y0 + 120, y0 + 880)
        self.quebra = y0 + 420           # só quebra perto da areia (mar cheio)
        self.sweet = (PICO_X, y0 + 340)
        self.fora = (PICO_X, y0 + 760)
        self.ombro = (930, y0 + 470)
        self.poste = (PICO_X, y0 + 60)
        self.fundo = self._fundo()

    def _fundo(self):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        a0, a1 = self.agua
        for y in range(a0, a1, 4):
            u = (y - a0) / (a1 - a0)
            cor = tuple(int(BAR[i] * (1 - u) * 0.55 + TEAL[i] * (1 - u) * 0.45 + SURFACE[i] * u) for i in range(3))
            d.rectangle([40, y, W - 40, y + 4], fill=cor + (255,))
        # banco de areia do pico (mais raso)
        banco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(banco).ellipse([PICO_X - 260, a0 + 40, PICO_X + 260, a0 + 420], fill=BAR + (70,))
        img.alpha_composite(banco)
        d.rounded_rectangle([40, self.areia[0], W - 40, a0 + 10], radius=0, fill=AREIA + (255,))
        d.line([(40, a0 + 10), (W - 40, a0 + 10)], fill=FG + (255,), width=4)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle([40, self.areia[0], W - 40, a1], radius=36, fill=255)
        img.putalpha(Image.eval(ImageChopsMin(img.getchannel("A"), m), lambda v: v))
        return img

    def crista(self, x, frente):
        return frente + 0.0009 * (x - PICO_X) ** 2

    def ondas(self, frentes, t, peel_extra=0.0):
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        a0, a1 = self.agua
        for F in frentes:
            pts = [(x, self.crista(x, F)) for x in range(44, W - 43, 8)]
            pts = [(x, y) for x, y in pts if a0 + 14 < y < a1 - 4]
            if len(pts) < 2: continue
            d.line(pts, fill=FG + (150,), width=4)
            # trecho quebrando: perto do pico e já no inside
            prof = self.quebra - F
            if prof > 0:
                larg = min(420, prof * 1.6 + peel_extra)
                esp = [(x, y) for x, y in pts if abs(x - PICO_X) < larg]
                if len(esp) > 1:
                    d.line(esp, fill=FG + (255,), width=13)
                    for i, (x, y) in enumerate(esp[::3]):
                        r = 4 + (i % 3) * 2
                        d.ellipse([x - r, y + 8 + (i % 2) * 6 - r, x + r, y + 8 + (i % 2) * 6 + r], fill=FG + (200,))
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle([40, a0 + 12, W - 40, a1], radius=36, fill=255)
        cam.putalpha(ImageChopsMin(cam.getchannel("A"), m))
        return cam

    def desenha(self, base, t, frentes, alpha=1.0, poste_pisca=False, peel_extra=0.0):
        cola(base, self.fundo, 0, 0, alpha)
        base.alpha_composite(self.ondas(frentes, t, peel_extra)) if alpha >= 0.99 else cola(base, self.ondas(frentes, t, peel_extra), 0, 0, alpha)
        # poste de referência na areia
        px, py = self.poste
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        luz = (0.5 + 0.5 * math.sin(t * 10)) if poste_pisca else 0.0
        if luz > 0:
            r = 30 + 26 * luz
            d.ellipse([px - r, py - 40 - r, px + r, py - 40 + r], fill=ACCENT + (int(90 * luz),))
        d.line([(px, py + 34), (px, py - 34)], fill=BG + (255,), width=8)
        d.rectangle([px - 18, py - 50, px + 18, py - 32], fill=(ACCENT if poste_pisca else EDGE) + (255,))
        cola(base, cam, 0, 0, alpha)
        cola(base, rotulo("POSTE (referência)", 22, ON_ACCENT, AREIA + (0,)), px + 30, py - 22, alpha)

def ImageChopsMin(a, b):
    from PIL import ImageChops
    return ImageChops.darker(a, b)

def boneco_cima(estado, t, olhar=None):
    """visto de cima, bico para cima (praia)."""
    def des(d, ss, _):
        S = lambda x, y: (x * ss, y * ss)
        d.ellipse([S(42, 20), S(78, 140)], fill=ACCENT + (255,))
        d.ellipse([S(54, 24), S(66, 30)], fill=ON_ACCENT + (120,))
        if estado == "remando":
            for lado in (-1, 1):
                a = t * 9 + (0 if lado < 0 else math.pi)
                hy = 62 + 26 * math.sin(a)
                d.line([S(60 + lado * 10, 70), S(60 + lado * 30, hy)], fill=FG + (255,), width=int(7 * ss))
            d.ellipse([S(50, 62), S(70, 108)], fill=FG + (255,))
            d.ellipse([S(49, 46), S(71, 68)], fill=FG + (255,))
        elif estado == "empe":
            d.line([S(60, 50), S(60, 112)], fill=FG + (180,), width=int(9 * ss))
            d.ellipse([S(48, 66), S(72, 90)], fill=FG + (255,))
            d.line([S(30, 76), S(90, 80)], fill=FG + (255,), width=int(7 * ss))
        else:  # sentado
            d.ellipse([S(48, 64), S(72, 94)], fill=FG + (255,))
            bal = 3 * math.sin(t * 3)
            d.line([S(52, 90), S(30, 104 + bal)], fill=FG + (255,), width=int(7 * ss))
            d.line([S(68, 90), S(90, 104 - bal)], fill=FG + (255,), width=int(7 * ss))
            d.ellipse([S(51, 52), S(69, 70)], fill=FG + (255,))
    return suave(des, 120, 160, 2)

def cola_boneco_cima(base, img, x, y, ang=0.0, alpha=1.0, esc=1.0):
    im = img.rotate(ang, resample=Image.BICUBIC, expand=True) if ang else img
    if esc != 1.0: im = im.resize((int(im.width * esc), int(im.height * esc)), Image.BICUBIC)
    cola(base, im, x - im.width / 2, y - im.height / 2, alpha)

def zonas(base, cima, alpha=1.0, so=None):
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    y0 = cima.y0
    if so in (None, "morta"):
        d.rounded_rectangle([60, y0 + 650, W - 60, y0 + 860], radius=30, fill=ERRO + (45,), outline=ERRO + (200,), width=3)
    if so in (None, "ombro"):
        d.rounded_rectangle([800, y0 + 330, W - 60, y0 + 620], radius=30, fill=MUTED + (40,), outline=MUTED + (200,), width=3)
    if so in (None, "certa"):
        sx, sy = cima.sweet
        d.ellipse([sx - 150, sy - 95, sx + 150, sy + 95], fill=ACCENT + (55,), outline=ACCENT + (230,), width=4)
    cola(base, cam, 0, 0, alpha)
    if so in (None, "morta"):
        cola(base, rotulo("ZONA MORTA · muito fora", 26, ERRO), 80, y0 + 800, alpha)
    if so in (None, "ombro"):
        cola(base, rotulo("OMBRO GORDO", 26, FG), 812, y0 + 340, alpha)
    if so in (None, "certa"):
        centro(base, rotulo("ZONA CERTA · inside + pico", 26, ON_ACCENT, ACCENT + (255,)), cima.sweet[1] + 120, alpha=alpha, cx=cima.sweet[0])

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
LAT_Y = 760   # onde o quadro do corte lateral entra na tela

def cena_gancho(base, lt, t, hook):
    t0 = 0.15
    xc = pos_onda(lt - t0, NIVEL_CHEIO, x0=-120)
    bx = 420 + 18 * lt
    b = boneco_lado("remando", t, olhar_tras=lt > 1.2, suor=True, braco_vel=22)
    GANHO[0] = 2.2
    cam = cena_lateral(t, xc, NIVEL_CHEIO, [(b, bx, 0, 1.0)])
    Z = 1.7; cx0, cy0 = bx - 540 / Z, 330 - 470 / Z
    cam = cam.crop((int(cx0), int(cy0), int(cx0 + W / Z), int(cy0 + 900 / Z))).resize((W, 900), Image.LANCZOS)
    fa = Image.linear_gradient("L").resize((W, 220)); a = cam.getchannel("A")
    a.paste(Image.composite(Image.new("L", (W, 220), 0), a.crop((0, 680, W, 900)), fa), (0, 680)); cam.putalpha(a)
    cola(base, cam, 0, 640)
    # riscos de esforço e selo de elevador (em coordenadas de tela, após o zoom)
    by = 640 + (superficie(bx, xc, NIVEL_CHEIO, t) - cy0) * Z
    sobe = superficie(bx, xc, NIVEL_CHEIO, t) < NIVEL_CHEIO - 20
    GANHO[0] = 1.0
    bx = (bx - cx0) * Z
    d = ImageDraw.Draw(base)
    for k in range(3):
        f = (t * 4 + k * 0.33) % 1
        d.line([(bx - 110 - 40 * f, by - 60 + k * 18), (bx - 80 - 40 * f, by - 60 + k * 18)], fill=FG + (int(200 * (1 - f)),), width=4)
    if 0.8 < lt < 2.6:
        cola(base, rotulo("ELEVADOR", 34, ON_ACCENT, INFO + (255,)), bx + 90, by - 190, clamp((lt - 0.8) / 0.2))
        cam2 = Image.new("RGBA", (60, 90), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam2)
        dd.polygon([(30, 4), (52, 34), (8, 34)], fill=(FG if sobe else LINE) + (255,))
        dd.polygon([(30, 86), (52, 56), (8, 56)], fill=(LINE if sobe else FG) + (255,))
        cola(base, cam2, bx + 300, by - 200, clamp((lt - 0.8) / 0.2))
    carimbo(base, lt, TL.ERRO_X["gancho"], "x", None, bx + 40, by - 230, 110)
    # texto
    for i, ((txt, dest), y) in enumerate(zip(TL.HOOKS[hook]["linhas"], [270, 370, 500])):
        st = 0.05 + i * 0.25
        u = (lt - st) / 0.25
        if u <= 0: continue
        tam = 118 if dest else 84
        img = texto([(txt, ACCENT if dest else FG)], tam, "ExtraBold", -0.02)
        if img.width > 1000: img = texto([(txt, ACCENT if dest else FG)], int(tam * 1000 / img.width), "ExtraBold", -0.02)
        centro(base, img, y, alpha=clamp(u * 2), esc=(1.3 - 0.3 * eback(u)) if dest else (0.9 + 0.1 * eback(u)))

def cena_mare(base, lt, t):
    topo(base, lt, "MAR CHEIO", "Por que o mar cheio muda tudo", "mais água sobre o banco de areia")
    sobe = eo((lt - 0.4) / 1.2)
    nivel = NIVEL_NORMAL + (NIVEL_CHEIO - NIVEL_NORMAL) * sobe
    xc = pos_onda(lt - 2.3, nivel, x0=-200) if lt > 2.3 else -400
    cam = cena_lateral(t, xc, nivel)
    d = ImageDraw.Draw(cam)
    # linha da maré normal (tracejada) e da maré cheia
    pontilhada(d, [(0, NIVEL_NORMAL), (LW_, NIVEL_NORMAL)], FG + (150,), 3, 18, 14)
    cola(cam, rotulo("maré normal", 22, MUTED, BG2 + (0,)), 20, NIVEL_NORMAL + 6, clamp(sobe * 2))
    cola(cam, rotulo("MAR CHEIO", 24, ON_ACCENT, ACCENT + (255,)), 20, nivel - 46, clamp((lt - 0.4) / 0.3))
    # coluna d'água extra sobre o banco
    xa = 600
    if sobe > 0.05:
        seta(d, xa, fundo_y(xa) - 6, xa, nivel + 14, INFO + (255,), 5, 18)
        cola(cam, rotulo("mais fundo", 24, INFO), xa + 16, (fundo_y(xa) + nivel) / 2 - 16, clamp(sobe * 2))
    # onde arma a rampa: no mar normal (fantasma) e no cheio
    if lt > 1.6:
        k = clamp((lt - 1.6) / 0.4)
        xn, xch = x_quebra(NIVEL_NORMAL) - 90, x_quebra(NIVEL_CHEIO) - 90
        pontilhada(d, [(xn, 40), (xn, NIVEL_NORMAL - 20)], MUTED + (int(200 * k),), 3, 10, 8)
        rn = rotulo("rampa no mar normal", 22, MUTED); cola(cam, rn, xn - rn.width - 10, 40, k)
        d.line([(xch, 70), (xch, nivel - 30)], fill=ACCENT + (int(255 * k),), width=5)
        cola(cam, rotulo("RAMPA NO MAR CHEIO", 24, ON_ACCENT, ACCENT + (255,)), xch + 12, 70, k)
    cola_lateral(base, cam, LAT_Y)
    # rótulos da onda: gorda lá fora, rampa lá dentro
    ki = inclinacao(xc, nivel)
    if -100 < xc < LW_:
        ya = LAT_Y + superficie(xc, xc, nivel, t)
        if ki < 0.35:
            centro(base, rotulo("GORDA · sem parede", 28, FG), ya - 70, cx=max(200, xc), alpha=clamp((lt - 2.6) / 0.3))
            cam2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); seta(ImageDraw.Draw(cam2), xc - 60, ya - 20, xc + 60, ya - 20, MUTED + (220,), 5, 18)
            base.alpha_composite(cam2)
        elif xc < x_quebra(nivel) + 60:
            centro(base, rotulo("RAMPA · a gravidade empurra", 28, ON_ACCENT, ACCENT + (255,)), ya - 80, cx=min(820, xc), alpha=1.0)
            cam2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ang = math.radians(inclin_sup(xc + 50, xc, nivel, t))
            seta(ImageDraw.Draw(cam2), xc + 20, ya + 10, xc + 20 + 90 * math.cos(ang), ya + 10 + 90 * math.sin(ang), ACCENT + (255,), 6, 22)
            base.alpha_composite(cam2)
    if lt > 5.0:
        k = (lt - 5.0) / 0.3
        centro(base, rotulo("Sem inclinação = a onda não te empurra.", 36, ON_ACCENT, FG + (255,)), 600,
               alpha=clamp(k * 2), esc=0.85 + 0.15 * eback(k))

def cena_erro1(base, lt, t):
    topo(base, lt, "ERRO 1", "Sentou fundo demais", "onde você senta no mar seco")
    xc = pos_onda(lt - 1.0, NIVEL_CHEIO, x0=-200)
    bx = 360
    if lt < 3.0: est, olh, suor = "sentado", False, False
    elif lt < 4.0: est, olh, suor = "remando", lt > 3.6, True
    else: est, olh, suor = "sentado", True, True
    bx += 26 * clamp((lt - 3.0) / 1.0)
    b = boneco_lado(est, t, olhar_tras=olh, suor=suor, braco_vel=16)
    cam = cena_lateral(t, xc, NIVEL_CHEIO, [(b, bx, 0, 1.0)])
    cola_lateral(base, cam, LAT_Y)
    by = LAT_Y + superficie(bx, xc, NIVEL_CHEIO, t)
    if lt < 2.6:
        centro(base, rotulo("aqui no mar seco dava onda...", 28, FG), by - 150, cx=bx + 40, alpha=clamp((lt - 0.4) / 0.3))
    if 2.6 < lt < 4.6:
        cola(base, rotulo("ELEVADOR", 30, ON_ACCENT, INFO + (255,)), bx + 90, by - 170, clamp((lt - 2.6) / 0.2))
        cam2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam2)
        seta(dd, bx - 120, by + 30, bx - 120, by - 70, FG + (220,), 5, 18); seta(dd, bx - 90, by - 70, bx - 90, by + 30, FG + (220,), 5, 18)
        base.alpha_composite(cam2)
    carimbo(base, lt, TL.ERRO_X["erro1"], "x", "Erro 1: fundo demais, virou elevador", W / 2, 560, 120)
    medidor(base, 0.12, clamp((lt - 0.5) / 0.3))

def cena_erro2(base, lt, t):
    topo(base, lt, "ERRO 2", "Fugiu pro ombro", "longe do pico e sem referência")
    cima = CIMA_E2
    F = cima.agua[1] + 120 - 150 * max(0, lt - 2.2)
    cima.desenha(base, t, [F, F + 300])
    zonas(base, cima, clamp((lt - 0.4) / 0.3) * 0.9, so="ombro")
    # deriva com a correnteza
    u = eo(clamp((lt - 0.6) / 3.0))
    x0, y0 = PICO_X + 90, cima.sweet[1] + 120
    x1, y1 = cima.ombro
    bx, by = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for k in range(3):
        yy = cima.y0 + 560 + k * 70
        pontilhada(d, [(380, yy), (760, yy)], INFO + (210,), 5, 18, 12, fase=t * 60)
        seta(d, 750, yy, 790, yy, INFO + (230,), 5, 20)
    # a referência que ele perdeu
    a_ref = clamp((lt - 1.5) / 0.4)
    px, py = cima.poste
    pontilhada(d, [(px, py + 40), (bx, by - 40)], ERRO + (int(200 * a_ref),), 4, 12, 10)
    base.alpha_composite(cam)
    cola(base, rotulo("correnteza", 26, INFO), 420, cima.y0 + 500, clamp((lt - 0.6) / 0.3))
    olh = lt > 4.6
    cola_boneco_cima(base, boneco_cima("sentado", t), bx, by, ang=0)
    if lt > 2.0:
        cola(base, rotulo("perdeu a referência", 24, ERRO), bx - 330, by - 160, a_ref)
    carimbo(base, lt, TL.ERRO_X["erro2"], "x", "Erro 2: sem parede + perdeu a referência", W / 2, cima.y0 + 250, 120)
    medidor(base, 0.15, clamp((lt - 0.5) / 0.3))

CHECK = [("Avança mais pro inside", 2.0), ("Alinha no pico + referência na areia", 3.9), ("Rema 2–3 s antes, peso pra frente", 7.0)]

def checklist(base, lt, y0=380):
    for i, (txt, st) in enumerate(CHECK):
        ativo = lt >= st
        cam = Image.new("RGBA", (900, 62), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.rounded_rectangle([0, 0, 899, 61], radius=31, fill=(SURFACE if ativo else BG2) + (235,), outline=(ACCENT if ativo else LINE) + (255,), width=3)
        d.ellipse([10, 9, 54, 53], fill=(ACCENT if ativo else BG) + (255,), outline=(ACCENT if ativo else EDGE) + (255,), width=3)
        if ativo:
            d.line([(21, 32), (29, 40), (44, 22)], fill=ON_ACCENT + (255,), width=6, joint="curve")
        else:
            n = texto([(str(i + 1), MUTED)], 26, "ExtraBold"); cam.alpha_composite(n, (32 - n.width // 2, 12))
        cam.alpha_composite(texto([(txt, FG if ativo else MUTED)], 32, "ExtraBold" if ativo else "SemiBold"), (72, 10))
        pul = 1 + 0.05 * (1 - eo((lt - st) / 0.3)) if 0 <= lt - st < 0.3 else 1.0
        centro(base, cam, y0 + i * 74, alpha=clamp(lt / 0.3), esc=pul)

def cena_certo(base, lt, t):
    centro(base, pilula("A POSIÇÃO CERTA", 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=clamp(lt / 0.25))
    centro(base, texto("3 ajustes", 80, "ExtraBold", -0.02), 270, alpha=clamp(lt / 0.25))
    checklist(base, lt)
    T_LAT = 4.6
    chance = 0.15 + 0.3 * eo((lt - 0.5) / 1.5) + 0.25 * eo((lt - 2.2) / 1.7) + 0.25 * eo((lt - 5.5) / 1.5)
    if lt < T_LAT + 0.3:
        cima = CIMA_C
        a = 1 - clamp((lt - T_LAT) / 0.3)
        F = cima.agua[1] + 40
        cima.desenha(base, t, [F + 40 * math.sin(t)], alpha=a, poste_pisca=2.2 < lt < 4.2)
        zonas(base, cima, clamp((lt - 0.3) / 0.3) * 0.85 * a, so="certa")
        u1 = eo(clamp((lt - 0.5) / 1.4)); u2 = eo(clamp((lt - 2.3) / 1.4))
        x0, y0 = PICO_X + 70, cima.fora[1]
        x1, y1 = PICO_X + 70, cima.sweet[1]
        bx = x0 + (PICO_X - x0) * u2; by = y0 + (y1 - y0) * u1
        cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        if 0.3 < lt < 2.2:
            pontilhada(d, [(x0, y0 - 60), (x1, y1 + 70)], ACCENT + (230,), 5, 14, 10, fase=-t * 40)
            seta(d, x1, y1 + 90, x1, y1 + 66, ACCENT + (255,), 5, 22)
        if 2.2 < lt < 4.6:
            px, py = cima.poste
            pontilhada(d, [(px, py + 40), (px, by - 50)], ACCENT + (230,), 4, 14, 10, fase=-t * 40)
        cola(base, cam, 0, 0, a)
        est = "remando" if 0.5 < lt < 1.9 or 2.3 < lt < 3.7 else "sentado"
        cola_boneco_cima(base, boneco_cima(est, t), bx, by, alpha=a)
    if lt > T_LAT:
        a = clamp((lt - T_LAT) / 0.3)
        dt = lt - T_LAT
        xc = pos_onda(dt + 0.6, NIVEL_CHEIO, x0=-80)
        pega = 1.95
        if dt < pega:
            bx = 620 + 22 * dt
            b = boneco_lado("remando", t, braco_vel=12)
            aj = 6
        else:
            bx = xc + 50
            b = boneco_lado("empe" if dt > pega + 0.25 else "remando", t, feliz=True)
            aj = 0
        cam = cena_lateral(t, xc, NIVEL_CHEIO, [(b, bx, aj, 1.0)])
        d = ImageDraw.Draw(cam)
        if dt < pega:
            cola(cam, rotulo("rema ANTES da onda chegar", 26, ON_ACCENT, ACCENT + (255,)), bx - 80, superficie(bx, xc, NIVEL_CHEIO, t) - 170, 1.0)
        if dt > pega:  # rastro do drop
            for k in range(1, 6):
                xx = bx - 30 * k
                d.line([(xx, superficie(xx, xc, NIVEL_CHEIO, t) + 2), (xx - 22, superficie(xx - 22, xc, NIVEL_CHEIO, t) + 2)],
                       fill=FG + (int(200 - 35 * k),), width=4)
        cola_lateral(base, cam, LAT_Y + 40, a)
    carimbo(base, lt, TL.ACERTO["certo"], "check", None, 900, 720, 100)
    medidor(base, chance, clamp((lt - 0.3) / 0.3))

SPLIT = [(380, "ERRADO", ERRO), (950, "CERTO", ACCENT)]

def cena_split(base, lt, t):
    centro(base, pilula("REPLAY · MESMA ONDA", 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=clamp(lt / 0.25))
    xc = pos_onda(lt - 0.3, NIVEL_CHEIO, x0=-180)
    for i, (y, tit, cor) in enumerate(SPLIT):
        if i == 0:
            bx = 360 + 24 * clamp((lt - 2.0) / 1.2)
            est = "remando" if 2.0 < lt < 3.3 else "sentado"
            b = boneco_lado(est, t, olhar_tras=lt > 2.9, suor=lt > 2.0, braco_vel=16)
            bon = [(b, bx, 0, 1.0)]
        else:
            pega = 3.45
            if lt < pega:
                bx = 610 + 20 * max(0, lt - 1.2)
                b = boneco_lado("remando" if lt > 1.2 else "sentado", t, braco_vel=12); aj = 6 if lt > 1.2 else 0
            else:
                bx = min(xc + 50, 900)
                b = boneco_lado("empe", t, feliz=True); aj = 0
            bon = [(b, bx, aj, 1.0)]
        cam = cena_lateral(t, xc, NIVEL_CHEIO, bon)
        painel = cam.crop((0, 130, LW_, LH_)).resize((1000, int((LH_ - 130) * 1000 / LW_)), Image.LANCZOS)
        moldura = Image.new("RGBA", (1000, painel.height), (0, 0, 0, 0))
        ImageDraw.Draw(moldura).rounded_rectangle([0, 0, 999, painel.height - 1], radius=30, fill=BG2 + (200,))
        moldura.alpha_composite(painel)
        m = Image.new("L", moldura.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, 999, painel.height - 1], radius=30, fill=255)
        moldura.putalpha(ImageChopsMin(moldura.getchannel("A"), m))
        ImageDraw.Draw(moldura).rounded_rectangle([0, 0, 999, painel.height - 1], radius=30, outline=cor + (255,), width=4)
        cola(base, moldura, 40, y, clamp((lt - i * 0.15) / 0.3))
        cola(base, rotulo(tit, 34, ON_ACCENT, cor + (255,)), 70, y + 20, clamp((lt - i * 0.15) / 0.3))
        sub = "lá fora · remou tarde" if i == 0 else "inside + pico · remou antes"
        cola(base, rotulo(sub, 26, FG), 70 + texto([(tit, FG)], 34, "ExtraBold", 0.02).width + 48, y + 24, clamp((lt - 0.4 - i * 0.15) / 0.3))
    carimbo(base, lt, 3.3, "x", None, 940, 380 + 120, 90)
    carimbo(base, lt, TL.ACERTO["split"], "check", "dropou liso e correu a parede!", 760, 950 + 110, 90)

def cena_desafio(base, lt, t):
    centro(base, pilula("DESAFIO", 26, BG + (235,), ACCENT, borda=ACCENT + (150,), track=0.12), 175, alpha=clamp(lt / 0.25))
    centro(base, texto("Onde você senta", 80, "ExtraBold", -0.02), 270, alpha=clamp(lt / 0.25))
    centro(base, texto([("pra dropar essa?", ACCENT)], 80, "ExtraBold", -0.02), 360, alpha=clamp((lt - 0.1) / 0.25))
    cima = CIMA_D
    a0, a1 = TL.CONTAGEM
    rev = lt >= a1
    andando = max(0, lt - (a1 + 0.3))
    F = cima.y0 + 600 - 160 * andando
    cima.desenha(base, t, [F, F + 300], peel_extra=0)
    if not rev:
        cola(base, rotulo("II  CONGELOU", 24, ON_ACCENT, FG + (255,)), 70, cima.agua[0] + 30, clamp((lt - 0.3) / 0.3))
    pos = {"A": cima.fora, "B": cima.sweet, "C": cima.ombro}
    for i, (letra, (x, y)) in enumerate(pos.items()):
        k = (lt - 0.8 - i * 0.3) / 0.3
        if k <= 0: continue
        certo = letra == "B"
        al = 1.0 if not rev or certo else 0.45
        if certo and rev and andando > 0.4:
            # B rema e dropa: corre a crista para a esquerda
            u = clamp((andando - 0.4) / 1.6)
            bx = x - 330 * eo(u); by = cima.crista(bx, F) + 30 if andando > 0.9 else y - 20 * clamp(andando)
            est = "empe" if andando > 0.9 else "remando"
            cola_boneco_cima(base, boneco_cima(est, t), bx, by, ang=55 * clamp((andando - 0.9) / 0.4))
            d = ImageDraw.Draw(base)
            if andando > 0.9:
                for j in range(1, 7):
                    d.line([(bx + 24 * j, by + 4 * j), (bx + 24 * j + 14, by + 4 * j + 2)], fill=FG + (200 - 25 * j,), width=5)
        else:
            cola_boneco_cima(base, boneco_cima("sentado", t), x, y, alpha=al * clamp(k * 2))
        cor = ACCENT if (rev and certo) else (BG if rev else FG)
        cam = Image.new("RGBA", (90, 90), (0, 0, 0, 0)); dd = ImageDraw.Draw(cam)
        dd.ellipse([4, 4, 86, 86], fill=cor + (255,), outline=(ACCENT if certo and rev else EDGE) + (255,), width=4)
        tl = texto([(letra, ON_ACCENT if cor != BG else MUTED)], 48, "ExtraBold"); cam.alpha_composite(tl, (45 - tl.width // 2, 12))
        cola(base, cam, x - 120 if letra != "C" else x - 140, y - 45, clamp(k * 2) * (al if not certo else 1.0), 1.15 if rev and certo else 1.0)
        if rev and not certo:
            cola(base, icone("x", 50), x + 50, y - 60, clamp((lt - a1) / 0.2))
    legendas = {"A": "bem lá fora", "B": "inside, perto do pico", "C": "longe, no ombro"}
    for letra, (x, y) in pos.items():
        k = (lt - 1.2) / 0.3
        if k > 0 and not (rev and letra == "B" and andando > 0.4):
            cola(base, rotulo(legendas[letra], 22, FG), x - 120 if letra != "C" else x - 260, y + 50, clamp(k * 2) * (1.0 if not rev or letra == "B" else 0.45))
    if a0 <= lt < a1:
        n = 3 - int(lt - a0); u = (lt - a0) % 1
        cam = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
        d.ellipse([10, 10, 290, 290], fill=BG2 + (225,), outline=LINE + (255,), width=12)
        d.arc([10, 10, 290, 290], -90, -90 + 360 * (1 - u), fill=ACCENT + (255,), width=12)
        ti = texto([(str(n), FG)], 150, "ExtraBold"); cam.alpha_composite(ti, ((300 - ti.width) // 2, (300 - ti.height) // 2 - 8))
        centro(base, cam, cima.y0 + 520, esc=(1.12 - 0.12 * eo(u / 0.25)) * 0.85, cx=260)
        centro(base, rotulo("Crava nos comentários!", 32, ON_ACCENT, ACCENT + (255,)), cima.y0 + 680, cx=260)
    if rev:
        carimbo(base, lt, a1, "check", "B: inside + perto do pico", 760, cima.y0 + 200, 90) if lt < TL.ACERTO["desafio"] + 9 else None
        medidor(base, 0.92, clamp((lt - a1) / 0.3))

def cena_cta(base, lt, t):
    ap = lambda st, d=0.3: (lt - st) / d
    centro(base, assinatura(64), 260, alpha=clamp(ap(0) * 2), esc=0.85 + 0.15 * eback(ap(0)))
    centro(base, texto("Salva esse vídeo", 80, "ExtraBold", -0.02), 420, alpha=clamp(ap(0.25) * 2))
    centro(base, texto([("pra não virar elevador", ACCENT)], 58, "ExtraBold", -0.02), 510, alpha=clamp(ap(0.4) * 2))
    centro(base, texto([("na próxima queda cheia.", ACCENT)], 58, "ExtraBold", -0.02), 576, alpha=clamp(ap(0.5) * 2))
    k = ap(3.9)
    if k > 0:
        centro(base, texto([("Qual erro você mais comete?", FG)], 50, "ExtraBold", -0.01), 700, alpha=clamp(k * 2))
        centro(base, pilula("ERRO 1 · MUITO FORA", 28, ERRO + (255,), ON_ACCENT, padx=24, pady=12), 790, alpha=clamp(k * 2), cx=300,
               esc=0.8 + 0.2 * eback(k))
        centro(base, pilula("ERRO 2 · OMBRO MORTO", 28, SURFACE + (255,), FG, padx=24, pady=12, borda=EDGE + (255,)), 790,
               alpha=clamp((k - 0.3) * 2), cx=780, esc=0.8 + 0.2 * eback(k - 0.3))
        centro(base, texto([("comenta aí", MUTED)], 34, "Bold"), 860, alpha=clamp((k - 0.5) * 2))
    k = ap(5.6)
    if k > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 40, FG + (255,), ON_ACCENT, padx=38, pady=20), 960, alpha=clamp(k * 2), esc=0.7 + 0.3 * eback(k))
        centro(base, texto([("pra mais leitura de onda", MUTED)], 32, "SemiBold"), 1040, alpha=clamp((k - 0.3) * 2))
    # bonequinho surfando no rodapé (a câmera acompanha a onda)
    xc = 620
    bx = xc + 46 + 14 * math.sin(t * 1.6)
    b = boneco_lado("empe" if int(t * 0.5) % 3 else "comemora", t, feliz=True)
    cam = cena_lateral(t, xc, NIVEL_CHEIO + 30, [(b, bx, 0, 1.0)])
    d = ImageDraw.Draw(cam)
    for k2 in range(1, 7):
        xx = bx - 30 * k2
        d.line([(xx, superficie(xx, xc, NIVEL_CHEIO + 30, t) + 2), (xx - 22, superficie(xx - 22, xc, NIVEL_CHEIO + 30, t) + 2)], fill=FG + (200 - 30 * k2,), width=4)
    cola(base, cam.crop((0, 150, LW_, 560)), 0, 1100, clamp(lt / 0.4))
    centro(base, texto([("O mar não para.", ACCENT)], 46, "ExtraBold", -0.01), 1530, alpha=clamp(ap(7.0) * 2))

CIMA_E2 = Cima(470)
CIMA_C = Cima(600)
CIMA_D = Cima(430)

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1600 + i * 50); centro(base, img, 1600 + i * 50)

CENAS_FN = {"mare": cena_mare, "erro1": cena_erro1, "erro2": cena_erro2, "certo": cena_certo,
            "split": cena_split, "desafio": cena_desafio, "cta": cena_cta}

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
    tremor = 0.0; flash = 0.0
    for cena, st in list(TL.ERRO_X.items()) + [("split", 3.3)]:
        if cid == cena:
            k = (lt - st) * FPS
            if 0 <= k < 8: tremor = 10 * (1 - k / 8)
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
    TL.HOOKS["_capa"] = {"linhas": [("No mar cheio,", False), ("a onda passou", False), ("POR BAIXO?", True)], "falas": []}
    base = FUNDO.copy()
    cena_gancho(base, 2.0, 2.0, "_capa")
    centro(base, rotulo("o erro é onde você senta", 40, ON_ACCENT, ACCENT + (255,)), 610)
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
            final = os.path.join(saida_dir, f"banzeiro_posicionamento_gancho-{hook}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", so_video, "-i", trilha, "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
            with open(os.path.join(saida_dir, f"legendas_gancho-{hook}.srt"), "w") as f: f.write(TL.srt(hook))
            for x in (gan, lista, so_video, trilha): os.remove(x)
            print(final)
    os.remove(corpo)

def renderiza_cena(cid, hook, saida_dir):
    """clipe de uma cena só (estado de replay), sem áudio."""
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
        capa(os.path.join(a.saida, "capa_posicionamento.png")); sys.exit()
    if a.cena:
        renderiza_cena(a.cena, a.gancho, a.saida); sys.exit()
    if a.quadros:
        for ts in a.quadros:
            render_quadro(int(round(ts * FPS)), a.gancho, a.legendas).save(os.path.join(a.saida, f"quadro_{ts:05.2f}.png"))
        sys.exit()
    renderiza(list(TL.HOOKS) if a.todos else [a.gancho], a.legendas, a.saida)
