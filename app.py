import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import agents, data, journal

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)


def get_secret(key_name, default=""):
    val = os.getenv(key_name, "")
    if val:
        return val
    try:
        return str(st.secrets.get(key_name, default))
    except Exception:
        return default


st.set_page_config(
    page_title="EuroFootball Pro · Broadcast & Analytics Studio",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 3rem !important;
    max-width: 1420px;
}

.hero-box {
    background: linear-gradient(135deg, #0B1120 0%, #111827 55%, #064E3B 100%);
    border: 1px solid rgba(0, 230, 118, 0.28);
    border-radius: 16px;
    padding: 18px 24px;
    margin-bottom: 16px;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.45);
}
.hero-title {
    font-size: 1.65rem;
    font-weight: 900;
    color: #FFFFFF;
    margin: 0 0 4px 0;
    letter-spacing: -0.02em;
}
.hero-sub {
    font-size: 0.9rem;
    color: #94A3B8;
    margin: 0;
}
.status-row {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 12px;
}
.pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.77rem;
    font-weight: 600;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.12);
}
.pill-ok { color: #00E676; border-color: rgba(0, 230, 118, 0.35); }
.pill-warn { color: #FBBF24; border-color: rgba(251, 191, 36, 0.35); }
.pill-off { color: #F87171; border-color: rgba(248, 113, 113, 0.35); }

.match-center {
    background: radial-gradient(circle at top center, #1E293B 0%, #0F172A 75%);
    border: 1px solid #334155;
    border-radius: 18px;
    padding: 22px 28px;
    margin: 12px 0 18px 0;
    box-shadow: 0 14px 32px rgba(0,0,0,0.45);
}
.mc-top-meta {
    text-align: center;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
    margin-bottom: 14px;
}
.mc-teams-grid {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 20px;
}
.mc-team-box {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
}
.mc-crest {
    width: 58px;
    height: 58px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.35rem;
    font-weight: 900;
    color: #090D16;
    margin-bottom: 8px;
    box-shadow: 0 6px 16px rgba(0,0,0,0.4);
}
.mc-team-name {
    font-size: 1.35rem;
    font-weight: 800;
    color: #F8FAFC;
    margin-bottom: 6px;
}
.mc-xg-box {
    text-align: center;
    background: rgba(9, 13, 22, 0.7);
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 12px 22px;
}
.mc-xg-val {
    font-size: 1.9rem;
    font-weight: 900;
    color: #00E676;
    letter-spacing: 0.03em;
}
.mc-xg-lbl {
    font-size: 0.72rem;
    color: #94A3B8;
    text-transform: uppercase;
    font-weight: 700;
}
.form-dots {
    display: inline-flex;
    gap: 5px;
    margin-top: 4px;
}
.f-dot {
    width: 22px;
    height: 22px;
    border-radius: 6px;
    font-size: 0.72rem;
    font-weight: 800;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #090D16;
}
.f-V { background: #00E676; }
.f-N { background: #FBBF24; }
.f-P { background: #F87171; color: #FFF; }

.prob-bar-wrap {
    margin-top: 18px;
}
.prob-bar-labels {
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    font-weight: 700;
    margin-bottom: 6px;
    color: #E2E8F0;
}
.prob-bar-track {
    display: flex;
    height: 12px;
    border-radius: 999px;
    overflow: hidden;
    background: #1E293B;
}

.kpi-card {
    background: #111827;
    border: 1px solid #1F2937;
    border-radius: 14px;
    padding: 14px 14px;
    text-align: center;
    transition: transform 0.15s ease, border-color 0.15s ease;
}
.kpi-card:hover {
    border-color: #00E676;
    transform: translateY(-2px);
}
.kpi-label {
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #94A3B8;
    font-weight: 700;
    margin-bottom: 4px;
}
.kpi-value {
    font-size: 1.55rem;
    font-weight: 800;
    color: #F8FAFC;
    line-height: 1.15;
}
.kpi-sub {
    font-size: 0.76rem;
    color: #00E676;
    margin-top: 4px;
    font-weight: 600;
}

.receipt-card {
    background: #111827;
    border: 1px solid #334155;
    border-top: 4px solid #00E676;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 12px;
    box-shadow: 0 10px 24px rgba(0,0,0,0.35);
}
.receipt-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px dashed #334155;
    padding-bottom: 12px;
    margin-bottom: 12px;
    flex-wrap: wrap;
    gap: 10px;
}
.receipt-leg {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 9px 12px;
    background: rgba(15, 23, 42, 0.75);
    border: 1px solid #1E293B;
    border-radius: 10px;
    margin-bottom: 8px;
}
.receipt-leg-odd {
    background: rgba(0, 230, 118, 0.15);
    color: #00E676;
    border: 1px solid rgba(0, 230, 118, 0.35);
    font-weight: 800;
    padding: 4px 10px;
    border-radius: 8px;
    font-size: 0.92rem;
}
.receipt-footer {
    border-top: 1px dashed #334155;
    padding-top: 12px;
    margin-top: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background-color: #111827;
    padding: 6px;
    border-radius: 12px;
    border: 1px solid #1F2937;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 600;
    color: #94A3B8;
}
.stTabs [aria-selected="true"] {
    background-color: #00E676 !important;
    color: #090D16 !important;
    font-weight: 800 !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #00E676 0%, #00C853 100%);
    color: #090D16;
    font-weight: 800;
    border: none;
    border-radius: 10px;
    padding: 0.6rem 1.1rem;
    box-shadow: 0 4px 14px rgba(0, 230, 118, 0.25);
}
</style>
""", unsafe_allow_html=True)


def salva_chiavi_env(odds_k, af_k, ant_k):
    righe = [
        f"ODDS_API_KEY={odds_k.strip()}",
        f"API_FOOTBALL_KEY={af_k.strip()}",
        f"ANTHROPIC_API_KEY={ant_k.strip()}",
        f"CLAUDE_MODEL={os.getenv('CLAUDE_MODEL', 'claude-sonnet-5-5')}",
    ]
    ENV_PATH.write_text("\n".join(righe) + "\n", encoding="utf-8")
    os.environ["ODDS_API_KEY"] = odds_k.strip()
    os.environ["API_FOOTBALL_KEY"] = af_k.strip()
    os.environ["ANTHROPIC_API_KEY"] = ant_k.strip()


def messaggio_errore_chiaro(err):
    msg = str(err).lower()
    if "401" in msg or "unauthorized" in msg or "invalid" in msg or "api key" in msg:
        return "Chiave API non valida o scaduta. Controlla di averla copiata senza spazi."
    if "429" in msg or "quota" in msg or "limit" in msg or "usage" in msg:
        return "Crediti API esauriti per questo mese o limite giornaliero raggiunto."
    if "404" in msg or "not found" in msg:
        return "Dati o partita non ancora disponibili presso il fornitore."
    if "timeout" in msg or "connection" in msg or "resolve" in msg:
        return "Problema di connessione a Internet o server momentaneamente lento. Riprova tra poco."
    return f"Errore tecnico: {err}"


def render_form_dots(form_str):
    if not form_str:
        return "<span style='color:#64748B;font-size:0.78rem;'>N/D</span>"
    dots = "".join(f'<span class="f-dot f-{ch}">{ch}</span>' for ch in form_str)
    return f'<div class="form-dots">{dots}</div>'


def team_initials(name):
    parts = [p for p in str(name).split() if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return str(name)[:3].upper()


@st.cache_resource(ttl=6 * 3600, show_spinner="Caricamento database storico campionato...")
def load_league_hist(fd_code):
    return data.load_history(fd_code, 3)


@st.cache_resource(ttl=6 * 3600)
def get_stats(fd_code, prev_w):
    h = load_league_hist(fd_code)
    return agents.Stats(h, prev_w=prev_w)


@st.cache_data(ttl=900, show_spinner=False)
def events(key, sport):
    return data.upcoming_events(key, sport=sport)


with st.sidebar:
    st.markdown("### 🏆 Campionato")
    league_name = st.selectbox("Seleziona Lega", list(data.LEAGUES.keys()), index=0)
    league_cfg = data.LEAGUES[league_name]

    st.markdown("### 🔑 Connessioni API")
    odds_key = st.text_input(
        "The Odds API (Quote & Calendario)",
        value=get_secret("ODDS_API_KEY", ""),
        type="password",
        placeholder="Incolla qui la chiave...",
    )
    af_key = st.text_input(
        "API-Football (Formazioni & Infortuni)",
        value=get_secret("API_FOOTBALL_KEY", ""),
        type="password",
        placeholder="Opzionale...",
    )
    ant_key = st.text_input(
        "Anthropic Claude (Scout AI)",
        value=get_secret("ANTHROPIC_API_KEY", ""),
        type="password",
        placeholder="Opzionale...",
    )
    if st.button("💾 Salva chiavi nel PC", use_container_width=True):
        salva_chiavi_env(odds_key, af_key, ant_key)
        st.success("Chiavi salvate correttamente!")

    has_llm = bool(ant_key.strip())
    use_llm = st.toggle("Abilita Scout Web + Commento AI", value=has_llm, disabled=not has_llm)

    with st.expander("⚙️ Parametri Avanzati Modello", expanded=False):
        prev_w = st.slider("Peso stagioni passate (%)", 0, 100, 50, 5) / 100
        w_model = st.slider("Fiducia Modello vs Bookmaker (%)", 0, 100, 40, 5) / 100
        min_edge = st.slider("Edge minimo Value Bet (%)", 0, 15, 3, 1) / 100
        min_odds = st.number_input("Quota minima singola", 1.05, 5.0, 1.25, 0.05)

    with st.expander("💰 Gestione Budget (Bankroll)", expanded=False):
        bankroll = st.number_input("Budget iniziale (€)", 10, 1_000_000, 500, 50)
        kelly = st.slider("Prudenza puntata (Kelly)", 0.05, 0.5, 0.25, 0.05)
        cap = st.slider("Puntata massima singola (%)", 0.5, 5.0, 2.0, 0.5) / 100

try:
    hist = load_league_hist(league_cfg["fd"])
except Exception as e:
    st.error(f"Impossibile caricare lo storico per {league_name}. {messaggio_errore_chiaro(e)}")
    st.stop()

cur = hist[hist.season == hist.season.iloc[-1]]
teams = sorted(set(cur.HomeTeam) | set(cur.AwayTeam))
stats = get_stats(league_cfg["fd"], prev_w)

p1_cls = "pill-ok" if odds_key.strip() else "pill-off"
p1_txt = "🟢 Quote & Radar Flussi Attivi" if odds_key.strip() else "🔴 Chiave Quote Mancante"

p2_cls = "pill-ok" if af_key.strip() else "pill-warn"
p2_txt = "🟢 Formazioni Live" if af_key.strip() else "🟡 Infortuni Manuali"

p3_cls = "pill-ok" if has_llm else "pill-warn"
p3_txt = "🟢 Scout AI Attivo" if has_llm else "🟡 Scout AI Off"

st.markdown(f"""
<div class="hero-box">
    <div class="hero-title">⚽ EUROFOOTBALL PRO · {league_name.upper()}</div>
    <p class="hero-sub">Match Center Broadcast, Heatmap Risultati Esatti, Radar Dropping Odds, Schedine & Sistemi con Copertura e Diario Equity Curve.</p>
    <div class="status-row">
        <span class="pill pill-ok">🏆 {league_name}</span>
        <span class="pill {p1_cls}">{p1_txt}</span>
        <span class="pill {p2_cls}">{p2_txt}</span>
        <span class="pill {p3_cls}">{p3_txt}</span>
    </div>
</div>
""", unsafe_allow_html=True)

ev, evs = None, []
if odds_key.strip():
    try:
        evs = events(odds_key.strip(), league_cfg["odds"])
    except Exception as e:
        st.warning(f"Calendario non scaricato: {messaggio_errore_chiaro(e)}")

NOMI_MERCATI = {
    "1X2": "Esito Finale (1X2)",
    "DC": "Doppia Chance",
    "GOALS": "Under / Over Gol",
    "BTTS": "Goal / No Goal",
    "HT_1X2": "Esito 1° Tempo",
    "HT_GOALS": "Under / Over 1° Tempo",
    "CORNERS": "Under / Over Corner",
    "CARDS": "Under / Over Cartellini",
    "SHOTS": "Under / Over Tiri Totali",
    "SOT": "Under / Over Tiri in Porta",
    "FOULS": "Under / Over Falli Totali",
}

NOMI_SELEZIONI = {
    "Yes": "Goal (Entrambe segnano)",
    "No": "No Goal (Almeno una non segna)",
}


def formatta_semaforo_confidenza(val):
    return {"Alta": "🟢 Alta", "Media": "🟡 Media", "Bassa": "🔴 Bassa"}.get(val, "—")


def colora_edge(val):
    if pd.isna(val):
        return ""
    if val >= min_edge * 100:
        return "background-color: rgba(0, 230, 118, 0.22); color: #00E676; font-weight: bold;"
    if val >= 0:
        return "background-color: rgba(251, 191, 36, 0.18); color: #FBBF24;"
    return "background-color: rgba(248, 113, 113, 0.15); color: #F87171;"


def show_table(df):
    if df.empty:
        st.info("Nessun pronostico trovato con i filtri attuali.")
        return
    cols = [c for c in ["Partita", "Mercato", "Selezione", "Quota", "Var_Quota", "Book", "P_modello", "P_mercato", "P_finale",
                        "Edge", "Stake", "Confidenza"] if c in df.columns]
    d = df[cols].copy()
    d["Mercato"] = d["Mercato"].map(lambda x: NOMI_MERCATI.get(x, x))
    d["Selezione"] = d["Selezione"].map(lambda x: NOMI_SELEZIONI.get(x, x))
    d["Confidenza"] = d["Confidenza"].map(formatta_semaforo_confidenza)
    for c in ("P_modello", "P_mercato", "P_finale", "Edge"):
        d[c] = d[c] * 100
    d["Stake €"] = d["Stake"] * bankroll / 100

    styler = d.style.map(colora_edge, subset=["Edge"])
    pct = lambda t: st.column_config.NumberColumn(t, format="%.0f%%")
    st.dataframe(styler, hide_index=True, use_container_width=True, column_config={
        "Book": st.column_config.TextColumn("Bookmaker"),
        "Quota": st.column_config.NumberColumn("Quota", format="%.2f"),
        "Var_Quota": st.column_config.NumberColumn("Var. Quota", format="%+.1f%%"),
        "P_modello": pct("Modello %"),
        "P_mercato": pct("Mercato %"),
        "P_finale": pct("Finale %"),
        "Edge": st.column_config.NumberColumn("Edge %", format="%+.1f%%"),
        "Stake": st.column_config.NumberColumn("Stake %", format="%.2f%%"),
        "Stake €": st.column_config.NumberColumn("Puntata €", format="%.2f €"),
    })


tab_singola, tab_giornata, tab_schedina, tab_diario, tab_backtest = st.tabs([
    "🔍 Match Center & Analisi",
    "🗓️ Turno & Radar Quote",
    "🎯 Generatore Schedine & Sistemi",
    "📒 Diario & Equity Curve",
    "🧪 Calibrazione & Backtest"
])

with tab_singola:
    with st.container(border=True):
        if evs:
            lab = [f"{e['home_team']} vs {e['away_team']}  ·  "
                   f"{pd.Timestamp(e['commence_time']).tz_convert('Europe/Rome'):%d/%m ore %H:%M}" for e in evs]
            ev = evs[st.selectbox("📅 Partita in calendario", range(len(evs)), format_func=lambda i: lab[i])]
        else:
            st.info("💡 Inserisci la chiave **The Odds API** a sinistra per scaricare partite e quote reali, oppure scegli le squadre a mano.")

        hg = data.match_team(ev["home_team"], teams) if ev else None
        ag = data.match_team(ev["away_team"], teams) if ev else None
        c1, c2, c3 = st.columns([2, 2, 2])
        home = c1.selectbox("Squadra di Casa", teams, index=teams.index(hg) if hg else 0)
        away = c2.selectbox("Squadra in Trasferta", teams, index=teams.index(ag) if ag else 1)
        refs = sorted(cur.Referee.dropna().unique())
        referee = c3.selectbox("Arbitro designato (opzionale)", ["— Non specificato —"] + refs)
        referee = None if referee == "— Non specificato —" else referee

        with st.expander("🩹 Aggiustamenti manuali per assenze o forma (±15%)"):
            a, b = st.columns(2)
            att_h = a.slider(f"Forza attacco {home} (%)", -15, 15, 0)
            dfn_h = a.slider(f"Fragilita' difesa {home} (%)", -15, 15, 0)
            att_a = b.slider(f"Forza attacco {away} (%)", -15, 15, 0)
            dfn_a = b.slider(f"Fragilita' difesa {away} (%)", -15, 15, 0)
        adj = {"att_h": 1 + att_h / 100, "dfn_h": 1 + dfn_h / 100, "att_a": 1 + att_a / 100, "dfn_a": 1 + dfn_a / 100}

        cfg = dict(
            odds_key=odds_key.strip(), af_key=af_key.strip(), use_llm=use_llm, w_model=w_model,
            min_edge=min_edge, min_odds=min_odds, kelly=kelly, cap=cap, referee=referee, adj=adj,
            league_name=league_name, odds_sport=league_cfg["odds"], af_league_id=league_cfg["af_id"]
        )

        col_btn1, col_btn2 = st.columns([3, 1])
        if home == away:
            st.error("⚠️ Seleziona due squadre diverse.")
        else:
            if col_btn1.button("🚀 Avvia Analisi Completa", type="primary", use_container_width=True):
                with st.spinner("Elaborazione statistica, matrice Poisson e confronto quote..."):
                    st.session_state.res = agents.run_team(stats, hist, home, away, ev, cfg, force_refresh_lineups=False)
            if col_btn2.button("🔄 Aggiorna Formazioni (45' prima)", use_container_width=True, disabled=not bool(af_key.strip())):
                with st.spinner("Scarico formazioni ufficiali live da API-Football..."):
                    st.session_state.res = agents.run_team(stats, hist, home, away, ev, cfg, force_refresh_lineups=True)

    res = st.session_state.get("res")
    if res:
        S, T, sc = res["stats"], res["table"], res["scout"]
        if res["err"]:
            st.warning(f"⚠️ Quote non scaricate ({messaggio_errore_chiaro(res['err'])}).")

        kickoff_str = "ORARIO DA DEFINIRE"
        if res.get("event") and res["event"].get("commence_time"):
            dt_it = pd.Timestamp(res["event"]["commence_time"]).tz_convert("Europe/Rome")
            kickoff_str = dt_it.strftime("%d/%m/%Y · ORE %H:%M")

        lineup_badge = "🟡 PROBABILI FORMAZIONI"
        if res.get("auto"):
            lineup_badge = "🟢 FORMAZIONI UFFICIALI CONFERMATE" if res["auto"]["lineups"] else "🟡 BOLLETTINO INFORTUNI LIVE"

        df_1x2_mc = T[T["Mercato"] == "1X2"].set_index("Selezione")
        p1_mc = float(df_1x2_mc.loc["1", "P_finale"]) * 100 if "1" in df_1x2_mc.index else 33.3
        px_mc = float(df_1x2_mc.loc["X", "P_finale"]) * 100 if "X" in df_1x2_mc.index else 33.3
        p2_mc = float(df_1x2_mc.loc["2", "P_finale"]) * 100 if "2" in df_1x2_mc.index else 33.4

        st.markdown(f"""
        <div class="match-center">
            <div class="mc-top-meta">{league_name} &nbsp;•&nbsp; {kickoff_str} &nbsp;•&nbsp; {lineup_badge}</div>
            <div class="mc-teams-grid">
                <div class="mc-team-box">
                    <div class="mc-crest" style="background: linear-gradient(135deg, #00E676, #059669);">{team_initials(res['home'])}</div>
                    <div class="mc-team-name">{res['home']}</div>
                    {render_form_dots(sc['form'].get(res['home'], ''))}
                </div>
                <div class="mc-xg-box">
                    <div class="mc-xg-lbl">Expected Goals (xG)</div>
                    <div class="mc-xg-val">{S['xg'][0]:.2f} &nbsp;-&nbsp; {S['xg'][1]:.2f}</div>
                    <div class="mc-xg-lbl" style="margin-top:4px;">1° Tempo: {S['ht_xg'][0]:.2f} - {S['ht_xg'][1]:.2f}</div>
                </div>
                <div class="mc-team-box">
                    <div class="mc-crest" style="background: linear-gradient(135deg, #38BDF8, #0284C7);">{team_initials(res['away'])}</div>
                    <div class="mc-team-name">{res['away']}</div>
                    {render_form_dots(sc['form'].get(res['away'], ''))}
                </div>
            </div>
            <div class="prob-bar-wrap">
                <div class="prob-bar-labels">
                    <span style="color:#00E676;">1 ({res['home']}): {p1_mc:.0f}%</span>
                    <span style="color:#FBBF24;">X (Pareggio): {px_mc:.0f}%</span>
                    <span style="color:#38BDF8;">2 ({res['away']}): {p2_mc:.0f}%</span>
                </div>
                <div class="prob-bar-track">
                    <div style="width:{p1_mc:.1f}%; background:#00E676;"></div>
                    <div style="width:{px_mc:.1f}%; background:#FBBF24;"></div>
                    <div style="width:{p2_mc:.1f}%; background:#38BDF8;"></div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.markdown(f'<div class="kpi-card"><div class="kpi-label">Gol {res["home"]}</div><div class="kpi-value">{S["xg"][0]:.2f}</div><div class="kpi-sub">1°T: {S["ht_xg"][0]:.2f}</div></div>', unsafe_allow_html=True)
        k2.markdown(f'<div class="kpi-card"><div class="kpi-label">Gol {res["away"]}</div><div class="kpi-value">{S["xg"][1]:.2f}</div><div class="kpi-sub">1°T: {S["ht_xg"][1]:.2f}</div></div>', unsafe_allow_html=True)
        k3.markdown(f'<div class="kpi-card"><div class="kpi-label">Tiri Totali</div><div class="kpi-value">{S["shots"]:.1f}</div><div class="kpi-sub">In porta: {S["sot"]:.1f}</div></div>', unsafe_allow_html=True)
        k4.markdown(f'<div class="kpi-card"><div class="kpi-label">Corner</div><div class="kpi-value">{S["corners"]:.1f}</div><div class="kpi-sub">{S["cs"][0]:.1f} + {S["cs"][1]:.1f}</div></div>', unsafe_allow_html=True)
        k5.markdown(f'<div class="kpi-card"><div class="kpi-label">Falli</div><div class="kpi-value">{S["fouls"]:.1f}</div><div class="kpi-sub">{S["fl"][0]:.1f} + {S["fl"][1]:.1f}</div></div>', unsafe_allow_html=True)
        k6.markdown(f'<div class="kpi-card"><div class="kpi-label">Cartellini</div><div class="kpi-value">{S["cards"]:.1f}</div><div class="kpi-sub">Arbitro x{S["ref_factor"]:.2f}</div></div>', unsafe_allow_html=True)

        st.write("")
        g_col1, g_col2 = st.columns([1.15, 1])
        with g_col1:
            with st.container(border=True):
                st.markdown(f"**🔥 Matrice Risultati Esatti (% Probabilita') · {res['home']} (righe) vs {res['away']} (colonne)**")
                mat = S.get("matrix")
                if mat:
                    mat_5 = [[round(mat[i][j] * 100, 1) for j in range(5)] for i in range(5)]
                    df_mat = pd.DataFrame(
                        mat_5,
                        index=[f"{res['home'][:10]} {i}" for i in range(5)],
                        columns=[f"{res['away'][:10]} {j}" for j in range(5)],
                    )
                    st.dataframe(
                        df_mat.style.background_gradient(cmap="Greens", axis=None).format("{:.1f}%"),
                        use_container_width=True,
                    )

        with g_col2:
            with st.container(border=True):
                st.markdown("**📊 Confronto Pressione & Pericolosita' Offensiva**")
                df_comp = pd.DataFrame({
                    "Metrica": ["Gol Attesi", "Gol 1°T", "Tiri in Porta", "Corner"],
                    res["home"]: [S["xg"][0], S["ht_xg"][0], S["sot_t"][0], S["cs"][0]],
                    res["away"]: [S["xg"][1], S["ht_xg"][1], S["sot_t"][1], S["cs"][1]],
                }).set_index("Metrica")
                st.bar_chart(df_comp, height=235, color=["#00E676", "#38BDF8"])

        sub1, sub2, sub3, sub4, sub5 = st.tabs([
            "🎯 Pronostici Solidi",
            "💎 Value Bet",
            "📋 Tutti i Mercati",
            "📊 Statistiche & Classifica",
            "📝 Report Agenti"
        ])

        with sub1:
            has_q = T.Quota.notna().any()
            top = T[(T.P_finale >= 0.58) & ((T.Quota >= min_odds) if has_q else True)].sort_values("P_finale", ascending=False).groupby("Mercato").head(3)
            show_table(top)
            if not top.empty and has_q:
                with st.expander("📒 Salva una singola di questa partita nel Diario"):
                    opz = [f"{NOMI_MERCATI.get(r.Mercato, r.Mercato)} · {NOMI_SELEZIONI.get(r.Selezione, r.Selezione)} @ {r.Quota:.2f} ({r.P_finale*100:.0f}%)" for r in top.itertuples()]
                    sel_idx = st.selectbox("Scegli pronostico da registrare:", range(len(opz)), format_func=lambda i: opz[i], key="sel_single_journal")
                    punt_s = st.number_input("Importo puntato (€):", 1.0, 10000.0, 10.0, 1.0, key="stake_single_journal")
                    if st.button("💾 Registra Singola nel Diario", key="btn_save_single"):
                        r_sel = top.iloc[sel_idx]
                        journal.add_bet(
                            league_name=league_name,
                            fd_code=league_cfg["fd"],
                            bet_type="Singola",
                            items=[{
                                "Partita": f"{res['home']} - {res['away']}",
                                "Mercato": r_sel["Mercato"],
                                "Selezione": r_sel["Selezione"],
                                "Quota": round(float(r_sel["Quota"]), 2),
                                "Book": r_sel["Book"],
                            }],
                            total_odds=float(r_sel["Quota"]),
                            stake_eur=punt_s,
                            est_prob=float(r_sel["P_finale"])
                        )
                        st.success("✅ Singola salvata nel Diario!")

        with sub2:
            val = T[T.Edge >= min_edge].sort_values("Edge", ascending=False)
            if val.empty:
                st.info("Nessuna quota supera la soglia di vantaggio impostata.")
            else:
                show_table(val)

        with sub3:
            filtro_mk = st.multiselect(
                "Filtra per mercato (vuoto = mostra tutti):",
                options=list(NOMI_MERCATI.keys()),
                format_func=lambda k: NOMI_MERCATI.get(k, k)
            )
            df_show = T[T["Mercato"].isin(filtro_mk)] if filtro_mk else T
            show_table(df_show)

        with sub4:
            st.write("**Medie stagionali complete**")
            tr = sc["trends"]
            st.dataframe(tr, hide_index=True, use_container_width=True, column_config={
                c: st.column_config.NumberColumn(format="%.1f") for c in tr.columns if c not in ("Squadra", "Partite")})
            st.write("**Incrocio statistico Casa vs Trasferta**")
            cr = S["cross"]
            st.dataframe(cr, hide_index=True, use_container_width=True, column_config={
                c: st.column_config.NumberColumn(format="%.2f") for c in cr.columns if c != "Statistica"})
            st.write(f"**Classifica {league_name}**")
            hl = lambda r: ["background-color: rgba(0, 230, 118, 0.18)"] * len(r) if r.Squadra in (res["home"], res["away"]) else [""] * len(r)
            st.dataframe(sc["table"].style.apply(hl, axis=1), use_container_width=True)
            st.write("**Ultimi scontri diretti**")
            st.dataframe(sc["h2h"], hide_index=True, use_container_width=True)
            if res["auto_err"]:
                st.warning(f"Assenze automatiche non disponibili: {messaggio_errore_chiaro(res['auto_err'])}")
            elif res["auto"]:
                st.write("**Assenze rilevate (API-Football)**")
                st.markdown("\n".join(f"- {d}" for d in res["auto"]["details"]) or "Nessuna assenza di rilievo.")
            if sc["notes"]:
                st.write("**Notizie dal web (Scout AI)**")
                st.write(sc["notes"])

        with sub5:
            with st.container(border=True):
                st.markdown(res["report"])

with tab_giornata:
    with st.container(border=True):
        st.subheader(f"🗓️ Analisi massiva del turno & Radar Flussi Quote · {league_name}")
        st.caption("Analizza tutto il turno in un clic, individua le quote in crollo (Dropping Odds) e carica le partite nel Generatore Schedine.")

        if not evs:
            st.warning("Inserisci la chiave **The Odds API** nella barra a sinistra per caricare le partite.")
        else:
            n_gare = st.slider("Numero di partite del calendario da analizzare:", 2, len(evs), min(10, len(evs)))
            if st.button("⚡ Analizza Tutto il Turno", type="primary", use_container_width=True):
                tabelle_giornata = []
                prog = st.progress(0, text="Analisi del turno in corso...")
                cfg_day = dict(
                    odds_key=odds_key.strip(), af_key=af_key.strip(), use_llm=False, w_model=w_model,
                    min_edge=min_edge, min_odds=min_odds, kelly=kelly, cap=cap, referee=None,
                    adj={"att_h": 1.0, "dfn_h": 1.0, "att_a": 1.0, "dfn_a": 1.0},
                    league_name=league_name, odds_sport=league_cfg["odds"], af_league_id=league_cfg["af_id"]
                )
                for idx, e in enumerate(evs[:n_gare]):
                    h_team = data.match_team(e["home_team"], teams)
                    a_team = data.match_team(e["away_team"], teams)
                    prog.progress((idx + 1) / n_gare, text=f"Analizzo {e['home_team']} - {e['away_team']} ({idx + 1}/{n_gare})...")
                    if h_team and a_team and h_team != a_team:
                        r = agents.run_team(stats, hist, h_team, a_team, e, cfg_day)
                        df_p = r["table"].copy()
                        df_p.insert(0, "Partita", f"{h_team} - {a_team}")
                        df_p.insert(1, "Lega", league_name)
                        df_p.insert(2, "FD_Code", league_cfg["fd"])
                        tabelle_giornata.append(df_p)
                prog.empty()
                if tabelle_giornata:
                    new_day = pd.concat(tabelle_giornata, ignore_index=True)
                    st.session_state.day_df = new_day
                    prev_multi = st.session_state.get("multi_league_df", pd.DataFrame())
                    if not prev_multi.empty:
                        prev_multi = prev_multi[prev_multi["Lega"] != league_name]
                    st.session_state.multi_league_df = pd.concat([prev_multi, new_day], ignore_index=True)
                    st.success(f"✅ Analizzate {len(tabelle_giornata)} partite di {league_name}!")

    day_df = st.session_state.get("day_df")
    if day_df is not None and not day_df.empty:
        c_d1, c_d2, c_d3 = st.tabs([
            "🏆 Top Pronostici del Turno",
            "💎 Migliori Value Bet del Turno",
            "📉 Radar Dropping Odds (Crollo Quote)"
        ])
        with c_d1:
            top_day = day_df[(day_df["P_finale"] >= 0.60) & (day_df["Quota"] >= min_odds)].sort_values("P_finale", ascending=False).head(20)
            show_table(top_day)
        with c_d2:
            val_day = day_df[day_df["Edge"] >= min_edge].sort_values("Edge", ascending=False).head(20)
            show_table(val_day)
        with c_d3:
            st.caption("Mostra gli esiti la cui quota e' scesa maggiormente rispetto alla prima rilevazione effettuata dall'app (segnale di forte flusso di puntate).")
            drops = day_df[day_df["Var_Quota"].notna() & (day_df["Var_Quota"] <= -2.0)].sort_values("Var_Quota", ascending=True).head(20)
            if drops.empty:
                st.info("Nessun crollo significativo registrato finora. Rilancia l'analisi tra qualche ora per monitorare il movimento delle quote rispetto all'apertura.")
            else:
                show_table(drops)

with tab_schedina:
    with st.container(border=True):
        st.subheader("🎯 Generatore AI Schedine & Sistemi ad Alta Affidabilita'")
        st.caption("Ricevute digitali ad alta affidabilita' con opzione Sistema con 1 errore tollerato e copia rapida con 1 clic.")

        col_q1, col_q2, col_q3, col_q4 = st.columns([1.6, 2.4, 1.4, 1.6])
        target_odds = col_q1.number_input("Quota totale desiderata", min_value=1.25, max_value=500.0, value=2.80, step=0.25)

        profilo_label = col_q2.selectbox(
            "Profilo di selezione AI",
            [
                "🛡️ Prudente (Esiti >= 64%, Conf. Alta/Media, mercati base)",
                "⚖️ Equilibrata (Esiti >= 56%, Conf. Alta/Media, tutti mercati)",
                "🔥 Ambiziosa (Esiti >= 48% per quote alte)"
            ]
        )
        profilo_code = "prudente" if profilo_label.startswith("🛡️") else ("equilibrato" if profilo_label.startswith("⚖️") else "ambizioso")
        puntata_schedina = col_q3.number_input("Puntata totale (€)", min_value=1.0, max_value=50000.0, value=10.0, step=1.0)
        modalita_gioco = col_q4.selectbox("Modalita' giocata", ["Multipla Secca", "Sistema (1 Errore Tollerato)"])

        pool_df = None
        multi_df = st.session_state.get("multi_league_df")
        day_df = st.session_state.get("day_df")
        res_single = st.session_state.get("res")

        opzioni_sorgente = []
        if multi_df is not None and not multi_df.empty and multi_df["Lega"].nunique() > 1:
            opzioni_sorgente.append(f"🌍 Tutti i campionati analizzati ({multi_df['Lega'].nunique()} leghe)")
        if day_df is not None and not day_df.empty:
            opzioni_sorgente.append(f"🏆 Tutto il turno di {league_name}")
        if res_single is not None:
            opzioni_sorgente.append(f"⚽ Solo {res_single['home']} - {res_single['away']}")

        if opzioni_sorgente:
            c_src, c_same = st.columns([3, 1])
            sorgente = c_src.radio("Base dati per la schedina:", opzioni_sorgente, horizontal=True)
            allow_same = c_same.checkbox("Max 2 esiti/gara", value=False)
            if sorgente.startswith("🌍"):
                pool_df = multi_df.copy()
            elif sorgente.startswith("🏆"):
                pool_df = day_df.copy()
            else:
                pool_df = res_single["table"].copy()
                pool_df.insert(0, "Partita", f"{res_single['home']} - {res_single['away']}")
                pool_df.insert(1, "Lega", league_name)
                pool_df.insert(2, "FD_Code", league_cfg["fd"])

        if pool_df is None or pool_df.empty:
            st.warning("⚠️ Prima avvia un'analisi nella scheda **Match Center & Analisi** oppure **Turno & Radar Quote**.")
        elif not pool_df["Quota"].notna().any():
            st.warning("⚠️ Serve inserire la chiave **The Odds API** a sinistra per scaricare le quote reali.")
        else:
            if st.button("🤖 Genera Schedine Selezionate AI", type="primary", use_container_width=True):
                with st.spinner("Costruzione ricevute ottimali in corso..."):
                    st.session_state.generated_combos = agents.build_smart_combos(
                        pool_df,
                        target_odds=target_odds,
                        profile=profilo_code,
                        allow_same_match=allow_same
                    )

            combos = st.session_state.get("generated_combos")
            if combos is not None:
                if not combos:
                    st.warning("Nessuna schedina raggiunge questa quota con i criteri del profilo scelto. Prova a passare al profilo **Equilibrata**, ad analizzare piu' partite o ad abbassare la quota.")
                else:
                    st.success(f"✨ Generate **{len(combos)}** proposte ottimali:")
                    for idx, cb in enumerate(combos, 1):
                        is_sys = (modalita_gioco == "Sistema (1 Errore Tollerato)") and (cb["n_eventi"] >= 3)
                        if is_sys:
                            min_w, max_w, n_col = agents.compute_system_payouts(cb["items"], puntata_schedina)
                            header_badge = f"SISTEMA {cb['n_eventi']-1}/{cb['n_eventi']} ({n_col} COLONNE)"
                            payout_html = f"Vincita con 1 errore: <b>{min_w:.2f} €</b> &nbsp;|&nbsp; En-plein: <b style='color:#00E676'>{max_w:.2f} €</b>"
                        else:
                            vincita_pot = puntata_schedina * cb["quota_totale"]
                            header_badge = "SINGOLA" if cb["n_eventi"] == 1 else f"MULTIPLA {cb['n_eventi']} EVENTI"
                            payout_html = f"Quota Totale: <b style='color:#00E676; font-size:1.25rem;'>{cb['quota_totale']:.2f}</b> &nbsp;|&nbsp; Vincita Pot.: <b style='color:#00E676; font-size:1.2rem;'>{vincita_pot:.2f} €</b>"

                        legs_html = ""
                        testo_copia = [f"⚽ SCHEDINA AI #{idx} · {header_badge}"]
                        for it in cb["items"]:
                            mk_it = NOMI_MERCATI.get(it["Mercato"], it["Mercato"])
                            sel_it = NOMI_SELEZIONI.get(it["Selezione"], it["Selezione"])
                            lg_it = it.get("Lega", league_name)
                            conf_ic = formatta_semaforo_confidenza(it.get("Confidenza"))
                            legs_html += f"""
                            <div class="receipt-leg">
                                <div>
                                    <div style="font-size:0.74rem; color:#94A3B8; font-weight:600;">{lg_it} · Book: {it['Book']} · {conf_ic}</div>
                                    <div style="font-size:0.98rem; font-weight:800; color:#F8FAFC;">{it['Partita']}</div>
                                    <div style="font-size:0.86rem; color:#CBD5E1;">{mk_it}: <b style="color:#00E676;">{sel_it}</b> (Prob. {it['P_finale']*100:.0f}%)</div>
                                </div>
                                <div class="receipt-leg-odd">@ {it['Quota']:.2f}</div>
                            </div>
                            """
                            testo_copia.append(f"• {it['Partita']}: {mk_it} -> {sel_it} @ {it['Quota']:.2f} ({it['Book']})")

                        if is_sys:
                            testo_copia.append(f"🛡️ Sistema {cb['n_eventi']-1}/{cb['n_eventi']} · Puntata: {puntata_schedina:.2f} € -> Min (1 err): {min_w:.2f} € | Max: {max_w:.2f} €")
                        else:
                            testo_copia.append(f"💰 Quota Tot: {cb['quota_totale']:.2f} | Puntata: {puntata_schedina:.2f} € -> Vincita: {vincita_pot:.2f} €")

                        st.markdown(f"""
                        <div class="receipt-card">
                            <div class="receipt-top">
                                <div>
                                    <span style="color:#00E676; font-weight:800; font-size:0.85rem;">RICEVUTA AI #{idx} · {header_badge}</span><br/>
                                    <span style="color:#E2E8F0; font-size:0.92rem;">{payout_html}</span>
                                </div>
                                <div style="text-align:right;">
                                    <span style="background:rgba(0,230,118,0.14); color:#00E676; padding:4px 10px; border-radius:8px; font-size:0.8rem; font-weight:700;">Prob. Successo: {cb['prob_successo']*100:.1f}%</span>
                                </div>
                            </div>
                            {legs_html}
                            <div class="receipt-footer">
                                <span style="font-size:0.82rem; color:#94A3B8;">Puntata impostata: <b>{puntata_schedina:.2f} €</b></span>
                                <span style="font-size:0.82rem; color:#38BDF8; font-weight:700;">Vantaggio Matematico (Edge): {cb['ev']*100:+.1f}%</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        c_act1, c_act2 = st.columns([3, 1])
                        with c_act1.expander("📋 Testo pronto da copiare (WhatsApp / Telegram / Bookmaker)"):
                            st.code("\n".join(testo_copia), language=None)
                        if c_act2.button(f"📒 Salva Ricevuta #{idx} nel Diario", key=f"save_combo_{idx}", use_container_width=True):
                            items_to_save = [{
                                "Partita": it["Partita"],
                                "Mercato": it["Mercato"],
                                "Selezione": it["Selezione"],
                                "Quota": round(float(it["Quota"]), 2),
                                "Book": it["Book"],
                            } for it in cb["items"]]
                            first_fd = cb["items"][0].get("FD_Code", league_cfg["fd"])
                            first_lg = cb["items"][0].get("Lega", league_name)
                            journal.add_bet(
                                league_name=first_lg,
                                fd_code=first_fd,
                                bet_type=header_badge.title(),
                                items=items_to_save,
                                total_odds=cb["quota_totale"],
                                stake_eur=puntata_schedina,
                                est_prob=cb["prob_successo"]
                            )
                            st.success(f"✅ Ricevuta #{idx} registrata nel Diario!")
                        st.write("")

with tab_diario:
    with st.container(border=True):
        c_top1, c_top2 = st.columns([3, 1])
        c_top1.subheader("📒 Registro Storico, Equity Curve & Verifica Risultati")
        c_top1.caption("Controllo automatico dei risultati ufficiali, grafico dell'andamento del capitale e resa divisa per campionato.")
        if c_top2.button("🔄 Verifica Risultati Ora", type="primary", use_container_width=True):
            with st.spinner("Controllo risultati reali in corso..."):
                agg = journal.verify_all_pending()
            if agg > 0:
                st.success(f"🎉 Aggiornate {agg} giocate con i risultati reali!")
            else:
                st.info("Nessun nuovo risultato definitivo trovato per le giocate in attesa.")

    entries = journal.load_entries()
    if not entries:
        st.info("Il tuo Diario e' ancora vuoto. Salva una singola o una ricevuta AI per iniziare a monitorare la tua Equity Curve.")
    else:
        df_j = pd.DataFrame(entries)
        chiuse = df_j[df_j["stato"].isin(["VINTA", "PERSA"])].copy()
        tot_puntato = chiuse["puntata_eur"].sum() if not chiuse.empty else 0.0
        profitto_netto = chiuse["profitto_eur"].sum() if not chiuse.empty else 0.0
        roi = (profitto_netto / tot_puntato * 100) if tot_puntato > 0 else 0.0
        win_rate = (100 * (chiuse["stato"] == "VINTA").mean()) if not chiuse.empty else 0.0

        m1, m2, m3, m4 = st.columns(4)
        m1.markdown(f'<div class="kpi-card"><div class="kpi-label">Giocate Chiuse</div><div class="kpi-value">{len(chiuse)} / {len(df_j)}</div><div class="kpi-sub">In attesa: {(df_j["stato"] == "IN ATTESA").sum()}</div></div>', unsafe_allow_html=True)
        m2.markdown(f'<div class="kpi-card"><div class="kpi-label">Win Rate Reale</div><div class="kpi-value">{win_rate:.1f}%</div><div class="kpi-sub">Su giocate refertate</div></div>', unsafe_allow_html=True)
        m3.markdown(f'<div class="kpi-card"><div class="kpi-label">Profitto Netto</div><div class="kpi-value" style="color:{"#00E676" if profitto_netto >= 0 else "#F87171"}">{profitto_netto:+.2f} €</div><div class="kpi-sub">Puntato: {tot_puntato:.2f} €</div></div>', unsafe_allow_html=True)
        m4.markdown(f'<div class="kpi-card"><div class="kpi-label">ROI Reale</div><div class="kpi-value" style="color:{"#00E676" if roi >= 0 else "#F87171"}">{roi:+.1f}%</div><div class="kpi-sub">Rendimento sul capitale</div></div>', unsafe_allow_html=True)

        if not chiuse.empty:
            st.write("")
            eq_c1, eq_c2 = st.columns([1.4, 1])
            with eq_c1:
                with st.container(border=True):
                    st.markdown("**📈 Equity Curve · Andamento Bankroll (€)**")
                    chiuse_ord = chiuse.iloc[::-1].reset_index(drop=True)
                    chiuse_ord["Capitale (€)"] = bankroll + chiuse_ord["profitto_eur"].cumsum()
                    chiuse_ord["Giocata #"] = range(1, len(chiuse_ord) + 1)
                    st.line_chart(chiuse_ord.set_index("Giocata #")[["Capitale (€)"]], height=220, color="#00E676")
            with eq_c2:
                with st.container(border=True):
                    st.markdown("**🏆 Profitto Netto per Campionato (€)**")
                    by_lg = chiuse.groupby("lega")["profitto_eur"].sum().rename("Profitto (€)")
                    st.bar_chart(by_lg, height=220, color="#38BDF8")

        st.write("")
        for e in entries:
            badge_stato = {"VINTA": "🟢 VINTA", "PERSA": "🔴 PERSA", "IN ATTESA": "⏳ IN ATTESA"}.get(e["stato"], e["stato"])
            with st.expander(f"{badge_stato} · {e['data_salvataggio']} · {e['lega']} · {e['tipo']} @ {e['quota_totale']:.2f} (Puntata: {e['puntata_eur']:.2f} € | Profitto: {e['profitto_eur']:+.2f} €)"):
                ev_rows = []
                for ev_item in e.get("eventi", []):
                    ev_rows.append({
                        "Partita": ev_item.get("Partita"),
                        "Mercato": NOMI_MERCATI.get(ev_item.get("Mercato"), ev_item.get("Mercato")),
                        "Pronostico": NOMI_SELEZIONI.get(ev_item.get("Selezione"), ev_item.get("Selezione")),
                        "Quota": ev_item.get("Quota"),
                        "Risultato Reale": ev_item.get("risultato_reale", "—"),
                    })
                st.dataframe(pd.DataFrame(ev_rows), hide_index=True, use_container_width=True)
                b1, b2, b3, b4 = st.columns(4)
                if b1.button("✅ Segna Vinta", key=f"win_{e['id']}"):
                    journal.set_manual_status(e["id"], "VINTA")
                    st.rerun()
                if b2.button("❌ Segna Persa", key=f"lose_{e['id']}"):
                    journal.set_manual_status(e["id"], "PERSA")
                    st.rerun()
                if b3.button("⏳ Rimetti in Attesa", key=f"wait_{e['id']}"):
                    journal.set_manual_status(e["id"], "IN ATTESA")
                    st.rerun()
                if b4.button("🗑️ Elimina", key=f"del_{e['id']}"):
                    journal.delete_bet(e["id"])
                    st.rerun()

with tab_backtest:
    with st.container(border=True):
        st.subheader(f"🧪 Test & Calibrazione Storica · {league_name}")
        st.caption("Verifica l'accuratezza matematica dell'algoritmo sulle ultime partite reali gia' disputate (simulazione walk-forward senza sbirciare il futuro).")

        bc1, bc2 = st.columns(2)
        n_bt = bc1.slider("Numero di partite storiche da simulare:", 40, 250, 100, 20)
        soglia_bt = bc2.slider("Soglia minima probabilita' pronostico (%):", 55, 75, 62, 1) / 100

        if st.button("🔬 Avvia Simulazione Storica", type="primary", use_container_width=True):
            with st.spinner(f"Simulazione walk-forward su {n_bt} partite di {league_name}..."):
                sum_df, overall = agents.run_historical_backtest(
                    hist, n_matches=n_bt, prob_threshold=soglia_bt, prev_w=prev_w
                )
            if sum_df.empty:
                st.warning("Nessun pronostico sopra questa soglia nel campione analizzato. Prova ad abbassare la soglia al 58-60%.")
            else:
                o1, o2, o3, o4 = st.columns(4)
                o1.markdown(f'<div class="kpi-card"><div class="kpi-label">Partite Testate</div><div class="kpi-value">{overall["tot_partite"]}</div><div class="kpi-sub">{league_name}</div></div>', unsafe_allow_html=True)
                o2.markdown(f'<div class="kpi-card"><div class="kpi-label">Pronostici Emessi</div><div class="kpi-value">{overall["tot_pick"]}</div><div class="kpi-sub">Soglia >= {soglia_bt*100:.0f}%</div></div>', unsafe_allow_html=True)
                o3.markdown(f'<div class="kpi-card"><div class="kpi-label">Accuratezza Reale</div><div class="kpi-value">{overall["acc_globale"]:.1f}%</div><div class="kpi-sub">Stimata: {overall["prob_media"]:.1f}%</div></div>', unsafe_allow_html=True)
                o4.markdown(f'<div class="kpi-card"><div class="kpi-label">Brier Score</div><div class="kpi-value">{overall["brier"]:.3f}</div><div class="kpi-sub">Più basso = più preciso</div></div>', unsafe_allow_html=True)

                st.write("")
                st.markdown("**Dettaglio affidabilita' per singolo mercato:**")
                st.dataframe(sum_df, hide_index=True, use_container_width=True)
                st.info("💡 **Come leggerlo:** se lo *Scarto Calibrazione* e' vicino a **0%** (o positivo), le probabilita' stimate dal modello sono ben calibrate rispetto ai risultati reali del campionato.")

st.divider()
st.caption("⚠️ **Avviso:** Le probabilita' e le ricevute sono stime matematiche basate sui dati storici e non rappresentano certezze. Gioca in modo responsabile.")
