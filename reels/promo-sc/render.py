"""Renderiza o Reels promocional "Banzeiro Surf em SC" (1080x1920, 30 fps, 34 s), em formato de conversa.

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
    midia/locucao/<cena>.wav   locução por cena (gancho, resposta, melhor_pico, sete_dias,
                               satelite, mapa, interacao, cta; gancho_B.wav / gancho_C.wav).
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
SW_, SH_ = 616, 1333
BZ, RAD = 12, 56
PX = (W - (SW_ + 2 * BZ)) // 2
PY = 300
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
        pasta = os.path.join(CACHE, f"{nome}_{a}_{b}_{vel}_{SW_}")
        if os.path.isdir(pasta) and os.listdir(pasta): continue
        os.makedirs(pasta, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", TELA, "-vf",
                        f"setpts=(PTS-STARTPTS)/{vel},fps={FPS},scale={SW_}:{SH_}:flags=lanczos",
                        "-q:v", "2", os.path.join(pasta, "%04d.jpg")], check=True)

@lru_cache(maxsize=64)
def _quadro_trecho(nome, k):
    a, b, vel = TL.TRECHOS[nome]
    pasta = os.path.join(CACHE, f"{nome}_{a}_{b}_{vel}_{SW_}")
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
        d.rectangle([0, 0, SW_, 60], fill=CREAM + (255,))
        d.rounded_rectangle([SW_ / 2 - 88, 13, SW_ / 2 + 88, 48], radius=16, fill=(6, 18, 25, 255))
    else:
        sc = _tela_vazia()
    sc.putalpha(_masc)
    img = _moldura.copy(); img.alpha_composite(sc, (BZ, BZ))
    return img

# ---------------------------------------------------------------------------
# conversa (formato desta versão)
# ---------------------------------------------------------------------------
from PIL import ImageChops  # noqa: E402

HEADER_Y = (110, 250)
INPUT_Y = (1400, 1508)
Y_BASE = 1370          # a mensagem mais nova encosta aqui
GAP = 22
MARGEM = 64
CLIP_TOPO = 262

_mask = Image.new("L", (W, H), 0)
_dm = ImageDraw.Draw(_mask)
for y in range(CLIP_TOPO, INPUT_Y[0] - 8):
    _dm.line([(0, y), (W, y)], fill=int(255 * clamp((y - CLIP_TOPO) / 70)))
MASCARA_CHAT = _mask

def cor_destaque(hook):
    return (ERRO, ON_ACCENT) if hook in ("A", "B") else (FG, ON_ACCENT)

_B = {}
def _caixa_bolha(w, h, lado, cor):
    """balão com rabinho embaixo, do lado de quem manda."""
    def des(d, ss, _):
        d.rounded_rectangle([0, 0, (w - 1) * ss, (h - 1) * ss], radius=40 * ss, fill=cor + (255,))
        if lado == "in":
            d.polygon([(0, (h - 46) * ss), (34 * ss, (h - 1) * ss), (0, (h + 16) * ss)], fill=cor + (255,))
        else:
            d.polygon([(w * ss, (h - 46) * ss), ((w - 34) * ss, (h - 1) * ss), (w * ss, (h + 16) * ss)], fill=cor + (255,))
    return suave(des, w, h + 18, 2)

def bolha_texto(txt, lado, grande=False, cores=None, tam=None):
    key = ("t", txt, lado, grande, cores, tam)
    if key in _B: return _B[key]
    fundo, cor_txt = cores or ((SURFACE, FG) if lado == "in" else (ACCENT, ON_ACCENT))
    tam, peso = (128, "ExtraBold") if grande else (tam or 50, "Bold")
    linhas = quebra(txt, tam, peso, 760)
    imgs = [texto([(ln, cor_txt)], tam, peso, -0.02 if grande else 0) for ln in linhas]
    lh = int(tam * (1.08 if grande else 1.25))
    w = max(i.width for i in imgs) + 72
    h = lh * len(imgs) + (36 if grande else 40)
    img = _caixa_bolha(w, h, lado, fundo)
    for k, ti in enumerate(imgs):
        img.alpha_composite(ti, (36, (8 if grande else 14) + k * lh))
    _B[key] = img
    return img

def bolha_digitando(t):
    img = _caixa_bolha(150, 88, "in", SURFACE)
    d = ImageDraw.Draw(img)
    for k in range(3):
        u = 0.5 + 0.5 * math.sin(t * 12 - k * 0.9)
        cx, cy = 42 + k * 33, 44 - 7 * u
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=MUTED + (int(120 + 135 * u),))
    return img

def chip_data():
    return pilula("SÁBADO · 5:42", 26, SURFACE + (255,), MUTED, padx=22, pady=9, track=0.1)

LINK_W, LINK_H = 700, 420
def bolha_link(apertado=0.0):
    key = ("link", round(apertado, 2))
    if key in _B: return _B[key]
    img = _caixa_bolha(LINK_W, LINK_H, "out", ACCENT)
    inner = Image.new("RGBA", (LINK_W - 28, 230), (0, 0, 0, 0))
    ImageDraw.Draw(inner).rounded_rectangle([0, 0, inner.width - 1, inner.height - 1], radius=28, fill=BG + (255,))
    a = assinatura(62)
    inner.alpha_composite(a, ((inner.width - a.width) // 2, (inner.height - a.height) // 2))
    img.alpha_composite(inner, (14, 14))
    img.alpha_composite(texto([("Boletim de ondas de SC", ON_ACCENT)], 44, "ExtraBold", -0.01), (34, 262))
    img.alpha_composite(texto([("banzeirosurf.com.br", ON_ACCENT)], 34, "SemiBold"), (34, 330))
    if apertado > 0:
        sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).rounded_rectangle([0, 0, LINK_W - 1, LINK_H - 1], radius=40, fill=BG2 + (int(70 * apertado),))
        img.alpha_composite(sombra)
    _B[key] = img
    return img

MAPA_ESC = 0.48
MAPA_W, MAPA_H = int(MW * MAPA_ESC), int(MH * MAPA_ESC)
def bolha_mapa(t, lt, destaque=None):
    """lt: segundos desde que a bolha chegou (conta as praias acendendo)."""
    w, h = MAPA_W + 200, MAPA_H + 150
    img = _caixa_bolha(w, h, "out", ACCENT)
    inner = Image.new("RGBA", (w - 28, h - 28), (0, 0, 0, 0))
    ImageDraw.Draw(inner).rounded_rectangle([0, 0, inner.width - 1, inner.height - 1], radius=28, fill=BG + (255,))
    acende = clamp((lt - 0.15) / 1.6)
    n = int(round(22 * eo(acende)))
    inner.alpha_composite(texto([(f"{n} ", ACCENT), ("praias de SC", FG)], 50, "ExtraBold", -0.02), (28, 16))
    inner.alpha_composite(texto([("do Litoral Norte ao Sul", MUTED)], 30, "SemiBold"), (30, 80))
    m = mapa(t, acende=acende, rotulos=0, destaque=destaque).resize((MAPA_W, MAPA_H), Image.LANCZOS)
    inner.alpha_composite(m, (inner.width - MAPA_W - 10, 120))
    img.alpha_composite(inner, (14, 14))
    return img

OPCOES = [("LITORAL NORTE", ("litoral-norte", "costa-esmeralda")), ("GRANDE FLORIPA", ("grande-florianopolis",)),
          ("LITORAL SUL", ("litoral-sul",))]
OPCAO_T = (0.7, 1.3, 1.9)   # segundos (desde a bolha) em que cada opção é marcada
def opcao_ativa(lt):
    if lt < OPCAO_T[0] or lt >= OPCAO_T[-1] + 0.6: return None
    return max(i for i, s in enumerate(OPCAO_T) if lt >= s)

def bolha_opcoes(lt):
    w, h = 720, 430
    img = _caixa_bolha(w, h, "in", SURFACE)
    img.alpha_composite(texto([("Onde você mais cai em ", FG), ("SC", ACCENT), ("?", FG)], 46, "ExtraBold", -0.01), (34, 22))
    d = ImageDraw.Draw(img)
    vez = opcao_ativa(lt)
    todas = lt >= OPCAO_T[-1] + 0.6
    for i, (txt, _) in enumerate(OPCOES):
        y = 112 + i * 102
        on = vez == i
        marcada = todas or (vez is not None and i <= vez)
        d.rounded_rectangle([28, y, w - 28, y + 86], radius=43, fill=(ACCENT if on else BG) + (255,),
                            outline=(ACCENT if marcada else EDGE) + (255,), width=3)
        img.alpha_composite(texto([(txt, ON_ACCENT if on else FG)], 36, "ExtraBold", 0.06), (64, y + 18))
        cx, cy = w - 80, y + 43
        d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], outline=(ON_ACCENT if on else EDGE) + (255,), width=4)
        if marcada:
            d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(ON_ACCENT if on else ACCENT) + (255,))
    return img

def itens_conversa(hook):
    cs = {c["id"]: c for c in TL.cenas(hook)}
    out = [dict(t=0.0, lado="meio", tipo="data")]
    for s, txt, dest in TL.HOOKS[hook]["mensagens"]:
        out.append(dict(t=s, lado="in", tipo="texto", txt=txt, dest=dest, tam=60))
    for cena, s, lado, tipo, txt in TL.CONVERSA:
        out.append(dict(t=cs[cena]["inicio"] + s, lado=lado, tipo=tipo, txt=txt, dest=False))
    out.append(dict(t=cs["cta"]["inicio"] + TL.ENVIA + 0.12, lado="out", tipo="texto", txt="banzeirosurf.com.br", dest=False))
    out.sort(key=lambda x: x["t"])
    return out

def digitando(itens, t):
    """o parceiro aparece digitando até 0,45 s antes de cada mensagem dele."""
    ant = 0.0
    for it in itens:
        if it["t"] > t:
            return it["lado"] == "in" and t >= max(ant + 0.05, it["t"] - 0.45)
        ant = it["t"]
    return False

def imagem_item(it, t, hook, local=None):
    lt = t - it["t"]
    if it["tipo"] == "data": return chip_data()
    if it["tipo"] == "texto":
        return bolha_texto(it["txt"], it["lado"], it["dest"], cor_destaque(hook) if it["dest"] else None, it.get("tam"))
    if it["tipo"] == "link":
        toque = local is not None and local[0] == "resposta" and local[1] >= TL.TOQUE_LINK
        return bolha_link(clamp(1 - abs(local[1] - TL.TOQUE_LINK - 0.12) / 0.15) if toque else 0.0)
    if it["tipo"] == "mapa":
        dest = None
        if local is not None and local[0] == "interacao":
            op = next(x for x in itens_conversa(hook) if x["tipo"] == "opcoes")
            v = opcao_ativa(t - op["t"])
            dest = OPCOES[v][1] if v is not None else None
        return bolha_mapa(t, lt, dest)
    if it["tipo"] == "opcoes": return bolha_opcoes(lt)

def layout_conversa(hook, t, local):
    """[(item, img, x, y, entrada)] da mais nova para a mais antiga."""
    itens = itens_conversa(hook)
    vis = [it for it in itens if it["t"] <= t]
    pilha = []
    if digitando(itens, t):
        pilha.append((dict(tipo="dig", lado="in"), bolha_digitando(t), 1.0))
    for it in reversed(vis):
        pilha.append((it, imagem_item(it, t, hook, local), eo((t - it["t"]) / 0.22)))
    out = []; yb = Y_BASE
    for it, img, g in pilha:
        h = img.height * g
        y = yb - h
        x = MARGEM if it["lado"] == "in" else (W - MARGEM - img.width if it["lado"] == "out" else (W - img.width) / 2)
        out.append((it, img, x, y - (img.height - h), g))
        yb = y - GAP * g
        if yb < CLIP_TOPO - 200: break
    return out

def cabecalho(base, t, itens, alpha=1.0, dy=0.0):
    w0, w1 = 40, W - 40
    y0, y1 = HEADER_Y[0] + dy, HEADER_Y[1] + dy
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.rounded_rectangle([w0, y0, w1, y1], radius=36, fill=SURFACE + (255,), outline=LINE + (255,), width=2)
    cx, cy = w0 + 90, (y0 + y1) / 2
    d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=TEAL + (255,))
    ini = texto([("P", FG)], 50, "ExtraBold")
    cam.alpha_composite(ini, (int(cx - ini.width / 2), int(cy - ini.height / 2) - 2))
    cam.alpha_composite(texto([("Parceiro do surf", FG)], 42, "ExtraBold", -0.01), (int(cx + 70), int(cy - 50)))
    dig = digitando(itens, t)
    st = texto([("digitando...", ACCENT)] if dig else [("online", MUTED)], 30, "SemiBold")
    cam.alpha_composite(st, (int(cx + 72), int(cy + 6)))
    cola(base, cam, 0, 0, alpha)

def barra_mensagem(base, digitado="", cursor=False, toque=None, alpha=1.0):
    y0, y1 = INPUT_Y
    cam = Image.new("RGBA", (W, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    d.rounded_rectangle([40, 0, 880, y1 - y0], radius=(y1 - y0) // 2, fill=SURFACE + (255,), outline=LINE + (255,), width=2)
    if digitado:
        ti = texto([(digitado, FG)], 44, "Bold")
        cam.alpha_composite(ti, (82, (y1 - y0 - ti.height) // 2))
        if cursor: d.rectangle([82 + ti.width - 2, 30, 86 + ti.width, y1 - y0 - 30], fill=ACCENT + (255,))
    else:
        ti = texto([("Mensagem", MUTED)], 40, "SemiBold")
        cam.alpha_composite(ti, (82, (y1 - y0 - ti.height) // 2))
    cx, cy, r = 970, (y1 - y0) / 2, 54
    esc_b = 1.0 if toque is None else 1 - 0.12 * clamp(1 - abs(toque) / 0.12)
    rr = r * esc_b
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(ACCENT if digitado else EDGE) + (255,))
    # seta de enviar
    d.polygon([(cx - 20 * esc_b, cy - 22 * esc_b), (cx + 26 * esc_b, cy), (cx - 20 * esc_b, cy + 22 * esc_b),
               (cx - 10 * esc_b, cy)], fill=ON_ACCENT + (255,))
    cola(base, cam, 0, y0, alpha)

def desenha_conversa(base, hook, t, local, alpha=1.0, digitado="", cursor=False, toque=None, pular=None):
    itens = itens_conversa(hook)
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay = layout_conversa(hook, t, local)
    for it, img, x, y, g in lay:
        if it is pular: continue
        esc = 0.86 + 0.14 * eback(g) if g < 1 else 1.0
        cola(cam, img, x, y, clamp(g * 1.6), esc)
    cam.putalpha(ImageChops.multiply(cam.getchannel("A"), MASCARA_CHAT))
    cola(base, cam, 0, 0, alpha)
    cabecalho(base, t, itens, alpha)
    barra_mensagem(base, digitado, cursor, toque, alpha)
    return lay

# ---------------------------------------------------------------------------
# cenas
# ---------------------------------------------------------------------------
def cena_gancho(base, lt, t, hook):
    desenha_conversa(base, hook, t, ("gancho", lt))

def tela_inicial():
    return celular(TL.TELA_SITE[0], 0)

def cena_resposta(base, lt, t, hook):
    if lt < TL.ABRE_LINK:
        lay = desenha_conversa(base, hook, t, ("resposta", lt))
        if lt >= TL.TOQUE_LINK:
            it = next((x for x in lay if x[0].get("tipo") == "link"), None)
            if it: anel_toque(base, it[2] + LINK_W - 150, it[3] + 300, lt - TL.TOQUE_LINK)
        return
    # o card do link cresce e vira a tela do site
    u = eo((lt - TL.ABRE_LINK) / (4.0 - TL.ABRE_LINK - 0.05))
    lay = layout_conversa(hook, TL.cenas(hook)[1]["inicio"] + TL.ABRE_LINK, ("resposta", TL.ABRE_LINK))
    it = next(x for x in lay if x[0].get("tipo") == "link")
    desenha_conversa(base, hook, t, ("resposta", lt), alpha=1 - u, pular=it[0])
    x0, y0, w0 = it[2], it[3], LINK_W
    x1, y1, w1 = PX, PY, SW_ + 2 * BZ
    esc = (w0 + (w1 - w0) * u) / w1
    x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
    tel = tela_inicial()
    cola(base, _sombra, x - 100 * esc, y - 100 * esc, u * 0.9, 1.0)
    img = tel.resize((max(1, int(tel.width * esc)), max(1, int(tel.height * esc))), Image.BICUBIC)
    cola(base, img, x, y, clamp(u * 3))
    if u < 0.5:
        lk = bolha_link(0)
        lk = lk.resize((max(1, int(lk.width * esc * w1 / w0)), max(1, int(lk.height * esc * w1 / w0))), Image.BICUBIC)
        cola(base, lk, x, y, 1 - u * 2)

ETIQUETAS = {
    "melhor_pico": ("MELHOR PICO", "perto de você", "esq", 380, -4),
    "sete_dias": ("7 DIAS", "e o melhor dia", "dir", 560, 3),
    "hora_a_hora": ("HORA A HORA", "atualizado a cada hora", "esq", 930, -3),
    "satelite": ("SATÉLITE", "veja o pico antes de sair", "dir", 1130, 4),
}

_ETQ = {}
def etiqueta(nome):
    if nome in _ETQ: return _ETQ[nome]
    tit, sub, _, _, ang = ETIQUETAS[nome]
    a = texto([(tit, ON_ACCENT)], 78, "ExtraBold", -0.01)
    b = texto([(sub, FG)], 36, "Bold")
    vivo = nome == "hora_a_hora"
    wa, wb = a.width + 56, b.width + 48 + (40 if vivo else 0)
    img = Image.new("RGBA", (max(wa, wb) + 20, a.height + b.height + 48), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, wa, a.height + 18], radius=18, fill=ACCENT + (255,))
    img.alpha_composite(a, (28, 6))
    yb = a.height + 10
    d.rounded_rectangle([12, yb, 12 + wb, yb + b.height + 22], radius=16, fill=BG2 + (240,))
    if vivo:
        d.ellipse([36, yb + b.height / 2 + 2, 56, yb + b.height / 2 + 22], fill=OK + (255,))
    img.alpha_composite(b, (36 + (40 if vivo else 0), yb + 8))
    img = img.rotate(ang, resample=Image.BICUBIC, expand=True)
    _ETQ[nome] = img
    return img

def progresso(base, atual, frac):
    n = len(TL.TELA_SITE); w = (W - 120 - (n - 1) * 14) / n
    cam = Image.new("RGBA", (W, 30), (0, 0, 0, 0)); d = ImageDraw.Draw(cam)
    for i in range(n):
        x = 60 + i * (w + 14)
        d.rounded_rectangle([x, 8, x + w, 18], radius=5, fill=LINE + (255,))
        f = 1 if i < atual else (frac if i == atual else 0)
        if f > 0: d.rounded_rectangle([x, 8, x + w * f, 18], radius=5, fill=ACCENT + (255,))
    base.alpha_composite(cam, (0, 205))

def cena_tela(base, lt, t, nome, dur):
    idx = TL.TELA_SITE.index(nome)
    progresso(base, idx, clamp(lt / dur))
    soco = 1 + 0.035 * (1 - eo(lt / 0.22)) if idx > 0 else 1.0
    sai = clamp((lt - (dur - 0.35)) / 0.35) if idx == len(TL.TELA_SITE) - 1 else 0
    esc = soco * (1 - 0.35 * eo(sai))
    img = celular(nome, lt)
    cola(base, _sombra, PX - 100, PY - 100, 0.9 * (1 - sai), esc)
    cola(base, img, PX, PY, 1 - sai, esc)
    selo = pilula("DEMONSTRAÇÃO DA INTERFACE", 20, BG + (225,), MUTED, padx=18, pady=8, track=0.1)
    centro(base, selo, PY + SH_ - 20, alpha=1 - sai)
    _, _, lado, y, _ = ETIQUETAS[nome]
    k = (lt - 0.08) / 0.3
    if k > 0:
        e = etiqueta(nome)
        x = 34 if lado == "esq" else W - 34 - e.width
        cola(base, e, x, y, clamp(k * 3) * (1 - sai), (1.45 - 0.45 * eback(k)))

def cena_mapa(base, lt, t, hook):
    a = eo(lt / 0.3)
    desenha_conversa(base, hook, t, ("mapa", lt), alpha=a)

def cena_interacao(base, lt, t, hook):
    desenha_conversa(base, hook, t, ("interacao", lt))
    k = (lt - 3.0) / 0.35
    if k > 0:
        # o pedido de comentário entra no lugar do cabeçalho
        w, h = W - 80, 180
        cam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(cam).rounded_rectangle([0, 0, w - 1, h - 1], radius=40, fill=ACCENT + (255,))
        a = texto([("Comenta seu pico!", ON_ACCENT)], 76, "ExtraBold", -0.02)
        b = texto([("manda aí nos comentários", ON_ACCENT)], 34, "Bold")
        cam.alpha_composite(a, ((w - a.width) // 2, 14)); cam.alpha_composite(b, ((w - b.width) // 2, 114))
        pul = 1 + 0.025 * math.sin((lt - 3.0) * 6) if lt > 3.5 else 1.0
        cola(base, cam, 40, HEADER_Y[0] - 20 - 260 * (1 - eo(k)), clamp(k * 2), (0.85 + 0.15 * eback(k)) * pul)

def balao(txt):
    t = texto([(txt, ON_ACCENT)], 46, "ExtraBold", -0.01)
    w, h = t.width + 72, t.height + 40
    img = _caixa_bolha(w, h, "in", FG)
    img.alpha_composite(t, (36, 16))
    return img

def seta_encaminhar(tam=64, cor=ACCENT):
    def des(d, ss, _):
        s = tam * ss / 24
        d.polygon([(x * s, y * s) for x, y in [(14, 4), (23, 12), (14, 20), (14, 15), (8, 15), (4, 18), (4, 13), (8, 9), (14, 9)]],
                  fill=cor + (255,))
    return suave(des, tam, tam)

def cena_cta(base, lt, t, hook):
    a0, a1 = TL.DIGITA
    url = "banzeirosurf.com.br"
    n = int(len(url) * clamp((lt - a0) / (a1 - a0)))
    dig = url[:n] if lt < TL.ENVIA else ""
    if lt < TL.CARD_FINAL + 0.6:
        desenha_conversa(base, hook, t, ("cta", lt), digitado=dig, cursor=(int(lt * 4) % 2 == 0 or lt < a1),
                         toque=(lt - TL.ENVIA) if lt >= TL.ENVIA - 0.15 else None)
        if TL.ENVIA - 0.15 <= lt < TL.ENVIA + 0.6:
            anel_toque(base, 970, INPUT_Y[0] + 54, lt - TL.ENVIA + 0.15)
    # card final
    k = (lt - TL.CARD_FINAL) / 0.5
    if k <= 0:
        return
    y_off = 1900 * (1 - eo(k))
    card = Image.new("RGBA", (W, H + 60), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, W, H + 80], radius=60, fill=BG + (255,))
    card.alpha_composite(FUNDO, (0, 0))
    ondas_rodape(card, t, 1.0, 1660)
    base.alpha_composite(card, (0, int(y_off)))
    ap = lambda st, d=0.3: (lt - TL.CARD_FINAL - st) / d
    dy = y_off
    centro(base, assinatura(70), 330 + dy, alpha=clamp(ap(0.25) * 2), esc=0.85 + 0.15 * eback(ap(0.25)))
    centro(base, texto([("Confere o mar", FG)], 88, "ExtraBold", -0.02), 520 + dy, alpha=clamp(ap(0.35) * 2))
    centro(base, texto([("antes de sair.", ACCENT)], 88, "ExtraBold", -0.02), 620 + dy, alpha=clamp(ap(0.45) * 2),
           esc=0.88 + 0.12 * eback(ap(0.45)))
    k2 = ap(0.55)
    if k2 > 0:
        centro(base, pilula("SEGUE @banzeirosurf", 40, FG + (255,), ON_ACCENT, padx=38, pady=20), 790 + dy,
               alpha=clamp(k2 * 2), esc=0.7 + 0.3 * eback(k2))
    k3 = ap(0.85)
    if k3 > 0:
        centro(base, texto([("Manda pro parceiro que sempre pergunta", MUTED)], 38, "SemiBold"), 930 + dy, alpha=clamp(k3 * 2))
        b = balao("como tá o mar?")
        centro(base, b, 1040 + dy, alpha=clamp((k3 - 0.4) * 2), esc=0.6 + 0.4 * eback(k3 - 0.4), dx=-30)
        sa = seta_encaminhar(76)
        mov = 10 * math.sin((lt - 3.0) * 6)
        cola(base, sa, W / 2 + b.width / 2 - 10 + mov, 1040 + dy - 50, clamp((k3 - 0.8) * 2))
    k4 = ap(1.7)
    if k4 > 0:
        centro(base, pilula("banzeirosurf.com.br  ·  LINK NA BIO", 32, ACCENT + (255,), ON_ACCENT, padx=34, pady=16),
               1230 + dy, alpha=clamp(k4 * 2), esc=0.8 + 0.2 * eback(k4))
    centro(base, texto([("O mar não para.", ACCENT)], 52, "ExtraBold", -0.01), 1400 + dy, alpha=clamp(ap(2.9) * 2))

# ---------------------------------------------------------------------------
def legenda(base, falas, lt):
    atual = [f for s, f in falas if s <= lt]
    if not atual: return
    for i, ln in enumerate(quebra(atual[-1], 36, "SemiBold", 900)[:2]):
        img = texto([(ln, FG)], 36, "SemiBold")
        fundo = Image.new("RGBA", (img.width + 24, img.height + 4), BG2 + (210,))
        centro(base, fundo, 1600 + i * 50); centro(base, img, 1600 + i * 50)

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
    elif cid == "resposta": cena_resposta(base, lt, t, hook)
    elif cid in TL.TELA_SITE: cena_tela(base, lt, t, cid, c["dur"])
    elif cid == "mapa": cena_mapa(base, lt, t, hook)
    elif cid == "interacao": cena_interacao(base, lt, t, hook)
    elif cid == "cta": cena_cta(base, lt, t, hook)
    if com_legenda:
        falas = c["falas"] or next(x for x in reversed(cenas) if x["inicio"] < c["inicio"] and x["falas"])["falas"]
        legenda(base, falas, lt if c["falas"] else 99)
    flash = tremor = 0.0
    if cid == "gancho":
        k = (lt - TL.impacto_gancho(hook)) * FPS
        if 0 <= k < 4: flash = 0.45 * (1 - k / 4)
        if 0 <= k < 10: tremor = 16 * (1 - k / 10)
    img = base.convert("RGB")
    if tremor:
        dx = int(tremor * math.sin(fi * 2.3)); dy = int(tremor * math.cos(fi * 3.1))
        q = Image.new("RGB", (W, H), BG); q.paste(img.resize((W + 40, H + 70)), (-20 + dx, -35 + dy)); img = q
    if flash:
        img = Image.blend(img, Image.new("RGB", (W, H), FG), flash)
    return img

def capa(saida):
    base = FUNDO.copy()
    cabecalho(base, 99, [])
    centro(base, chip_data(), 330)
    b1 = bolha_texto("Onde cair", "in", True, (FG, ON_ACCENT))
    b2 = bolha_texto("hoje?", "in", True, (ACCENT, ON_ACCENT))
    cola(base, b1, MARGEM, 400); cola(base, b2, MARGEM, 400 + b1.height + 10)
    m = bolha_mapa(1.0, 9.0)
    cola(base, m, W - MARGEM - m.width, 760)
    centro(base, texto([("22 praias de SC num lugar só", FG)], 48, "ExtraBold", -0.01), 1530)
    centro(base, assinatura(44), 1640)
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
