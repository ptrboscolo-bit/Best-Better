"""Livello dati multilega: storico (football-data.co.uk), quote reali (The Odds API) e Radar Dropping Odds."""
import difflib, hashlib, io, json, os, re, time, unicodedata
from datetime import date

import pandas as pd
import requests

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
os.makedirs(CACHE, exist_ok=True)
OPENING_ODDS_FILE = os.path.join(CACHE, "opening_odds_snapshot.json")
ODDS = "https://api.the-odds-api.com/v4"

LEAGUES = {
    "🇮🇹 Serie A": {"fd": "I1", "odds": "soccer_italy_serie_a", "af_id": 135},
    "🇮🇹 Serie B": {"fd": "I2", "odds": "soccer_italy_serie_b", "af_id": 136},
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": {"fd": "E0", "odds": "soccer_epl", "af_id": 39},
    "🇪🇸 La Liga": {"fd": "SP1", "odds": "soccer_spain_la_liga", "af_id": 140},
    "🇩🇪 Bundesliga": {"fd": "D1", "odds": "soccer_germany_bundesliga", "af_id": 78},
    "🇫🇷 Ligue 1": {"fd": "F1", "odds": "soccer_france_ligue_one", "af_id": 61},
}

MARKETS_FULL = "h2h,totals,btts,double_chance,h2h_h1,totals_h1,alternate_totals_corners,alternate_totals_cards"
MARKETS_MED = "h2h,totals,btts,double_chance"
MARKETS_BASIC = "h2h,totals,btts"

NUM = [
    "FTHG", "FTAG", "HTHG", "HTAG",
    "HS", "AS", "HST", "AST",
    "HF", "AF", "HC", "AC",
    "HY", "AY", "HR", "AR",
]


def _get(url, params=None, ttl=3600, as_json=False, headers=None, nocache=None, force_refresh=False):
    key = hashlib.md5((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    path = os.path.join(CACHE, key)
    if not force_refresh and os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl:
        with open(path, "rb") as f:
            raw = f.read()
    else:
        r = requests.get(url, params=params, timeout=30, headers={"User-Agent": "Mozilla/5.0", **(headers or {})})
        r.raise_for_status()
        raw = r.content
        if not (nocache and nocache(json.loads(raw))):
            with open(path, "wb") as f:
                f.write(raw)
    return json.loads(raw) if as_json else raw


def season_codes(n=3, today=None):
    today = today or date.today()
    start = today.year if today.month >= 7 else today.year - 1
    return [f"{(start - i) % 100:02d}{(start - i + 1) % 100:02d}" for i in range(n)]


def load_history(fd_code="I1", n_seasons=3, force_refresh=False):
    frames = []
    for code in season_codes(n_seasons):
        try:
            raw = _get(f"https://www.football-data.co.uk/mmz4281/{code}/{fd_code}.csv",
                       ttl=6 * 3600, force_refresh=force_refresh)
        except Exception:
            continue
        df = pd.read_csv(io.BytesIO(raw), encoding="latin-1")
        for c in NUM + ["Referee", "Date", "HomeTeam", "AwayTeam"]:
            if c not in df:
                df[c] = None
        df = df[["Date", "HomeTeam", "AwayTeam", "Referee"] + NUM].copy()
        for c in NUM:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed", errors="coerce")
        df["season"] = code
        frames.append(df.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]))
    if not frames:
        raise RuntimeError(f"Impossibile scaricare lo storico ({fd_code}) da football-data.co.uk")
    return pd.concat(frames).sort_values("Date").reset_index(drop=True)


ALIASES = {
    "inter milan": "inter", "internazionale": "inter", "hellas verona": "verona",
    "manchester united": "man united", "manchester city": "man city",
    "tottenham hotspur": "tottenham", "wolverhampton wanderers": "wolves",
    "newcastle united": "newcastle", "west ham united": "west ham",
    "nottingham forest": "nott'm forest", "brighton and hove albion": "brighton",
    "atletico madrid": "ath madrid", "athletic bilbao": "ath bilbao",
    "real betis": "betis", "real sociedad": "sociedad", "celta vigo": "celta",
    "bayern munich": "bayern munich", "borussia dortmund": "dortmund",
    "borussia monchengladbach": "m'gladbach", "bayer leverkusen": "leverkusen",
    "rb leipzig": "rb leipzig", "eintracht frankfurt": "ein frankfurt",
    "paris saint germain": "paris sg", "olympique marseille": "marseille",
    "olympique lyonnais": "lyon", "as monaco": "monaco",
}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r" (fc|ac|as|ss|ssc|us|acf|bc|sv|vfb|vfl|tsg|fsv|rc|rcd|ud|sd|cd|cf|ogc|osc|aj|calcio|\d{4}) ", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def match_team(name, known):
    n = norm(name)
    n = ALIASES.get(n, n)
    kn = {norm(k): k for k in known}
    if n in kn:
        return kn[n]
    subs = [k for k in kn if k and (k in n or n in k)]
    if subs:
        return kn[max(subs, key=len)]
    m = difflib.get_close_matches(n, list(kn), n=1, cutoff=0.58)
    return kn[m[0]] if m else None


