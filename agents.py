"""Il team completo: Scout, Statistico, Analista quote, Value & Rischio, Coordinatore + Ottimizzatore Schedine + Sistemi + Backtester."""
import itertools, json, math, os

import pandas as pd

import data, injuries, models

CORNER_R = CARD_R = SHOTS_R = FOULS_R = 40
COLS = ["Mercato", "Selezione", "Quota", "Apertura", "Var_Quota", "Book", "P_modello", "P_mercato", "P_finale",
        "Edge", "Stake", "Confidenza"]

NOMI_MERCATI_REP = {
    "1X2": "Esito Finale (1X2)",
    "DC": "Doppia Chance",
    "GOALS": "Under/Over Gol",
    "BTTS": "Goal/No Goal",
    "HT_1X2": "Esito 1° Tempo",
    "HT_GOALS": "Under/Over 1° Tempo",
    "CORNERS": "Corner",
    "CARDS": "Cartellini",
    "SHOTS": "Tiri Totali",
    "SOT": "Tiri in Porta",
    "FOULS": "Falli Totali",
}

NOMI_SEL_REP = {
    "Yes": "Goal (Entrambe segnano)",
    "No": "No Goal (Almeno una non segna)",
}


def _claude(prompt, web=False, max_tokens=1200):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        return None
    import anthropic
    kw = {"tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 4}]} if web else {}
    r = anthropic.Anthropic(api_key=key).messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"), max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}], **kw)
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()


class Scout:
    name = "Scout"

    @staticmethod
    def standings(cur):
        rows = {}
        for m in cur.itertuples():
            for t, gf, ga in ((m.HomeTeam, m.FTHG, m.FTAG), (m.AwayTeam, m.FTAG, m.FTHG)):
                r = rows.setdefault(t, dict(G=0, V=0, N=0, P=0, GF=0, GS=0))
                r["G"] += 1; r["GF"] += gf; r["GS"] += ga
                r["V" if gf > ga else "N" if gf == ga else "P"] += 1
        df = pd.DataFrame(rows).T.astype(int)
        df["Pt"] = df.V * 3 + df.N
        df["DR"] = df.GF - df.GS
        df = df.sort_values(["Pt", "DR", "GF"], ascending=False).reset_index(names="Squadra")
        df.index += 1
        return df

    @staticmethod
    def form(hist, team, n=5):
        out = ""
        for m in hist[(hist.HomeTeam == team) | (hist.AwayTeam == team)].tail(n).itertuples():
            gf, ga = (m.FTHG, m.FTAG) if m.HomeTeam == team else (m.FTAG, m.FTHG)
            out += "V" if gf > ga else "N" if gf == ga else "P"
        return out

    @staticmethod
    def h2h(hist, a, b, n=6):
        g = hist[((hist.HomeTeam == a) & (hist.AwayTeam == b)) | ((hist.HomeTeam == b) & (hist.AwayTeam == a))].tail(n)
        g = g.assign(
            Data=g.Date.dt.strftime("%d/%m/%Y"),
            Ris=g.FTHG.astype(int).astype(str) + "-" + g.FTAG.astype(int).astype(str),
            PT=(g.HTHG.fillna(0).astype(int).astype(str) + "-" + g.HTAG.fillna(0).astype(int).astype(str)),
            Tiri=(g.HS.fillna(0) + g.AS.fillna(0)).astype(int),
            Corner=(g.HC.fillna(0) + g.AC.fillna(0)).astype(int),
            Cartellini=(g.HY.fillna(0) + g.AY.fillna(0) + g.HR.fillna(0) + g.AR.fillna(0)).astype(int),
        )
        return g[["Data", "HomeTeam", "AwayTeam", "Ris", "PT", "Tiri", "Corner", "Cartellini"]].rename(
            columns={"HomeTeam": "Casa", "AwayTeam": "Trasferta", "PT": "1° Tempo"})

    @staticmethod
    def trends(cur, teams):
        rows = []
        for t in teams:
            g = cur[(cur.HomeTeam == t) | (cur.AwayTeam == t)]
            if g.empty:
                rows.append({"Squadra": t, "Partite": 0})
                continue
            h = g.HomeTeam == t
            gf, ga = g.FTHG.where(h, g.FTAG), g.FTAG.where(h, g.FTHG)
            ht_gf, ht_ga = g.HTHG.where(h, g.HTAG), g.HTAG.where(h, g.HTHG)
            rows.append({
                "Squadra": t,
                "Partite": len(g),
                "Gol fatti": gf.mean(),
                "Gol subiti": ga.mean(),
                "Gol 1°T fatti": ht_gf.mean(),
                "Over 2.5 %": 100 * ((gf + ga) > 2.5).mean(),
                "Goal %": 100 * ((gf > 0) & (ga > 0)).mean(),
                "Clean sheet %": 100 * (ga == 0).mean(),
                "Tiri fatti": g.HS.where(h, g.AS).mean(),
                "Tiri in porta": g.HST.where(h, g.AST).mean(),
                "Corner fatti": g.HC.where(h, g.AC).mean(),
                "Falli commessi": g.HF.where(h, g.AF).mean(),
                "Cartellini": (g.HY + g.HR).where(h, g.AY + g.AR).mean(),
            })
        return pd.DataFrame(rows)

    def run(self, hist, home, away, league_name="Serie A", use_llm=False):
        cur = hist[hist.season == hist.season.iloc[-1]]
        notes = None
        if use_llm:
            try:
                notes = _claude(
                    f"Sei uno scout di calcio. Cerca sul web le notizie piu' recenti su {home} - {away} ({league_name}): "
                    "infortunati e squalificati, probabili formazioni, forma, motivazioni di classifica, "
                    "turnover per impegni europei. Italiano, max 150 parole, "
                    "solo fatti con fonte e data; se non trovi nulla, dillo.", web=True)
            except Exception as e:
                notes = f"(Scout web non disponibile: {e})"
        return {"table": self.standings(cur), "form": {home: self.form(hist, home), away: self.form(hist, away)},
                "h2h": self.h2h(hist, home, away), "notes": notes,
                "trends": self.trends(cur, [home, away])}


def _build(h, hc, ac, k):
    d = h.dropna(subset=[hc, ac])
    if d.empty:
        return {"avg_h": 1.0, "avg_a": 1.0, "teams": {}}
    w = d["w"]
    avg_h, avg_a = (d[hc] * w).sum() / w.sum(), (d[ac] * w).sum() / w.sum()

    def shr(g, col, avg):
        return ((g[col] * g["w"]).sum() + k * avg) / (g["w"].sum() + k)

    teams = {}
    for t in set(d.HomeTeam) | set(d.AwayTeam):
        gh, ga = d[d.HomeTeam == t], d[d.AwayTeam == t]
        teams[t] = {"for_h": shr(gh, hc, avg_h), "ag_h": shr(gh, ac, avg_a),
                    "for_a": shr(ga, ac, avg_a), "ag_a": shr(ga, hc, avg_h), "n": len(gh) + len(ga)}
    return {"avg_h": avg_h, "avg_a": avg_a, "teams": teams}


class Stats:
    name = "Statistico"

    def __init__(self, hist, half_life=240, k=4, prev_w=0.5, ref_date=None):
        h = hist.copy()
        ref = pd.Timestamp(ref_date).normalize() if ref_date is not None else pd.Timestamp.today().normalize()
        days = (ref - h["Date"]).dt.days.clip(lower=0)
        seasons = sorted(h.season.unique(), reverse=True)
        h["w"] = h.season.map({s: prev_w ** i for i, s in enumerate(seasons)}) * 0.5 ** (days / half_life)
        self.season_share = (h.groupby("season").w.sum() / h.w.sum()).to_dict()
        h["ch"], h["ca"] = h.HY + h.HR, h.AY + h.AR
        self.hist = hist
        self.rates = {s: _build(h, a, b, k) for s, (a, b) in {
            "goals": ("FTHG", "FTAG"),
            "ht_goals": ("HTHG", "HTAG"),
            "corners": ("HC", "AC"),
            "cards": ("ch", "ca"),
            "shots": ("HS", "AS"),
            "sot": ("HST", "AST"),
            "fouls": ("HF", "AF"),
        }.items()}
        self.lg_cards = (hist.HY + hist.AY + hist.HR + hist.AR).dropna().mean()
        self.lg_fouls = (hist.HF + hist.AF).dropna().mean()

    def _exp(self, stat, H, A):
        R = self.rates[stat]
        ah, aa = R["avg_h"], R["avg_a"]
        dflt = {"for_h": ah, "ag_h": aa, "for_a": aa, "ag_a": ah}
        h, a = R["teams"].get(H, dflt), R["teams"].get(A, dflt)
        return h["for_h"] * a["ag_a"] / max(ah, 1e-6), a["for_a"] * h["ag_h"] / max(aa, 1e-6)

    def cross(self, home, away):
        rows = []
        mapping = (
            ("goals", "Gol (90')"),
            ("ht_goals", "Gol (1° Tempo)"),
            ("shots", "Tiri totali"),
            ("sot", "Tiri in porta"),
            ("corners", "Corner"),
            ("fouls", "Falli commessi"),
            ("cards", "Cartellini"),
        )
        for stat, lab in mapping:
            R = self.rates[stat]
            ah, aa = R["avg_h"], R["avg_a"]
            dflt = {"for_h": ah, "ag_h": aa, "for_a": aa, "ag_a": ah}
            h, a = R["teams"].get(home, dflt), R["teams"].get(away, dflt)
            eh, ea = self._exp(stat, home, away)
            rows.append({"Statistica": lab, "Media lega casa": ah, "Media lega trasf.": aa,
                         "Casa fa": h["for_h"], "Casa subisce": h["ag_h"],
                         "Trasf. fa": a["for_a"], "Trasf. subisce": a["ag_a"],
                         "Atteso casa": eh, "Atteso trasf.": ea})
        return pd.DataFrame(rows)

    def ref_factor(self, ref, k=8):
        if not ref:
            return 1.0
        g = self.hist[self.hist.Referee == ref].dropna(subset=["HY", "AY", "HR", "AR"])
        if g.empty:
            return 1.0
        tot = (g.HY + g.AY + g.HR + g.AR).sum()
        return ((tot + k * self.lg_cards) / (len(g) + k)) / self.lg_cards

    def run(self, home, away, adj, referee=None):
        lh, la = self._exp("goals", home, away)
        lh *= adj["att_h"] * adj["dfn_a"]
        la *= adj["att_a"] * adj["dfn_h"]
        probs, scores, matrix = models.goal_markets(lh, la)

        ht_lh, ht_la = self._exp("ht_goals", home, away)
        ht_lh *= adj["att_h"] * adj["dfn_a"]
        ht_la *= adj["att_a"] * adj["dfn_h"]
        ht_probs, _, _ = models.goal_markets(ht_lh, ht_la, prefix="HT_")
        probs.update(ht_probs)

        cs = self._exp("corners", home, away)
        corners = sum(cs)
        rf = self.ref_factor(referee)
        ks = tuple(x * rf for x in self._exp("cards", home, away))
        cards = sum(ks)

        sh = self._exp("shots", home, away)
        shots = sum(sh)
        sot_t = self._exp("sot", home, away)
        sot = sum(sot_t)
        fl = tuple(x * (1 + (rf - 1) * 0.4) for x in self._exp("fouls", home, away))
        fouls = sum(fl)

        probs.update(models.count_market("CORNERS", corners, CORNER_R, models.lines_around(corners)))
        probs.update(models.count_market("CARDS", cards, CARD_R, models.lines_around(cards)))
        probs.update(models.count_market("SHOTS", shots, SHOTS_R, models.lines_around(shots, k=2)))
        probs.update(models.count_market("SOT", sot, SHOTS_R, models.lines_around(sot, k=2)))
        probs.update(models.count_market("FOULS", fouls, FOULS_R, models.lines_around(fouls, k=2)))

        g = self.rates["goals"]["teams"]
        return {
            "probs": probs,
            "scores": scores,
            "matrix": matrix,
            "xg": (lh, la),
            "ht_xg": (ht_lh, ht_la),
            "corners": corners,
            "cards": cards,
            "shots": shots,
            "sot": sot,
            "fouls": fouls,
            "ref_factor": rf,
            "cs": cs,
            "ks": ks,
            "sh": sh,
            "sot_t": sot_t,
            "fl": fl,
            "cross": self.cross(home, away),
            "n_matches": (g.get(home, {}).get("n", 0), g.get(away, {}).get("n", 0)),
        }


class OddsAgent:
    name = "Analista quote"

    def run(self, key, ev, sport):
        raw = data.event_odds(key, ev["id"], sport=sport)
        return data.parse_odds(raw), len(raw.get("bookmakers", []))


class ValueAgent:
    name = "Value & Rischio"

    @staticmethod
    def _conf(mk, diff, n_books):
        if diff is None:
            return "Bassa"
        c = "Alta" if diff <= 0.05 and n_books >= 3 else "Media" if diff <= 0.10 else "Bassa"
        return "Media" if mk in ("CORNERS", "CARDS", "HT_1X2", "HT_GOALS", "SHOTS", "SOT", "FOULS") and c == "Alta" else c

    def run(self, probs, odds, cfg):
        w, rows = cfg["w_model"], []
        for (mk, sel), pm in probs.items():
            o = odds.get((mk, sel))
            pk = o["p_mkt"] if o else None
            pf = w * pm + (1 - w) * pk if pk is not None else pm
            row = dict(Mercato=mk, Selezione=sel, P_modello=pm, P_mercato=pk, P_finale=pf)
            if o:
                q = o["best"]
                edge = pf * q - 1
                row.update(
                    Quota=q,
                    Apertura=o.get("open", q),
                    Var_Quota=o.get("drop_pct", 0.0),
                    Book=o["book"],
                    Edge=edge,
                    Stake=100 * max(0.0, min(cfg["cap"], cfg["kelly"] * edge / (q - 1))),
                    Confidenza=self._conf(mk, abs(pm - pk) if pk is not None else None, o["n"]),
                )
            rows.append(row)
        df = pd.DataFrame(rows).reindex(columns=COLS)
        for c in ("Quota", "Apertura", "Var_Quota", "P_mercato", "Edge", "Stake"):
            df[c] = pd.to_numeric(df[c], errors="coerce")
        return df


def _why(mk, st, cfg):
    if mk == "CORNERS":
        return f"corner attesi {st['corners']:.1f} ({st['cs'][0]:.1f}+{st['cs'][1]:.1f})"
    if mk == "CARDS":
        return f"cartellini attesi {st['cards']:.1f}" + (f", arbitro x{st['ref_factor']:.2f}" if cfg.get("referee") else "")
    if mk == "SHOTS":
        return f"tiri totali attesi {st['shots']:.1f} ({st['sh'][0]:.1f}+{st['sh'][1]:.1f})"
    if mk == "SOT":
        return f"tiri in porta attesi {st['sot']:.1f} ({st['sot_t'][0]:.1f}+{st['sot_t'][1]:.1f})"
    if mk == "FOULS":
        return f"falli attesi {st['fouls']:.1f} ({st['fl'][0]:.1f}+{st['fl'][1]:.1f})"
    if mk.startswith("HT_"):
        return f"gol 1°T attesi {st['ht_xg'][0]:.2f}-{st['ht_xg'][1]:.2f}"
    return f"gol attesi {st['xg'][0]:.2f}-{st['xg'][1]:.2f}"


class Coordinator:
    name = "Coordinatore"

    def run(self, home, away, scout, st, table, odds_n, err, cfg, auto=None, auto_err=None):
        xh, xa = st["xg"]
        hth, hta = st["ht_xg"]
        out = [
            f"## {home} - {away}",
            f"**Gol attesi (90'):** {home} {xh:.2f} - {away} {xa:.2f} (totale {xh + xa:.2f}) | "
            f"**Gol 1° Tempo:** {hth:.2f} - {hta:.2f}  \n"
            f"**Tiri attesi:** {st['shots']:.1f} (in porta {st['sot']:.1f}) · "
            f"**Corner attesi:** {st['corners']:.1f} · "
            f"**Falli attesi:** {st['fouls']:.1f} · "
            f"**Cartellini attesi:** {st['cards']:.1f}"
            + (f" (arbitro x{st['ref_factor']:.2f})" if cfg.get("referee") else ""),
            "**Risultati esatti piu' probabili:** " + ", ".join(f"{s} ({p * 100:.0f}%)" for s, p in st["scores"][:4])
        ]

        has_q = table.Quota.notna().any()
        top = table[(table.P_finale >= 0.6) & ((table.Quota >= cfg["min_odds"]) if has_q else True)]             .sort_values("P_finale", ascending=False).head(5)
        out.append("### Pronostici piu' solidi\n" + "\n".join(
            [f"- **{NOMI_MERCATI_REP.get(r.Mercato, r.Mercato)} · {NOMI_SEL_REP.get(r.Selezione, r.Selezione)}**: "
             f"**{r.P_finale * 100:.0f}%**"
             + (f" @ {r.Quota:.2f} ({r.Book})" if pd.notna(r.Quota) else "")
             + f" — {_why(r.Mercato, st, cfg)}" for r in top.itertuples()]
            or ["- Nessun pronostico supera la soglia di probabilita'/quota impostata."]))

        val = table[table.Edge >= cfg["min_edge"]].sort_values("Edge", ascending=False).head(5)
        out.append("### Quote con valore (Value Bet)\n" + "\n".join(
            [f"- **{NOMI_MERCATI_REP.get(r.Mercato, r.Mercato)} · {NOMI_SEL_REP.get(r.Selezione, r.Selezione)}** "
             f"@ {r.Quota:.2f} ({r.Book}): vantaggio (edge) {r.Edge * 100:+.1f}%, "
             f"puntata consigliata {r.Stake:.2f}% del budget, confidenza {r.Confidenza} — {_why(r.Mercato, st, cfg)}" for r in val.itertuples()]
            or ["- Nessuna quota con valore sopra la soglia: e' l'esito piu' frequente, non un errore."]))

        warn = []
        if err:
            warn.append(f"Quote non scaricate: {err}")
        elif not odds_n:
            warn.append("Nessuna quota disponibile: vedi solo le probabilita' del modello, nessun valore calcolabile.")
        if auto_err:
            warn.append(f"Assenze automatiche non disponibili ({auto_err}): usa i cursori manuali.")
        elif auto and not auto["lineups"]:
            warn.append("Formazioni non ancora ufficiali: uso il bollettino infortuni. "
                        "Rilancia l'analisi circa 45 minuti prima del fischio d'inizio.")
        big = table[(table.P_modello - table.P_mercato).abs() > 0.15]
        if len(big):
            warn.append(f"Su {len(big)} selezioni il modello diverge di oltre 15 punti dal mercato: verifica prima di fidarti.")
        if min(st["n_matches"]) < 8:
            warn.append("Poche partite storiche per una delle due squadre: stime meno affidabili.")
        if cfg.get("referee") in (None, ""):
            warn.append("Arbitro non indicato: i cartellini usano solo la media delle squadre.")
        if scout.get("notes"):
            warn.append("Le notizie dello Scout sono generate da un LLM con ricerca web: controlla le fonti.")
        if auto and auto["details"]:
            out.append("### Assenze considerate\n" + "\n".join(f"- {d}" for d in auto["details"]))
        out.append("### Avvertenze\n" + "\n".join([f"- {w}" for w in warn] or ["- Nessuna."]))

        if cfg.get("use_llm"):
            try:
                payload = {"partita": f"{home}-{away}", "xg": [round(xh, 2), round(xa, 2)],
                           "corner": round(st["corners"], 1), "cartellini": round(st["cards"], 1),
                           "tiri": round(st["shots"], 1), "falli": round(st["fouls"], 1),
                           "top": top[["Mercato", "Selezione", "P_finale", "Quota"]].round(3).to_dict("records"),
                           "value": val[["Mercato", "Selezione", "Quota", "Edge", "Confidenza"]].round(3).to_dict("records"),
                           "avvertenze": warn, "notizie": scout.get("notes")}
                txt = _claude("Sei il coordinatore di un team di analisi calcistica. In italiano, max 120 parole, "
                              "commenta questi risultati senza inventare dati ne' promettere esiti; "
                              "evidenzia le incertezze.\n" + json.dumps(payload, ensure_ascii=False, default=str))
                if txt:
                    out.insert(1, f"> {txt}")
            except Exception as e:
                out.append(f"_(Commento AI non disponibile: {e})_")
        return "\n\n".join(out)


def run_team(stats, hist, home, away, event, cfg, force_refresh_lineups=False):
    scout = Scout().run(hist, home, away, cfg.get("league_name", "Serie A"), cfg["use_llm"])
    adj, auto, auto_err = dict(cfg["adj"]), None, None
    if cfg.get("af_key"):
        try:
            auto = injuries.run(
                cfg["af_key"], home, away, list(stats.rates["goals"]["teams"]),
                league_id=cfg.get("af_league_id", 135),
                force_refresh=force_refresh_lineups
            )
            adj = {k: adj[k] * auto["adj"][k] for k in adj}
        except Exception as e:
            auto_err = str(e)
    st = stats.run(home, away, adj, cfg["referee"])
    odds, n_books, err = {}, 0, None
    if event and cfg["odds_key"]:
        try:
            odds, n_books = OddsAgent().run(cfg["odds_key"], event, sport=cfg.get("odds_sport", "soccer_italy_serie_a"))
        except Exception as e:
            err = str(e)
    table = ValueAgent().run(st["probs"], odds, cfg)
    report = Coordinator().run(home, away, scout, st, table, n_books, err, cfg, auto, auto_err)
    return {"home": home, "away": away, "scout": scout, "stats": st, "table": table,
            "report": report, "err": err, "n_books": n_books, "auto": auto, "auto_err": auto_err, "event": event}


def _compatible_same_match(sel1, sel2):
    m1, s1 = sel1["Mercato"], sel1["Selezione"]
    m2, s2 = sel2["Mercato"], sel2["Selezione"]
    if m1 == m2:
        return False
    if {m1, m2} == {"1X2", "DC"}:
        return False
    if {m1, m2} == {"GOALS", "BTTS"}:
        g_sel = s1 if m1 == "GOALS" else s2
        b_sel = s1 if m1 == "BTTS" else s2
        if b_sel == "Yes" and g_sel in ("Under 0.5", "Under 1.5"):
            return False
    if {m1, m2} == {"1X2", "HT_1X2"}:
        ft = s1 if m1 == "1X2" else s2
        ht = s1 if m1 == "HT_1X2" else s2
        if (ft == "1" and "2" in ht) or (ft == "2" and "1" in ht):
            return False
    return True


def _quality_score_row(r):
    p = float(r["P_finale"])
    conf_bonus = {"Alta": 1.08, "Media": 1.00, "Bassa": 0.78}.get(r.get("Confidenza"), 0.85)
    mk_bonus = 1.05 if r["Mercato"] in ("1X2", "DC", "GOALS", "BTTS") else 0.94
    edge = float(r["Edge"]) if pd.notna(r.get("Edge")) else 0.0
    edge_factor = 1.0 + max(-0.08, min(0.10, edge)) * 0.5
    return p * conf_bonus * mk_bonus * edge_factor


def compute_system_payouts(items, total_stake):
    """Calcola vincita minima (con 1 errore tollerato) e vincita massima (tutti presi) di un sistema (N-1)/N."""
    n = len(items)
    if n < 3:
        q_tot = math.prod(x["Quota"] for x in items)
        return round(total_stake * q_tot, 2), round(total_stake * q_tot, 2), 1
    combos = list(itertools.combinations(items, n - 1))
    n_col = len(combos)
    stake_per_col = total_stake / n_col
    col_payouts = [stake_per_col * math.prod(x["Quota"] for x in c) for c in combos]
    min_win = min(col_payouts)
    max_win = sum(col_payouts)
    return round(min_win, 2), round(max_win, 2), n_col


def build_smart_combos(all_rows_df, target_odds, profile="prudente", allow_same_match=False):
    df = all_rows_df.copy()
    df = df[df["Quota"].notna() & (df["Quota"] >= 1.12)].copy()
    if df.empty:
        return []

    if profile == "prudente":
        df = df[(df["P_finale"] >= 0.64) & (df["Confidenza"].isin(["Alta", "Media"])) &
                (df["Mercato"].isin(["1X2", "DC", "GOALS", "BTTS"])) & (df["Edge"] >= -0.06)]
        tol = 0.22
        leg_penalty = 0.97
    elif profile == "equilibrato":
        df = df[(df["P_finale"] >= 0.56) & (df["Confidenza"].isin(["Alta", "Media"])) & (df["Edge"] >= -0.08)]
        tol = 0.24
        leg_penalty = 0.985
    else:
        df = df[(df["P_finale"] >= 0.48) & (df["Edge"] >= -0.10)]
        tol = 0.28
        leg_penalty = 0.995

    if df.empty:
        return []

    df["q_score"] = df.apply(_quality_score_row, axis=1)
    per_match_cap = 2 if allow_same_match else 1
    df = df.sort_values("q_score", ascending=False).groupby("Partita").head(per_match_cap)
    candidates = df.sort_values("q_score", ascending=False).head(50).to_dict("records")

    min_q = max(1.15, target_odds * (1.0 - tol))
    max_q = target_odds * (1.0 + tol * 1.25)

    beam = [(1.0, 1.0, 1.0, 1.0, 0, [])]
    completed = []
    seen_sigs = set()

    max_depth = min(len(candidates), 15)
    for _depth in range(max_depth):
        next_beam = []
        for _sc, cur_q, cur_p, cur_qs, same_pairs, idxs in beam:
            start_i = idxs[-1] + 1 if idxs else 0
            for i in range(start_i, len(candidates)):
                cand = candidates[i]
                new_q = cur_q * cand["Quota"]
                if new_q > max_q:
                    continue

                ok = True
                new_same = same_pairs
                for prev_i in idxs:
                    prev_cand = candidates[prev_i]
                    if prev_cand["Partita"] == cand["Partita"]:
                        if not allow_same_match:
                            ok = False
                            break
                        if not _compatible_same_match(prev_cand, cand):
                            ok = False
                            break
                        new_same += 1
                if not ok:
                    continue

                n_legs = len(idxs) + 1
                new_p = cur_p * cand["P_finale"] * (0.95 if new_same > same_pairs else 1.0)
                new_qs = cur_qs * cand["q_score"] * (leg_penalty ** (n_legs - 1))
                new_idxs = idxs + [i]

                if new_q >= min_q:
                    sig = tuple(sorted((candidates[k]["Partita"], candidates[k]["Mercato"], candidates[k]["Selezione"]) for k in new_idxs))
                    if sig not in seen_sigs:
                        seen_sigs.add(sig)
                        ev = new_p * new_q - 1.0
                        dist_pen = abs(new_q - target_odds) / max(target_odds, 1.0)
                        final_score = new_qs * (1.0 - 0.14 * dist_pen) + max(0.0, ev) * 0.03
                        completed.append({
                            "items": [candidates[k] for k in new_idxs],
                            "quota_totale": new_q,
                            "prob_successo": new_p,
                            "ev": ev,
                            "n_eventi": n_legs,
                            "stessa_partita": new_same > 0,
                            "score": final_score,
                        })

                if new_q < max_q * 0.96:
                    beam_priority = new_qs * (new_q ** 0.12)
                    next_beam.append((beam_priority, new_q, new_p, new_qs, new_same, new_idxs))

        if not next_beam:
            break
        next_beam.sort(key=lambda x: x[0], reverse=True)
        beam = next_beam[:250]

    completed.sort(key=lambda x: x["score"], reverse=True)
    return completed[:5]


def run_historical_backtest(hist, n_matches=120, prob_threshold=0.62, prev_w=0.5):
    df = hist.sort_values("Date").reset_index(drop=True)
    if len(df) < n_matches + 60:
        n_matches = max(30, len(df) - 60)

    start_idx = len(df) - n_matches
    adj_neutral = {"att_h": 1.0, "dfn_h": 1.0, "att_a": 1.0, "dfn_a": 1.0}

    records = []
    step = 10
    for b_start in range(start_idx, len(df), step):
        train_df = df.iloc[:b_start]
        test_slice = df.iloc[b_start:min(b_start + step, len(df))]
        ref_dt = test_slice["Date"].iloc[0]
        st_model = Stats(train_df, prev_w=prev_w, ref_date=ref_dt)

        for row in test_slice.itertuples():
            out = st_model.run(row.HomeTeam, row.AwayTeam, adj_neutral, referee=row.Referee)
            probs = out["probs"]

            actuals = {
                ("1X2", "1"): row.FTHG > row.FTAG,
                ("1X2", "X"): row.FTHG == row.FTAG,
                ("1X2", "2"): row.FTAG > row.FTHG,
                ("DC", "1X"): row.FTHG >= row.FTAG,
                ("DC", "X2"): row.FTAG >= row.FTHG,
                ("DC", "12"): row.FTHG != row.FTAG,
                ("GOALS", "Over 1.5"): (row.FTHG + row.FTAG) > 1.5,
                ("GOALS", "Over 2.5"): (row.FTHG + row.FTAG) > 2.5,
                ("GOALS", "Under 2.5"): (row.FTHG + row.FTAG) < 2.5,
                ("BTTS", "Yes"): (row.FTHG > 0) and (row.FTAG > 0),
                ("BTTS", "No"): not ((row.FTHG > 0) and (row.FTAG > 0)),
            }
            if pd.notna(row.HTHG) and pd.notna(row.HTAG):
                actuals[("HT_GOALS", "Over 0.5 (1°T)")] = (row.HTHG + row.HTAG) > 0.5
                actuals[("HT_GOALS", "Under 1.5 (1°T)")] = (row.HTHG + row.HTAG) < 1.5

            for (mk, sel), is_hit in actuals.items():
                p = probs.get((mk, sel))
                if p is not None:
                    records.append({
                        "Mercato": mk,
                        "Selezione": sel,
                        "Prob": p,
                        "Preso": int(bool(is_hit)),
                        "Brier": (p - int(bool(is_hit))) ** 2,
                    })

    res_df = pd.DataFrame(records)
    if res_df.empty:
        return pd.DataFrame(), {}

    picked = res_df[res_df["Prob"] >= prob_threshold].copy()
    summary_rows = []
    for mk, grp in picked.groupby("Mercato"):
        summary_rows.append({
            "Mercato": NOMI_MERCATI_REP.get(mk, mk),
            "Pronostici sopra soglia": len(grp),
            "Vinti": int(grp["Preso"].sum()),
            "Accuratezza Reale %": round(100 * grp["Preso"].mean(), 1),
            "Prob. Media Stimata %": round(100 * grp["Prob"].mean(), 1),
            "Scarto Calibrazione": round(100 * (grp["Preso"].mean() - grp["Prob"].mean()), 1),
        })

    sum_df = pd.DataFrame(summary_rows).sort_values("Accuratezza Reale %", ascending=False)
    overall = {
        "tot_partite": n_matches,
        "tot_pick": len(picked),
        "acc_globale": round(100 * picked["Preso"].mean(), 1) if not picked.empty else 0.0,
        "prob_media": round(100 * picked["Prob"].mean(), 1) if not picked.empty else 0.0,
        "brier": round(res_df["Brier"].mean(), 4),
    }
    return sum_df, overall
