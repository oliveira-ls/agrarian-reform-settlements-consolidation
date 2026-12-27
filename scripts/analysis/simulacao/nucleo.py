"""Core of the Article 3 method, sections 6 to 11 of protocol 1.0: mixing intervals, deprivation score, acceptable
weight set and its vertices, robust classification of the priority set, origin of the indecision, value of each
judgment, field surveys chosen by value of information and the reference rules.

Indicators are fractions in [0, 1] in the order (water, energy, access). A settlement carries an interval [lo, hi]
and a central point mid for each indicator. Scores are linear in weights and indicators, so every comparison over
the weight set is decided at its vertices with the interval ends.
"""
import itertools
import math

import numpy as np

DIM = 3
TOL = 1e-12
PARES = [(0, 1), (0, 2), (1, 2)]


# ---------- section 6, data uncertainty

def intervalo_mistura(p, f):
    """Bounds of the deprivation q of the households inside the perimeters in a sector with deprivation p and purity f,
    from p = f q + (1 - f) r with r in [0, 1]."""
    p, f = np.asarray(p, float), np.asarray(f, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        lo = np.where(f > 0, np.clip((p - 1 + f) / f, 0, 1), 0.0)
        hi = np.where(f > 0, np.clip(p / f, 0, 1), 1.0)
    return lo, hi


def agrega(valores, pesos, grupo, n_grupos):
    """Weighted mean per group (sector pieces to settlement), weights = households of the sector inside the perimeter."""
    soma = np.bincount(grupo, weights=pesos * valores, minlength=n_grupos)
    tot = np.bincount(grupo, weights=pesos, minlength=n_grupos)
    with np.errstate(invalid="ignore"):
        return soma / tot


# ---------- section 8, weights

def pesos_iguais():
    return np.full(DIM, 1 / DIM)


def pesos_critic(X):
    """CRITIC (Diakoulaki, Mavrotas and Papayannakis, 1995) on min-max normalized columns, population deviation."""
    X = np.asarray(X, float)
    amp = X.max(0) - X.min(0)
    Z = (X - X.min(0)) / np.where(amp > 0, amp, 1)
    r = np.corrcoef(Z, rowvar=False)
    c = Z.std(0) * (1 - r).sum(0)
    return c / c.sum()


def pesos_ahp_gaussiano(X):
    """Gaussian AHP (Santos, Costa and Gomes, 2021): coefficient of variation of each column, normalized."""
    X = np.asarray(X, float)
    cv = X.std(0) / X.mean(0)
    return cv / cv.sum()


def vertices(l, u, cortes=()):
    """Vertices of {w >= 0, sum w = 1, l <= w <= u, w_a >= w_b for (a, b) in cortes}. Empty array if infeasible."""
    l, u = np.asarray(l, float), np.asarray(u, float)
    eq = [(np.eye(DIM)[k], l[k]) for k in range(DIM)] + [(np.eye(DIM)[k], u[k]) for k in range(DIM)]
    eq += [(np.eye(DIM)[a] - np.eye(DIM)[b], 0.0) for a, b in cortes]
    pts = []
    for (g1, h1), (g2, h2) in itertools.combinations(eq, 2):
        A = np.vstack([np.ones(DIM), g1, g2])
        if abs(np.linalg.det(A)) < 1e-12:
            continue
        w = np.linalg.solve(A, [1.0, h1, h2])
        if (w >= -1e-9).all() and (w >= l - 1e-9).all() and (w <= u + 1e-9).all() and all(w[a] >= w[b] - 1e-9 for a, b in cortes):
            pts.append(np.clip(w, 0, 1))
    if not pts:
        return np.empty((0, DIM))
    V = np.unique(np.round(np.array(pts), 12), axis=0)
    c = V.mean(0)
    ang = np.arctan2(V[:, 1] - c[1], V[:, 0] - c[0])
    return V[np.argsort(ang)]


def conjunto_pesos(X):
    """Plan B weight set: box between the smallest and largest value of each weight over the three justified vectors."""
    vet = {"iguais": pesos_iguais(), "critic": pesos_critic(X), "ahp_gaussiano": pesos_ahp_gaussiano(X)}
    M = np.array(list(vet.values()))
    l, u = M.min(0), M.max(0)
    return {"vetores": vet, "l": l, "u": u, "vertices": vertices(l, u), "centro": M.mean(0)}


# ---------- section 9, classification

def tamanho_conjunto(n, fracao=0.20):
    return math.ceil(fracao * n - 1e-9)


def classificar(lo, hi, V, K):
    """Status of each settlement of one group: 1 safe priority, -1 safe out, 0 undecided.
    can[j, i]: j can beat i at some vertex. sure[j, i]: j beats i at every vertex."""
    lo, hi, V = np.asarray(lo, float), np.asarray(hi, float), np.atleast_2d(V)
    n = len(lo)
    loS, hiS = lo @ V.T, hi @ V.T
    can = np.zeros((n, n), bool)
    sure = np.ones((n, n), bool)
    for v in range(V.shape[0]):
        can |= hiS[:, v][:, None] > loS[:, v][None, :]
        sure &= loS[:, v][:, None] > hiS[:, v][None, :]
    np.fill_diagonal(can, False)
    np.fill_diagonal(sure, False)
    C, S = can.sum(0), sure.sum(0)
    return np.where(C < K, 1, np.where(S >= K, -1, 0))


def classificar_grupos(lo, hi, V, grupos, fracao=0.20):
    st = np.zeros(len(lo), int)
    for g in np.unique(grupos):
        m = grupos == g
        st[m] = classificar(lo[m], hi[m], V, tamanho_conjunto(m.sum(), fracao))
    return st


def origem(lo, hi, mid, conj, grupos, fracao=0.20):
    """Status under the full uncertainty and the origin of each undecided settlement: normative (decided once the weights
    are fixed at the centre), informational (decided once the intervals shrink to the central point), either, or joint."""
    completo = classificar_grupos(lo, hi, conj["vertices"], grupos, fracao)
    pesos_fixos = classificar_grupos(lo, hi, conj["centro"], grupos, fracao)
    dados_fixos = classificar_grupos(mid, mid, conj["vertices"], grupos, fracao)
    ind = completo == 0
    cat = np.full(len(lo), "", object)
    cat[ind & (pesos_fixos != 0) & (dados_fixos == 0)] = "normativa"
    cat[ind & (pesos_fixos == 0) & (dados_fixos != 0)] = "informacional"
    cat[ind & (pesos_fixos != 0) & (dados_fixos != 0)] = "qualquer_uma"
    cat[ind & (pesos_fixos == 0) & (dados_fixos == 0)] = "conjunta"
    return {"completo": completo, "pesos_fixos": pesos_fixos, "dados_fixos": dados_fixos, "categoria": cat}


def fracao_indecidida(status, grupos):
    """Median over groups of the share of undecided settlements, and the share per group."""
    por = {g: float((status[grupos == g] == 0).mean()) for g in np.unique(grupos)}
    return float(np.median(list(por.values()))), por


# ---------- value of judgments (normative indecision, intervals at the central point)

def cortes_possiveis():
    return [(a, b) for a, b in PARES] + [(b, a) for a, b in PARES]


def valor_juizos(mid, conj, grupos, fracao=0.20):
    """Median share of undecided settlements after each single comparison, with the data at the central point."""
    base = fracao_indecidida(classificar_grupos(mid, mid, conj["vertices"], grupos, fracao), grupos)[0]
    out = []
    for c in cortes_possiveis():
        V = vertices(conj["l"], conj["u"], [c])
        med = fracao_indecidida(classificar_grupos(mid, mid, V, grupos, fracao), grupos)[0] if len(V) else None
        out.append({"corte": c, "vertices": len(V), "indecididos_mediana": med})
    return base, sorted(out, key=lambda x: (x["indecididos_mediana"] is None, x["indecididos_mediana"]))


def um_juizo_por_vez(mid, conj, grupos, fracao=0.20, passos=3):
    """Reference rule: at each step fix the comparison that most reduces the undecided at that step."""
    cortes, trilha = [], []
    for _ in range(passos):
        melhor = None
        for c in cortes_possiveis():
            if c in cortes or (c[1], c[0]) in cortes:
                continue
            V = vertices(conj["l"], conj["u"], cortes + [c])
            if not len(V):
                continue
            med = fracao_indecidida(classificar_grupos(mid, mid, V, grupos, fracao), grupos)[0]
            if melhor is None or med < melhor[1]:
                melhor = (c, med)
        if melhor is None:
            break
        cortes.append(melhor[0])
        trilha.append({"corte": melhor[0], "indecididos_mediana": melhor[1]})
    return trilha


def corte_metodologico(conj):
    """Reference rule for the weights: the comparison on which the three vectors diverge most, in the direction of the
    median of the three differences."""
    M = np.array(list(conj["vetores"].values()))
    a, b = max(PARES, key=lambda p: np.ptp(M[:, p[0]] - M[:, p[1]]))
    return (a, b) if np.median(M[:, a] - M[:, b]) >= 0 else (b, a)


# ---------- section 11, field surveys (informational indecision, weights fixed at the centre)

class Grupo1D:
    """One Superintendency with weights fixed: each settlement is a score interval [a, b]."""

    def __init__(self, a, b, K):
        self.a, self.b, self.K = np.array(a, float), np.array(b, float), K
        self.atualiza()

    def atualiza(self):
        a, b, n = self.a, self.b, len(self.a)
        sb, sa = np.sort(b), np.sort(a)
        self.C = n - np.searchsorted(sb, a, "right") - (b > a)
        self.S = n - np.searchsorted(sa, b, "right")
        self.status = np.where(self.C < self.K, 1, np.where(self.S >= self.K, -1, 0))
        U = self.status == 0
        self.a_in = np.sort(a[U & (self.C == self.K)])
        self.b_out = np.sort(b[U & (self.S == self.K - 1)])
        self.sa, self.sb, self.todos = sa, sb, np.sort(np.concatenate([a, b]))

    def resolvidos(self, i, s):
        """Undecided settlements resolved when settlement i is observed at score s (vector of s)."""
        a, b, K = self.a, self.b, self.K
        s = np.asarray(s, float)
        A = np.searchsorted(self.a_in, b[i], "left") - np.searchsorted(self.a_in, s, "left")
        if self.status[i] == 0 and self.C[i] == self.K and a[i] < b[i]:
            A = A - (s <= a[i])
        B = np.searchsorted(self.b_out, s, "left") - np.searchsorted(self.b_out, a[i], "left")
        n = len(a)
        Ci = n - np.searchsorted(self.sb, s, "right") - (b[i] > s)
        Si = n - np.searchsorted(self.sa, s, "right") - (a[i] > s)
        D = ((Ci < K) | (Si >= K)) & (self.status[i] == 0)
        return np.maximum(A, 0) + np.maximum(B, 0) + D

    def _quebras(self, i):
        a, b = self.a[i], self.b[i]
        lo, hi = np.searchsorted(self.todos, a, "right"), np.searchsorted(self.todos, b, "left")
        return np.unique(np.concatenate([[a, b], self.todos[lo:hi]]))

    def pior_caso(self, i):
        """Minimum over s in [a_i, b_i] of the undecided resolved by observing i, and the minimizing s."""
        if self.b[i] - self.a[i] <= TOL:
            return 0, self.a[i]
        pts = self._quebras(i)
        pts = np.concatenate([pts, (pts[:-1] + pts[1:]) / 2])
        r = self.resolvidos(i, pts)
        k = int(np.argmin(r))
        return int(r[k]), float(pts[k])

    def esperado(self, i):
        """Expected undecided resolved by observing i, with the observed score uniform on [a_i, b_i]. The count is
        constant between breakpoints, so the integral is exact."""
        if self.b[i] - self.a[i] <= TOL:
            return 0.0
        pts = self._quebras(i)
        return float(self.resolvidos(i, (pts[:-1] + pts[1:]) / 2) @ np.diff(pts) / (self.b[i] - self.a[i]))

    def observa(self, i, s):
        self.a[i] = self.b[i] = s
        self.atualiza()


def vistorias(a, b, grupos, custo, teto, fracao=0.20, regra="valor", observado=None, centro=None, criterio="esperado"):
    """Surveys under a national budget of forms. regra 'valor': greedy by undecided resolved per form, expected with the
    observed score uniform on the interval (criterio 'esperado', main rule after the deviation of 03/11/2026) or in the
    worst case (criterio 'pior', sensitivity). regra 'metodologica': settlements with central score closest to the
    threshold of their group. The observed score is `observado` (a simulated truth or a draw within the interval) and,
    only under criterio 'pior', the worst-case score when `observado` is None."""
    if observado is None and criterio != "pior":
        raise ValueError("criterio 'esperado' needs observed or drawn scores")
    a, b, custo = np.asarray(a, float), np.asarray(b, float), np.asarray(custo, float)
    G = {}
    for g in np.unique(grupos):
        idx = np.flatnonzero(grupos == g)
        G[g] = (idx, Grupo1D(a[idx], b[idx], tamanho_conjunto(len(idx), fracao)))
    inicial = sum(int((gr.status == 0).sum()) for _, gr in G.values())
    resto, ordem, parou_sem_ganho = float(teto), [], False

    def melhor_do_grupo(g):
        idx, gr = G[g]
        ganho = gr.esperado if criterio == "esperado" else (lambda k: gr.pior_caso(k)[0])
        cand = [(ganho(k) / custo[idx[k]], k) for k in range(len(idx))
                if gr.b[k] - gr.a[k] > TOL and custo[idx[k]] <= resto]
        return max(cand) if cand else (0.0, None)

    if regra == "valor":
        cache = {g: melhor_do_grupo(g) for g in G}
        while True:
            g = max(cache, key=lambda x: cache[x][0])
            razao, k = cache[g]
            if k is None or razao <= 0:
                parou_sem_ganho = k is not None
                break
            idx, gr = G[g]
            s = observado[idx[k]] if observado is not None else gr.pior_caso(k)[1]
            resto -= custo[idx[k]]
            ordem.append(int(idx[k]))
            gr.observa(k, s)
            cache = {h: (melhor_do_grupo(h) if h == g or cache[h][1] is not None and custo[G[h][0][cache[h][1]]] > resto else cache[h]) for h in G}
    else:
        c = (a + b) / 2 if centro is None else np.asarray(centro, float)
        dist = np.empty(len(a))
        for g, (idx, gr) in G.items():
            limiar = np.sort(c[idx])[::-1][gr.K - 1]
            dist[idx] = np.abs(c[idx] - limiar)
        for i in np.argsort(dist, kind="stable"):
            if custo[i] > resto or b[i] - a[i] <= TOL:
                continue
            g = grupos[i]
            idx, gr = G[g]
            k = int(np.flatnonzero(idx == i)[0])
            s = observado[i] if observado is not None else gr.pior_caso(k)[1]
            resto -= custo[i]
            ordem.append(int(i))
            gr.observa(k, s)
    status = np.zeros(len(a), int)
    for idx, gr in G.values():
        status[idx] = gr.status
    return {"ordem": ordem, "formularios": float(teto - resto), "indecididos_inicio": inicial,
            "indecididos_fim": int((status == 0).sum()), "parou_sem_ganho": parou_sem_ganho, "status": status}


def sorteia_observados(a, b, semente):
    """Observed scores drawn uniformly within the intervals, the planning outcome of a survey without field data."""
    return a + np.random.default_rng(semente).random(len(a)) * (b - a)


# ---------- counting rule (reference for H3)

def regra_contagem(mid, grupos, fracao=0.20, semente=20261103):
    """Priority set of the counting rule: number of dimensions above 0.5, ties broken by the sum of the fractions and
    then by a seeded draw. Returns a boolean mask."""
    mid = np.asarray(mid, float)
    sorteio = np.random.default_rng(semente).random(len(mid))
    conta, soma = (mid > 0.5).sum(1), mid.sum(1)
    dentro = np.zeros(len(mid), bool)
    for g in np.unique(grupos):
        idx = np.flatnonzero(grupos == g)
        o = np.lexsort((-sorteio[idx], -soma[idx], -conta[idx]))
        dentro[idx[o[:tamanho_conjunto(len(idx), fracao)]]] = True
    return dentro


def medida_h3(status_completo, contagem):
    """Share of the counting rule's priority set that is safe out under the full uncertainty."""
    return float((status_completo[contagem] == -1).mean())


def margem_h2(r_valor, r_metodologica):
    """Difference between the shares of the initially undecided resolved by the method and by the methodological rule."""
    ini = r_valor["indecididos_inicio"]
    return ((ini - r_valor["indecididos_fim"]) - (r_metodologica["indecididos_inicio"] - r_metodologica["indecididos_fim"])) / ini
