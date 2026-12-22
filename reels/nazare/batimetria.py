"""Batimetria esquemática da costa central de Portugal e do Canhão da Nazaré.

Não é um levantamento real: o contorno da costa segue coordenadas aproximadas e o fundo é
um modelo simples (plataforma até ~200 m, talude e planície abissal) com o canhão escavado
ao longo de um eixo de ~215 km que vai de ~5.000 m de fundo até a cabeceira, a ~500 m da
Praia do Norte. Serve para os diagramas do vídeo, com as faixas do briefing.

Também simula as frentes de onda (tempo de chegada de um swell de período T sobre esse
fundo, pela relação de dispersão linear) para a vista de cima.
"""
import math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

G = 9.81

# costa (lat, lon), de norte a sul. Em Nazaré: Praia do Norte, ponta do Forte de São Miguel
# Arcanjo (Promontório do Sítio) e a Praia da Nazaré, abrigada ao sul.
COSTA = [
    (41.10, -8.66), (40.90, -8.66), (40.64, -8.75), (40.40, -8.81), (40.15, -8.87), (39.95, -8.93),
    (39.80, -9.00), (39.72, -9.035), (39.68, -9.052), (39.645, -9.068), (39.625, -9.077),
    (39.612, -9.083), (39.6075, -9.088), (39.6045, -9.0905), (39.6025, -9.086), (39.601, -9.079),
    (39.598, -9.073), (39.592, -9.071), (39.582, -9.076), (39.565, -9.087), (39.54, -9.10),
    (39.47, -9.16), (39.40, -9.25), (39.37, -9.36), (39.355, -9.41), (39.34, -9.37), (39.30, -9.33),
    (39.20, -9.35), (39.05, -9.40), (38.90, -9.45), (38.78, -9.50), (38.70, -9.42), (38.69, -9.30),
    (38.66, -9.22), (38.55, -9.20), (38.42, -9.22), (38.40, -9.10), (38.20, -8.86), (38.00, -8.82),
]
_LAT = np.array([p[0] for p in COSTA][::-1])
_LON = np.array([p[1] for p in COSTA][::-1])

# eixo do canhão, da cabeceira (a ~500 m da Praia do Norte) até a planície abissal
EIXO = [(39.6110, -9.0895), (39.6080, -9.100), (39.603, -9.115), (39.596, -9.140), (39.590, -9.180),
        (39.582, -9.240), (39.570, -9.330), (39.555, -9.450), (39.530, -9.650), (39.505, -9.900),
        (39.500, -10.200), (39.470, -10.500), (39.430, -10.850), (39.390, -11.250), (39.350, -11.600)]

PRAIA_NORTE = (39.618, -9.080)
FORTE = (39.6045, -9.0905)
PRAIA_NAZARE = (39.597, -9.072)


def km_por_grau_lon(lat):
    return 111.32 * math.cos(math.radians(lat))


def _xy(lat, lon, lat0=39.6):
    return (np.asarray(lon) * km_por_grau_lon(lat0), np.asarray(lat) * 111.32)


def eixo_km():
    """comprimento do eixo (km)."""
    x, y = _xy([p[0] for p in EIXO], [p[1] for p in EIXO])
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))


def _dist_linha(px, py, pontos):
    """distância (km) de cada ponto até a polilinha e posição ao longo dela."""
    ex, ey = _xy([p[0] for p in pontos], [p[1] for p in pontos])
    melhor = np.full(px.shape, np.inf); s_melhor = np.zeros(px.shape); s0 = 0.0
    for i in range(len(pontos) - 1):
        ax, ay, bx, by = ex[i], ey[i], ex[i + 1], ey[i + 1]
        vx, vy = bx - ax, by - ay; L = math.hypot(vx, vy)
        u = np.clip(((px - ax) * vx + (py - ay) * vy) / (L * L), 0, 1)
        dist = np.hypot(px - (ax + u * vx), py - (ay + u * vy))
        m = dist < melhor
        melhor = np.where(m, dist, melhor); s_melhor = np.where(m, s0 + u * L, s_melhor)
        s0 += L
    return melhor, s_melhor


def perfil_eixo(s):
    """profundidade (m) ao longo do eixo do canhão, s = km a partir da cabeceira.
    Perto da cabeceira as paredes são íngremes; lá fora chega a ~5.000 m."""
    s = np.asarray(s, float)
    return np.minimum(40 + 4800 * (1 - np.exp(-s / 55)) + 200 * (1 - np.exp(-s / 0.45)), 5000)


