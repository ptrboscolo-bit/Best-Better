"""Diario Giocate & Verifica Automatica Risultati su storico reale."""
import json
import os
import uuid
from datetime import datetime

import pandas as pd
import data

JOURNAL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diario_giocate.json")


def load_entries():
    if not os.path.exists(JOURNAL_FILE):
        return []
    try:
        with open(JOURNAL_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_entries(entries):
    with open(JOURNAL_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def add_bet(league_name, fd_code, bet_type, items, total_odds, stake_eur, est_prob):
    entries = load_entries()
    entry = {
        "id": str(uuid.uuid4())[:8],
        "data_salvataggio": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "lega": league_name,
        "fd_code": fd_code,
        "tipo": bet_type,
        "quota_totale": round(float(total_odds), 2),
        "puntata_eur": round(float(stake_eur), 2),
        "prob_stimata": round(float(est_prob), 4),
        "stato": "IN ATTESA",
        "profitto_eur": 0.0,
        "eventi": items,
    }
    entries.insert(0, entry)
    save_entries(entries)
    return entry["id"]


def delete_bet(bet_id):
    entries = [e for e in load_entries() if e.get("id") != bet_id]
    save_entries(entries)


def set_manual_status(bet_id, status):
    entries = load_entries()
    for e in entries:
        if e.get("id") == bet_id:
            e["stato"] = status
            if status == "VINTA":
                e["profitto_eur"] = round(e["puntata_eur"] * (e["quota_totale"] - 1.0), 2)
            elif status == "PERSA":
                e["profitto_eur"] = round(-e["puntata_eur"], 2)
            else:
                e["profitto_eur"] = 0.0
    save_entries(entries)


def _eval_selection(mk, sel, row):
    hg, ag = float(row["FTHG"]), float(row["FTAG"])
    tot_g = hg + ag
    ht_hg = float(row["HTHG"]) if pd.notna(row["HTHG"]) else None
    ht_ag = float(row["HTAG"]) if pd.notna(row["HTAG"]) else None

    if mk == "1X2":
        res = "1" if hg > ag else ("2" if ag > hg else "X")
        return res == sel
    if mk == "DC":
        if sel == "1X":
            return hg >= ag
        if sel == "X2":
            return ag >= hg
        if sel == "12":
            return hg != ag
    if mk == "BTTS":
        both = (hg > 0) and (ag > 0)
        return both if sel == "Yes" else (not both)
    if mk == "GOALS":
        parts = sel.split()
        val = float(parts[1])
        return tot_g > val if parts[0] == "Over" else tot_g < val
    if mk == "HT_1X2" and ht_hg is not None and ht_ag is not None:
        res = "1 (1°T)" if ht_hg > ht_ag else ("2 (1°T)" if ht_ag > ht_hg else "X (1°T)")
        return res == sel
    if mk == "HT_GOALS" and ht_hg is not None and ht_ag is not None:
        parts = sel.split()
        val = float(parts[1])
        return (ht_hg + ht_ag) > val if parts[0] == "Over" else (ht_hg + ht_ag) < val
    if mk == "CORNERS" and pd.notna(row["HC"]) and pd.notna(row["AC"]):
        tot_c = float(row["HC"]) + float(row["AC"])
        parts = sel.split()
        val = float(parts[1])
        return tot_c > val if parts[0] == "Over" else tot_c < val
    if mk == "CARDS" and pd.notna(row["HY"]) and pd.notna(row["AY"]):
        tot_k = float(row["HY"]) + float(row["AY"]) + float(row.get("HR") or 0) + float(row.get("AR") or 0)
        parts = sel.split()
        val = float(parts[1])
        return tot_k > val if parts[0] == "Over" else tot_k < val
    if mk == "SHOTS" and pd.notna(row["HS"]) and pd.notna(row["AS"]):
        tot_s = float(row["HS"]) + float(row["AS"])
        parts = sel.split()
        val = float(parts[1])
        return tot_s > val if parts[0] == "Over" else tot_s < val
    if mk == "SOT" and pd.notna(row["HST"]) and pd.notna(row["AST"]):
        tot_st = float(row["HST"]) + float(row["AST"])
        parts = sel.split()
        val = float(parts[1])
        return tot_st > val if parts[0] == "Over" else tot_st < val
    if mk == "FOULS" and pd.notna(row["HF"]) and pd.notna(row["AF"]):
        tot_f = float(row["HF"]) + float(row["AF"])
        parts = sel.split()
        val = float(parts[1])
        return tot_f > val if parts[0] == "Over" else tot_f < val
    return None


def verify_all_pending():
    entries = load_entries()
    if not entries:
        return 0
    hist_cache = {}
    updated = 0
    for e in entries:
        if e.get("stato") != "IN ATTESA":
            continue
        fd = e.get("fd_code", "I1")
        if fd not in hist_cache:
            try:
                hist_cache[fd] = data.load_history(fd, n_seasons=1, force_refresh=True)
            except Exception:
                hist_cache[fd] = pd.DataFrame()
        df_h = hist_cache[fd]
        if df_h.empty:
            continue

        saved_dt = pd.to_datetime(e["data_salvataggio"][:10]) - pd.Timedelta(days=1)
        recent = df_h[df_h["Date"] >= saved_dt]
        if recent.empty:
            continue

        outcomes = []
        for ev in e.get("eventi", []):
            partita = ev.get("Partita", "")
            if " - " not in partita:
                outcomes.append(None)
                continue
            h_name, a_name = partita.split(" - ", 1)
            m = recent[(recent["HomeTeam"] == h_name) & (recent["AwayTeam"] == a_name)]
            if m.empty:
                outcomes.append(None)
            else:
                row = m.iloc[-1]
                res = _eval_selection(ev["Mercato"], ev["Selezione"], row)
                ev["risultato_reale"] = f"{int(row['FTHG'])}-{int(row['FTAG'])}"
                outcomes.append(res)

        if any(o is False for o in outcomes):
            e["stato"] = "PERSA"
            e["profitto_eur"] = round(-e["puntata_eur"], 2)
            updated += 1
        elif outcomes and all(o is True for o in outcomes):
            e["stato"] = "VINTA"
            e["profitto_eur"] = round(e["puntata_eur"] * (e["quota_totale"] - 1.0), 2)
            updated += 1

    if updated > 0:
        save_entries(entries)
    return updated