def upcoming_events(key, sport="soccer_italy_serie_a"):
    ev = _get(f"{ODDS}/sports/{sport}/events", {"apiKey": key}, ttl=900, as_json=True)
    now = pd.Timestamp.now(tz="UTC")
    return sorted((e for e in ev if pd.Timestamp(e["commence_time"]) > now),
                  key=lambda e: e["commence_time"])[:20]


def event_odds(key, event_id, sport="soccer_italy_serie_a", regions="eu", force_refresh=False):
    last = None
    for mk in (MARKETS_FULL, MARKETS_MED, MARKETS_BASIC):
        try:
            return _get(f"{ODDS}/sports/{sport}/events/{event_id}/odds",
                        {"apiKey": key, "regions": regions, "markets": mk, "oddsFormat": "decimal"},
                        ttl=600, as_json=True, force_refresh=force_refresh)
        except requests.HTTPError as e:
            last = e
    raise last


def _load_opening_snap():
    if not os.path.exists(OPENING_ODDS_FILE):
        return {}
    try:
        with open(OPENING_ODDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_opening_snap(snap):
    try:
        with open(OPENING_ODDS_FILE, "w", encoding="utf-8") as f:
            json.dump(snap, f)
    except Exception:
        pass


def _std(key, o, home, away):
    n, pt = o["name"], o.get("point")
    if key in ("h2h", "h2h_3_way"):
        return "1X2", None, "1" if n == home else "2" if n == away else "X"
    if key == "h2h_h1":
        sel = "1 (1°T)" if n == home else "2 (1°T)" if n == away else "X (1°T)"
        return "HT_1X2", None, sel
    if key == "btts":
        return "BTTS", None, n.title()
    if key == "double_chance":
        low = n.lower().replace(home.lower(), "home").replace(away.lower(), "away")
        d = "draw" in low
        if d and "home" in low:
            return "DC", None, "1X"
        if d and "away" in low:
            return "DC", None, "X2"
        if "home" in low and "away" in low:
            return "DC", None, "12"
        return None
    if key == "totals_h1" and pt is not None:
        return "HT_GOALS", pt, f"{n.title()} {pt} (1°T)"
    mk = {"totals": "GOALS", "alternate_totals": "GOALS",
          "alternate_totals_corners": "CORNERS", "alternate_totals_cards": "CARDS"}.get(key)
    if mk and pt is not None:
        return mk, pt, f"{n.title()} {pt}"
    return None


def parse_odds(ev):
    home, away = ev["home_team"], ev["away_team"]
    ev_id = str(ev.get("id", f"{home}_{away}"))
    groups = {}
    for bk in ev.get("bookmakers", []):
        for mk in bk.get("markets", []):
            for o in mk.get("outcomes", []):
                m = _std(mk["key"], o, home, away)
                if m:
                    groups.setdefault(m[:2], {}).setdefault(bk["title"], {})[m[2]] = o["price"]

    snap = _load_opening_snap()
    ev_snap = snap.setdefault(ev_id, {})
    snap_changed = False

    out = {}
    for (market, _line), books in groups.items():
        sels = {s for b in books.values() for s in b}
        probs = {s: [] for s in sels}
        for b in books.values():
            if market != "DC" and len(b) >= 2 and all(s in b for s in sels):
                tot = sum(1 / p for p in b.values())
                for s, p in b.items():
                    probs[s].append((1 / p) / tot)
        for s in sels:
            best, name = max((b[s], bn) for bn, b in books.items() if s in b)
            s_key = f"{market}|{s}"
            if s_key not in ev_snap:
                ev_snap[s_key] = best
                snap_changed = True
            open_q = ev_snap[s_key]
            drop_pct = ((best - open_q) / open_q) * 100 if open_q > 0 else 0.0
            out[(market, s)] = {
                "best": best,
                "open": open_q,
                "drop_pct": drop_pct,
                "book": name,
                "n": sum(s in b for b in books.values()),
                "p_mkt": sum(probs[s]) / len(probs[s]) if probs[s] else None,
            }
    if snap_changed:
        _save_opening_snap(snap)

    if all(("1X2", s) in out and out[("1X2", s)]["p_mkt"] is not None for s in "1X2"):
        p = {s: out[("1X2", s)]["p_mkt"] for s in "1X2"}
        for sel, ps in (("1X", p["1"] + p["X"]), ("X2", p["X"] + p["2"]), ("12", p["1"] + p["2"])):
            if ("DC", sel) in out:
                out[("DC", sel)]["p_mkt"] = ps
    return out