def profundidade(lat, lon):
    """profundidade (m, positiva) em grade; terra = 0 e máscara separada."""
    lat = np.asarray(lat, float); lon = np.asarray(lon, float)
    terra = lon > np.interp(lat, _LAT, _LON)
    px, py = _xy(lat, lon)
    x, _ = _dist_linha(px, py, COSTA)  # km até a costa
    d = np.where(x < 45, 4 + x * 4.3, np.where(x < 95, 197 + (x - 45) * 58, 3100 + (x - 95) * 16))
    d = np.minimum(d, 4700)
    # canhão: distância até o eixo e posição ao longo dele
    melhor, s_melhor = _dist_linha(px, py, EIXO)
    eixo_d = perfil_eixo(s_melhor)                               # ~5.000 m no fim do eixo
    largura = 0.45 + 0.085 * s_melhor                            # meia largura (km)
    canhao = eixo_d * np.exp(-(melhor / largura) ** 2)
    # o canhão só vale além da cabeceira (não entra em terra)
    canhao = np.where(melhor < 4 * largura, canhao, 0)
    d = np.maximum(d, canhao)
    return np.where(terra, 0.0, d), terra


# ---------------------------------------------------------------------------
# cores: rampa de profundidade com as cores da marca (raso claro -> abismo escuro)
# ---------------------------------------------------------------------------
PARADAS = [(0, (157, 189, 186)), (60, (110, 158, 156)), (200, (61, 119, 119)), (1000, (29, 69, 84)),
           (3000, (16, 44, 58)), (5000, (9, 28, 38))]
TERRA = (233, 227, 214)


def colorir(d, terra):
    x = np.log10(np.maximum(d, 1) + 10)
    xs = [math.log10(p + 10) for p, _ in PARADAS]
    rgb = np.zeros(d.shape + (3,))
    for c in range(3):
        rgb[..., c] = np.interp(x, xs, [cor[c] for _, cor in PARADAS])
    rgb[terra] = TERRA
    return rgb.astype(np.uint8)


# ---------------------------------------------------------------------------
# frentes de onda: tempo de chegada de um swell de período T
# ---------------------------------------------------------------------------
def celeridade(h, T):
    """velocidade de fase pela dispersão linear (aprox. de Eckart)."""
    w = 2 * math.pi / T
    k0 = w * w / G
    h = np.maximum(h, 0.5)
    k = k0 / np.sqrt(np.tanh(k0 * h))
    return w / k


def tempo_chegada(lat0, lat1, lon0, lon1, nx, ny, T=18.0, vindo_de=290.0):
    """grade (ny, nx) com o tempo (s) de chegada de uma frente plana vinda de `vindo_de` graus."""
    lats = np.linspace(lat1, lat0, ny); lons = np.linspace(lon0, lon1, nx)
    LO, LA = np.meshgrid(lons, lats)
    d, terra = profundidade(LA, LO)
    c = celeridade(d, T)
    dx = (lon1 - lon0) / (nx - 1) * km_por_grau_lon((lat0 + lat1) / 2) * 1000
    dy = (lat1 - lat0) / (ny - 1) * 111320
    agua = ~terra
    idx = -np.ones((ny, nx), int); idx[agua] = np.arange(agua.sum())
    n = int(agua.sum())
    lin, col, peso = [], [], []
    viz = [(0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)]
    for oy, ox in viz:
        ra, rb = slice(0, ny - oy), slice(oy, ny)
        ca_, cb_ = (slice(0, nx - ox), slice(ox, nx)) if ox >= 0 else (slice(-ox, nx), slice(0, nx + ox))
        a, b = idx[ra, ca_], idx[rb, cb_]
        ca, cb = c[ra, ca_], c[rb, cb_]
        ok = (a >= 0) & (b >= 0)
        dist = math.hypot(ox * dx, oy * dy)
        t = dist / ((ca[ok] + cb[ok]) / 2)
        lin += [a[ok], b[ok]]; col += [b[ok], a[ok]]; peso += [t, t]
    # supernó de origem ligado às bordas oeste e norte, com o atraso da frente plana
    rad = math.radians(vindo_de + 180)  # direção de propagação
    ux, uy = math.sin(rad), math.cos(rad)  # leste, norte
    X = (LO - lon0) * km_por_grau_lon((lat0 + lat1) / 2) * 1000
    Y = (LA - lat0) * 111320
    proj = X * ux + Y * uy
    cdeep = G * T / (2 * math.pi)
    borda = np.zeros((ny, nx), bool); borda[:, 0] = True; borda[0, :] = True
    borda &= agua
    fonte = idx[borda]; t0 = (proj[borda] - proj[borda].min()) / cdeep
    lin.append(np.full(len(fonte), n)); col.append(fonte); peso.append(t0 + 1e-3)
    gr = coo_matrix((np.concatenate(peso), (np.concatenate(lin), np.concatenate(col))), shape=(n + 1, n + 1)).tocsr()
    dist = dijkstra(gr, directed=True, indices=n)
    tempo = np.full((ny, nx), np.nan); tempo[agua] = dist[:n]
    return tempo, d, terra
