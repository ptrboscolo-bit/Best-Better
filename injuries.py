"""Assenze e formazioni ufficiali da API-Football -> aggiustamenti automatici."""
import data

AF = "https://v3.football.api-sports.io"
CAP = 0.15
STARTER = 0.5


def _af(key, path, params, ttl, force_refresh=False):
    r = data._get(f"{AF}/{path}", params, ttl=ttl, as_json=True, headers={"x-apisports-key": key},
                  nocache=lambda j: bool(j.get("errors")), force_refresh=force_refresh)
    if r.get("errors"):
        raise RuntimeError(str(r["errors"]))
    return r


def squad(key, team_id, season, league_id):
    players, page = [], 1
    while page <= 3:
        r = _af(key, "players", {"team": team_id, "league": league_id, "season": season, "page": page}, 24 * 3600)
        for it in r["response"]:
            s = (it.get("statistics") or [{}])[0]
            g, gl = s.get("games") or {}, s.get("goals") or {}
            players.append({"id": it["player"]["id"], "name": it["player"]["name"], "pos": g.get("position"),
                            "min": g.get("minutes") or 0, "g": gl.get("total") or 0, "a": gl.get("assists") or 0})
        if page >= (r.get("paging") or {}).get("total", 1):
            break
        page += 1
    return players


def impact(players, out):
    possible = max([p["min"] for p in players] + [90])
    prod = sum(p["g"] + 0.6 * p["a"] for p in players) or 1
    att = dfn = 0.0
    det = []
    for p in players:
        w = out.get(p["id"])
        if not w:
            continue
        a = 0.5 * w * (p["g"] + 0.6 * p["a"]) / prod
        d = w * {"Goalkeeper": 0.06, "Defender": 0.03}.get(p["pos"], 0.0) if p["min"] / possible >= STARTER else 0.0
        if a >= 0.01 or d:
            att += a
            dfn += d
            tag = {1: "assente", 0.5: "in dubbio"}.get(w, "fuori dall'XI")
            det.append(f"{p['name']} ({p['pos']}, {tag}): attacco -{a * 100:.0f}%, gol subiti +{d * 100:.0f}%")
    if att > CAP or dfn > CAP:
        det.append(f"tetto di +/-{CAP * 100:.0f}% applicato")
    return 1 - min(att, CAP), 1 + min(dfn, CAP), det


def run(key, home, away, known, league_id=135, force_refresh=False):
    season = int(data.season_codes(1)[0][:2]) + 2000
    fx = _af(key, "fixtures", {"league": league_id, "season": season, "next": 20}, 1800, force_refresh)["response"]
    f = next((x for x in fx if data.match_team(x["teams"]["home"]["name"], known) == home
              and data.match_team(x["teams"]["away"]["name"], known) == away), None)
    if not f:
        raise RuntimeError("partita non trovata nel calendario di API-Football")
    fid = f["fixture"]["id"]
    ids = {home: f["teams"]["home"]["id"], away: f["teams"]["away"]["id"]}
    inj = _af(key, "injuries", {"fixture": fid}, 1800, force_refresh)["response"]
    lin = _af(key, "fixtures/lineups", {"fixture": fid}, 300, force_refresh)["response"]
    xi = {l["team"]["id"]: {p["player"]["id"] for p in l.get("startXI", [])} for l in lin}
    res, det = {}, []
    for team, tid in ids.items():
        sq = squad(key, tid, season, league_id)
        out = {i["player"]["id"]: (0.5 if i["player"].get("type") == "Questionable" else 1.0)
               for i in inj if i["team"]["id"] == tid}
        if xi.get(tid):
            possible = max([p["min"] for p in sq] + [90])
            for p in sq:
                if p["min"] / possible >= STARTER and p["id"] not in xi[tid]:
                    out.setdefault(p["id"], 0.7)
        att, dfn, d = impact(sq, out)
        res[team] = (att, dfn)
        det += [f"{team}: {x}" for x in d]
    return {"adj": {"att_h": res[home][0], "dfn_h": res[home][1], "att_a": res[away][0], "dfn_a": res[away][1]},
            "details": det, "lineups": bool(lin)}
