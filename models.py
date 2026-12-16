"""Matematica dei mercati (solo libreria standard).
Gol (90' e Primo Tempo): Poisson bivariata + correzione Dixon-Coles sui punteggi bassi.
Corner, cartellini, tiri e falli: Binomiale Negativa (varianza maggiore della Poisson).
"""
import math


def _pois(k, mu):
    return math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1)) if mu > 0 else float(k == 0)


def _nbinom(k, mu, r):
    p = r / (r + mu)
    return math.exp(math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1)
                    + r * math.log(p) + k * math.log(1 - p))


def score_matrix(lh, la, rho=-0.06, n=10):
    M = [[_pois(i, lh) * _pois(j, la) for j in range(n)] for i in range(n)]
    M[0][0] *= 1 - lh * la * rho
    M[0][1] *= 1 + lh * rho
    M[1][0] *= 1 + la * rho
    M[1][1] *= 1 - rho
    s = sum(map(sum, M))
    return [[x / s for x in row] for row in M]


def goal_markets(lh, la, prefix=""):
    M = score_matrix(lh, la)
    n = len(M)
    p1 = sum(M[i][j] for i in range(n) for j in range(n) if i > j)
    px = sum(M[i][i] for i in range(n))
    p2 = 1 - p1 - px

    if prefix == "HT_":
        out = {
            ("HT_1X2", "1 (1°T)"): p1,
            ("HT_1X2", "X (1°T)"): px,
            ("HT_1X2", "2 (1°T)"): p2,
        }
        tot = {}
        for i in range(n):
            for j in range(n):
                tot[i + j] = tot.get(i + j, 0) + M[i][j]
        for line in (0.5, 1.5, 2.5):
            po = sum(p for t, p in tot.items() if t > line)
            out[("HT_GOALS", f"Over {line} (1°T)")] = po
            out[("HT_GOALS", f"Under {line} (1°T)")] = 1 - po
        return out, [], M

    out = {
        ("1X2", "1"): p1,
        ("1X2", "X"): px,
        ("1X2", "2"): p2,
        ("DC", "1X"): p1 + px,
        ("DC", "X2"): px + p2,
        ("DC", "12"): p1 + p2,
    }
    tot = {}
    for i in range(n):
        for j in range(n):
            tot[i + j] = tot.get(i + j, 0) + M[i][j]
    for line in (0.5, 1.5, 2.5, 3.5, 4.5):
        po = sum(p for t, p in tot.items() if t > line)
        out[("GOALS", f"Over {line}")] = po
        out[("GOALS", f"Under {line}")] = 1 - po
    pb = sum(M[i][j] for i in range(1, n) for j in range(1, n))
    out[("BTTS", "Yes")] = pb
    out[("BTTS", "No")] = 1 - pb
    top = sorted(((M[i][j], f"{i}-{j}") for i in range(n) for j in range(n)), reverse=True)[:5]
    return out, [(s, p) for p, s in top], M


def lines_around(mu, k=3):
    return [l for l in (math.floor(mu) + d + 0.5 for d in range(-k, k)) if l > 0]


def count_market(name, mu, r, lines):
    mu = max(mu, 1e-6)
    kmax = int(mu * 4 + 25)
    pmf = [_nbinom(k, mu, r) for k in range(kmax)]
    out = {}
    for line in lines:
        pu = sum(p for k, p in enumerate(pmf) if k < line)
        out[(name, f"Under {line}")] = pu
        out[(name, f"Over {line}")] = 1 - pu
    return out
