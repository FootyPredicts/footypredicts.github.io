# -*- coding: utf-8 -*-
"""
Build the FootyPredicts website (docs/, served by GitHub Pages) from the
per-league prediction files in data/site/<league>.json.

    python build_site.py

Pages:
  docs/index.html            this week across all leagues
  docs/<league>/index.html   one page per league, one panel per match
"""
import json
import re
import unicodedata
import math
import os
from datetime import datetime, timedelta, timezone
from html import escape

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# The public "How we did" page lists each match with a tick or cross but shows NO accuracy percentages or totals.
# Run locally with SHOW_TRACK_RECORD=1 to build the full version (percentages, markets, leagues) for yourself only.
SHOW_TRACK_RECORD = os.environ.get("SHOW_TRACK_RECORD") == "1"
# The "How we did" page is switched off (hidden from the menu, not built, not in the sitemap).
# Set SHOW_HOW_WE_DID=1 (or SHOW_TRACK_RECORD=1) to bring it back.
HOW_WE_DID_ON = os.environ.get("SHOW_HOW_WE_DID") == "1" or SHOW_TRACK_RECORD
SITE_DATA = os.path.join(BASE_DIR, "data", "site")
OUT_DIR = os.path.join(BASE_DIR, "docs")
# Public address of the site (used for sharing previews and the sitemap). Change if you buy a domain.
def _live_url():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "live_config.json"), encoding="utf-8") as fh:
            return json.load(fh).get("url", "") or ""
    except Exception:
        return ""


LIVE_PICKS = {}
SQUADS = {}   # player id (str) -> shirt number, from data/<league>/squads.json


# Main shirt colour per club (plain colours only, no crests or logos).
SHIRT_COLOUR = {
    "Arsenal": "#EF0107", "Aston Villa": "#670E36", "Bournemouth": "#DA291C", "Brentford": "#E30613", "Brighton": "#0057B8",
    "Chelsea": "#034694", "Coventry": "#5BC2E7", "Crystal Palace": "#1B458F", "Everton": "#003399", "Fulham": "#FFFFFF",
    "Hull City": "#F5A12D", "Ipswich": "#3A64A3", "Leeds": "#FFFFFF", "Liverpool": "#C8102E", "Manchester City": "#6CABDD",
    "Manchester United": "#DA291C", "Newcastle": "#222222", "Nottingham Forest": "#DD0000", "Sunderland": "#EB172B", "Tottenham": "#FFFFFF",
    "Alaves": "#0761AF", "Athletic Club": "#EE2523", "Atletico Madrid": "#CB3524", "Barcelona": "#A50044", "Celta Vigo": "#8AC3EE",
    "Deportivo La Coruna": "#0A57A8", "Elche": "#FFFFFF", "Espanyol": "#0070B8", "Getafe": "#005999", "Levante": "#B4053F",
    "Malaga": "#1F6FB5", "Osasuna": "#D91A21", "Racing Santander": "#00A651", "Rayo Vallecano": "#FFFFFF", "Real Betis": "#0BB363",
    "Real Madrid": "#FFFFFF", "Real Sociedad": "#0067B1", "Sevilla": "#FFFFFF", "Valencia": "#FFFFFF", "Villarreal": "#FBE10F",
    "1. FC K\u00f6ln": "#FFFFFF", "1899 Hoffenheim": "#1961B5", "Bayer Leverkusen": "#E32221", "Bayern M\u00fcnchen": "#DC052D",
    "Borussia Dortmund": "#FDE100", "Borussia M\u00f6nchengladbach": "#FFFFFF", "Eintracht Frankfurt": "#E1000F", "FC Augsburg": "#BA3733",
    "FC Schalke 04": "#004D9D", "FSV Mainz 05": "#C3141E", "Hamburger SV": "#FFFFFF", "RB Leipzig": "#FFFFFF", "SC Freiburg": "#E2001A",
    "SC Paderborn 07": "#004B9B", "SV Elversberg": "#222222", "Union Berlin": "#EB1923", "VfB Stuttgart": "#FFFFFF", "Werder Bremen": "#1D9053",
    "AC Milan": "#FB090B", "AS Roma": "#8E1F2F", "Atalanta": "#1E71B8", "Bologna": "#1A2F48", "Cagliari": "#A21C26", "Como": "#0A58A3",
    "Fiorentina": "#5F2D87", "Frosinone": "#FFDD00", "Genoa": "#B5121B", "Inter": "#0068A8", "Juventus": "#FFFFFF", "Lazio": "#87D8F7",
    "Lecce": "#F4D10D", "Monza": "#E5232B", "Napoli": "#12A0D7", "Parma": "#FFFFFF", "Sassuolo": "#00A651", "Torino": "#8B1A2B",
    "Udinese": "#FFFFFF", "Venezia": "#F36F21",
    "Angers": "#FFFFFF", "Auxerre": "#FFFFFF", "Estac Troyes": "#0064B0", "Le Havre": "#5AA0DC", "Le Mans": "#F2C400", "Lens": "#F6C300",
    "Lille": "#E01E13", "Lorient": "#F57F20", "Lyon": "#FFFFFF", "Marseille": "#FFFFFF", "Monaco": "#E32A27", "Nice": "#E2001A",
    "Paris FC": "#1D3D8F", "Paris Saint Germain": "#004170", "Rennes": "#E13327", "Stade Brestois 29": "#E30613", "Strasbourg": "#0072BC",
    "Toulouse": "#5B2C83",
}
SHIRT_PATH = "M11 2 L5 5 L1 11 L6 14 L8 12 L8 28 L24 28 L24 12 L26 14 L31 11 L27 5 L21 2 Q16 6 11 2 Z"


def shirt_colours(team):
    bg = SHIRT_COLOUR.get(team, "#2f4a3a")
    r, g, b = (int(bg[i:i + 2], 16) for i in (1, 3, 5))
    fg = "#16231b" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"
    return bg, fg


def shirt_html(num, team):
    bg, fg = shirt_colours(team)
    return (f'<span class="shirt" title="Shirt number" style="--c:{bg};--t:{fg}"><svg viewBox="0 0 32 30" aria-hidden="true">'
            f'<path d="{SHIRT_PATH}"/></svg><b>{num}</b></span>')


TEAM_NEWS = {}


def load_news():
    TEAM_NEWS.clear()
    try:
        with open(os.path.join("data", "team_news.json"), encoding="utf-8") as fh:
            TEAM_NEWS.update(json.load(fh).get("teams", {}))
    except (FileNotFoundError, ValueError):
        pass


def news_block(f):
    """Linked headlines about each club, from the news feed. Headlines only; each links to the publisher."""
    cols, any_ = [], False
    for team in (f["home"], f["away"]):
        items = [x for x in TEAM_NEWS.get(team, []) if str(x.get("u", "")).startswith(("http://", "https://"))][:3]
        any_ = any_ or bool(items)
        li = "".join(
            f'<li><a href="{esc(x["u"])}" target="_blank" rel="noopener nofollow">{esc(x["t"])}</a>'
            f'<span class="nw-src">{esc(x.get("s", ""))}{" · " + esc(x["d"][5:10].replace("-", "/")) if x.get("d") else ""}</span></li>'
            for x in items) or '<li class="none">No recent headlines</li>'
        cols.append(f'<div><h4>{esc(team)}</h4><ul>{li}</ul></div>')
    if not any_:
        return ""
    return f"""
      <section class="block nw">
        <h3>Team news <span class="sub">latest headlines, from the publishers' own sites</span></h3>
        <div class="nw-cols">{cols[0]}{cols[1]}</div>
      </section>"""


TEAM_ID = {}       # team name -> API-Football team id (for logos)
LINEUPS = {}       # fixture id (str) -> {home: {formation, xi, subs}, away: {...}}
PLAYER_NAMES = {}  # player id (str) -> name


def load_squads():
    SQUADS.clear()
    LINEUPS.clear()
    TEAM_ID.clear()
    PLAYER_NAMES.clear()
    for lg in ALL_SLUGS:
        try:
            with open(os.path.join("data", lg, "fixtures_2026.json"), encoding="utf-8") as fh:
                for r in json.load(fh):
                    if r.get("home_id"):
                        TEAM_ID[r["home"]] = r["home_id"]
                    if r.get("away_id"):
                        TEAM_ID[r["away"]] = r["away_id"]
        except (OSError, ValueError):
            pass
        for fn, tgt in (("lineups.json", None), ("players_2026.json", None)):
            try:
                with open(os.path.join("data", lg, fn), encoding="utf-8") as fh:
                    obj = json.load(fh)
            except (FileNotFoundError, ValueError):
                continue
            if fn == "lineups.json":
                LINEUPS.update(obj)
            else:
                for p in obj:
                    PLAYER_NAMES[str(p["id"])] = p["name"]
    for lg in LEAGUE_ORDER:
        try:
            with open(os.path.join("data", lg, "squads.json"), encoding="utf-8") as fh:
                SQUADS.update(json.load(fh))
        except (FileNotFoundError, ValueError):
            pass


def shirt(pid):
    n = SQUADS.get(str(pid))
    return None if n is None else int(n)
SITE_URL = os.environ.get("SITE_URL", "https://footypredicts.com/").rstrip("/") + "/"
DRAW_RISK_GAP = 8   # draw within this many points of the favourite -> "Draw risk"
LEAGUE_ORDER = ["premier-league", "la-liga", "bundesliga", "serie-a", "ligue-1"]
SHOW_EUROPE = True      # switch on again once the European model has more data
from pipeline.config import EXTRA_LEAGUES as _EX
EXTRA = {k: {"name": v[0], "api": v[1], "country": v[2], "kind": v[3]} for k, v in _EX.items()}
ALL_SLUGS = LEAGUE_ORDER + list(EXTRA)
EURO_ORDER = ["champions-league", "europa-league"]


# ---------------------------------------------------------------- helpers

def esc(v):
    return escape("" if v is None else str(v))


def pct(v):
    return "—" if v is None else f"{v:.0f}%"


def short(name):
    n = str(name).replace("Manchester", "Man")
    return n if len(n) <= 16 else " ".join(n.split()[:2])


def kickoff(f):
    dt = datetime.fromisoformat(f["kickoff"]).replace(tzinfo=timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        dt = dt.astimezone(ZoneInfo("Europe/London"))
    except Exception:
        pass
    return dt.strftime("%a %d %b"), dt.strftime("%H:%M"), dt


def most_likely(f):
    if f["pick"] == "Home":
        return f["home"], f["home_pct"], "chance to win"
    if f["pick"] == "Away":
        return f["away"], f["away_pct"], "chance to win"
    return "Draw", f["draw_pct"], "chance of a draw"


def draw_risk(f):
    return f["pick"] != "Draw" and max(f["home_pct"], f["away_pct"]) - f["draw_pct"] < DRAW_RISK_GAP


def sel(f, group, key, label, price, prob, text=None):
    """A clickable price that adds a selection to the bet slip.
    group = one choice per group (e.g. home/draw/away of one match)."""
    shown = label if text is None else text
    if not price:
        return f'<span class="sel none-price">{esc(shown)} <small>no price</small></span>' if shown else ""
    match = f"{f['home']} v {f['away']}"
    return (f'<button type="button" class="sel" aria-pressed="false" data-key="{f["id"]}-{key}" '
            f'data-group="{f["id"]}-{group}" data-fid="{f["id"]}" data-label="{esc(label)}" data-match="{esc(match)}" '
            f'data-odd="{price["odd"]:.2f}" data-bookie="{esc(price["bookie"])}" data-p="{prob:.4f}" '
            f'data-best-odd="{price["odd"]:.2f}" data-best-bookie="{esc(price["bookie"])}" '
            f'data-books="{esc(json.dumps(price.get("books") or {}))}" '
            f'title="Best price {price["odd"]:.2f} at {esc(price["bookie"])} (implies {100 / price["odd"]:.0f}%)">'
            + (f'<span class="sel-l">{esc(shown)}</span>' if shown else '') + f'<b>{price["odd"]:.2f}</b><small>{esc(price["bookie"])}</small></button>')


def odds_of(f, k):
    return (f.get("odds") or {}).get(k)


def meter(label, value, buttons=""):
    w = 0 if value is None else max(0, min(100, value))
    return f"""
        <div class="meter">
          <div class="meter-top"><span>{label}</span><b>{pct(value)}</b></div>
          <div class="meter-track"><div class="meter-fill" style="width:{w:.0f}%"></div></div>
          {f'<div class="meter-sel">{buttons}</div>' if buttons else ''}
        </div>"""


def names(f, lst, team, kind):
    if not lst:
        return '<span class="none">No pick</span>'
    out = []
    for x in lst:
        what = "to score" if kind == "scorer" else "to be booked"
        price = x.get("price")
        num = shirt(x.get("id"))
        tag = shirt_html(num, team) if num is not None else ""
        if kind == "scorer" and x.get("gl") is not None:
            ast = f', {x["as"]} assist{"s" if x["as"] != 1 else ""}' if x.get("as") is not None else ""
            rec = f' <small class="rec">{x["gl"]} goal{"s" if x["gl"] != 1 else ""}{ast} in {x["ap"]}</small>'
        elif kind == "booked" and x.get("yc") is not None:
            rec = f' <small class="rec">{x["yc"]} yellow{" " + str(x["rc"]) + " red" if x.get("rc") else ""} in {x["ap"]}</small>'
        else:
            rec = ""
        if price:
            out.append(f'<span class="pl">{tag}{esc(x["name"])} <small>{x["p"]:.0f}%</small>{rec} '
                       + sel(f, f"{kind}-{x.get('id', x['name'])}", f"{kind}-{x.get('id', x['name'])}",
                             f"{x['name']} ({team}) {what}", price, x["p"] / 100, text="") + "</span>")
        else:
            out.append(f'<span class="pl">{tag}{esc(x["name"])} <small>{x["p"]:.0f}%</small>{rec}</span>')
    return "".join(out)


def cards_block(f):
    c = f.get("cards")
    if not c:   # older prediction files
        return meter("5+ cards", f["cards5"])
    co = (f.get("odds") or {}).get("cards") or {}

    def line(l):
        p = c["over"][l]
        pr = co.get(l) or {}
        btns = (sel(f, f"cards{l}", f"cards_over{l}", f"Over {l} cards", pr.get("over"), p / 100, "Over")
                + sel(f, f"cards{l}", f"cards_under{l}", f"Under {l} cards", pr.get("under"), 1 - p / 100, "Under"))
        btns = btns if (pr.get("over") or pr.get("under")) else ""
        return meter(f"Over {l} cards", p, btns)

    return f"""
        <div class="cards-box">
          <div class="meter-top"><span>Cards expected</span><b>{c['exp']:.1f}</b></div>
          <div class="cards-split"><span>{esc(short(f['home']))} {c['home']:.1f}</span><span>{esc(short(f['away']))} {c['away']:.1f}</span></div>
          {line("3.5")}
          {line("4.5")}
        </div>"""


DECOR_DEFS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>
  <linearGradient id="fp-ring-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5a4300"/><stop offset=".5" stop-color="#2a2300"/><stop offset="1" stop-color="#0f3d2e"/></linearGradient>
  <radialGradient id="fp-dial-g" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#fff6c2"/><stop offset=".55" stop-color="#f6d33b"/><stop offset="1" stop-color="#d9b21c"/></radialGradient>
  <radialGradient id="fp-ball-g" cx=".35" cy=".3" r=".85"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#e6ebe7"/><stop offset="1" stop-color="#aab5ae"/></radialGradient>
  <linearGradient id="fp-post-g" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#b9c3bd"/></linearGradient>
  <symbol id="fp-ball" viewBox="0 0 100 100">
    <circle cx="50" cy="50" r="47" fill="url(#fp-ball-g)" stroke="#8d9a92" stroke-width="1.5"/>
    <polygon points="50,33 66,45 60,64 40,64 34,45" fill="#1d2a24"/>
    <g stroke="#1d2a24" stroke-width="2" fill="none" stroke-linecap="round">
      <path d="M50 33 L50 12"/><path d="M66 45 L86 38"/><path d="M60 64 L73 82"/><path d="M40 64 L27 82"/><path d="M34 45 L14 38"/></g>
    <g fill="#1d2a24"><polygon points="50,3 62,9 58,20 42,20 38,9"/><polygon points="93,38 95,53 85,58 79,45 86,36"/>
      <polygon points="7,38 14,36 21,45 15,58 5,53"/><polygon points="76,86 66,95 54,91 55,78 68,76"/><polygon points="24,86 32,76 45,78 46,91 34,95"/></g>
    <ellipse cx="36" cy="26" rx="16" ry="9" fill="#fff" opacity=".35" transform="rotate(-30 36 26)"/>
  </symbol>
  <symbol id="fp-flag" viewBox="0 0 80 120">
    <ellipse cx="22" cy="113" rx="16" ry="4" fill="#000" opacity=".18"/>
    <rect x="20" y="8" width="4" height="104" rx="2" fill="url(#fp-post-g)" stroke="#8d9a92" stroke-width=".8"/>
    <path d="M24 10 L70 24 L24 40 Z" fill="#f6d33b" stroke="#c9a227" stroke-width="1.2"/>
    <path d="M24 10 L70 24 L24 40 Z" fill="#fff" opacity=".18" transform="translate(0 -2)"/>
  </symbol>
  <symbol id="fp-kicker" viewBox="0 0 220 200">
    <ellipse cx="100" cy="190" rx="70" ry="6" fill="#000" opacity=".16"/>
    <g fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M96 112 L100 152 L96 184" stroke="#1d2a24" stroke-width="15"/>
      <path d="M96 184 L112 186" stroke="#f6d33b" stroke-width="12"/>
      <path d="M88 112 L122 138 L158 126" stroke="#2c3a33" stroke-width="15"/>
      <path d="M158 126 L170 122" stroke="#f6d33b" stroke-width="12"/>
      <path d="M92 82 L62 100 L44 88" stroke="#2c3a33" stroke-width="10"/>
      <path d="M96 80 L128 74 L146 58" stroke="#1d2a24" stroke-width="10"/>
      <path d="M90 118 L86 80" stroke="#f6d33b" stroke-width="30"/>
      <path d="M88 118 L100 116" stroke="#ffffff" stroke-width="26"/>
    </g>
    <circle cx="94" cy="56" r="14" fill="#1d2a24"/>
    <path d="M82 54 Q94 36 108 52" fill="none" stroke="#0f1814" stroke-width="5" stroke-linecap="round"/>
    <text x="86" y="104" font-family="Barlow Condensed,sans-serif" font-weight="800" font-size="22" fill="#145039" text-anchor="middle" transform="rotate(-4 86 100)">9</text>
    <use href="#fp-ball" x="170" y="104" width="38" height="38"/>
    <g stroke="#9db0a6" stroke-width="3" stroke-linecap="round" opacity=".8"><path d="M200 94 L214 88"/><path d="M204 150 L216 156"/><path d="M148 156 L130 164"/></g>
  </symbol>
  <symbol id="fp-goal" viewBox="0 0 140 100">
    <g stroke="#9db0a6" stroke-width="1" opacity=".9">
      <path d="M18 14 H122 M18 28 H122 M18 42 H122 M18 56 H122 M18 70 H122"/>
      <path d="M32 14 V86 M46 14 V86 M60 14 V86 M74 14 V86 M88 14 V86 M102 14 V86 M116 14 V86"/></g>
    <path d="M8 90 V10 Q8 6 12 6 H128 Q132 6 132 10 V90" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round"/>
    <path d="M8 90 V10 Q8 6 12 6 H128 Q132 6 132 10 V90" fill="none" stroke="#b9c3bd" stroke-width="1.5" transform="translate(1.5 1.5)" opacity=".7"/>
  </symbol>
</defs></svg>"""

DECOR = DECOR_DEFS + """
<div class="decor decor-l" aria-hidden="true">
  <svg class="d-ball d1"><use href="#fp-ball"/></svg>
  <svg class="d-flag"><use href="#fp-flag"/></svg>
  <svg class="d-ball d2"><use href="#fp-ball"/></svg>
</div>
<div class="decor decor-r" aria-hidden="true">
  <svg class="d-goal"><use href="#fp-goal"/></svg>
  <svg class="d-ball d3"><use href="#fp-ball"/></svg>
  <svg class="d-ball d4"><use href="#fp-ball"/></svg>
</div>"""


TEAM_COLOURS = {
 # Premier League
 "Arsenal":"#EF0107","Aston Villa":"#7B003C","Bournemouth":"#DA291C","Brentford":"#E30613","Brighton":"#0057B8",
 "Chelsea":"#034694","Coventry":"#5BC2E7","Crystal Palace":"#1B458F","Everton":"#003399","Fulham":"#2b2b2b",
 "Hull City":"#F5A12D","Ipswich":"#3A64A3","Leeds":"#FFCD00","Liverpool":"#C8102E","Manchester City":"#6CABDD",
 "Manchester United":"#DA291C","Newcastle":"#2b2b2b","Nottingham Forest":"#DD0000","Sunderland":"#EB172B","Tottenham":"#132257",
 # La Liga
 "Alaves":"#0761AF","Athletic Club":"#EE2523","Atletico Madrid":"#CB3524","Barcelona":"#A50044","Celta Vigo":"#8AC3EE",
 "Deportivo La Coruna":"#0A5DAB","Elche":"#00873E","Espanyol":"#007FC8","Getafe":"#005999","Levante":"#B4053F",
 "Malaga":"#0077C8","Osasuna":"#D91A21","Racing Santander":"#00A650","Rayo Vallecano":"#E53027","Real Betis":"#00954C",
 "Real Madrid":"#FEBE10","Real Sociedad":"#0067B1","Sevilla":"#D4021D","Valencia":"#F18A00","Villarreal":"#FBE122",
 # Bundesliga
 "1. FC Köln":"#ED1C24","1899 Hoffenheim":"#1961B5","Bayer Leverkusen":"#E32221","Bayern München":"#DC052D",
 "Borussia Dortmund":"#FDE100","Borussia Mönchengladbach":"#00A651","Eintracht Frankfurt":"#E1000F","FC Augsburg":"#BA3733",
 "FC Schalke 04":"#004D9D","FSV Mainz 05":"#C3141E","Hamburger SV":"#005CA9","RB Leipzig":"#DD0741","SC Freiburg":"#D6001C",
 "SC Paderborn 07":"#004B93","SV Elversberg":"#2b2b2b","Union Berlin":"#EB1923","VfB Stuttgart":"#E32219","Werder Bremen":"#1D9053",
 # Serie A
 "AC Milan":"#FB090B","AS Roma":"#8E1F2F","Atalanta":"#1E71B8","Bologna":"#1A2F48","Cagliari":"#A6192E","Como":"#0B4EA2",
 "Fiorentina":"#5D2E8C","Frosinone":"#F2B705","Genoa":"#B1102F","Inter":"#0068A8","Juventus":"#2b2b2b","Lazio":"#7ABBE6",
 "Lecce":"#F9D923","Monza":"#E4002B","Napoli":"#12A0D7","Parma":"#FFD700","Sassuolo":"#00A859","Torino":"#8B1A1A",
 "Udinese":"#3a3a3a","Venezia":"#F26B1D",
 # Ligue 1
 "Angers":"#2b2b2b","Auxerre":"#0B5EA8","Estac Troyes":"#0F3E91","Le Havre":"#6DB1E3","Le Mans":"#F8C300","Lens":"#E5A800",
 "Lille":"#E01E13","Lorient":"#F26A21","Lyon":"#1B3F94","Marseille":"#2FAEE0","Monaco":"#E41B17","Nice":"#B3001B",
 "Paris FC":"#1A3A8A","Paris Saint Germain":"#004170","Rennes":"#E13327","Stade Brestois 29":"#E30613","Strasbourg":"#0066B3",
 "Toulouse":"#5E2B7E",
}
DEFAULT_RING = "#F6D33B"    # gold, used for a draw or an unknown club
DRAW_RING = "#9AA7A0"


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def _mix(c, other, t):
    return tuple(a + (b - a) * t for a, b in zip(c, other))


def _lum(c):
    r, g, b = (v / 255 for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def team_colour(team):
    return TEAM_COLOURS.get(team) or (DRAW_RING if team == "Draw" else DEFAULT_RING)


def ring(p, team="", uid=0):
    """Percentage dial coloured in the favoured club's colours."""
    base = _rgb(team_colour(team))
    light, dark = _mix(base, (255, 255, 255), .55), _mix(base, (0, 0, 0), .28)
    bright = _lum(base) > .42
    ink = "#1a1a14" if bright else "#ffffff"
    arc = _hex(_mix(base, (0, 0, 0), .62)) if bright else "#ffffff"
    gid = f"rg{uid}"
    r_arc = 2 * 3.14159 * 38
    return (f'<span class="stub-pct ring" role="img" aria-label="{p:.0f} percent"><svg viewBox="0 0 100 100">'
            f'<defs><radialGradient id="{gid}" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="{_hex(light)}"/>'
            f'<stop offset=".55" stop-color="{_hex(base)}"/><stop offset="1" stop-color="{_hex(dark)}"/></radialGradient></defs>'
            f'<circle class="r-shadow" cx="50" cy="54" r="44" style="fill:{_hex(_mix(base, (0, 0, 0), .55))};fill-opacity:.35"/>'
            f'<circle class="r-dial" cx="50" cy="50" r="46" style="fill:url(#{gid})"/>'
            f'<circle class="r-bg" cx="50" cy="50" r="38" style="stroke:{arc};stroke-opacity:.22"/>'
            f'<circle class="r-fg" cx="50" cy="50" r="38" stroke-dasharray="{r_arc * p / 100:.1f} {r_arc:.1f}" '
            f'transform="rotate(-90 50 50)" style="stroke:{arc}"/>'
            f'<text x="50" y="50" dominant-baseline="central" text-anchor="middle" style="fill:{ink}">{p:.0f}<tspan dy="-12" font-size="20">%</tspan></text>'
            f'</svg></span>')


def injury_list(items):
    items = [x for x in (items or []) if x.get("name")]
    if not items:
        return '<span class="none">None reported</span>'
    out = []
    for x in items:
        doubtful = "missing" not in (x.get("type") or "").lower()
        tag = "Doubtful" if doubtful else "Out"
        why = f" · {esc(x['reason'])}" if x.get("reason") else ""
        out.append(f'<span class="inj {"inj-q" if doubtful else "inj-out"}">{esc(x["name"])} <small>{tag}{why}</small></span>')
    return "".join(out)


def view_block(f):
    """Model v bookmakers, plus the reasons behind close calls and injury adjustments."""
    mk = f.get("market")
    notes = []
    if f.get("call_reason") and f["pick"] == "Draw":
        notes.append("<b>Called a draw:</b> the match is too close to separate." if f["call_reason"].startswith("too close") and "," not in f["call_reason"]
                     else f"<b>Called a draw:</b> the match is too close to separate ({esc(f['call_reason'])}).")
    elif f.get("low_data"):
        notes.append("<b>Low data:</b> one of these teams has fewer than 15 matches of recent league history, so its rating is a rough guess.")
    ie = f.get("injury_effect") or {}
    for side, team in (("home", f["home"]), ("away", f["away"])):
        e = ie.get(side) or {}
        bits = []
        if e.get("goals_lost_pct", 0) >= 1:
            bits.append(f"scoring cut by about {e['goals_lost_pct']:.0f}%")
        if e.get("defence_hit_pct", 0) >= 1:
            bits.append(f"opponent's goals up about {e['defence_hit_pct']:.0f}% (defence/keeper out)")
        if bits:
            who = f" – key absentees: {esc(', '.join(e['key_out']))}" if e.get("key_out") else ""
            notes.append(f"<b>{esc(team)}:</b> injuries and suspensions counted in the model, {'; '.join(bits)}{who}.")
    if not mk and not notes:
        return ""
    table = ""
    if mk:
        def r(label, h, d, a):
            return f'<tr><th>{label}</th><td>{h:.0f}%</td><td>{d:.0f}%</td><td>{a:.0f}%</td></tr>'
        table = (f'<table class="bk vm"><tr><th></th><th>{esc(short(f["home"]))}</th><th>Draw</th><th>{esc(short(f["away"]))}</th></tr>'
                 + r("Our model", f["home_pct"], f["draw_pct"], f["away_pct"])
                 + r("Bookmakers", mk["home"], mk["draw"], mk["away"]) + '</table>')
    note_html = "".join(f"<p class='vm-note'>{n}</p>" for n in notes)
    return f"""
      <section class="block">
        <h3>Model v bookmakers <span class="sub">where we agree and disagree</span></h3>
        {table}{note_html}
      </section>"""


BOOK_ORDER = ["William Hill", "Bet365", "BetVictor", "Betfair"]


def bookie_table(f):
    """1X2 prices from each bookmaker with a link to bet with them."""
    o = f.get("odds") or {}
    cols = [("home", f["home"]), ("draw", "Draw"), ("away", f["away"])]
    if not any((o.get(k) or {}).get("books") for k, _ in cols):
        return ""
    cfg = affiliate_config()
    best = {k: max(((o.get(k) or {}).get("books") or {"": 0}).values()) for k, _ in cols}
    rows = []
    for bk in BOOK_ORDER:
        prices = [((o.get(k) or {}).get("books") or {}).get(bk) for k, _ in cols]
        if not any(prices):
            continue
        cells = "".join(
            f'<td class="bk-p{" bk-best" if v and v >= best[k] else ""}">{f"{v:.2f}" if v else "–"}</td>'
            for (k, _), v in zip(cols, prices))
        c = cfg.get(bk) or {}
        link = (f'<a class="bk-go" href="{esc(c["url"])}" target="_blank" rel="{"sponsored " if c.get("aff") else ""}noopener nofollow">Bet</a>'
                if c.get("url") else "")
        rows.append(f'<tr><th>{esc(bk)}</th>{cells}<td>{link}</td></tr>')
    if not rows:
        return ""
    head = "".join(f"<th>{esc(short(n))}</th>" for _, n in cols)
    return f"""
      <section class="block bk-block">
        <h3>Compare bookmakers <span class="sub">match result prices · best price highlighted</span></h3>
        <table class="bk"><tr><th></th>{head}<th></th></tr>{''.join(rows)}</table>
        <p class="halves">Prices change often, so check the final price with the bookmaker. Links open the bookmaker's site and may be affiliate links. 18+ · <a href="{{prefix}}responsible-gambling/">Gamble responsibly</a></p>
      </section>"""


def mirror(rows):
    return "".join(f"<tr><td>{a}</td><th>{lbl}</th><td>{b}</td></tr>" for lbl, a, b in rows)


_PM_LABELS = [("pos", "Possession", "%"), ("xg", "Expected goals", ""), ("sh", "Shots", ""), ("sot", "Shots on target", ""),
              ("co", "Corners", ""), ("fo", "Fouls", ""), ("of", "Offsides", ""), ("sv", "Saves", ""),
              ("pp", "Pass accuracy", "%"), ("yc", "Yellow cards", ""), ("rc", "Red cards", "")]


VAPID_PUBLIC = "BB5-VWMp0PQzam8Qnnok8QdP07wLgs1iGtacsKSumJbR-DOe6E_WqWPRSUePJU2QG5GWbtRVuTZ_7Q6ryMlBSTE"

SW_JS = r"""// FootyPredicts alerts: wakes up on a push, asks the relay what is new for this browser, shows it.
const RELAY = new URL(self.location.href).searchParams.get('r') || '';
async function sha(s) {
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(h)).map(function (b) { return b.toString(16).padStart(2, '0'); }).join('').slice(0, 32);
}
async function getSince() { try { const c = await caches.open('fp-push'); const r = await c.match('since'); return r ? Number(await r.text()) || 0 : 0; } catch (e) { return 0; } }
async function setSince(t) { try { const c = await caches.open('fp-push'); await c.put('since', new Response(String(t))); } catch (e) {} }
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('push', function (e) {
  e.waitUntil((async function () {
    let msgs = [];
    try {
      const sub = await self.registration.pushManager.getSubscription();
      if (sub && RELAY) {
        const id = await sha(sub.endpoint), since = await getSince();
        const r = await fetch(RELAY + (RELAY.indexOf('?') > -1 ? '&' : '?') + 'push=msg&id=' + id + '&since=' + since, { cache: 'no-store' });
        if (r.ok) { const j = await r.json(); msgs = j.messages || []; await setSince(j.ts || Date.now()); }
      }
    } catch (err) {}
    if (!msgs.length) msgs = [{ title: 'FootyPredicts', body: 'There is an update for the clubs you follow.', url: '/superfan/' }];
    if (msgs.length > 3) msgs = msgs.slice(0, 2).concat([{ title: 'FootyPredicts', body: (msgs.length - 2) + ' more updates for your clubs', url: '/superfan/' }]);
    for (const m of msgs) await self.registration.showNotification(m.title, { body: m.body, tag: m.id || undefined, data: { url: m.url || '/' } });
  })());
});
self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || '/';
  e.waitUntil(self.clients.matchAll({ type: 'window' }).then(function (list) {
    for (const c of list) { if (c.url === url && 'focus' in c) return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
"""

ALERTS_JS = r"""(function () {
  var C = window.FP_PUSH || {}; if (!C.url) return;
  function b64(s) { var p = '='.repeat((4 - s.length % 4) % 4), r = atob((s + p).replace(/-/g, '+').replace(/_/g, '/')); var o = new Uint8Array(r.length); for (var i = 0; i < r.length; i++) o[i] = r.charCodeAt(i); return o; }
  function prefs() {
    var clubs = [], leagues = [];
    try { clubs = JSON.parse(localStorage.getItem('fp-clubs') || 'null') || []; if (!clubs.length) { var o = localStorage.getItem('fp-club'); if (o) clubs = [o]; } } catch (e) {}
    try { leagues = (JSON.parse(localStorage.getItem('fp-follow') || '{}').leagues) || []; } catch (e) {}
    return { clubs: clubs, leagues: leagues };
  }
  function supported() { return 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window; }
  function post(mode, body) {
    return fetch(C.url + (C.url.indexOf('?') > -1 ? '&' : '?') + 'push=' + mode, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(body) }).then(function (r) { return r.json(); });
  }
  function reg() { return navigator.serviceWorker.register('/sw.js?r=' + encodeURIComponent(C.url)).then(function () { return navigator.serviceWorker.ready; }); }
  var A = {
    supported: supported,
    on: function () { try { return localStorage.getItem('fp-alerts') === '1'; } catch (e) { return false; } },
    sync: function () {
      if (!A.on() || !supported()) return Promise.resolve();
      return reg().then(function (r) { return r.pushManager.getSubscription(); }).then(function (s) {
        if (!s) return; var p = prefs(); return post('sub', { endpoint: s.endpoint, clubs: p.clubs, leagues: p.leagues });
      }).catch(function () {});
    },
    enable: function () {
      if (!supported()) return Promise.reject(new Error('unsupported'));
      return Notification.requestPermission().then(function (perm) {
        if (perm !== 'granted') throw new Error('denied');
        return reg();
      }).then(function (r) {
        return r.pushManager.getSubscription().then(function (s) { return s || r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(C.key) }); });
      }).then(function (s) {
        var p = prefs(); return post('sub', { endpoint: s.endpoint, clubs: p.clubs, leagues: p.leagues });
      }).then(function (j) { if (!j || !j.ok) throw new Error('server'); try { localStorage.setItem('fp-alerts', '1'); } catch (e) {} });
    },
    disable: function () {
      try { localStorage.removeItem('fp-alerts'); } catch (e) {}
      if (!supported()) return Promise.resolve();
      return navigator.serviceWorker.getRegistration('/').then(function (r) { return r && r.pushManager.getSubscription(); }).then(function (s) {
        if (!s) return; var ep = s.endpoint; return s.unsubscribe().then(function () { return post('unsub', { endpoint: ep }); });
      }).catch(function () {});
    }
  };
  window.FPAlerts = A;
  A.sync();
})();
"""

FORM_JS = """<script>
(function () {
  function close() { var o = document.querySelector('.fm-ov'); if (o) o.remove(); }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function openTable(btn) {
    var el = document.getElementById('lt-data'); if (!el) return;
    var D; try { D = JSON.parse(el.textContent); } catch (_) { return; }
    close();
    var o = document.createElement('div'); o.className = 'fm-ov'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    var box = document.createElement('div'); box.className = 'fm-box fm-wide';
    var x = document.createElement('button'); x.type = 'button'; x.className = 'fm-x'; x.setAttribute('aria-label', 'Close'); x.textContent = '\u00d7';
    var body = document.createElement('div'); box.appendChild(x); box.appendChild(body); o.appendChild(box); document.body.appendChild(o); x.focus();
    var H = btn.getAttribute('data-h'), A = btn.getAttribute('data-a');
    function draw(live) {
      var T = {}; D.rows.forEach(function (r) { T[r.n] = Object.assign({ lv: false }, r); });
      var n = 0;
      live.forEach(function (m) {
        if (m.lg !== D.lg || D.done.indexOf(m.id) > -1 || !T[m.home] || !T[m.away]) return;
        if (['1H','HT','2H','ET','BT','P','LIVE','INT','FT','AET','PEN'].indexOf(m.st) < 0) return;
        if (m.st !== 'FT' && m.st !== 'AET' && m.st !== 'PEN') n++;
        [[m.home, m.hg, m.ag], [m.away, m.ag, m.hg]].forEach(function (z) {
          var r = T[z[0]]; r.lv = true; r.p++; r.gf += z[1]; r.ga += z[2];
          if (z[1] > z[2]) r.w++; else if (z[1] === z[2]) r.d++; else r.l++;
        });
      });
      var L = Object.keys(T).map(function (k) { var r = T[k]; r.pts = r.w * 3 + r.d; r.gd = r.gf - r.ga; return r; });
      L.sort(function (a, b) { return b.pts - a.pts || b.gd - a.gd || b.gf - a.gf || a.n.localeCompare(b.n); });
      var h = '<div class="fm-title"><b>League table</b></div><p class="halves lt-note">' +
        (n ? '<span class="lt-live">\u25cf Live</span> ' + n + ' match' + (n > 1 ? 'es' : '') + ' in play, scores counted as they stand.' : 'Based on finished matches. Live games are added while they are being played.') + '</p>' +
        '<table class="lt"><thead><tr><th>#</th><th class="tl">Team</th><th>P</th><th>W</th><th>D</th><th>L</th><th>GD</th><th>Pts</th></tr></thead><tbody>';
      L.forEach(function (r, i) {
        h += '<tr class="' + (r.n === H || r.n === A ? 'lt-me' : '') + '"><td>' + (i + 1) + '</td><td class="tl">' + esc(r.n) + (r.lv ? ' <span class="lt-dot" title="Playing now">\u25cf</span>' : '') +
          '</td><td>' + r.p + '</td><td>' + r.w + '</td><td>' + r.d + '</td><td>' + r.l + '</td><td>' + (r.gd > 0 ? '+' : '') + r.gd + '</td><td><b>' + r.pts + '</b></td></tr>';
      });
      body.innerHTML = h + '</tbody></table><p class="halves">Ties on points are split by goal difference, then goals scored.</p>';
      var me = body.querySelector('.lt-me'); if (me && me.scrollIntoView && !body.getAttribute('data-s')) { body.setAttribute('data-s', 1); me.scrollIntoView({ block: 'center' }); }
    }
    draw([]);
    if (D.url) fetch(D.url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { if (j && j.matches && document.body.contains(o)) draw(j.matches); }).catch(function () {});
    var iv = setInterval(function () {
      if (!document.body.contains(o)) { clearInterval(iv); return; }
      if (D.url) fetch(D.url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (j) { if (j && j.matches && document.body.contains(o)) draw(j.matches); }).catch(function () {});
    }, 30000);
  }
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  document.addEventListener('click', function (e) {
    var ov = e.target.closest('.fm-ov');
    if (ov && (e.target === ov || e.target.closest('.fm-x'))) { close(); return; }
    var lb = e.target.closest('.lt-btn'); if (lb) { openTable(lb); return; }
    var b = e.target.closest('.fchip'); if (!b) return;
    var t = b.parentNode.querySelector('template'); if (!t) return;
    close();
    var o = document.createElement('div'); o.className = 'fm-ov'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    var box = document.createElement('div'); box.className = 'fm-box';
    var x = document.createElement('button'); x.type = 'button'; x.className = 'fm-x'; x.setAttribute('aria-label', 'Close'); x.textContent = '\\u00d7';
    box.appendChild(x); box.appendChild(t.content.cloneNode(true)); o.appendChild(box); document.body.appendChild(o); x.focus();
  });
})();
</script>"""


def prev_row(m):
    """One past meeting: a score row that opens to goals, cards and match stats."""
    head = (f'<span class="pm-date">{esc(m["date"])}</span><span class="pm-h">{esc(m["home"])}</span>'
            f'<span class="pm-score">{m["hg"]}\u2013{m["ag"]}</span><span class="pm-a">{esc(m["away"])}</span>')
    return f'<details class="pmx"><summary>{head}</summary><div class="pm-body">{pm_body(m)}</div></details>'


def pm_body(m):
    bits = [f'<p class="pm-meta">{esc(m["date"])}'
            + (f' \u00b7 Half-time {m["ht"][0]}\u2013{m["ht"][1]}' if m.get("ht") else "")
            + (f' \u00b7 Referee {esc(m["ref"])}' if m.get("ref") else "") + "</p>"]
    def evlist(items, fmt):
        out = []
        for side in ("h", "a"):
            names = [fmt(x) for x in items if x["t"] == side]
            out.append("<td>" + ("<br>".join(names) if names else '<span class="none">\u2013</span>') + "</td>")
        return "".join(out)
    if "goals" in m:
        bits.append(f'<table class="pm-ev"><tr><th>{esc(m["home"])}</th><th>{esc(m["away"])}</th></tr>'
                    f'<tr class="pm-sec"><td colspan="2">Goals</td></tr><tr>{evlist(m["goals"], lambda x: f"{esc(x["n"])} {x["m"]}&prime;")}</tr>'
                    f'<tr class="pm-sec"><td colspan="2">Cards</td></tr>'
                    f'<tr>{evlist(m["cards"], lambda x: ("&#128997; " if x["r"] else "&#128993; ") + f"{esc(x["n"])} {x["m"]}&prime;")}</tr></table>')
    sx = m.get("sx")
    if sx and sx.get("h") and sx.get("a"):
        rows = []
        for k, lbl, suf in _PM_LABELS:
            h, a = sx["h"].get(k), sx["a"].get(k)
            if h is None and a is None:
                continue
            def fm(v, k=k, suf=suf):
                return "\u2013" if v is None else (f"{v:.1f}" if k == "xg" else f"{v:.0f}{suf}")
            rows.append((lbl, fm(h), fm(a)))
        if rows:
            bits.append(f'<table class="mirror pm-stats"><tr class="names"><td>{esc(m["home"])}</td><th></th><td>{esc(m["away"])}</td></tr>{mirror(rows)}</table>')
    if len(bits) == 1:
        bits.append('<p class="halves">Detailed stats are not available for this match.</p>')
    return "".join(bits)


# ---------------------------------------------------------------- match panel

from pipeline.config import LEAGUES as _LG
LEAGUE_API = {k: v[1] for k, v in _LG.items()}
LEAGUE_API.update({k: v["api"] for k, v in EXTRA.items()})


def league_table_data(slug, api_id, raw=False):
    """Base standings from finished matches; the page adds in-play scores on top."""
    try:
        with open(os.path.join(BASE_DIR, "data", slug, "fixtures_2026.json"), encoding="utf-8") as fh:
            rows = json.load(fh)
    except Exception:
        return {} if raw else ""
    t, done = {}, []
    for r in rows:
        if r.get("status") not in ("FT", "AET", "PEN") or r.get("hg") is None or r.get("ag") is None:
            continue
        done.append(r["id"])
        for n, gf, ga in ((r["home"], r["hg"], r["ag"]), (r["away"], r["ag"], r["hg"])):
            x = t.setdefault(n, {"n": n, "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0})
            x["p"] += 1; x["gf"] += gf; x["ga"] += ga
            x["w" if gf > ga else "d" if gf == ga else "l"] += 1
    if not t:
        return {} if raw else ""
    data = {"url": _live_url(), "lg": api_id, "rows": list(t.values()), "done": done}
    if raw:
        return data
    return '<script type="application/json" id="lt-data">' + json.dumps(data).replace("</", "<\\/") + "</script>"


def lineup_section(f):
    """Starting XI for both teams, shown once the line-ups are confirmed."""
    lu = LINEUPS.get(str(f["id"]))
    home, away = f["home"], f["away"]
    if not lu or not lu.get("home") or not lu.get("away") or not lu["home"].get("xi"):
        return (f'<section class="block"><h3>Line-ups</h3><p class="halves">Confirmed line-ups appear here about an hour before kick-off.</p></section>')
    picked = set()
    for side in ("home", "away"):
        for k in ("scorers", "bookings"):
            for p in (f["players"][side].get(k) or []):
                picked.add(str(p.get("id")))
    order = {"G": 0, "D": 1, "M": 2, "F": 3}
    def col(side, team):
        t = lu[side]
        rows = []
        for p in sorted(t["xi"], key=lambda q: order.get(q.get("pos"), 9)):
            n = shirt(p["id"])
            tag = shirt_html(n, team) if n is not None else ""
            hot = " lu-hot" if str(p["id"]) in picked else ""
            rows.append(f'<li class="lu-p{hot}">{tag}<span>{esc(p["name"])}</span></li>')
        subs = [PLAYER_NAMES.get(str(i)) for i in (t.get("subs") or [])]
        subs = [x for x in subs if x]
        sub_html = f'<p class="lu-subs"><b>Subs:</b> {esc(", ".join(subs))}</p>' if subs else ""
        form = f' <span class="sub">{esc(t["formation"])}</span>' if t.get("formation") else ""
        return f'<div class="lu-t"><h4>{esc(team)}{form}</h4><ul>{"".join(rows)}</ul>{sub_html}</div>'
    return (f'<section class="block"><h3>Confirmed line-ups <span class="sub">starting players, highlighted = one of our picks</span></h3>'
            f'<div class="lu">{col("home", home)}{col("away", away)}</div></section>')


def render_match(f, i):
    day, time_, _ = kickoff(f)
    home, away = f["home"], f["away"]
    team, p, cap = most_likely(f)
    risk = (f'<span class="stub-risk">Draw risk · draw {f["draw_pct"]:.0f}%</span>' if draw_risk(f) else "")

    if f.get("referee"):
        avg = (f' <span class="ref-avg">({f["ref_cards"]:.1f} cards per game, {f["ref_games"]} games)</span>'
               if f.get("ref_cards") is not None else ' <span class="ref-avg">(no card history yet)</span>')
        ref = f'<p class="ref">Referee <b>{esc(f["referee"])}</b>{avg}</p>'
    elif f.get("euro"):
        ref = ""
    else:
        ref = '<p class="ref">Referee <b>to be confirmed</b></p>'

    pl = f["players"]
    def dfd(side):
        d = pl[side].get("defender")
        if not d:
            return '<span class="none">No pick</span>'
        num = shirt(d.get("id"))
        tag = shirt_html(num, f[side]) if num is not None else ""
        return f"<span>{tag}{esc(d['name'])} <small>{d['sot']} on target</small></span>"
    players = mirror([
        ("To score", names(f, pl["home"]["scorers"], home, "scorer"), names(f, pl["away"]["scorers"], away, "scorer")),
        ("To be booked", names(f, pl["home"]["bookings"], home, "booked"), names(f, pl["away"]["bookings"], away, "booked")),
        ("Defender shot on target", dfd("home"), dfd("away")),
    ])

    inj = f.get("injuries") or {"home": [], "away": []}
    inj_block = f"""
      <section class="block">
        <h3>Injuries &amp; suspensions <span class="sub">players ruled out are left out of the picks above</span></h3>
        <table class="mirror players"><tr class="names"><td>{esc(home)}</td><th></th><td>{esc(away)}</td></tr>{mirror([("Not available", injury_list(inj["home"]), injury_list(inj["away"]))])}</table>
      </section>"""

    euro = bool(f.get("euro"))
    g = f["goals"] or {}
    goals = "" if euro else mirror([
        ("To score", pct(g["home"]["any"]), pct(g["away"]["any"])),
        ("Score in 1st half", pct(g["home"]["fh"]), pct(g["away"]["fh"])),
        ("Score in 2nd half", pct(g["home"]["sh"]), pct(g["away"]["sh"])),
        ("Expected goals", f"{f['xg_home']:.1f}", f"{f['xg_away']:.1f}"),
    ])

    fh, fa = f["form"]["home"], f["form"]["away"]
    def fv(s, k):
        return "—" if not s else (str(s["played"]) if k == "played" else pct(s[k]))
    form = "" if euro else mirror([("Played", fv(fh, "played"), fv(fa, "played")), ("Win", fv(fh, "win"), fv(fa, "win")),
                   ("Over 2.5 goals", fv(fh, "over25"), fv(fa, "over25")), ("Both teams scored", fv(fh, "btts"), fv(fa, "btts"))])
    small = [s["played"] for s in (fh, fa) if s]
    form_note = ('<p class="halves">Early-season sample: percentages are based on only a few games '
                 'and will settle as more are played.</p>') if small and min(small) < 5 else ""

    prev = "".join(prev_row(m) for m in f["previous"])
    prev_block = f"""
      <section class="block"><h3>Last meetings</h3><p class="halves pm-tip">Tap a match for the full details.</p><div class="pm">{prev}</div></section>""" if prev else ""

    euro_note = ('<p class="halves euro-note"><b>European match.</b> Predictions use results only, with league strength '
                 'adjusted. Injuries and referee cards are not included yet.</p>') if euro else ""
    has_pl = any(f["players"][x]["scorers"] or f["players"][x]["bookings"] for x in ("home", "away"))
    players_sec = "" if (euro and not has_pl) else f"""
      <section class="block">
        <h3>Players to watch{" <span class=\"sub\">from the confirmed line-ups</span>" if f.get("lineup_confirmed") else ""}</h3>
        <table class="mirror players"><tr class="names"><td>{esc(home)}</td><th></th><td>{esc(away)}</td></tr>{players}</table>
      </section>"""
    inj_sec = "" if euro else inj_block
    goals_sec = f"""
      <section class="block">
        <h3>Goals</h3>
        <table class="mirror">{mirror([("Expected goals", f"{f['xg_home']:.1f}", f"{f['xg_away']:.1f}")])}</table>
      </section>""" if euro else f"""
      <section class="block">
        <h3>Goals</h3>
        <table class="mirror">{goals}</table>
        <p class="halves">Chance of a goal in the 1st half <b>{pct(g['match_fh'])}</b> · 2nd half <b>{pct(g['match_sh'])}</b></p>
      </section>"""
    vh, va = (f.get("venue") or {}).get("home"), (f.get("venue") or {}).get("away")
    def vv(s, k, fmt="{}", suffix=""):
        v = None if not s else s.get(k)
        return "&mdash;" if v is None else fmt.format(v) + suffix
    def last5(s, side):
        if not s or not s.get("last5"):
            return "&mdash;"
        games = s.get("games") or []
        out = []
        for c, gm in zip(s["last5"], games):
            mine, theirs = (gm["hg"], gm["ag"]) if side == "home" else (gm["ag"], gm["hg"])
            opp = gm["away"] if side == "home" else gm["home"]
            tip = f'{"vs" if side == "home" else "at"} {opp} {gm["hg"]}\u2013{gm["ag"]} \u00b7 {gm["date"]}'
            title = f'<div class="fm-title"><b>{esc(gm["home"])} {gm["hg"]}\u2013{gm["ag"]} {esc(gm["away"])}</b></div>'
            out.append(f'<span class="fchip-w"><button type="button" class="fchip f{c}" data-tip="{esc(tip)}" aria-label="{esc(tip)}">{c}</button>'
                       f'<template>{title}{pm_body(gm)}</template></span>')
        return "".join(out)
    venue_sec = "" if (euro or not (vh or va)) else f"""
      <section class="block">
        <h3>Home and away form <span class="sub">{esc(home)} at home v {esc(away)} away, this season</span></h3>
        <table class="mirror">{mirror([
            ("Record (W-D-L)", f"{vh['w']}-{vh['d']}-{vh['l']}" if vh else "&mdash;", f"{va['w']}-{va['d']}-{va['l']}" if va else "&mdash;"),
            ("Last 5", last5(vh, "home"), last5(va, "away")),
            ("Goals scored a game", vv(vh, "gf", "{:.1f}"), vv(va, "gf", "{:.1f}")),
            ("Goals conceded a game", vv(vh, "ga", "{:.1f}"), vv(va, "ga", "{:.1f}")),
            ("Clean sheets", vv(vh, "cs", "{}", "%"), vv(va, "cs", "{}", "%")),
            ("Failed to score", vv(vh, "fts", "{}", "%"), vv(va, "fts", "{}", "%")),
            ("Shots a game", vv(vh, "sh", "{:.1f}"), vv(va, "sh", "{:.1f}")),
            ("Shots on target a game", vv(vh, "sot", "{:.1f}"), vv(va, "sot", "{:.1f}")),
            ("Corners a game", vv(vh, "co", "{:.1f}"), vv(va, "co", "{:.1f}")),
            ("Yellow cards a game", vv(vh, "yc", "{:.1f}"), vv(va, "yc", "{:.1f}")),
        ])}</table>
      </section>"""
    form_sec = "" if euro else f"""
      <section class="block">
        <h3>This season <span class="sub">home record v away record</span></h3>
        <table class="mirror">{form}</table>{form_note}
      </section>"""

    return f"""
    <article id="m{i}" class="match" role="tabpanel" data-fid="{f["id"]}" hidden>
      <header class="match-head">
        <div class="kick">{esc(day)} · {esc(time_)} <button type="button" class="fav-btn" data-fav="{f["id"]}" aria-pressed="false">&#9734; Track this match</button> {('<button type="button" class="lt-btn" data-h="' + esc(home) + '" data-a="' + esc(away) + '">&#9776; League table</button>') if not euro else ""}</div>
        <h2 class="fixture"><span class="fx-t">{tlogo(home, 40, "tl tl-lg")}{esc(home)}</span><span class="vs">v</span><span class="fx-t">{tlogo(away, 40, "tl tl-lg")}{esc(away)}</span></h2>
        {ref}
        <div class="threeway" aria-label="Result chances">
          <div class="tw-bar"><span class="tw-h" style="flex:{f['home_pct']}"></span><span class="tw-d" style="flex:{f['draw_pct']}"></span><span class="tw-a" style="flex:{f['away_pct']}"></span></div>
          <div class="tw-legend"><span>Home {f['home_pct']:.0f}%</span><span>Draw {f['draw_pct']:.0f}%</span><span>Away {f['away_pct']:.0f}%</span></div>
          <div class="picks3">
            {sel(f, "1x2", "home", f"{home} to win", odds_of(f, "home"), f["home_pct"] / 100, text=short(home))}
            {sel(f, "1x2", "draw", "Draw", odds_of(f, "draw"), f["draw_pct"] / 100)}
            {sel(f, "1x2", "away", f"{away} to win", odds_of(f, "away"), f["away_pct"] / 100, text=short(away))}
          </div>
        </div>
        <div class="markets">
          {meter("Over 2.5 goals", f["over25"],
                 sel(f, "ou25", "over25", "Over 2.5 goals", odds_of(f, "over25"), f["over25"] / 100, "Over")
                 + sel(f, "ou25", "under25", "Under 2.5 goals", odds_of(f, "under25"), 1 - f["over25"] / 100, "Under"))}
          {meter("Both teams to score", f["btts"],
                 sel(f, "btts", "btts_yes", "Both teams to score", odds_of(f, "btts_yes"), f["btts"] / 100, "Yes")
                 + sel(f, "btts", "btts_no", "Both teams to score - No", odds_of(f, "btts_no"), 1 - f["btts"] / 100, "No"))}
          {"" if euro else cards_block(f)}
        </div>
        <div class="stub">
          <span class="stub-label" style="background:{_hex(_mix(_rgb(team_colour(team)), (0, 0, 0), .5))}">Favoured</span>
          {risk}
          <span class="stub-team">{esc(team)}</span>
          {ring(p, team, f["id"])}
          <span class="stub-cap">{cap}</span>
        </div>
      </header>
      {euro_note}
      {news_block(f)}
      {view_block(f)}
      {lineup_section(f) if not euro else ""}
      {players_sec}
      {bookie_table(f)}
      {inj_sec}
      {goals_sec}
      {form_sec}
      {venue_sec}
      {prev_block}
    </article>"""


def chip(f, i, href="#"):
    day, time_, _ = kickoff(f)
    team, p, _ = most_likely(f)
    risk = " · draw risk" if draw_risk(f) else ""
    tag = "a" if href != "#" else "button"
    attr = (f'href="{href}#m{i}"' if href != "#" else f'role="tab" data-tab="m{i}" aria-controls="m{i}" aria-selected="false"')
    return f"""
      <{tag} class="chip" data-ko="{f['kickoff']}Z" {attr}>
        <span class="chip-when">{esc(day)} {esc(time_)}</span>
        <span class="chip-teams"><span class="ct">{tlogo(f['home'], 16)}{esc(short(f['home']))}</span> <i>v</i> <span class="ct">{tlogo(f['away'], 16)}{esc(short(f['away']))}</span></span>
        <span class="chip-pick">{esc(short(team))} {p:.0f}%{risk}</span>
      </{tag}>"""


# ---------------------------------------------------------------- pages

def league_nav(leagues, current, prefix):
    links = [f'<a href="{prefix}scores/" class="lg{" on" if current == "scores" else ""}">Live scores</a>',
             f'<a href="{prefix}" class="lg{" on" if current is None else ""}">All leagues</a>']
    for d in leagues:
        on = " on" if current == d["league"] else ""
        links.append(f'<a href="{prefix}{d["league"]}/" class="lg{on}">{esc(d["name"])}</a>')
    links.append(f'<a href="{prefix}live/" class="lg{" on" if current == "live" else ""}">Live</a>')
    links.append(f'<a href="{prefix}superfan/" class="lg{" on" if current == "superfan" else ""}">Superfan</a>')
    links.append(f'<a href="{prefix}quiz/" class="lg{" on" if current == "quiz" else ""}">Daily quiz</a>')
    links.append(f'<a href="{prefix}fantasy/" class="lg{" on" if current == "fantasy" else ""}">Fantasy captains</a>')
    if HOW_WE_DID_ON:
        links.append(f'<a href="{prefix}track-record/" class="lg lg-tr{" on" if current == "track-record" else ""}">How we did</a>')
    return '<nav class="leagues" aria-label="Leagues">' + "".join(links) + "</nav>"


def track_record_page(leagues, upd):
    tr = os.path.join(BASE_DIR, "data", "track_record")
    try:
        with open(os.path.join(tr, "matches.json"), encoding="utf-8") as fh:
            matches = json.load(fh)
    except (FileNotFoundError, ValueError):
        matches = []
    euro_matches = [m for m in matches if m.get("league") in EURO_ORDER] if SHOW_EUROPE else []
    matches = [m for m in matches if m.get("league") not in EURO_ORDER]    # domestic record stays separate
    summary = {"overall": {"matches": 0}, "leagues": {}}
    if SHOW_TRACK_RECORD:       # totals and percentages: private, only when you build it on your own computer
        try:
            with open(os.path.join(tr, "summary.json"), encoding="utf-8") as fh:
                summary = json.load(fh)
        except (FileNotFoundError, ValueError):
            pass
    o = summary["overall"]
    n = len(matches)

    def rate(a, b):
        return f"{a} of {b} <small>({100 * a / b:.0f}%)</small>" if b else "—"

    if not n:
        body = '<section class="block"><p>No finished matches yet. Results appear here the morning after each game.</p></section>'
    else:
        first = min(m["kickoff"] for m in matches)[:10]
        since = datetime.fromisoformat(first).strftime("%d %b %Y")
        private = ""
        if SHOW_TRACK_RECORD:
            hero = f"""
      <section class="tr-hero">
        <div class="tr-big"><b>{100 * o['result_correct'] / n:.0f}%</b><span>of match results called right<br>{o['result_correct']} of {n} matches since {since}</span></div>
        <p class="tr-calib">Our picks carried an average chance of <b>{o['avg_pick_pct']:.0f}%</b>. Over many games a well-calibrated model lands close to that figure; good weeks and bad weeks even out.</p>
      </section>"""
            mk = [
                ("Over 2.5 goals", o.get("over25_expected"), o.get("over25_happened"), rate(o.get("over25_correct", 0), n), n),
                ("Both teams to score", o.get("btts_expected"), o.get("btts_happened"), rate(o.get("btts_correct", 0), n), n),
                ("Over 4.5 cards", o.get("cards5_expected"), o.get("cards5_happened"), rate(o.get("cards5_correct", 0), o.get("cards_matches", 0)), o.get("cards_matches", 0)),
                *([("Cards per match <small>(average)</small>", o["cards_exp_avg"], o["cards_actual_avg"],
                    f"typical miss ±{o['cards_mae']:.1f}", None)] if o.get("cards_exp_avg") is not None else []),
                ("Players to score", o.get("scorers_expected"), o.get("scorers_hits"), f"{o.get('scorers_picks', 0)} picks", None),
                ("Players to be booked", o.get("bookings_expected"), o.get("bookings_hits"), f"{o.get('bookings_picks', 0)} picks", None),
            ]
            mk_rows = "".join(f"<tr><th>{a}</th><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d, _ in mk)
            markets = f"""
      <section class="block"><h3>Markets <span class="sub">how often it happened v how often the model expected it</span></h3>
        <table class="tr-table"><tr><th></th><td>Model expected</td><td>Happened</td><td>Calls right</td></tr>{mk_rows}</table></section>"""
            lg_rows = "".join(
                f"<tr><th><a href='../{k}/'>{esc(v['name'])}</a></th><td>{v['matches']}</td><td>{rate(v['result_correct'], v['matches'])}</td>"
                f"<td>{v['scorers_hits']} of {v['scorers_picks']}</td></tr>"
                for k, v in sorted(summary["leagues"].items(), key=lambda kv: LEAGUE_ORDER.index(kv[0]) if kv[0] in LEAGUE_ORDER else 99))
            by_league = f"""
      <section class="block"><h3>By league</h3>
        <table class="tr-table"><tr><th></th><td>Matches</td><td>Results right</td><td>Scorer picks</td></tr>{lg_rows}</table></section>"""
            private = hero + markets + by_league
        def surname(x):
            w = [t for t in re.sub(r"[^a-z ]", " ", unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower()).split() if len(t) > 1]
            return w[-1] if w else ""

        def goals_col(m, team):
            picked = {surname(x["name"]) for x in m.get("scorers", []) if x["team"] == team}
            items = [g for g in m.get("goal_events", []) if g["team"] == team]
            if not items:
                return '<li class="none">–</li>'
            return "".join(
                f'<li class="{"hit" if surname(g["name"]) in picked else ""}"><span class="min">{g.get("minute") or ""}{"&prime;" if g.get("minute") else ""}</span>'
                f'<span class="ico">&#9917;</span>{esc(g["name"])}</li>' for g in items)

        def cards_col(m, team):
            picked = {surname(x["name"]) for x in m.get("bookings", []) if x["team"] == team}
            items = [c for c in m.get("card_events", []) if c["team"] == team]
            if not items:
                return '<li class="none">–</li>'
            return "".join(
                f'<li class="{"hit" if surname(c["name"]) in picked else ""}"><span class="min">{c.get("minute") or ""}{"&prime;" if c.get("minute") else ""}</span>'
                f'<span class="card {"red" if c["card"] == "Red" else "yellow"}"></span>{esc(c["name"])}</li>' for c in items)

        def mk_chips(m):
            out = []
            def chip_(text, hit):
                out.append(f'<span class="mk {"ok" if hit else "miss"}">{text} {"&#10003;" if hit else "&#10007;"}</span>')
            if m.get("over25_p") is not None and m.get("over25") is not None:
                over = m["over25_p"] >= 50
                chip_("Over 2.5 goals" if over else "Under 2.5 goals", over == bool(m["over25"]))
            if m.get("btts_p") is not None and m.get("btts") is not None:
                yes = m["btts_p"] >= 50
                chip_("Both teams score" if yes else "Not both score", yes == bool(m["btts"]))
            if m.get("cards5_p") is not None and m.get("cards") is not None:
                over = m["cards5_p"] >= 50
                chip_("Over 4.5 cards" if over else "Under 4.5 cards", over == (m["cards"] > 4.5))
            return f'<div class="mks">{"".join(out)}</div>' if out else ""

        def match_card(m):
            d = datetime.fromisoformat(m["kickoff"][:19]).strftime("%H:%M")
            if m["correct"]:
                mark = '<span class="ok">&#10003; right</span>'
            else:
                mark = f'<span class="miss">&#10007; {"it was a draw" if m.get("actual") == "Draw" else "other result"}</span>'
            pick = "Draw" if m["pick"] == "Draw" else (m["home"] if m["pick"] == "Home" else m["away"])
            return f"""
        <details class="rc">
          <summary>
            <span class="rc-line"><span class="t">{esc(short(m['home']))}</span><b>{m['score']}</b><span class="t">{esc(short(m['away']))}</span></span>
            <span class="rc-pick">{d} · pick <b>{esc(short(pick))}</b> {m['pick_pct']:.0f}% {mark}</span>
          </summary>
          <div class="rc-body">
            <p class="rc-lg">{esc(m['league_name'])}</p>
            {mk_chips(m)}
            <div class="rc-cols">
              <div><h4 class="tn">{esc(short(m['home']))}</h4><h4>Goals</h4><ul>{goals_col(m, m['home'])}</ul><h4>Cards</h4><ul>{cards_col(m, m['home'])}</ul></div>
              <div><h4 class="tn">{esc(short(m['away']))}</h4><h4>Goals</h4><ul>{goals_col(m, m['away'])}</ul><h4>Cards</h4><ul>{cards_col(m, m['away'])}</ul></div>
            </div>
          </div>
        </details>"""

        def every_section(items_all, heading, sub, open_first=True):
            ms = sorted(items_all, key=lambda m: m["kickoff"], reverse=True)[:400]
            days = {}
            for m in ms:
                days.setdefault(m["kickoff"][:10], []).append(m)
            latest = datetime.fromisoformat(next(iter(days))).date()

            def day_block(day, items, open_):
                right = sum(1 for m in items if m["correct"])
                title = datetime.fromisoformat(day).strftime("%a %d %b")
                return (f'<details class="day"{" open" if open_ else ""}><summary><span class="dt">{title}</span>'
                        f'<span class="dsum">{right} of {len(items)} results right</span></summary>'
                        f'<div class="rc-list">{"".join(match_card(m) for m in items)}</div></details>')

            recent_html, older_html, older_n = [], [], 0
            for i, (day, items) in enumerate(days.items()):
                if (latest - datetime.fromisoformat(day).date()).days < 7:
                    recent_html.append(day_block(day, items, open_first and i < 1))
                else:
                    older_html.append(day_block(day, items, False))
                    older_n += len(items)
            older = (f'<details class="older"><summary>Show older matches ({older_n})</summary>{"".join(older_html)}</details>'
                     if older_html else "")
            return f"""
      <section class="block"><h3>{heading} <span class="sub">{sub}</span></h3>
        {"".join(recent_html)}{older}</section>"""

        recent = every_section(matches, "Every match", "newest first; tap a day or a match to open it. Highlighted names were our player picks.")
        euro_sec = every_section(euro_matches, "Champions League and Europa League",
                                 "tracked separately from the domestic leagues, because European matches are harder to call.", False) if euro_matches else ""
        # whichever list has the most recent results goes first
        euro_latest = max((m["kickoff"] for m in euro_matches), default="")
        dom_latest = max((m["kickoff"] for m in matches), default="")
        body = private + ((euro_sec + recent) if euro_latest > dom_latest else (recent + euro_sec))
    body += """
      <section class="block tr-method"><h3>How this is checked</h3>
        <p>Only predictions published before kick-off count, and they can't be changed afterwards. Results are checked automatically each morning.</p>
        <p><b>Model update, 23 Oct 2026:</b> predictions now factor in injuries and suspensions, and flag close or thin-data matches. Earlier matches used the previous model.</p></section>"""
    return page("Football prediction results: how accurate are our tips? | FootyPredicts",
                "Every FootyPredicts prediction is published before kick-off and checked against the result. See exactly how many we got right.",
                league_nav(leagues, "track-record", "../"), f"Results · updated {upd}", "", body, "../", "track-record/")


def affiliate_config():
    try:
        with open(os.path.join(BASE_DIR, "affiliates.json"), encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        raw = {}
    return {k: {"url": v.get("tracking_url") or v.get("url") or "", "aff": bool(v.get("tracking_url"))}
            for k, v in raw.items() if isinstance(v, dict)}


def responsible_page(leagues):
    body = """
      <section class="block"><h3>Responsible gambling</h3>
        <p><b>You must be 18 or over to gamble.</b> FootyPredicts shows football predictions and prices from bookmakers.
        We do not take bets, hold money or run an account for you.</p>
        <p>Predictions are probabilities. Even a good model is wrong often, and bookmakers build a margin into every price,
        so most people who bet lose money over time. Never bet money you need for rent, bills or food, and never chase losses.</p>
        <p>Set a deposit limit with your bookmaker, take regular breaks, and stop if it stops being fun.</p></section>
      <section class="block"><h3>Free, confidential help</h3>
        <ul>
          <li><a href="https://www.begambleaware.org" rel="noopener">BeGambleAware.org</a> – advice and support</li>
          <li>National Gambling Helpline – <b>0808 8020 133</b> (free, 24 hours)</li>
          <li><a href="https://www.gamstop.co.uk" rel="noopener">GAMSTOP</a> – block yourself from UK online gambling sites</li>
          <li><a href="https://www.gamcare.org.uk" rel="noopener">GamCare</a> – support and live chat</li>
        </ul></section>
      <section class="block"><h3>How this site is funded</h3>
        <p>Where we link to a bookmaker, the link may be an <b>affiliate link</b>: if you sign up through it, we may earn a commission.
        Links do not change our predictions, and the results page shows how our picks turned out.</p></section>"""
    return page("Responsible gambling – FootyPredicts",
                "Help with gambling, how FootyPredicts is funded, and an 18+ reminder.",
                league_nav(leagues, None, "../"), "Responsible gambling", "", body, "../", "responsible-gambling/")


def head_tags(title, desc, path):
    url = SITE_URL + path
    return (f'<link rel="canonical" href="{url}">\n'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="FootyPredicts">\n'
            f'<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">\n'
            f'<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE_URL}og.png">\n'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}">\n'
            f'<meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{SITE_URL}og.png">\n'
            f'<meta name="theme-color" content="#0f3d2e">')


def page(title, desc, nav, sub, chips, body, prefix, path=""):
    html = PAGE.format(title=esc(title), desc=esc(desc), nav=nav, sub=sub, chips=chips, body=body,
                       css=CSS, extra_css=EXTRA_CSS, prefix=prefix)
    html = html.replace("{prefix}", prefix)
    on_live = path == "" or path.rstrip("/") in LEAGUE_ORDER or path.rstrip("/") in EURO_ORDER
    html = html.replace("__LIVESTRIP__", '<section id="myfav" class="live" hidden></section><section id="live" class="live" aria-live="polite" hidden></section>' if on_live else "")
    if path == "":
        ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "FootyPredicts", "url": SITE_URL,
              "description": "Live football scores and free predictions: win chances, expected goals, likely scorers and cards."}
        html = html.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld).replace("</", "<\\/") + "</script></head>", 1)
    import live_page
    html = html.replace("__PRESSURE_JS__", live_page.PRESSURE_JS)
    html = html.replace("__SHIRTPATH__", SHIRT_PATH)
    html = html.replace("__LIVEDATA__", json.dumps({"url": _live_url() if on_live else "", "picks": LIVE_PICKS,
                                                       "league": path.rstrip("/") if (path.rstrip("/") in LEAGUE_ORDER or path.rstrip("/") in EURO_ORDER) else ""}).replace("</", "<\\/"))
    html = html.replace("__DECOR__", DECOR_DEFS).replace("__HEAD__", head_tags(esc(title), esc(desc), path))
    html = html.replace("</body>", HIDE_PLAYED_JS + "</body>", 1) if "data-ko=" in html else html
    html = html.replace("</body>", FORM_JS + "</body>", 1) if ("fchip" in html or "lt-btn" in html or 'id="ls"' in html) else html
    return html.replace("__BOOKIES__", json.dumps(affiliate_config()).replace("</", "<\\/"))


# Safety net: the pages are rebuilt a few times a day, so a match that has already been played can still be on a page.
# This hides anything that kicked off more than 2h45m ago, in the visitor's browser, with no waiting for the next update.
HIDE_PLAYED_JS = """<script>(function(){try{var cut=Date.now()-165*60000,gone=0;
document.querySelectorAll('[data-ko]').forEach(function(e){var t=Date.parse(e.getAttribute('data-ko'));if(t&&t<cut){e.hidden=true;e.style.display='none';gone++;}});
if(!gone)return;
document.querySelectorAll('.league-block').forEach(function(b){if(!b.querySelector('.row:not([hidden])'))b.style.display='none';});
}catch(e){}})();</script>"""


FANTASY_TOP = []


def quiz_promo(leagues):
    """Quiz card: in the empty left margin on wide screens, and as a banner under the pick of the day on narrow ones."""
    card = """<a class="qp-card" href="quiz/"><span class="qp-tag">Daily quiz</span><b class="qp-h">10 new questions every day</b>
        <span class="qp-s">Pick the best of three, guess the player. Keep your streak going.</span><span class="qp-go" data-qp="go">Play today&rsquo;s quiz &rarr;</span></a>"""
    js = """<script>(function(){try{var s=JSON.parse(localStorage.getItem('fp-quiz-v1'))||{};var d=Math.floor((Date.now()-Date.UTC(2026,10,6))/864e5)+1;
      var done=s.days&&s.days[d];document.querySelectorAll('[data-qp]').forEach(function(e){e.textContent=done?('Done today: '+done.s+'/10 \u00b7 '+(s.streak||1)+' day streak'):(s.streak?('Keep your '+s.streak+' day streak \u2192'):'Play today\u2019s quiz \u2192');});}catch(e){}})();</script>"""
    fantasy_page(leagues, "")      # fills FANTASY_TOP
    names = ", ".join(f'{esc(c["name"])} {c["inv"]:.0f}%' for c in FANTASY_TOP[:3])
    fan = f"""<a class="qp-card qp-fan" href="fantasy/"><span class="qp-tag qp-tag2">Fantasy captains</span><b class="qp-h">Who to captain this week</b>
        <span class="qp-s">{names or "Players ranked by chance to score or assist."}</span><span class="qp-go">See the shortlist &rarr;</span></a>""" if FANTASY_TOP else ""
    return f'<aside class="qp-side">{card}{fan}</aside><div class="qp-inline">{card}{fan}</div>{js}'


def pick_of_day(leagues):
    """The single match we are most sure about in the next day or so (skips low-data and close calls)."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    best = None
    for hours in (30, 54):
        for d in leagues:
            for i, f in enumerate(d["fixtures"]):
                ko = datetime.fromisoformat(f["kickoff"]).replace(tzinfo=None)
                if not (now < ko <= now + timedelta(hours=hours)):
                    continue
                if f["pick"] == "Draw" or f.get("low_data") or f.get("call_reason") or draw_risk(f):
                    continue
                p = max(f["home_pct"], f["away_pct"])
                if best is None or p > best[0]:
                    best = (p, d, i, f)
        if best:
            break
    if not best:
        return ""
    p, d, i, f = best
    team, _, _ = most_likely(f)
    day, time_, _ = kickoff(f)
    side = "home" if f["pick"] == "Home" else "away"
    sc = f["players"][side]["scorers"]
    extra = f' Most likely scorer: <b>{esc(sc[0]["name"])}</b> ({sc[0]["p"]:.0f}%).' if sc else ""
    return f"""
      <section class="potd" data-ko="{f['kickoff']}Z">
        <span class="potd-tag">Pick of the day</span>
        <h2><a href="{d['league']}/#m{i}">{esc(f['home'])} <i>v</i> {esc(f['away'])}</a></h2>
        <p><b>{esc(team)}</b> to win, <b>{p:.0f}%</b> chance. Expected goals {f['xg_home']:.1f} to {f['xg_away']:.1f}.{extra}</p>
        <p class="potd-sub">{esc(d['name'])} · {esc(day)} {esc(time_)} · the match our model is most confident about. Probabilities, not guarantees.</p>
      </section>"""


def fantasy_page(leagues, upd):
    """Captain shortlist for fantasy football: the players with the best chance to score in the next round of Premier League games."""
    pl = next((d for d in leagues if d["league"] == "premier-league"), None)
    cands, defs = [], []
    if pl:
        fx = pl["fixtures"]
        first = datetime.fromisoformat(fx[0]["kickoff"]) if fx else None
        for f in fx:
            if first and datetime.fromisoformat(f["kickoff"]) - first > timedelta(days=5):
                continue
            day, time_, _ = kickoff(f)
            for team, opp, ven, opp_xg, side in ((f["home"], f["away"], "H", f["xg_away"], "home"), (f["away"], f["home"], "A", f["xg_home"], "away")):
                d_ = f["players"][side].get("defender")
                defs.append({"team": team, "opp": opp, "ven": ven, "cs": 100 * math.exp(-opp_xg), "oxg": opp_xg,
                             "when": f"{day} {time_}", "d": d_["name"] if d_ else ""})
            for side, team, opp, win, xg in (("home", f["home"], f["away"], f["home_pct"], f["xg_home"]),
                                             ("away", f["away"], f["home"], f["away_pct"], f["xg_away"])):
                doubt = {x["name"] for x in (f.get("injuries") or {}).get(side, []) if "missing" not in x["type"].lower()}
                pls = f["players"][side].get("cap") or [dict(x, g=x["p"], a=0, inv=x["p"]) for x in f["players"][side]["scorers"]]
                for pk in pls:
                    cands.append({"name": pk["name"], "id": pk["id"], "team": team, "opp": opp, "ven": "H" if side == "home" else "A",
                                  "p": pk["g"], "a": pk["a"], "inv": pk["inv"], "win": win, "xg": xg, "when": f"{day} {time_}", "doubt": pk["name"] in doubt})
    cands.sort(key=lambda c: (c["inv"] + 0.15 * c["win"]), reverse=True)
    top = cands[:12]
    FANTASY_TOP[:] = top[:3]
    rows = "".join(f"""
        <tr><td class="fc-n">{n}</td>
          <td class="fc-p">{shirt_html(shirt(c['id']), c['team']) if shirt(c['id']) else ''}<b>{esc(c['name'])}</b>{' <em class="fc-doubt">doubtful</em>' if c['doubt'] else ''}<span>{esc(short(c['team']))} ({c['ven']}) v {esc(short(c['opp']))} · {esc(c['when'])}</span></td>
          <td class="fc-v"><b>{c['inv']:.0f}%</b><span>goal or assist</span></td>
          <td class="fc-v fc-xg"><b>{c['p']:.0f}%</b><span>to score</span></td>
          <td class="fc-v fc-xg"><b>{c['a']:.0f}%</b><span>to assist</span></td>
          <td class="fc-v"><b>{c['win']:.0f}%</b><span>team win</span></td></tr>""" for n, c in enumerate(top, 1))
    defs.sort(key=lambda x: x["cs"], reverse=True)
    cs_rows = "".join(f"""
        <tr><td class="fc-n">{n}</td>
          <td class="fc-p"><b>{esc(c['team'])}</b><span>({c['ven']}) v {esc(short(c['opp']))} · {esc(c['when'])}</span></td>
          <td class="fc-v"><b>{c['cs']:.0f}%</b><span>clean sheet</span></td>
          <td class="fc-v fc-xg"><b>{c['oxg']:.1f}</b><span>goals against</span></td></tr>""" for n, c in enumerate(defs[:8], 1))
    cs_sec = f"""
      <section class="block">
        <h3>Best clean sheet chances <span class="sub">for defenders and goalkeepers</span></h3>
        <p class="halves">The chance each team concedes no goals, from the number of goals the model expects the opponent to score. Pick your defenders and goalkeeper from the top of this list.</p>
        <table class="fc">{cs_rows}</table>
      </section>""" if defs else ""
    if top:
        body = f"""
      <section class="block">
        <h3>Captain shortlist <span class="sub">next round of Premier League matches</span></h3>
        <p class="halves">Ranked by each player's chance to score or assist in the match, with a small bonus for a team likely to win. Players ruled out are never listed; doubtful players are flagged, so check team news before you lock in.</p>
        <table class="fc">{rows}</table>
      </section>
      {cs_sec}
      <section class="block"><h3>How to use this</h3>
        <p>Goals and assists are the biggest source of points for a captain, but the model can't see bonus points, saves or rotation. Clean sheets are covered in the second table. Treat the list as a shortlist and use your own judgement. These are probabilities, not guarantees.</p>
        <p class="halves">FootyPredicts is not affiliated with the Premier League or any fantasy game.</p>
      </section>"""
    else:
        body = '<section class="block"><p>The next round of Premier League matches is not available yet. Check back soon.</p></section>'
    return page("Fantasy Premier League captain picks this gameweek | FootyPredicts",
                "Who to captain this gameweek: Premier League players ranked by their chance to score or assist, plus the best clean sheet chances for defenders and keepers. Updated daily.",
                league_nav(leagues, "fantasy", "../"), f"Fantasy captain picks · updated {upd}", "", body, "../", "fantasy/")


def quiz_page(leagues):
    import quiz_build
    return page("Daily football quiz: 10 new questions every day | FootyPredicts",
                "A free daily football quiz built from this season's real stats: pick the best of three, guess the player, and more. Keep your streak going.",
                league_nav(leagues, "quiz", "../"), "Daily quiz", "", quiz_build.quiz_body(quiz_build.build_pool(SQUADS)), "../", "quiz/")


def scores_block():
    import scores_page
    tables = {}
    for slug, api_id in LEAGUE_API.items():
        d = league_table_data(slug, api_id, raw=True)
        if d:
            tables[api_id] = {"rows": d["rows"], "done": d["done"]}
    return scores_page.scores_body(_live_url(), LIVE_PICKS, tables)


MEDIA = "https://media.api-sports.io/football/"


def tlogo(name, size=22, cls="tl"):
    """Club badge from API-Football's image service; removes itself if it cannot load."""
    i = TEAM_ID.get(name)
    if not i:
        return ""
    return (f'<img class="{cls}" src="{MEDIA}teams/{i}.png" alt="" width="{size}" height="{size}" loading="lazy" decoding="async" '
            f'referrerpolicy="no-referrer" onerror="this.remove()">')


def llogo(api_id, size=22, cls="tl"):
    if not api_id:
        return ""
    return (f'<img class="{cls}" src="{MEDIA}leagues/{api_id}.png" alt="" width="{size}" height="{size}" loading="lazy" decoding="async" '
            f'referrerpolicy="no-referrer" onerror="this.remove()">')


def alerts_head():
    url = _live_url()
    if not url:
        return ""
    return ('<script>window.FP_PUSH=' + json.dumps({"url": url, "key": VAPID_PUBLIC}) + ';</script><script src="/alerts.js" defer></script>')


def club_slug(name):
    t = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def club_data(leagues):
    """team -> {league name, league slug, results, upcoming, position, points, played, comps}"""
    teams, tables = {}, {}
    names = {d["league"]: d["name"] for d in leagues}
    names.update({k: v["name"] for k, v in EXTRA.items()})
    for slug in ALL_SLUGS:
        try:
            with open(os.path.join(BASE_DIR, "data", slug, "fixtures_2026.json"), encoding="utf-8") as fh:
                rows = json.load(fh)
        except (OSError, ValueError):
            continue
        t = {}
        cup = EXTRA.get(slug, {}).get("kind") == "cup"
        for r in rows:
            if cup and any(w in (r.get("round") or "") for w in ("Qualifying", "Preliminary")):
                continue      # qualifying rounds are left out: the club lists show the main competition only
            for side in ("home", "away"):
                tm = teams.setdefault(r[side], {"lg": slug, "ln": names.get(slug, slug), "res": [], "up": [], "comps": set()})
                tm["comps"].add(slug)
            for side, other in (("home", "away"), ("away", "home")):
                me = r[side]
                if teams[me]["lg"] != slug:      # a club with a league keeps its league form, not its cup games
                    continue
                if r.get("status") in ("FT", "AET", "PEN") and r.get("hg") is not None:
                    gf, ga = (r["hg"], r["ag"]) if side == "home" else (r["ag"], r["hg"])
                    teams[me]["res"].append((r["date"], r[other], side == "home", gf, ga))
                    if not cup:
                        x = t.setdefault(me, {"n": me, "p": 0, "pts": 0, "gf": 0, "ga": 0})
                        x["p"] += 1; x["gf"] += gf; x["ga"] += ga
                        x["pts"] += 3 if gf > ga else 1 if gf == ga else 0
                elif r.get("status") in ("NS", "TBD") or not r.get("status"):
                    teams[me]["up"].append((r["date"], r[other], side == "home", r["id"]))
        order = sorted(t.values(), key=lambda x: (-x["pts"], -(x["gf"] - x["ga"]), -x["gf"], x["n"]))
        tables[slug] = {x["n"]: (i + 1, x) for i, x in enumerate(order)}
    for name, c in teams.items():
        c["res"].sort(); c["up"].sort()
        pos = tables.get(c["lg"], {}).get(name)
        c["pos"], c["st"] = (pos[0], pos[1]) if pos else (None, None)
        c["slug"] = club_slug(name)
        c["total"] = len(tables.get(c["lg"], {}))
    return teams


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def club_page(name, c, leagues, upd):
    fx_by_id = {f["id"]: (d, f) for d in leagues for f in d["fixtures"]}
    fx_idx = {f["id"]: i for d in leagues for i, f in enumerate(d["fixtures"])}
    chips = "".join(
        f'<span class="fchip-w"><span class="fchip f{"W" if gf > ga else "D" if gf == ga else "L"}" title="{"vs" if home else "at"} {esc(opp)} {gf}\u2013{ga}">{"W" if gf > ga else "D" if gf == ga else "L"}</span></span>'
        for _, opp, home, gf, ga in c["res"][-5:])
    last = "".join(
        f'<tr><td>{esc(datetime.fromisoformat(dt).strftime("%d %b"))}</td><td>{"vs" if home else "at"} {tlogo(opp, 18)}{esc(opp)}</td><td><b>{gf}\u2013{ga}</b></td></tr>'
        for dt, opp, home, gf, ga in reversed(c["res"][-5:]))
    st = c["st"]
    stand = ""
    if c["pos"] and st:
        stand = (f'<p class="club-stand"><b>{ordinal(c["pos"])}</b> in the {esc(c["ln"])} · {st["pts"]} points from {st["p"]} games · '
                 f'goal difference {st["gf"] - st["ga"]:+d}</p>')
    nxt = ""
    if c["up"]:
        dt, opp, home, fid = c["up"][0]
        when = datetime.fromisoformat(dt).astimezone(timezone.utc)
        try:
            from zoneinfo import ZoneInfo
            when = when.astimezone(ZoneInfo("Europe/London"))
        except Exception:
            pass
        pk = LIVE_PICKS.get(str(fid))
        pick = ""
        if pk:
            who = pk["h"] if pk["pk"] == "Home" else pk["a"] if pk["pk"] == "Away" else "Draw"
            pc = pk["hp"] if pk["pk"] == "Home" else pk["ap"] if pk["pk"] == "Away" else pk["dp"]
            pick = f'<p>Our pick: <b>{esc(who)} {pc}%</b> · <a href="../../{c["lg"]}/#m{fx_idx.get(fid, 0)}">full prediction</a></p>'
        inj = ""
        if fid in fx_by_id:
            _, f = fx_by_id[fid]
            side = "home" if home else "away"
            inj = (f'<h4>Injuries and suspensions</h4><div class="club-inj">{injury_list((f.get("injuries") or {}).get(side))}</div>')
            if str(fid) in LINEUPS:
                inj += '<p class="halves">Line-ups are confirmed: see the match card in the <a href="../../' + c["lg"] + '/#m' + str(fx_idx.get(fid, 0)) + '">' + esc(c["ln"]) + ' page</a>.</p>'
        nxt = (f'<section class="block"><h3>Next match</h3><p class="club-next"><b>{tlogo(name, 24)}{esc(name)} {"v" if home else "at"} {tlogo(opp, 24)}{esc(opp)}</b><br>'
               f'{when:%a %d %b} · {when:%H:%M}</p>{pick}{inj}</section>')
    news = TEAM_NEWS.get(name, [])
    items = "".join(
        f'<li><a href="{esc(n["u"])}" rel="noopener nofollow" target="_blank">{esc(n["t"])}</a> <span class="club-src">{esc(n.get("s") or "")}{(" · " + n["d"][:10]) if n.get("d") else ""}</span></li>'
        for n in news if str(n.get("u", "")).startswith(("http://", "https://")))
    news_sec = (f'<section class="block"><h3>Latest news <span class="sub">headlines link to the original publishers</span></h3><ul class="club-news">{items}</ul></section>'
                if items else '<section class="block"><h3>Latest news</h3><p class="halves">No recent headlines found for this club yet.</p></section>')
    form_sec = (f'<section class="block"><h3>Recent form</h3><p>{chips}</p><table class="mirror pm-stats">{last}</table></section>' if c["res"] else "")
    body = f"""
    <section class="block club-head">
      <h2 class="fixture"><span class="fx-t">{tlogo(name, 56, "tl tl-lg")}{esc(name)}</span></h2>
      <p class="halves">{llogo(LEAGUE_API.get(c['lg']), 18)}{('<a href="../../' + c['lg'] + '/">' + esc(c['ln']) + '</a>') if c['lg'] not in EXTRA else esc(c['ln'])}</p>
      {stand}
      <button type="button" class="lt-btn club-mine" data-club="{esc(name)}" data-slug="{c['slug']}">&#9734; Follow this club</button>
    </section>
    {nxt}{form_sec}{news_sec}
    {alerts_head()}
    <script>(function(){{var b=document.querySelector('.club-mine');if(!b)return;
      function get(){{var l=[];try{{l=JSON.parse(localStorage.getItem('fp-clubs')||'null');if(!l){{l=[];var o=localStorage.getItem('fp-club');if(o)l=[o];}}}}catch(e){{l=[];}}return l;}}
      function put(l){{try{{localStorage.setItem('fp-clubs',JSON.stringify(l));}}catch(e){{}}}}
      function paint(){{b.textContent=get().indexOf(b.dataset.slug)>-1?'\u2605 Following this club':'\u2606 Follow this club';}}
      b.onclick=function(){{var l=get(),i=l.indexOf(b.dataset.slug);if(i>-1)l.splice(i,1);else l.push(b.dataset.slug);put(l);paint();if(window.FPAlerts)window.FPAlerts.sync();}};paint();}})();
    </script>"""
    return page(f"{name} news, injuries and next match | FootyPredicts",
                f"{name}: latest news, injuries, form, league position and our prediction for the next match.",
                league_nav(leagues, "superfan", "../../"), f"{name} · club page · updated {upd}", "", body, "../../", "club/" + c["slug"] + "/")


def superfan_page(leagues, clubs):
    data = []
    lst = [{"league": d["league"], "name": d["name"], "country": d.get("country", "")} for d in leagues]
    lst += [{"league": k, "name": v["name"], "country": v["country"]} for k, v in EXTRA.items()]
    for d in lst:
        sl = d["league"]
        mine = sorted((n, c) for n, c in clubs.items() if sl in c["comps"])
        if not mine:
            continue
        feed, seen = [], set()
        for n, c in mine:
            for it in TEAM_NEWS.get(n, []):
                sig = re.sub(r"[^a-z]", "", it["t"].lower())[:40]
                if sig in seen or not str(it.get("u", "")).startswith(("http://", "https://")):
                    continue
                seen.add(sig)
                feed.append({"t": it["t"], "u": it["u"], "s": it.get("s") or "", "d": (it.get("d") or "")[:10], "c": n, "k": c["slug"]})
        feed.sort(key=lambda x: x["d"], reverse=True)
        data.append({"id": sl, "n": d["name"], "co": d.get("country", ""), "kn": {c["slug"]: [{"t": it["t"], "u": it["u"], "s": it.get("s") or "", "d": (it.get("d") or "")[:10], "c": n, "k": c["slug"]} for it in TEAM_NEWS.get(n, []) if str(it.get("u", "")).startswith(("http://", "https://"))] for n, c in mine}, "lid": LEAGUE_API.get(sl), "clubs": [[n, c["slug"], SHIRT_COLOUR.get(n, "#2f4a3a"), TEAM_ID.get(n)] for n, c in mine], "news": feed[:60]})
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    body = f"""
    <section class="block">
      <h2 class="fixture"><span>Superfan</span></h2>
      <p>Pick a league, then your club, for its next match, injuries, form and news. Or open the whole league for all its news in one place.</p>
      <div id="sf-alerts" class="sf-alerts" hidden>
        <h3>Alerts</h3>
        <p id="sf-al-text" class="halves">Get a notification when line-ups are announced for the clubs you follow, and when there is news about them or the leagues you tick. On iPhone, first add this site to your Home Screen.</p>
        <button type="button" id="sf-al-btn" class="sf-all">Turn on alerts</button>
      </div>
      <p id="sf-mine" class="halves" hidden></p>
      <div id="sf-leagues" class="sf-tiles"></div>
      <div id="sf-panel" class="sf-panel" hidden></div>
      <div id="sf-news" class="sf-mynews" hidden></div>
    </section>
    {alerts_head()}
    <script>(function(){{
      var D={blob}, L=document.getElementById('sf-leagues'), P=document.getElementById('sf-panel'), M=document.getElementById('sf-mine');
      function el(t,c,x){{var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}}
      D.forEach(function(lg){{
        var b=el('button','sf-tile');b.type='button';var bd=el('span','sf-badge',lg.n.split(' ').map(function(w){{return w[0];}}).join('').slice(0,3));
        if(lg.lid){{var im=new Image();im.alt='';im.src='https://media.api-sports.io/football/leagues/'+lg.lid+'.png';im.className='sf-logo';im.onload=function(){{bd.textContent='';bd.className='sf-badge sf-badge-img';bd.appendChild(im);}};}}
        b.appendChild(bd);
        b.appendChild(el('b','',lg.n));b.appendChild(el('small','',lg.co));
        b.onclick=function(){{open(lg,b);}};L.appendChild(b);
      }});
      function open(lg,btn){{
        Array.prototype.forEach.call(L.children,function(x){{x.setAttribute('aria-pressed',x===btn?'true':'false');}});
        P.hidden=false;P.textContent='';
        P.appendChild(el('h3','',lg.n));
        var grid=el('div','sf-clubs');
        lg.clubs.forEach(function(c){{var a=el('a','sf-club');a.href='../club/'+c[1]+'/';var dot=el('i');dot.style.background=c[2];if(c[3]){{var im=new Image();im.alt='';im.width=22;im.height=22;im.src='https://media.api-sports.io/football/teams/'+c[3]+'.png';im.className='tl';im.onload=function(){{dot.replaceWith(im);}};}}a.appendChild(dot);a.appendChild(document.createTextNode(c[0]));
          var st=el('span','sf-star');st.setAttribute('role','button');st.title='Follow this club';st.textContent=getC().indexOf(c[1])>-1?'\u2605':'\u2606';
          st.onclick=function(e){{e.preventDefault();e.stopPropagation();var l=getC(),i=l.indexOf(c[1]);if(i>-1)l.splice(i,1);else l.push(c[1]);putC(l);st.textContent=i>-1?'\u2606':'\u2605';mineNews();showMine();if(window.FPAlerts)window.FPAlerts.sync();}};
          a.appendChild(st);grid.appendChild(a);}});
        P.appendChild(grid);
        var fl=el('label','sf-follow');var cb=document.createElement('input');cb.type='checkbox';cb.checked=F.leagues.indexOf(lg.id)>-1;
        cb.onchange=function(){{var i=F.leagues.indexOf(lg.id);if(cb.checked&&i<0)F.leagues.push(lg.id);if(!cb.checked&&i>-1)F.leagues.splice(i,1);saveF();mineNews();if(window.FPAlerts)window.FPAlerts.sync();}};
        fl.appendChild(cb);fl.appendChild(document.createTextNode(' Follow all '+lg.n+' news (shown below)'));P.appendChild(fl);
        var all=el('button','sf-all','All '+lg.n+' news');all.type='button';P.appendChild(all);
        var feed=el('ul','club-news');feed.hidden=true;P.appendChild(feed);
        all.onclick=function(){{
          feed.hidden=!feed.hidden;if(feed.hidden||feed.childNodes.length)return;
          if(!lg.news.length){{feed.appendChild(el('li','','No recent headlines yet.'));return;}}
          lg.news.forEach(function(n){{var li=el('li');var a=el('a','',n.t);a.href=n.u;a.target='_blank';a.rel='noopener nofollow';li.appendChild(a);
            var sp=el('span','club-src');sp.textContent=n.c+' \u00b7 '+n.s+(n.d?' \u00b7 '+n.d:'');li.appendChild(sp);feed.appendChild(li);}});
        }};
        P.scrollIntoView({{behavior:'smooth',block:'nearest'}});
      }}
      var F={{leagues:[]}};try{{var raw=JSON.parse(localStorage.getItem('fp-follow')||'{{}}');if(raw.leagues)F.leagues=raw.leagues;}}catch(e){{}}
      function saveF(){{try{{localStorage.setItem('fp-follow',JSON.stringify(F));}}catch(e){{}}}}
      function getC(){{var l=[];try{{l=JSON.parse(localStorage.getItem('fp-clubs')||'null');if(!l){{l=[];var o=localStorage.getItem('fp-club');if(o)l=[o];}}}}catch(e){{l=[];}}return l;}}
      function putC(l){{try{{localStorage.setItem('fp-clubs',JSON.stringify(l));}}catch(e){{}}}}
      function nameOf(slug){{var r=null;D.forEach(function(lg){{lg.clubs.forEach(function(c){{if(c[1]===slug)r=c[0];}});}});return r;}}
      function showMine(){{
        var l=getC();M.textContent='';
        if(!l.length){{M.hidden=true;return;}}
        M.hidden=false;M.appendChild(document.createTextNode('Your clubs: '));
        l.forEach(function(sl,i){{var n=nameOf(sl);if(!n)return;if(i)M.appendChild(document.createTextNode(', '));var a=el('a','',n);a.href='../club/'+sl+'/';a.style.fontWeight='700';M.appendChild(a);}});
      }}
      function mineNews(){{
        var box=document.getElementById('sf-news');box.textContent='';var seen={{}},items=[];
        var mine=getC();
        D.forEach(function(lg){{
          if(F.leagues.indexOf(lg.id)>-1)lg.news.forEach(function(n){{items.push(n);}});
          mine.forEach(function(m){{if(lg.kn[m])lg.kn[m].forEach(function(n){{items.push(n);}});}});
        }});
        items=items.filter(function(n){{if(seen[n.u])return false;seen[n.u]=1;return true;}});
        items.sort(function(a,b){{return a.d<b.d?1:a.d>b.d?-1:0;}});
        if(!items.length){{box.hidden=true;return;}}
        box.hidden=false;box.appendChild(el('h3','','My news'));
        var ul=el('ul','club-news');
        items.slice(0,40).forEach(function(n){{var li=el('li');var a=el('a','',n.t);a.href=n.u;a.target='_blank';a.rel='noopener nofollow';li.appendChild(a);
          var sp=el('span','club-src');sp.textContent=n.c+' \u00b7 '+n.s+(n.d?' \u00b7 '+n.d:'');li.appendChild(sp);ul.appendChild(li);}});
        box.appendChild(ul);
      }}
      mineNews();
      showMine();
      (function(){{
        var box=document.getElementById('sf-alerts'),btn=document.getElementById('sf-al-btn'),tx=document.getElementById('sf-al-text');
        function ready(f){{if(window.FPAlerts)f();else window.addEventListener('load',function(){{if(window.FPAlerts)f();}});}}
        ready(function(){{
          var A=window.FPAlerts;box.hidden=false;
          function paint(){{
            if(!A.supported()){{btn.hidden=true;tx.textContent='This browser cannot receive alerts. On iPhone, add the site to your Home Screen first, then open it from there.';return;}}
            btn.textContent=A.on()?'Turn alerts off':'Turn on alerts';
          }}
          btn.onclick=function(){{
            if(A.on()){{A.disable().then(paint);return;}}
            btn.disabled=true;
            A.enable().then(function(){{tx.textContent='Alerts are on for the clubs you follow and the leagues you ticked.';}}).catch(function(e){{tx.textContent=e&&e.message==='denied'?'Notifications are blocked for this site. Allow them in your browser settings and try again.':'Could not turn alerts on. Please try again.';}}).then(function(){{btn.disabled=false;paint();}});
          }};
          paint();
        }});
      }})();
    }})();</script>"""
    return page("Superfan: your club's news, injuries and predictions | FootyPredicts",
                "Choose your league and club to see its next match, injuries, form, league position and the latest news.",
                league_nav(leagues, "superfan", "../"), "Superfan · pick your club", "", body, "../", "superfan/")


def live_tab(leagues):
    import live_page
    url = _live_url()
    if url:
        url += ("&" if "?" in url else "?") + "scope=all"
    return page("Live football: attacking pressure and match stats | FootyPredicts",
                "Live matches with shots, possession, corners and an experimental attacking pressure meter, refreshed every minute.",
                league_nav(leagues, "live", "../"), "Live matches · experimental", "", live_page.live_body(url, LIVE_PICKS), "../", "live/")


def build():
    load_squads()
    load_news()
    leagues = []
    for key in LEAGUE_ORDER:
        path = os.path.join(SITE_DATA, f"{key}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            if d.get("fixtures"):
                leagues.append(d)
    if not leagues:
        raise SystemExit("No prediction files in data/site/ - run: python -m pipeline.run")
    euro = []
    for key in (EURO_ORDER if SHOW_EUROPE else []):
        path = os.path.join(SITE_DATA, f"{key}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            if d.get("fixtures"):
                euro.append(d)
    domestic = leagues
    leagues = domestic + euro      # navigation, league pages, live picks, sitemap
    # Picks for the live strip. A pick is refreshed until kick-off and then frozen, so the
    # "We said ..." label keeps showing what was published before the match started.
    keep_path = os.path.join(BASE_DIR, "data", "live_picks.json")
    try:
        with open(keep_path, encoding="utf-8") as fh:
            saved = json.load(fh)
    except (FileNotFoundError, ValueError):
        saved = {}
    now_utc = datetime.now(timezone.utc)
    LIVE_PICKS.clear()
    LIVE_PICKS.update({k: v for k, v in saved.items()
                       if now_utc - datetime.fromisoformat(v["ko"].replace("Z", "+00:00")) < timedelta(hours=30)})
    for d in leagues:
        for f in d["fixtures"]:
            ko = datetime.fromisoformat(f["kickoff"]).replace(tzinfo=timezone.utc)
            if ko > now_utc or str(f["id"]) not in LIVE_PICKS:
                LIVE_PICKS[str(f["id"])] = {"lg": d["league"], "h": f["home"], "a": f["away"], "pk": f["pick"],
                                            "ko": f["kickoff"] + "Z", "xh": round(f["xg_home"], 2), "xa": round(f["xg_away"], 2), "hp": round(f["home_pct"]), "dp": round(f["draw_pct"]), "ap": round(f["away_pct"]),
                                            "sc": [x["name"] for side in ("home", "away") for x in f["players"][side]["scorers"]],
                                            "bk": [x["name"] for side in ("home", "away") for x in f["players"][side]["bookings"]],
                                            "no": {x["name"]: [shirt(x.get("id"))] + list(shirt_colours(f[side])) for side in ("home", "away")
                                                   for x in f["players"][side]["scorers"] + f["players"][side]["bookings"]
                                                   if shirt(x.get("id")) is not None}}
    os.makedirs(os.path.dirname(keep_path), exist_ok=True)
    with open(keep_path, "w", encoding="utf-8") as fh:
        json.dump(LIVE_PICKS, fh)
    updated = max(datetime.fromisoformat(d["updated"]) for d in leagues).astimezone()
    upd = updated.strftime("%d %b, %H:%M")

    # league pages
    for d in leagues:
        fx = d["fixtures"]
        first, last = kickoff(fx[0])[2], kickoff(fx[-1])[2]
        sub = f"{esc(d['name'])} · {first:%d %b} – {last:%d %b %Y} · updated {upd}"
        html = page(f"{d['name']} predictions {first:%d %b} – {last:%d %b} | FootyPredicts",
                    f"{d['name']} predictions for {first:%d %b} to {last:%d %b %Y}: win chances, expected goals, likely scorers, cards and team news for every match.",
                    league_nav(leagues, d["league"], "../"), sub,
                    '<nav class="chips" role="tablist" aria-label="Fixtures">' + "".join(chip(f, i) for i, f in enumerate(fx)) + "</nav>",
                    "".join(render_match(f, i) for i, f in enumerate(fx)) + league_table_data(d["league"], (LEAGUE_API.get(d["league"]) or 0)), "../", d["league"] + "/")
        os.makedirs(os.path.join(OUT_DIR, d["league"]), exist_ok=True)
        with open(os.path.join(OUT_DIR, d["league"], "index.html"), "w", encoding="utf-8") as fh:
            fh.write(html)

    # front page: every league's upcoming matches
    sections = []
    # Leagues playing soonest go first (by the day of their next match); on the same day, the most popular league goes first.
    POPULAR = ["champions-league", "premier-league", "la-liga", "bundesliga", "serie-a", "ligue-1", "europa-league"]
    def _front_key(d):
        days = [kickoff(f)[2].date() for f in d["fixtures"]]
        pop = POPULAR.index(d["league"]) if d["league"] in POPULAR else len(POPULAR) + (ALL_SLUGS.index(d["league"]) if d["league"] in ALL_SLUGS else 99)
        return (min(days) if days else datetime.max.date(), pop)
    for d in sorted(leagues, key=_front_key):
        rows = []
        for i, f in enumerate(d["fixtures"]):
            day, time_, _ = kickoff(f)
            team, p, _ = most_likely(f)
            rows.append(f"""
          <a class="row" data-ko="{f['kickoff']}Z" href="{d['league']}/#m{i}">
            <span class="row-when">{esc(day)} {esc(time_)}</span>
            <span class="row-teams"><span class="rt">{tlogo(f['home'], 20)}{esc(f['home'])}</span> <i>v</i> <span class="rt">{tlogo(f['away'], 20)}{esc(f['away'])}</span></span>
            <span class="row-bar"><span class="tw-h" style="flex:{f['home_pct']}"></span><span class="tw-d" style="flex:{f['draw_pct']}"></span><span class="tw-a" style="flex:{f['away_pct']}"></span></span>
            <span class="row-pick">{esc(short(team))} <b>{p:.0f}%</b>{'<em>draw risk</em>' if draw_risk(f) else ''}</span>
          </a>""")
        more = ""
        if d.get("euro") and len(rows) > 6:
            more = f'<p class="more"><a href="{d["league"]}/">All {len(rows)} {esc(d["name"])} matches &rarr;</a></p>'
            rows = rows[:6]
        sections.append(f"""
      <section class="league-block">
        <h2><a href="{d['league']}/">{esc(d['name'])}</a> <span class="sub">{esc(d['country'])}</span></h2>
        <div class="rows">{''.join(rows)}</div>{more}
      </section>""")
    html = page("Free football predictions today | FootyPredicts",
                "Live football scores from every league in the world, plus free predictions: win chances, expected goals, likely scorers and cards for the Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Champions League and Europa League.",
                league_nav(leagues, None, ""), f"Upcoming matches in Europe's top five leagues and the Champions League and Europa League · updated {upd}" if euro else f"Upcoming matches in Europe's top five leagues · updated {upd}",
                "", pick_of_day(leagues) + quiz_promo(leagues) + "".join(sections), "", "")
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    if HOW_WE_DID_ON:
        os.makedirs(os.path.join(OUT_DIR, "track-record"), exist_ok=True)
        with open(os.path.join(OUT_DIR, "track-record", "index.html"), "w", encoding="utf-8") as fh:
            fh.write(track_record_page(leagues, upd))
    else:
        import shutil
        shutil.rmtree(os.path.join(OUT_DIR, "track-record"), ignore_errors=True)
    os.makedirs(os.path.join(OUT_DIR, "scores"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "scores", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("Live football scores today, every league | FootyPredicts",
                      "Live football scores from every league in the world: goals, cards, league tables and kick-off times, updated about every 30 seconds.",
                      league_nav(leagues, "scores", "../"), "Live scores · every league in the world", "", scores_block(), "../", "scores/"))
    clubs = club_data(leagues)
    import shutil
    keep = {c["slug"] for c in clubs.values()}
    cdir = os.path.join(OUT_DIR, "club")
    if os.path.isdir(cdir):
        for d_ in os.listdir(cdir):
            if d_ not in keep:
                shutil.rmtree(os.path.join(cdir, d_), ignore_errors=True)
    for cname, c in clubs.items():
        os.makedirs(os.path.join(OUT_DIR, "club", c["slug"]), exist_ok=True)
        with open(os.path.join(OUT_DIR, "club", c["slug"], "index.html"), "w", encoding="utf-8") as fh:
            fh.write(club_page(cname, c, leagues, upd))
    os.makedirs(os.path.join(OUT_DIR, "api"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "sw.js"), "w", encoding="utf-8") as fh:
        fh.write(SW_JS)
    with open(os.path.join(OUT_DIR, "alerts.js"), "w", encoding="utf-8") as fh:
        fh.write(ALERTS_JS)
    fx_idx_all = {f["id"]: (d["league"], i) for d in leagues for i, f in enumerate(d["fixtures"])}
    seen_fx, fxl, newsd = set(), [], {}
    for cname, c in clubs.items():
        for dt, opp, home, fid in c["up"][:1]:
            if fid in seen_fx:
                continue
            seen_fx.add(fid)
            hn, an = (cname, opp) if home else (opp, cname)
            hs, as_ = (c["slug"], club_slug(opp)) if home else (club_slug(opp), c["slug"])
            lg_i = fx_idx_all.get(fid)
            fxl.append({"id": fid, "ko": dt, "h": hn, "a": an, "hs": hs, "as": as_,
                        "u": SITE_URL + (f"{lg_i[0]}/#m{lg_i[1]}" if lg_i else f"club/{c['slug']}/")})
        items = [{"t": n["t"], "u": n["u"], "s": n.get("s") or "", "d": n.get("d") or ""} for n in TEAM_NEWS.get(cname, [])[:3]
                 if str(n.get("u", "")).startswith(("http://", "https://"))]
        if items:
            newsd[c["slug"]] = {"n": cname, "lg": c["lg"], "i": items}
    with open(os.path.join(OUT_DIR, "api", "next.json"), "w", encoding="utf-8") as fh:
        json.dump({"fx": fxl}, fh, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "api", "news.json"), "w", encoding="utf-8") as fh:
        json.dump({"clubs": newsd}, fh, ensure_ascii=False)
    os.makedirs(os.path.join(OUT_DIR, "superfan"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "superfan", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(superfan_page(leagues, clubs))
    os.makedirs(os.path.join(OUT_DIR, "live"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "live", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(live_tab(leagues))
    os.makedirs(os.path.join(OUT_DIR, "quiz"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "quiz", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(quiz_page(leagues))
    os.makedirs(os.path.join(OUT_DIR, "fantasy"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "fantasy", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(fantasy_page(leagues, upd))
    os.makedirs(os.path.join(OUT_DIR, "responsible-gambling"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "responsible-gambling", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(responsible_page(leagues))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    paths = ["", "scores/", "superfan/"] + ["club/" + c["slug"] + "/" for c in clubs.values()] + [d["league"] + "/" for d in leagues] + ["live/", "quiz/", "fantasy/"] + (["track-record/"] if HOW_WE_DID_ON else []) + ["responsible-gambling/"]
    with open(os.path.join(OUT_DIR, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                 + "".join(f"  <url><loc>{SITE_URL}{x}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq></url>\n" for x in paths)
                 + "</urlset>\n")
    with open(os.path.join(OUT_DIR, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    open(os.path.join(OUT_DIR, ".nojekyll"), "w").close()
    print(f"Built site: {len(leagues)} leagues, {sum(len(d['fixtures']) for d in leagues)} fixtures")


CSS = r""":root {
  --pitch:#0f3d2e; --pitch-2:#145039; --chalk:#f6f7f2; --paper:#ffffff;
  --ink:#14211b; --muted:#5d6b64; --line:#dfe5df; --flood:#f6d33b; --flood-ink:#2a2300;
  --home:#145039; --draw:#9aa7a0; --away:#c9a227;
}
* { box-sizing:border-box; }
html { background:var(--chalk); }
body { margin:0; font:16px/1.5 Barlow,system-ui,sans-serif; color:var(--ink); background:var(--chalk); }
.cond { font-family:"Barlow Condensed",Barlow,sans-serif; }

/* top bar */
.top { background:var(--pitch); color:#fff; padding:22px 16px 0; position:relative; overflow:hidden; }
.top::after { content:""; position:absolute; inset:auto -10% -140px auto; width:420px; height:420px;
  border:2px solid rgba(255,255,255,.08); border-radius:50%; pointer-events:none; }
.top-in { max-width:960px; margin:0 auto; position:relative; z-index:1; }
.brand { display:flex; align-items:baseline; justify-content:space-between; gap:12px; flex-wrap:wrap; }
.brand h1 { margin:0; font:800 clamp(30px,6vw,44px)/1 "Barlow Condensed",sans-serif; letter-spacing:.01em; }
.brand h1 span { color:var(--flood); }
.brand-l { display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; }
.brand .tag { font:600 12px Barlow,sans-serif; letter-spacing:.08em; text-transform:uppercase; color:rgba(255,255,255,.72); }
.brand p { margin:0; color:rgba(255,255,255,.72); font-size:14px; }

/* fixture chips */
.chips { display:grid; grid-template-columns:repeat(auto-fill,minmax(138px,1fr)); gap:6px; padding:14px 0 14px; }
.chip { display:grid; gap:1px; text-align:left; cursor:pointer; min-width:0;
  padding:6px 9px 7px; border-radius:10px; border:1px solid rgba(255,255,255,.16);
  background:rgba(255,255,255,.06); color:#fff; font:inherit; }
.chip:hover { background:rgba(255,255,255,.12); }
.chip[aria-selected="true"] { background:#fff; color:var(--ink); border-color:#fff; }
.chip:focus-visible, .match :focus-visible { outline:3px solid var(--flood); outline-offset:2px; }
.chip-when { font-size:11px; opacity:.75; }
.chip-teams { font:700 15px/1.2 "Barlow Condensed",sans-serif; display:flex; flex-direction:column; }
.chip-teams i { display:none; }
.chip-teams .ct { display:flex; align-items:center; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.chip-pick { font-size:11px; font-weight:600; color:var(--flood); }
.chip[aria-selected="true"] .chip-pick { color:#8a6d00; }

/* match */
main { max-width:960px; margin:0 auto; padding:20px 16px 56px; }
.match-head { position:relative; background:var(--paper); border-radius:18px; padding:22px 22px 26px;
  border:1px solid var(--line); overflow:hidden; }
.kick { color:var(--muted); font-size:14px; }
.fixture { margin:6px 0 16px; display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 12px;
  font:800 clamp(30px,6.4vw,52px)/1 "Barlow Condensed",sans-serif; letter-spacing:-.005em; padding-right:6px; }
.ref { margin:-6px 0 16px; font-size:19px; color:var(--ink); }
.ref b { font:700 24px/1.1 "Barlow Condensed",sans-serif; }
.ref-avg { color:var(--muted); font-size:16px; }
.fixture .vs { font-weight:500; color:var(--muted); font-size:.6em; }

.threeway { margin:0 0 18px; max-width:520px; }
.tw-bar { display:flex; height:10px; border-radius:6px; overflow:hidden; gap:2px; }
.tw-h { background:var(--home); } .tw-d { background:var(--draw); } .tw-a { background:var(--away); }
.tw-legend { display:flex; justify-content:space-between; font-size:13px; color:var(--muted); margin-top:5px; }

.markets { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px 20px; max-width:620px; }
.meter-top { display:flex; justify-content:space-between; gap:8px; font-size:14px; color:var(--muted); }
.meter-top b { color:var(--ink); font:700 22px/1 "Barlow Condensed",sans-serif; }
.meter-track { height:6px; background:#edf1ed; border-radius:4px; margin-top:6px; overflow:hidden; }
.meter-fill { height:100%; background:var(--pitch-2); border-radius:4px; }
.meter-note { font-size:12px; color:var(--muted); margin-top:3px; }
.meter-note.is-value { color:#7a5d00; font-weight:600; }
.halves { margin:10px 2px 0; font-size:14px; color:var(--muted); }
.halves b { color:var(--ink); }

/* the "back" stub - bottom right */
.stub { position:absolute; right:0; bottom:0; display:grid; justify-items:end; gap:0;
  background:var(--flood); color:var(--flood-ink); padding:14px 20px 14px 26px; min-width:190px;
  border-top-left-radius:16px; }
.stub { background:linear-gradient(155deg,#ffe56b 0%,#f6d33b 45%,#dcb41d 100%);
  box-shadow:-6px -6px 18px rgba(255,255,255,.7) inset, 6px 8px 14px rgba(120,90,0,.25) inset, -10px -6px 24px rgba(15,61,46,.18); }
.stub::before { content:""; position:absolute; left:-1px; top:12px; bottom:12px; width:0;
  border-left:3px dotted rgba(42,35,0,.35); }
.stub-label { font-size:13px; font-weight:600; }
.stub-team { font:800 24px/1.05 "Barlow Condensed",sans-serif; text-align:right; max-width:230px; }
.stub-pct { font:800 46px/.95 "Barlow Condensed",sans-serif; margin-top:2px; }
.stub-pct small { font-size:.5em; margin-left:1px; }
.stub-cap { font-size:12px; opacity:.8; }
.stub-risk { font-size:12px; font-weight:700; background:var(--flood-ink); color:var(--flood);
  padding:2px 8px; border-radius:999px; margin:2px 0 4px; }
.match-head { padding-bottom:26px; }
.markets { margin-right:220px; }

/* blocks */
.block { margin-top:26px; }
.block h3 { margin:0 0 10px; font:700 22px/1.1 "Barlow Condensed",sans-serif; }
.block h3 .sub { font:400 14px Barlow,sans-serif; color:var(--muted); margin-left:6px; }
.fW, .fD, .fL { display:inline-block; width:20px; height:20px; line-height:20px; text-align:center; border-radius:5px; color:#fff; font:700 12px Barlow,sans-serif; margin:0 1px; }
.fchip-w { display:inline-block; position:relative; }
button.fchip { border:0; cursor:pointer; padding:0; }
button.fchip:hover, button.fchip:focus-visible { outline:2px solid var(--ink); outline-offset:1px; }
td:last-child button.fchip:hover:after, td:last-child button.fchip:focus-visible:after { left:auto; right:0; }
button.fchip:hover:after, button.fchip:focus-visible:after { content:attr(data-tip); position:absolute; bottom:calc(100% + 6px); left:0; background:var(--ink); color:#fff; font:600 12px Barlow,sans-serif; padding:5px 8px; border-radius:6px; white-space:nowrap; z-index:5; pointer-events:none; }
.fm-ov { position:fixed; inset:0; background:rgba(0,0,0,.45); z-index:100; display:flex; align-items:center; justify-content:center; padding:16px; }
.fm-box { background:var(--paper,#fff); border-radius:16px; max-width:560px; width:100%; max-height:85vh; overflow:auto; padding:18px 18px 12px; position:relative; box-shadow:0 20px 60px rgba(0,0,0,.35); }
.lu { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
.lu-t h4 { margin:0 0 6px; font:700 16px Barlow,sans-serif; }
.lu-t ul { list-style:none; margin:0; padding:0; }
.lu-p { display:flex; align-items:center; gap:8px; padding:4px 6px; border-radius:6px; font-size:15px; }
.lu-hot { background:#fff6c9; font-weight:600; }
.lu-subs { font-size:13px; color:var(--muted); margin:8px 0 0; }
@media (max-width:560px) { .lu { grid-template-columns:1fr; } }
.tl { vertical-align:middle; margin-right:6px; object-fit:contain; } .tl-lg { margin-right:10px; } .fx-t { display:inline-flex; align-items:center; }
.chip-teams .tl, .row-teams .tl { margin-right:5px; } .row-teams .tl:not(:first-child), .chip-teams .tl:not(:first-child) { margin-left:4px; }
.sf-badge-img { background:#fff !important; border:1px solid var(--line); } .sf-logo { width:42px; height:42px; object-fit:contain; margin:0; }
.sf-tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:10px; margin:12px 0; }
.sf-tile { display:flex; flex-direction:column; align-items:center; gap:4px; padding:16px 10px; border:1px solid var(--line); background:var(--paper); border-radius:16px; cursor:pointer; font:600 15px Barlow,sans-serif; color:var(--ink); }
.sf-tile small { color:var(--muted); font-weight:500; }
.sf-tile:hover, .sf-tile[aria-pressed="true"] { border-color:var(--ink); box-shadow:0 0 0 2px var(--ink) inset; }
.sf-badge { flex:0 0 auto; overflow:hidden; display:flex; align-items:center; justify-content:center; width:56px; height:56px; border-radius:50%; background:var(--ink); color:#fff; font:800 20px "Barlow Condensed",sans-serif; letter-spacing:.04em; }
.sf-panel { margin-top:8px; } .sf-panel h3 { margin:0 0 10px; }
.sf-clubs { display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:8px; margin:0 0 12px; }
.sf-club { display:flex; align-items:center; gap:8px; padding:9px 12px; border:1px solid var(--line); background:var(--paper); border-radius:999px; text-decoration:none; color:var(--ink); font:600 15px Barlow,sans-serif; }
.sf-club:hover { border-color:var(--ink); } .sf-club i { width:12px; height:12px; border-radius:50%; border:1px solid rgba(0,0,0,.25); flex:0 0 auto; }
.sf-follow { display:flex; align-items:center; gap:6px; font:600 15px Barlow,sans-serif; margin:0 0 10px; cursor:pointer; } .sf-follow input { width:20px; height:20px; accent-color:var(--ink); }
.sf-mynews { margin:18px 0 18px; padding:14px 16px; background:var(--paper); border:1px solid var(--line); border-radius:14px; } .sf-mynews h3 { margin:0 0 6px; }
.sf-star { margin-left:auto; font-size:18px; line-height:1; color:#b8a24a; padding:0 2px; } .sf-star:hover { color:var(--ink); }
.sf-alerts { margin:12px 0 16px; padding:14px 16px; background:var(--paper); border:1px solid var(--line); border-radius:14px; } .sf-alerts h3 { margin:0 0 6px; }
.sf-all { border:0; background:var(--ink); color:#fff; border-radius:999px; padding:10px 18px; font:700 15px Barlow,sans-serif; cursor:pointer; margin:0 0 10px; }
.club-news { list-style:none; margin:0; padding:0; } .club-news li { padding:9px 0; border-top:1px solid var(--line); font-size:16px; } .club-news li:first-child { border-top:0; } .club-src { display:block; font-size:13px; color:var(--muted); }
.club-inj { background:var(--paper); border:1px solid var(--line); border-radius:14px; padding:6px 14px; } .club-inj .inj { display:block; padding:5px 0; font-size:16px; }
.club-stand { font-size:16px; margin:4px 0 10px; } .club-next { font-size:18px; margin:0 0 6px; } .club-mine { margin:0; }
.fm-wide { max-width:640px; }
.lt-btn { border:1px solid var(--line); background:var(--paper); border-radius:999px; padding:3px 10px; font:600 12px Barlow,sans-serif; cursor:pointer; margin-left:6px; color:var(--ink); }
.lt-btn:hover { border-color:var(--ink); }
table.lt { width:100%; border-collapse:collapse; font-size:14px; }
table.lt th, table.lt td { padding:6px 5px; text-align:center; border-top:1px solid var(--line); }
table.lt th { font:600 11px Barlow,sans-serif; color:var(--muted); text-transform:uppercase; border-top:0; position:sticky; top:-18px; background:var(--paper); }
table.lt .tl { text-align:left; }
table.lt tr.lt-me td { background:#fff6c9; font-weight:600; }
.lt-dot, .lt-live { color:#c0392b; font-weight:700; }
.lt-dot { font-size:10px; }
.lt-note { margin:0 0 8px; }
.fm-x { position:absolute; top:8px; right:10px; border:0; background:none; font-size:26px; line-height:1; cursor:pointer; color:var(--muted); }
.fm-title { font:700 20px/1.2 Barlow,sans-serif; margin:0 28px 6px 0; }
.fW { background:#2e8b57; } .fD { background:#9aa5a0; } .fL { background:#c0392b; }
.mirror { width:100%; border-collapse:collapse; background:var(--paper); border:1px solid var(--line); border-radius:14px; overflow:hidden; }
.mirror td, .mirror th { padding:10px 14px; border-top:1px solid var(--line); vertical-align:top; }
.mirror tr:first-child td, .mirror tr:first-child th { border-top:0; }
.mirror td { width:40%; }
.mirror td:last-child { text-align:right; }
.mirror th { width:20%; text-align:center; font-weight:500; color:var(--muted); font-size:13px; }
.players td span { display:block; font-weight:600; }
.players td small { font-weight:400; color:var(--muted); margin-left:4px; }
.players .names td { font:700 18px/1.2 "Barlow Condensed",sans-serif; background:#f1f4f0; }
.players .names th { background:#f1f4f0; }
button.sel.na { opacity:.45; cursor:not-allowed; }
.betwith { display:block; text-align:center; margin:10px 0 4px; padding:12px 16px; border-radius:10px; background:var(--flood); color:var(--flood-ink); font:700 18px "Barlow Condensed",sans-serif; text-decoration:none; }
.inj-out small { color:#b3261e; }
.inj-q small { color:#9a6700; }
.none { color:var(--muted); font-weight:400 !important; }
.mirror:not(.players) td { font:700 20px/1 "Barlow Condensed",sans-serif; }

.pm { font-size:15px; }
.pmx { border-bottom:1px solid var(--line); }
.pmx summary { display:grid; grid-template-columns:auto 1fr 64px 1fr; align-items:center; gap:0 8px; padding:10px 6px; cursor:pointer; list-style:none; }
.pmx summary::-webkit-details-marker { display:none; }
.pmx summary:hover { background:rgba(0,0,0,.03); }
.pm-date { color:var(--muted); white-space:nowrap; font-size:13px; padding-right:10px; }
.pm-h { text-align:right; }
.pm-score { text-align:center; font:700 18px/1 "Barlow Condensed",sans-serif; white-space:nowrap; }
.pmx[open] summary { background:rgba(0,0,0,.04); }
.pm-body { padding:10px 6px 16px; }
.pm-meta { margin:0 0 10px; font-size:13px; color:var(--muted); }
.pm-tip { margin:-4px 0 6px; }
.pm-ev { width:100%; border-collapse:collapse; margin-bottom:12px; font-size:14px; }
.pm-ev th { text-align:left; font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); padding:4px 6px; }
.pm-ev td { vertical-align:top; padding:3px 6px; }
.pm-ev .pm-sec td { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); padding-top:8px; border-top:1px solid var(--line); }

.foot a { color:inherit; }
.foot p { margin:0 0 8px; }
.foot { max-width:960px; margin:0 auto; padding:0 16px 40px; color:var(--muted); font-size:13px; }

@media (max-width:700px) {
  .match-head { padding:18px 16px 0; }
  .markets { grid-template-columns:1fr; margin-right:0; max-width:none; }
  .stub { position:relative; margin:20px -16px 0; border-radius:0; border-top-left-radius:0;
    grid-template-columns:auto 1fr auto; align-items:end; justify-items:start; gap:2px 12px; padding:14px 16px; min-width:0; }
  .stub::before { display:none; }
  .stub-label { grid-column:1; grid-row:1; }
  .stub-team { grid-column:1 / 3; grid-row:2; text-align:left; }
  .stub-pct { grid-column:3; grid-row:1 / 3; align-self:center; }
  .stub-cap { grid-column:1 / 4; grid-row:3; }
  .stub-risk { grid-column:1 / 4; grid-row:4; justify-self:start; margin-top:6px; }
  .mirror tr { display:grid; grid-template-columns:1fr 1fr; border-top:1px solid var(--line); }
  .mirror tr:first-child { border-top:0; }
  .mirror td, .mirror th { display:block; width:auto; border-top:0; padding:8px 12px; }
  .mirror th { grid-column:1 / 3; grid-row:1; text-align:center; font-size:12px; padding:8px 12px 0; }
  .mirror .names th { display:none; }
  .players td small { display:block; margin-left:0; }
  .pm-date { display:none; }
  .pmx summary { grid-template-columns:1fr 64px 1fr; }
}
@media (prefers-reduced-motion:no-preference) {
  .meter-fill { transition:width .5s ease; }
}"""

EXTRA_CSS = r"""

.qp-card { display:block; background:#fff; border:1px solid var(--line); border-radius:14px; padding:14px 16px; text-decoration:none; color:var(--ink); box-shadow:0 2px 10px rgba(16,61,43,.08); }
.qp-card:hover { border-color:var(--pitch); }
.qp-tag { display:inline-block; background:var(--pitch); color:#fff; font:700 11px/1 Barlow,sans-serif; letter-spacing:.06em; text-transform:uppercase; padding:5px 8px; border-radius:6px; }
.qp-h { display:block; font:800 24px/1.05 "Barlow Condensed",sans-serif; margin:8px 0 4px; }
.qp-s { display:block; font-size:14px; color:var(--muted); }
.qp-go { display:block; margin-top:10px; font-weight:700; color:var(--pitch); }
.qp-inline { margin:10px 0 4px; display:grid; grid-template-columns:1fr 1fr; gap:10px; }
.qp-inline .qp-card { padding:11px 12px; } .qp-inline .qp-h { font-size:19px; } .qp-inline .qp-s { display:none; } .qp-inline .qp-go { font-size:13px; margin-top:6px; }
.qp-side { gap:12px; }
.qp-tag2 { background:var(--flood); color:var(--flood-ink); }
.qp-side { display:none; }
@media (min-width:1520px) {
  .qp-inline { display:none; }
  .qp-side { display:grid; position:fixed; top:152px; width:250px; left:calc(50% + 504px); }
}


.potd { background:var(--pitch); color:#fff; border-radius:14px; padding:16px 18px 14px; margin:0 0 6px; }
.potd-tag { display:inline-block; background:var(--flood); color:var(--flood-ink); font:700 12px/1 Barlow,sans-serif; letter-spacing:.06em; text-transform:uppercase; padding:5px 8px; border-radius:6px; }
.potd h2 { margin:10px 0 4px; font:800 30px/1.05 "Barlow Condensed",sans-serif; }
.potd h2 a { color:#fff; text-decoration:none; } .potd h2 a:hover { text-decoration:underline; }
.potd h2 i { font-style:normal; opacity:.6; font-weight:500; }
.potd p { margin:2px 0; } .potd-sub { font-size:13px; color:rgba(255,255,255,.7); }
table.fc { width:100%; border-collapse:collapse; }
.fc td { padding:10px 6px; border-top:1px solid var(--line); vertical-align:middle; }
.fc tr:first-child td { border-top:0; }
.fc-n { width:26px; color:var(--muted); font:700 18px "Barlow Condensed",sans-serif; }
.fc-p b { font-size:16px; } .fc-p span.sub2, .fc-p > span:last-child { display:block; color:var(--muted); font-size:13px; }
.fc-v { text-align:right; white-space:nowrap; } .fc-v b { display:block; font:800 20px/1 "Barlow Condensed",sans-serif; }
.fc-v span { font-size:11px; color:var(--muted); }
.fc-doubt { font-style:normal; font-size:11px; font-weight:700; color:#7a5d00; background:#fbefb5; padding:1px 6px; border-radius:5px; margin-left:4px; }
@media (max-width:560px) { .fc-xg { display:none; } }

/* motion when a match opens */
@media (prefers-reduced-motion:no-preference) {
  .match.play .r-fg { animation:fp-sweep 1.1s cubic-bezier(.2,.8,.2,1) both; }
  .match.play .ring svg { animation:fp-pop .7s cubic-bezier(.2,1.4,.4,1) both; transform-origin:50% 50%; }
  .match.play .tw-bar { animation:fp-grow .8s cubic-bezier(.2,.8,.2,1) both; transform-origin:left center; }
  .match.play .meter-fill { animation:fp-bar .9s cubic-bezier(.2,.8,.2,1) .15s both; }
  .match.play .stub-team { animation:fp-slide .6s cubic-bezier(.2,.8,.2,1) .15s both; }
  .match.play .stub-label { animation:fp-slide .6s cubic-bezier(.2,.8,.2,1) both; }
  .match.play .picks3 .sel, .match.play .meter-sel .sel { animation:fp-rise .5s ease both; }
  .match.play .picks3 .sel:nth-child(2) { animation-delay:.08s; } .match.play .picks3 .sel:nth-child(3) { animation-delay:.16s; }
  .match.play .block { animation:fp-rise .6s ease both; }
  .match.play .block:nth-of-type(1) { animation-delay:.25s; } .match.play .block:nth-of-type(2) { animation-delay:.35s; }
  .match.play .block:nth-of-type(3) { animation-delay:.45s; } .match.play .block:nth-of-type(n+4) { animation-delay:.55s; }
  @keyframes fp-sweep { from { stroke-dasharray:0 240; } }
  @keyframes fp-pop { from { transform:scale(.6) rotate(-25deg); opacity:0; } }
  @keyframes fp-grow { from { transform:scaleX(0); } }
  @keyframes fp-bar { from { width:0; } }
  @keyframes fp-slide { from { opacity:0; transform:translateX(26px); } }
  @keyframes fp-rise { from { opacity:0; transform:translateY(14px); } }
}
.vm th:first-child { max-width:200px; }
.vm td { font:700 20px/1 "Barlow Condensed",sans-serif; }
.vm-note { margin:10px 0 0; font-size:15px; color:var(--ink); }
/* results cards */
.rc-list { display:grid; gap:14px; }
.rc { background:var(--paper); border:1px solid var(--line); border-radius:16px; padding:14px 16px; box-shadow:0 8px 16px -10px rgba(15,61,46,.25); }
.rc-top { display:flex; flex-wrap:wrap; justify-content:space-between; gap:4px 12px; font-size:13px; color:var(--muted); }
.rc-pick b { color:var(--ink); }
.rc .ok { color:#1b7a46; font-weight:700; } .rc .no { color:#b3261e; font-weight:700; }
.rc-score { display:grid; grid-template-columns:1fr auto 1fr; align-items:center; gap:10px; margin:10px 0 8px; font:700 22px/1.1 "Barlow Condensed",sans-serif; }
.rc-score .t:first-child { text-align:right; } .rc-score b { font-size:34px; background:#f1f4f0; border-radius:10px; padding:2px 12px; }
.rc-cols { display:grid; grid-template-columns:1fr 1fr; gap:8px 18px; border-top:1px solid var(--line); padding-top:8px; }


details.rc { padding:0; }
details.rc > summary { list-style:none; cursor:pointer; display:grid; grid-template-columns:1fr; gap:2px; padding:10px 14px; }
details.rc > summary::-webkit-details-marker { display:none; }
.rc-line { display:flex; align-items:baseline; gap:10px; font:700 20px/1.15 "Barlow Condensed",sans-serif; }
.rc-line b { background:#f1f4f0; border-radius:8px; padding:0 9px; font-size:22px; }
.rc-line .t:first-child { flex:1; text-align:right; } .rc-line .t:last-child { flex:1; }
details.rc > summary .rc-pick { font-size:13px; color:var(--muted); text-align:center; }
.rc-body { padding:0 14px 12px; border-top:1px solid var(--line); }
.rc-lg { margin:8px 0 6px; font-size:12px; color:var(--muted); }
details.rc[open] > summary { padding-bottom:8px; }
.day .rc-list { gap:8px; }
.day { margin:0 0 12px; }
.day > summary, .older > summary { list-style:none; cursor:pointer; display:flex; justify-content:space-between; align-items:baseline; gap:10px;
  padding:10px 14px; background:var(--paper); border:1px solid var(--line); border-radius:12px; font:700 18px/1.2 "Barlow Condensed",sans-serif; }
.day > summary::-webkit-details-marker, .older > summary::-webkit-details-marker { display:none; }
.day > summary::after { content:"\25BE"; color:var(--muted); margin-left:6px; }
.day[open] > summary::after { content:"\25B4"; }
.day .dsum { font:500 14px/1.2 Barlow,sans-serif; color:var(--muted); margin-left:auto; }
.day .rc-list, .older .day { margin-top:10px; }
.older > summary { justify-content:center; color:var(--pitch); }
.older { margin-top:6px; }
.rc .miss { color:var(--muted); font-weight:600; }
.mks { display:flex; flex-wrap:wrap; gap:6px; margin:0 0 8px; }
.mk { font-size:12px; padding:2px 8px; border-radius:99px; background:#f1f4f0; color:var(--muted); }
.mk.ok { background:#dff3e4; color:#115c2a; }
.rc-cols h4.tn { margin:0 0 4px; font:700 15px/1.1 "Barlow Condensed",sans-serif; text-transform:none; letter-spacing:0; color:var(--ink); }
@media (max-width:520px) { .rc-cols { grid-template-columns:1fr; } .rc-cols > div + div { border-top:1px solid var(--line); padding-top:8px; } }
.rc-cols h4 { margin:6px 0 3px; font:700 12px/1 Barlow,sans-serif; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); }
.rc-cols ul { list-style:none; margin:0; padding:0; font-size:14px; }
.rc-cols li { display:flex; gap:6px; align-items:baseline; padding:2px 4px; border-radius:6px; }
.rc-cols li.hit { background:linear-gradient(180deg,#fff7c9,#f6e27a); font-weight:700; }
.rc-cols .min { min-width:30px; color:var(--muted); font-size:12px; font-variant-numeric:tabular-nums; }
.rc-cols .none { color:var(--muted); }
.card { display:inline-block; width:9px; height:13px; border-radius:2px; flex:none; transform:translateY(2px); }
.card.yellow { background:#f6d33b; border:1px solid #c9a227; } .card.red { background:#d3262b; border:1px solid #8f1318; }
@media (max-width:520px) { .rc-score { font-size:18px; } .rc-score b { font-size:28px; } }
/* depth + football decoration */
.bk { width:100%; border-collapse:collapse; background:var(--paper); border:1px solid var(--line); border-radius:14px; overflow:hidden; box-shadow:0 8px 16px -10px rgba(15,61,46,.3); }
.bk th, .bk td { padding:10px 12px; border-top:1px solid var(--line); text-align:center; }
.bk tr:first-child th { border-top:0; font-size:13px; color:var(--muted); font-weight:600; background:#f1f4f0; }
.bk th:first-child { text-align:left; font-weight:700; }
.bk-p { font:700 20px/1 "Barlow Condensed",sans-serif; }
.bk-best { color:#0f3d2e; background:linear-gradient(180deg,#fff7c9,#f6e27a); border-radius:8px; box-shadow:inset 0 1px 0 #fff; }
.bk-go { display:inline-block; padding:7px 18px; border-radius:999px; background:var(--pitch); color:#fff; text-decoration:none; font:700 16px "Barlow Condensed",sans-serif; letter-spacing:.06em; box-shadow:0 3px 0 #0a2a20; }
.bk-go:hover { transform:translateY(-1px); }
.bk-block .halves a { color:inherit; }
.head-kicker { position:absolute; left:8px; bottom:4px; width:260px; height:236px; pointer-events:none; z-index:0;
  filter:drop-shadow(0 10px 8px rgba(15,61,46,.28)); }
@media (max-width:900px) { .head-kicker { display:none; } }
.stub { min-width:250px !important; padding:0 26px 22px 0 !important; gap:2px !important; }
.stub-label { background:var(--pitch); color:#fff; font:700 14px "Barlow Condensed",sans-serif !important; letter-spacing:.14em; text-transform:uppercase;
  padding:5px 14px; border-radius:999px; box-shadow:0 3px 0 #0a2a20, 0 6px 10px -3px rgba(15,61,46,.5); }
.stub-team { font-size:44px !important; line-height:1 !important; margin-top:10px; text-shadow:0 6px 10px rgba(15,61,46,.2); max-width:300px !important; }
.stub .ring { margin:8px 0 4px !important; }
.stub .ring svg { width:176px !important; height:176px !important; filter:drop-shadow(0 12px 12px rgba(15,61,46,.35)); }
.stub .ring text { font-size:36px !important; }
.stub-cap { font-size:14px !important; font-weight:600; opacity:1 !important; color:var(--muted); letter-spacing:.04em; }
.markets { margin-right:290px !important; }
@media (max-width:900px) { .markets { margin-right:0 !important; } .stub { position:relative !important; margin:18px 0 0 !important; min-width:0 !important; padding:0 !important; } }
@media (max-width:700px) { .stub-team { font-size:34px !important; } .stub .ring svg { width:132px !important; height:132px !important; } }
.stub { background:none !important; box-shadow:none !important; border-radius:0 !important; padding-right:22px !important; padding-bottom:18px !important; }
.stub::before { display:none !important; }
@media (max-width:700px) { .stub { margin:14px 0 0 !important; padding:0 0 4px !important; } }
.match-head { box-shadow:0 1px 0 #fff inset, 0 2px 0 rgba(15,61,46,.06), 0 10px 22px -8px rgba(15,61,46,.28), 0 28px 44px -26px rgba(15,61,46,.35);
  background:linear-gradient(180deg,#ffffff 0%,#f7faf6 100%); }
.head-ball { position:absolute; top:-26px; right:-22px; width:128px; height:128px; opacity:.95; pointer-events:none;
  filter:drop-shadow(0 12px 8px rgba(15,61,46,.3)); transform:rotate(18deg); }
.fixture, .kick, .ref, .threeway, .markets { position:relative; z-index:1; }
.threeway .tw-bar { height:12px; box-shadow:inset 0 2px 3px rgba(0,0,0,.25), 0 1px 0 #fff; }
.tw-h, .tw-d, .tw-a { background-image:linear-gradient(180deg,rgba(255,255,255,.35),rgba(0,0,0,.12)); }
.meter-track { box-shadow:inset 0 1px 3px rgba(0,0,0,.2); height:8px; }
.meter-fill { background-image:linear-gradient(180deg,#2b7a57,#0f3d2e); box-shadow:0 1px 2px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.35); }
button.sel { box-shadow:0 2px 0 rgba(15,61,46,.18), 0 5px 8px -3px rgba(15,61,46,.25), inset 0 1px 0 rgba(255,255,255,.8);
  transition:transform .12s ease, box-shadow .12s ease; }
button.sel:hover:not(:disabled) { transform:translateY(-1px); box-shadow:0 3px 0 rgba(15,61,46,.2), 0 9px 12px -4px rgba(15,61,46,.3), inset 0 1px 0 #fff; }
button.sel:active:not(:disabled), button.sel[aria-pressed="true"] { transform:translateY(1px); box-shadow:inset 0 2px 4px rgba(0,0,0,.25); }
.mirror, .tr-hero, .row { box-shadow:0 1px 0 #fff inset, 0 8px 16px -10px rgba(15,61,46,.3); }
.decor { position:fixed; top:110px; bottom:0; width:calc((100vw - 960px) / 2 - 24px); max-width:240px; pointer-events:none; display:none; z-index:0; }
.decor-l { left:12px; } .decor-r { right:12px; }
.decor svg { position:absolute; filter:drop-shadow(0 14px 10px rgba(15,61,46,.28)); }
.d-ball { width:84px; height:84px; } .d-flag { width:78px; height:117px; left:50%; top:34%; margin-left:-30px; }
.d-goal { width:170px; height:121px; right:0; top:8%; }
.d1 { left:30%; top:12%; transform:rotate(-20deg); } .d2 { left:8%; top:68%; width:62px; height:62px; transform:rotate(40deg); }
.d3 { right:34%; top:46%; width:96px; height:96px; transform:rotate(25deg); } .d4 { right:10%; top:78%; width:58px; height:58px; }
main, .top, .foot { position:relative; z-index:1; }

@media (prefers-reduced-motion:no-preference) {
  .d1, .d3 { animation:fp-float 7s ease-in-out infinite; } .d2, .d4 { animation:fp-float 9s ease-in-out -3s infinite; }
  @keyframes fp-float { 0%,100% { translate:0 0; } 50% { translate:0 -12px; } }
}
@media (max-width:700px) { .head-ball { width:64px; height:64px; top:-16px; right:-18px; opacity:.85; } }

/* cards */
.cards-box .meter-top b { font-size:26px; }
.cards-split { display:flex; justify-content:space-between; font-size:13px; color:var(--muted); margin:2px 0 8px; }
.cards-box .meter { margin-top:8px; }
.cards-box .meter .meter-top b { font-size:18px; }

/* track record */
.lg-tr { border-style:dashed; }
.tr-hero { background:var(--paper); border:1px solid var(--line); border-radius:18px; padding:22px; display:grid; gap:10px; }
.tr-big { display:flex; align-items:center; gap:18px; }
.tr-big b { font:800 clamp(56px,10vw,84px)/1 "Barlow Condensed",sans-serif; color:var(--pitch); }
.tr-big span { font-size:17px; line-height:1.35; }
.tr-calib { margin:0; color:var(--muted); max-width:62ch; }
.tr-calib b { color:var(--ink); }
.tr-table { width:100%; border-collapse:collapse; background:var(--paper); border:1px solid var(--line); border-radius:14px; overflow:hidden; }
.tr-table th, .tr-table td { padding:10px 14px; border-top:1px solid var(--line); text-align:left; }
.tr-table tr:first-child td { color:var(--muted); font-size:13px; border-top:0; }
.tr-table tr:first-child th { border-top:0; }
.tr-table td { font:700 19px/1.1 "Barlow Condensed",sans-serif; }
.tr-table td small { font:400 13px Barlow,sans-serif; color:var(--muted); }
.tr-table th a { color:var(--ink); }
.tr-scroll { overflow-x:auto; }
.tr-list { width:100%; border-collapse:collapse; font-size:14px; }
.tr-list td { padding:8px 8px; border-bottom:1px solid var(--line); vertical-align:top; }
.tr-list .tr-m { white-space:nowrap; }
.tr-list .tr-sc { color:var(--muted); font-size:13px; }
.tr-list .tr-sc b { color:var(--ink); }
.ok { color:#1d7a46; font-weight:800; }
.no { color:#b3261e; font-weight:800; }
.tr-method p { color:var(--muted); max-width:70ch; }
@media (max-width:700px) { .tr-big { flex-direction:column; align-items:flex-start; gap:6px; } .tr-table th, .tr-table td { padding:8px 10px; } }

/* clickable prices */
.picks3 { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-top:10px; }
.meter-sel { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }
.sel { display:inline-flex; align-items:baseline; gap:6px; font:inherit; font-size:13px; color:var(--ink);
  background:#fff; border:1px solid var(--line); border-radius:9px; padding:6px 9px; cursor:pointer; text-align:left; }
button.sel:hover { border-color:var(--pitch-2); }
.sel b { font:700 18px/1 "Barlow Condensed",sans-serif; }
.sel small { color:var(--muted); font-size:11px; }
.sel[aria-pressed="true"] { background:var(--pitch); color:#fff; border-color:var(--pitch); }
.sel[aria-pressed="true"] small { color:rgba(255,255,255,.75); }
.picks3 .sel { justify-content:space-between; flex-wrap:wrap; }
.picks3 .sel-l { font-weight:600; flex:1 1 100%; }
.none-price { cursor:default; color:var(--muted); border-style:dashed; }
.pl .rec { color:var(--muted); font-size:12px; white-space:nowrap; }
.pl { display:block; margin:2px 0; }
.pl .sel { padding:3px 7px; margin-left:4px; vertical-align:middle; }
.pl .sel b { font-size:15px; }
.mirror td:last-child .pl { text-align:right; }
.markets { margin-right:220px; }

/* ring */
.ring svg { width:96px; height:96px; display:block; }
.ring .r-shadow { fill:rgba(42,35,0,.28); filter:blur(2.5px); }
.ring .r-dial { fill:url(#fp-dial-g); stroke:rgba(255,255,255,.55); stroke-width:1.2; }
.ring .r-bg { fill:none; stroke:rgba(42,35,0,.2); stroke-width:9; }
.ring .r-fg { fill:none; stroke:url(#fp-ring-g); stroke-width:9; stroke-linecap:round; filter:drop-shadow(0 1.5px 1px rgba(0,0,0,.35)); }
.ring text { font:800 34px "Barlow Condensed",sans-serif; fill:var(--flood-ink); }
.stub .ring { margin:4px 0 2px; }

/* bet slip */
.slip { position:fixed; right:16px; bottom:16px; z-index:20; width:min(360px, calc(100vw - 32px));
  background:var(--paper); border:1px solid var(--line); border-radius:16px;
  box-shadow:0 12px 34px rgba(15,61,46,.22); overflow:hidden; }
.slip[hidden] { display:none; }
.slip-head { width:100%; display:flex; justify-content:space-between; align-items:center; gap:10px; cursor:pointer;
  background:var(--pitch); color:#fff; border:0; padding:12px 16px; font:700 18px "Barlow Condensed",sans-serif; }
.slip-head b { color:var(--flood); }
.slip-body { padding:10px 16px 14px; max-height:55vh; overflow:auto; }
.slip.closed .slip-body { display:none; }
.slip-item { display:grid; grid-template-columns:1fr auto auto; gap:4px 10px; align-items:center; padding:8px 0; border-bottom:1px solid var(--line); }
.slip-item .what { font-weight:600; font-size:14px; }
.slip-item .m { grid-column:1; color:var(--muted); font-size:12px; }
.slip-item .o { font:700 18px "Barlow Condensed",sans-serif; grid-row:1 / 3; grid-column:2; }
.slip-item .x { grid-row:1 / 3; grid-column:3; border:0; background:none; font-size:20px; cursor:pointer; color:var(--muted); }
.slip-tot { display:flex; justify-content:space-between; margin-top:10px; font-size:14px; }
.slip-tot b { font:800 22px "Barlow Condensed",sans-serif; }
.slip-note { font-size:12px; color:var(--muted); margin:6px 0 0; }
.slip-actions { display:flex; gap:8px; margin-top:12px; }
.slip-actions button { flex:1; font:600 14px Barlow,sans-serif; padding:9px; border-radius:10px; cursor:pointer;
  border:1px solid var(--pitch); background:var(--pitch); color:#fff; }
.slip-actions .ghost { background:#fff; color:var(--pitch); }
.sel:focus-visible, .slip button:focus-visible { outline:3px solid var(--flood); outline-offset:2px; }
@media (max-width:700px) {
  .markets { margin-right:0; }
  .picks3 { gap:6px; }
  .picks3 .sel { padding:6px 7px; }
  .stub .ring { grid-column:3; grid-row:1 / 3; align-self:center; }
  .ring svg { width:76px; height:76px; }
  .slip { right:8px; left:8px; bottom:8px; width:auto; }
  main { padding-bottom:90px; }
}

/* league menu */
.leagues { display:flex; flex-wrap:wrap; gap:6px; padding:14px 0 2px; }
.lg { flex:0 0 auto; white-space:nowrap; color:rgba(255,255,255,.78); text-decoration:none; font:600 15px/1 Barlow,sans-serif;
  padding:8px 12px; border-radius:999px; border:1px solid rgba(255,255,255,.18); }
.lg:hover { color:#fff; border-color:rgba(255,255,255,.4); }
.lg.on { background:var(--flood); color:var(--flood-ink); border-color:var(--flood); }
.lg:focus-visible, .row:focus-visible, .chip:focus-visible { outline:3px solid var(--flood); outline-offset:2px; }
a.chip { text-decoration:none; }
.top-pad { padding-bottom:18px; }

/* front page */
.league-block { margin-top:28px; }
.league-block:first-child { margin-top:4px; }
.league-block h2 { margin:0 0 10px; font:800 30px/1 "Barlow Condensed",sans-serif; }
.league-block h2 a { color:var(--ink); text-decoration:none; }
.league-block h2 a:hover { text-decoration:underline; }
.league-block h2 .sub { font:400 15px Barlow,sans-serif; color:var(--muted); margin-left:6px; }
.rows { background:var(--paper); border:1px solid var(--line); border-radius:14px; overflow:hidden; }
.row { display:grid; grid-template-columns:120px 1fr 140px 170px; align-items:center; gap:14px;
  padding:11px 16px; border-top:1px solid var(--line); color:var(--ink); text-decoration:none; }
.row:first-child { border-top:0; }
.row:hover { background:#f6f8f5; }
.row-when { color:var(--muted); font-size:13px; }
.row-teams { font:700 19px/1.15 "Barlow Condensed",sans-serif; }
.row-teams i { font-style:normal; color:var(--muted); font-weight:500; }
.row-bar { display:flex; height:8px; border-radius:5px; overflow:hidden; gap:2px; }
.row-pick { text-align:right; font-size:14px; }
.row-pick b { font:800 20px/1 "Barlow Condensed",sans-serif; margin-left:4px; }
.row-pick em { display:block; font-style:normal; font-size:12px; font-weight:700; color:#7a5d00; }
@media (max-width:700px) {
  .row { grid-template-columns:1fr auto; gap:4px 10px; padding:10px 14px; }
  .row-when { grid-column:1 / 3; }
  .row-teams { grid-column:1; display:flex; flex-direction:column; gap:3px; }
  .row-teams i { display:none; }
  .row-teams .rt { display:flex; align-items:center; gap:6px; }
  .row-pick { grid-column:2; grid-row:2; }
  .row-bar { grid-column:1 / 3; }
}
"""

EXTRA_CSS += r"""
.slip-book { display:flex; align-items:center; justify-content:space-between; gap:10px; margin:0 0 10px; font-size:13px; color:var(--muted); }
.slip-book select { font:inherit; font-size:14px; color:var(--ink,#16231b); padding:6px 8px; border:1px solid var(--line); border-radius:8px; background:#fff; max-width:60%; }
.more { margin:8px 2px 0; font-size:14px; }
.more a { color:var(--pitch-2); font-weight:600; }
.euro-note { margin:14px 2px 0; }
.nw-cols { display:grid; grid-template-columns:1fr 1fr; gap:14px 20px; }
.nw h4 { margin:0 0 6px; font:700 18px/1.1 "Barlow Condensed",sans-serif; }
.nw ul { list-style:none; margin:0; padding:0; }
.nw li { padding:7px 0; border-top:1px solid var(--line); font-size:14px; line-height:1.35; }
.nw li:first-child { border-top:0; }
.nw a { color:var(--ink); font-weight:600; text-decoration:none; }
.nw a:hover { text-decoration:underline; }
.nw-src { display:block; color:var(--muted); font-size:12px; margin-top:1px; }
@media (max-width:700px) { .nw-cols { grid-template-columns:1fr; } }
/* live scores */
.players td span.shirt, .shirt { position:relative; display:inline-block; width:30px; height:28px; margin-right:6px; vertical-align:middle; flex:none; }
.shirt svg { position:absolute; inset:0; width:100%; height:100%; }
.shirt path { fill:var(--c); stroke:#16231b; stroke-width:1.2; stroke-linejoin:round; }
.shirt b { position:absolute; inset:0; padding-top:4px; text-align:center; font:700 14px/1 "Barlow Condensed",sans-serif; color:var(--t); }
.lv-ev li .shirt { width:24px; height:22px; margin:0 6px 0 0; }
.lv-ev li .shirt b { font-size:11px; padding-top:3px; }
.st-wait { margin:8px 0 0; font-size:12px; color:var(--muted); }
.lv-none { margin:0; font-size:13px; color:var(--muted); padding:8px 2px; }
.lv-key { margin:-2px 0 8px; font-size:12px; color:var(--muted); display:flex; align-items:center; gap:6px; }
.lv-key .sw { display:inline-block; width:22px; height:10px; border-radius:4px; background:linear-gradient(180deg,#fff7c9,#f6e27a); border:1px solid #e0c54a; }
.lv-stats { margin:8px 0 0; }
.lv-stats > summary { cursor:pointer; list-style:none; display:inline-block; font-size:13px; font-weight:600; color:var(--pitch); padding:2px 10px; border:1px solid var(--line); border-radius:99px; background:#fff; }
.lv-stats > summary::-webkit-details-marker { display:none; }
.lv-stats[open] > summary { background:#eef2ee; }
.st-grid { display:grid; gap:9px; margin-top:10px; }
.st-top { display:grid; grid-template-columns:48px 1fr 48px; align-items:baseline; font-size:14px; font-variant-numeric:tabular-nums; }
.st-top b { font-weight:700; } .st-top span { text-align:center; color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.06em; }
.st-top b:last-child { text-align:right; }
.st-bar { display:flex; height:6px; border-radius:4px; overflow:hidden; background:#e8ece8; margin-top:3px; gap:2px; }
.st-bar i { display:block; background:var(--home); } .st-bar i + i { background:var(--away); }

.lv-ev li.hit { background:linear-gradient(180deg,#fff7c9,#f6e27a); border-radius:6px; padding:1px 6px; font-weight:700; }
.pk-row { display:flex; flex-wrap:wrap; gap:6px; margin:8px 0 0; }
.pk { font-size:12px; padding:2px 9px; border-radius:99px; background:#f1f4f0; color:var(--muted); }
.pk.ok { background:#fff1a8; color:#4a3b00; font-weight:700; }
.pk.miss { text-decoration:line-through; opacity:.7; }
.lv-fav, .fav-btn { font:inherit; cursor:pointer; border:1px solid var(--line); background:#fff; color:var(--ink); border-radius:99px; }
.lv-fav { margin-left:auto; padding:2px 10px; font-size:16px; line-height:1.4; color:#8a6d00; }
.lv-fav.on, .fav-btn.on { background:#fff3b0; border-color:#e0c54a; }
.fav-btn { margin-left:10px; padding:2px 10px; font-size:13px; }
.lv-h { font:700 13px/1 Barlow,sans-serif; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin:0 0 8px; }
.lv-pre { color:var(--muted); }

.live { max-width:960px; margin:16px auto 0; padding:0 16px; }
.lv { background:var(--paper); border:1px solid var(--line); border-radius:14px; padding:12px 14px; margin:0 0 8px;
  box-shadow:0 1px 0 #fff inset, 0 8px 16px -10px rgba(15,61,46,.3); }
.lv-top { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
.lv-min { font:700 13px/1 Barlow,sans-serif; color:#b3261e; display:inline-flex; align-items:center; gap:6px; min-width:54px; }
.lv-min.ft { color:var(--muted); }
.lv-min i { width:8px; height:8px; border-radius:50%; background:#d93025; animation:lvp 1.4s infinite; }
.lv-min.ft i { display:none; }
@keyframes lvp { 50% { opacity:.25; } }
.lv-teams { font:700 20px/1.15 "Barlow Condensed",sans-serif; flex:1 1 220px; }
.lv-score { font:800 26px/1 "Barlow Condensed",sans-serif; letter-spacing:.04em; }
.pm { margin:8px 0 2px; }
.pm-row { display:flex; justify-content:space-between; gap:10px; flex-wrap:wrap; font-size:13px; color:var(--muted); }
.pm-row b { color:var(--ink); }
.pm-bar { display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px; }
.pm-bar i { height:8px; border-radius:4px; background:var(--line); }
.pm-bar.low i:nth-child(1) { background:#8aa597; }
.pm-bar.building i:nth-child(-n+2) { background:#d9a521; }
.pm-bar.high i { background:#c0392b; }
.pm.hot .pm-row b { color:#c0392b; }
.lv-pick { font-size:13px; padding:3px 9px; border-radius:99px; background:#eef2ee; color:var(--ink); white-space:nowrap; }
.lv-pick.ok { background:#dff3e4; color:#115c2a; }
.lv-pick.no { background:#fbe4e2; color:#8a1c14; }
.lv-ev { list-style:none; margin:8px 0 0; padding:0; display:grid; gap:2px; font-size:14px; }
.lv-ev li { display:flex; gap:8px; align-items:center; }
.lv-ev .t { color:var(--muted); min-width:34px; font-variant-numeric:tabular-nums; }
.lv-ev .h { justify-content:flex-start; } .lv-ev .a { justify-content:flex-start; }
.lv-ev .who { color:var(--muted); font-size:12px; }
.lv-card { display:inline-block; width:10px; height:14px; border-radius:2px; background:#f6d33b; }
.lv-card.red { background:#d93025; }
.lv-note { color:var(--muted); font-size:12px; margin:2px 0 8px; }
.live-box { margin:0 0 12px; }
"""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
__HEAD__
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700;800&family=Barlow:wght@400;500;600&display=swap" rel="stylesheet">
<style>{css}{extra_css}</style>
</head>
<body>
__DECOR__
<header class="top top-pad">
  <div class="top-in">
    <div class="brand">
      <div class="brand-l"><h1><a href="{prefix}" style="color:inherit;text-decoration:none">Footy<span>Predicts</span></a></h1><span class="tag">Live scores &amp; predictions</span></div>
      <p>{sub}</p>
    </div>
    {nav}
    {chips}
  </div>
</header>
<main>__LIVESTRIP__{body}
</main>
<footer class="foot">
<p><b>18+ only.</b> Gambling can be addictive. Please gamble responsibly and only with money you can afford to lose. Free, confidential help: <a href="https://www.begambleaware.org" rel="noopener">BeGambleAware.org</a> · National Gambling Helpline 0808 8020 133 · <a href="https://www.gamstop.co.uk" rel="noopener">GAMSTOP</a> · <a href="{prefix}responsible-gambling/">Responsible gambling and how this site is funded</a></p>
<p>Predictions come from statistical models trained on past matches. They are probabilities, not guarantees, and are not betting advice. Past results do not predict future results. Odds are the best price found across bookmakers at the last update and change often.</p>
<p>FootyPredicts does not take bets. If we link to a bookmaker, that link may be an affiliate link and we may be paid if you sign up. This never changes our predictions.</p>
<p>We count visits with Cloudflare Web Analytics, which does not use cookies or track you across sites. Bets you add to the slip and matches you star are kept only in your own browser.</p>
</footer>
<script>
(function () {
  var chips = document.querySelectorAll('button.chip');
  if (!chips.length) return;
  function play(id) {
    var m = document.getElementById(id); if (!m) return;
    m.classList.remove('play'); void m.offsetWidth; m.classList.add('play');
    var t = m.querySelector('.ring text');
    if (!t || !t.firstChild || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var target = parseFloat(t.firstChild.nodeValue) || 0, start = null;
    (function step(ts) {
      if (start === null) start = ts;
      var k = Math.min(1, (ts - start) / 1000), e = 1 - Math.pow(1 - k, 3);
      t.firstChild.nodeValue = Math.round(target * e);
      if (k < 1) requestAnimationFrame(step);
    })(performance.now());
  }
  function show(id) {
    document.querySelectorAll('.match').forEach(function (m) { m.hidden = m.id !== id; });
    play(id);
    chips.forEach(function (c) { c.setAttribute('aria-selected', c.dataset.tab === id ? 'true' : 'false'); });
    try { history.replaceState(null, '', '#' + id); } catch (e) {}
  }
  chips.forEach(function (c) { c.addEventListener('click', function () { show(c.dataset.tab); }); });
  var h = location.hash.slice(1);
  show(h && document.getElementById(h) ? h : chips[0].dataset.tab);
})();
</script>
<script>
/* Bet slip: picks are kept in this browser only (localStorage). */
(function () {
  var KEY = 'fp-slip-v1', BKEY = 'fp-book-v1', picks = [];
  var BOOKIES = __BOOKIES__, book = 'best';
  try { book = localStorage.getItem(BKEY) || 'best'; } catch (e) {}
  if (book !== 'best' && !BOOKIES[book]) book = 'best';
  try { picks = JSON.parse(localStorage.getItem(KEY) || '[]') || []; } catch (e) { picks = []; }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(picks)); } catch (e) {} }
  var slip = document.createElement('aside');
  slip.className = 'slip closed'; slip.setAttribute('aria-label', 'Bet slip'); slip.hidden = true;
  document.body.appendChild(slip);
  function fmt(n) { return n >= 100 ? n.toFixed(0) : n.toFixed(2); }
  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
  /* Show every price at the chosen bookmaker (or the best price found). */
  function priceFor(books, best, bestBk) {
    if (book === 'best') return { odd: best, bookie: bestBk };
    var o = books && books[book];
    return o ? { odd: o, bookie: book } : null;
  }
  function applyBook() {
    document.querySelectorAll('button.sel').forEach(function (b) {
      var books = {}; try { books = JSON.parse(b.dataset.books || '{}'); } catch (e) {}
      var pr = priceFor(books, parseFloat(b.dataset.bestOdd), b.dataset.bestBookie);
      var bEl = b.querySelector('b'), sm = b.querySelector('small');
      if (pr) { b.dataset.odd = pr.odd.toFixed(2); b.dataset.bookie = pr.bookie; b.disabled = false; b.classList.remove('na');
                bEl.textContent = pr.odd.toFixed(2); if (sm) sm.textContent = pr.bookie; }
      else { b.dataset.odd = ''; b.disabled = true; b.classList.add('na'); bEl.textContent = '\u2013'; if (sm) sm.textContent = 'not at ' + book; }
    });
    picks.forEach(function (p) {
      var pr = priceFor(p.books, p.bestOdd, p.bestBookie);
      p.odd = pr ? pr.odd : null; p.bookie = pr ? pr.bookie : null;
    });
  }
  function bookSelect() {
    return '<label class="slip-book">Prices from <select aria-label="Show prices from">' +
      '<option value="best"' + (book === 'best' ? ' selected' : '') + '>Best price found</option>' +
      Object.keys(BOOKIES).map(function (k) { return '<option value="' + esc(k) + '"' + (book === k ? ' selected' : '') + '>' + esc(k) + '</option>'; }).join('') +
      '</select></label>';
  }
  document.addEventListener('change', function (e) {
    var sel = e.target.closest && e.target.closest('.slip-book select');
    if (!sel) return;
    book = sel.value; try { localStorage.setItem(BKEY, book); } catch (er) {}
    applyBook(); save(); render();
  });
  function render() {
    document.querySelectorAll('button.sel').forEach(function (b) {
      b.setAttribute('aria-pressed', picks.some(function (p) { return p.key === b.dataset.key; }) ? 'true' : 'false');
    });
    if (!picks.length) { slip.hidden = true; return; }
    slip.hidden = false;
    var priced = picks.filter(function (p) { return p.odd; }), missing = picks.length - priced.length;
    var odds = priced.reduce(function (a, p) { return a * p.odd; }, 1);
    var chance = picks.reduce(function (a, p) { return a * p.p; }, 1);
    var fids = picks.map(function (p) { return p.fid; });
    var sameMatch = fids.some(function (f, i) { return fids.indexOf(f) !== i; });
    var items = picks.map(function (p, i) {
      return '<div class="slip-item"><span class="what">' + esc(p.label) + '</span>' +
        '<span class="m">' + esc(p.match) + ' · ' + (p.odd ? esc(p.bookie) : 'not at ' + esc(book)) + '</span>' +
        '<span class="o">' + (p.odd ? p.odd.toFixed(2) : '\u2013') + '</span>' +
        '<button class="x" data-i="' + i + '" aria-label="Remove ' + esc(p.label) + '">×</button></div>';
    }).join('');
    slip.innerHTML =
      '<button class="slip-head" aria-expanded="' + (!slip.classList.contains('closed')) + '">' +
      '<span>Bet slip (' + picks.length + ')</span><span>' + (picks.length > 1 ? 'Combined odds ' : 'Odds ') + '<b>' + fmt(odds) + '</b></span></button>' +
      '<div class="slip-body">' + bookSelect() + items +
      '<div class="slip-tot"><span>' + (picks.length > 1 ? 'Combined odds' : 'Odds') + '</span><b>' + fmt(odds) + '</b></div>' +
      '<div class="slip-tot"><span>Our model\u2019s chance' + (picks.length > 1 ? ' of all landing' : '') + '</span><b>' + (100 * chance).toFixed(chance < 0.1 ? 1 : 0) + '%</b></div>' +
      (sameMatch ? '<p class="slip-note">Picks from the same match are linked, so bookmakers price them differently from these simple combined odds.</p>' : '') +
      (picks.length > 1 && book === 'best' ? '<p class="slip-note">Prices are the best found for each pick, which may be at different bookmakers. Choose a bookmaker in \u201cPrices from\u201d above to see all prices from one place.</p>' : '') +
      (missing ? '<p class="slip-note">' + missing + ' pick(s) are not offered by ' + esc(book) + ' and are left out of the odds.</p>' : '') +
      betLink() +
      '<div class="slip-actions"><button class="copy">Copy slip</button><button class="ghost clear">Clear</button></div>' +
      '<p class="slip-note">Odds change. Check the price with the bookmaker. 18+ · BeGambleAware.org</p></div>';
  }
  function betLink() {
    if (book === 'best') return '<p class="slip-note">Choose a bookmaker in \u201cPrices from\u201d to get a link to bet with them.</p>';
    var c = BOOKIES[book]; if (!c || !c.url) return '';
    return '<a class="betwith" href="' + esc(c.url) + '" target="_blank" rel="' + (c.aff ? 'sponsored ' : '') + 'noopener nofollow">Bet with ' + esc(book) + ' \u2192</a>' +
      '<p class="slip-note">' + (c.aff ? 'Affiliate link: we may earn a commission if you sign up. ' : '') +
      'This opens ' + esc(book) + '\u2019s site \u2013 add your picks there and check the final price. 18+ only.</p>';
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('button.sel');
    if (b) {
      var k = b.dataset.key, i = picks.findIndex(function (p) { return p.key === k; });
      if (i >= 0) picks.splice(i, 1);
      else {
        picks = picks.filter(function (p) { return p.group !== b.dataset.group; });
        picks.push({ key: k, group: b.dataset.group, fid: b.dataset.fid, label: b.dataset.label, match: b.dataset.match,
                     odd: parseFloat(b.dataset.odd), bookie: b.dataset.bookie, p: parseFloat(b.dataset.p),
                     bestOdd: parseFloat(b.dataset.bestOdd), bestBookie: b.dataset.bestBookie,
                     books: JSON.parse(b.dataset.books || '{}') });
        if (picks.length === 1 && window.innerWidth > 700) slip.classList.remove('closed');
      }
      save(); render(); return;
    }
    if (e.target.closest('.slip-head')) { slip.classList.toggle('closed'); render(); return; }
    var x = e.target.closest('.slip .x');
    if (x) { picks.splice(+x.dataset.i, 1); save(); render(); return; }
    if (e.target.closest('.slip .clear')) { picks = []; save(); render(); return; }
    var c = e.target.closest('.slip .copy');
    if (c) {
      var odds = picks.filter(function (p) { return p.odd; }).reduce(function (a, p) { return a * p.odd; }, 1);
      var text = picks.map(function (p) { return p.match + ': ' + p.label + (p.odd ? ' @ ' + p.odd.toFixed(2) + ' (' + p.bookie + ')' : ' (not at ' + book + ')'); }).join('\n') +
        '\nCombined odds: ' + fmt(odds) + '\nfrom FootyPredicts';
      var done = function () { c.textContent = 'Copied'; setTimeout(function () { c.textContent = 'Copy slip'; }, 1500); };
      if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () {}); else done();
    }
  });
  applyBook(); save(); render();
})();
</script>
<script>
/* Live scores and "my matches". Polls the relay only while a match is on and the tab is open.
   Starred matches are kept in this browser only (localStorage). */
(function () {
  var SHIRT_D = '__SHIRTPATH__';
  var L = __LIVEDATA__;
  var strip = document.getElementById('live'), mine = document.getElementById('myfav');
  if (!L.url || !strip) return;
  var LG = { 39: 'premier-league', 140: 'la-liga', 78: 'bundesliga', 135: 'serie-a', 61: 'ligue-1', 2: 'champions-league', 3: 'europa-league' };
  var picks = L.picks, state = {}, favs = [], FKEY = 'fp-fav-v1';
__PRESSURE_JS__
  try { favs = JSON.parse(localStorage.getItem(FKEY) || '[]').map(String); } catch (e) { favs = []; }
  var SKEY = 'fp-live-v1';
  function restore() {
    try {
      var o = JSON.parse(localStorage.getItem(SKEY) || '{}'), now = Date.now();
      Object.keys(o).forEach(function (k) { if (now - o[k].t < 90 * 60000) { o[k].restored = true; state[k] = o[k]; } });
    } catch (e) {}
  }
  function persist() {
    try {
      var o = {}, now = Date.now();
      Object.keys(state).forEach(function (k) { var m = state[k]; if (now - (m.t || now) < 90 * 60000) o[k] = m; });
      localStorage.setItem(SKEY, JSON.stringify(o));
    } catch (e) {}
  }
  function saveFavs() { try { localStorage.setItem(FKEY, JSON.stringify(favs)); } catch (e) {} }
  function isFav(id) { return favs.indexOf(String(id)) > -1; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function minute(m) {
    if (m.pre) return new Date(Date.parse(m.ko)).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    if (m.fin) return 'FT';
    if (m.st === 'HT') return 'HT';
    if (m.st === 'BT' || m.st === 'INT') return 'Break';
    if (m.st === 'P') return 'Pens';
    return (m.el || 0) + (m.ex ? '+' + m.ex : '') + "'";
  }
  function box(m) {
    var pk = picks[String(m.id)], card = el('div', 'lv');
    var top = el('div', 'lv-top');
    var mn = el('span', 'lv-min' + (m.fin || m.pre ? ' ft' : '')); mn.appendChild(el('i')); mn.appendChild(document.createTextNode(minute(m)));
    top.appendChild(mn);
    top.appendChild(el('span', 'lv-teams', m.home + ' v ' + m.away));
    top.appendChild(el('span', 'lv-score' + (m.pre ? ' lv-pre' : ''), m.pre ? 'v' : m.hg + ' – ' + m.ag));
    if (pk) {
      var name = pk.pk === 'Home' ? pk.h : pk.pk === 'Away' ? pk.a : 'a draw';
      if (m.pre) top.appendChild(el('span', 'lv-pick', 'We said ' + name));
      else {
        var res = m.hg > m.ag ? 'Home' : m.hg < m.ag ? 'Away' : 'Draw', ok = res === pk.pk;
        top.appendChild(el('span', 'lv-pick ' + (ok ? 'ok' : 'no'), 'We said ' + name + (m.fin ? (ok ? ' · right' : ' · wrong') : (ok ? ' · on track' : ' · not on track'))));
      }
    }
    var b = el('button', 'lv-fav' + (isFav(m.id) ? ' on' : ''), isFav(m.id) ? '★' : '☆');
    b.type = 'button'; b.dataset.fav = m.id; b.title = isFav(m.id) ? 'Remove from my matches' : 'Add to my matches';
    b.setAttribute('aria-label', b.title);
    top.appendChild(b);
    card.appendChild(top);
    if (!m.fin && !m.pre && (m.st === '1H' || m.st === '2H' || m.st === 'ET' || m.st === 'HT')) {
      var md = model(m), pm = el('div', 'pm' + (m.sx && md.live && md.level === 'high' ? ' hot' : ''));
      var pr = el('div', 'pm-row');
      if (m.sx) {
        var txt = 'Pressure: ' + md.level + (md.level !== 'low' && md.who && md.who !== 'both sides' ? ' · ' + md.who : '');
        pr.appendChild(el('b', '', txt));
        pr.appendChild(el('span', '', 'Goal chance next ' + md.hor + ' min ' + Math.round(md.P * 100) + '%'));
        pm.appendChild(pr);
        var bar = el('div', 'pm-bar ' + md.level); bar.appendChild(el('i')); bar.appendChild(el('i')); bar.appendChild(el('i')); pm.appendChild(bar);
      } else {
        pr.appendChild(el('span', '', 'Pressure meter: waiting for match stats'));
        pm.appendChild(pr);
      }
      card.appendChild(pm);
    }
    var evs = (m.ev || []).slice();
    ['h', 'a'].forEach(function (side) {
      var goals = evs.filter(function (e) { return e.t === 'Goal' && e.d !== 'Missed Penalty' && ((e.d === 'Own Goal') ? e.s !== side : e.s === side); })
        .sort(function (x, y) { return (y.m + (y.x || 0) / 100) - (x.m + (x.x || 0) / 100); });
      var extra = goals.length - (side === 'h' ? m.hg : m.ag);
      for (var gi = 0; gi < extra; gi++) evs.splice(evs.indexOf(goals[gi]), 1);   // disallowed by VAR: not in the score
    });
    if (evs.length) {
      var ul = el('ul', 'lv-ev');
      evs.slice().sort(function (a, c) { return (a.m + (a.x || 0) / 100) - (c.m + (c.x || 0) / 100); }).forEach(function (e) {
        var isPick = pk && ((e.t === 'Goal' && e.d !== 'Missed Penalty' && e.d !== 'Own Goal' && (pk.sc || []).some(function (n) { return sn(n) === sn(e.p); })) ||
                            (e.t === 'Card' && (pk.bk || []).some(function (n) { return sn(n) === sn(e.p); })));
        var li = el('li', e.s + (isPick ? ' hit' : ''));
        li.appendChild(el('span', 't', e.m + (e.x ? '+' + e.x : '') + "'"));
        if (e.t === 'Card') li.appendChild(el('span', 'lv-card' + (e.d === 'Yellow Card' ? '' : ' red')));
        var label = e.t === 'Goal' ? (e.d === 'Own Goal' ? 'Own goal' : e.d === 'Missed Penalty' ? 'Penalty missed' : e.d === 'Penalty' ? 'Goal (pen)' : 'Goal') : '';
        if (isPick && pk.no) Object.keys(pk.no).forEach(function (n) {
          if (sn(n) !== sn(e.p) || li.querySelector('.shirt')) return;
          var v = pk.no[n], w = el('span', 'shirt'), ns = 'http://www.w3.org/2000/svg';
          w.style.setProperty('--c', v[1]); w.style.setProperty('--t', v[2]);
          var sv = document.createElementNS(ns, 'svg'), pa = document.createElementNS(ns, 'path');
          sv.setAttribute('viewBox', '0 0 32 30'); pa.setAttribute('d', SHIRT_D); sv.appendChild(pa); w.appendChild(sv); w.appendChild(el('b', '', String(v[0])));
          li.appendChild(w);
        });
        li.appendChild(el('span', '', (e.p || '') + (label ? ' · ' + label : '')));
        li.appendChild(el('span', 'who', e.s === 'h' ? m.home : m.away));
        ul.appendChild(li);
      });
      card.appendChild(ul);
    }
    if (!m.pre) { var sb = statsBlock(m); if (sb) card.appendChild(sb); else card.appendChild(el('p', 'st-wait', 'Match stats not available yet')); }
    return card;
  }
  function sn(x) {
    var w = String(x || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z ]/g, ' ').split(/\s+/).filter(function (t) { return t.length > 1; });
    return w.length ? w[w.length - 1] : '';
  }
  function pickChips(m, pk) {
    var row = el('div', 'pk-row'), any = false;
    function add(names, what, kind) {
      (names || []).forEach(function (n) {
        var hit = (m.ev || []).some(function (e) { return sn(e.p) === sn(n) && (kind === 'goal' ? (e.t === 'Goal' && e.d !== 'Missed Penalty' && e.d !== 'Own Goal') : e.t === 'Card'); });
        var cls = 'pk' + (hit ? ' ok' : (m.fin ? ' miss' : ''));
        row.appendChild(el('span', cls, (hit ? '\u2713 ' : '') + n + ' ' + what)); any = true;
      });
    }
    add(pk.sc, 'to score', 'goal'); add(pk.bk, 'to be booked', 'card');
    return any ? row : null;
  }
  var openStats = {};
  function statsBlock(m) {
    var sx = m.sx; if (!sx || !sx.h || !sx.a) return null;
    var rows = [['pos', 'Possession', '%'], ['sh', 'Shots', ''], ['sot', 'On target', ''], ['xg', 'Expected goals', ''], ['co', 'Corners', ''],
                ['fo', 'Fouls', ''], ['of', 'Offsides', ''], ['yc', 'Yellow cards', ''], ['rc', 'Red cards', '']];
    var grid = el('div', 'st-grid'), n = 0;
    rows.forEach(function (r) {
      var a = sx.h[r[0]], b = sx.a[r[0]];
      if (a == null && b == null) return;
      if (r[0] === 'xg' && (a == null || b == null || !(a > 0 || b > 0))) return;  // provider often sends 0.00 until later
      if (r[0] === 'rc' && !a && !b) return;
      a = a || 0; b = b || 0; n++;
      var fmt = function (v) { return (r[0] === 'xg' ? v.toFixed(2) : Math.round(v)) + r[2]; };
      var row = el('div', 'st-row'), top = el('div', 'st-top');
      top.appendChild(el('b', '', fmt(a))); top.appendChild(el('span', '', r[1])); top.appendChild(el('b', '', fmt(b)));
      var bar = el('div', 'st-bar'), t = a + b || 1, l = el('i'), rt = el('i');
      l.style.width = (100 * a / t) + '%'; rt.style.width = (100 * b / t) + '%';
      bar.appendChild(l); bar.appendChild(rt); row.appendChild(top); row.appendChild(bar); grid.appendChild(row);
    });
    if (!n) return null;
    var d = el('details', 'lv-stats'); d.appendChild(el('summary', '', 'Stats'));
    if (openStats[m.id]) d.open = true;
    d.addEventListener('toggle', function () { openStats[m.id] = d.open; });
    d.appendChild(grid);
    return d;
  }
  function pre(id) { var pk = picks[String(id)]; return pk ? { id: id, home: pk.h, away: pk.a, pre: true, ko: pk.ko, ev: [] } : null; }
  function render() {
    // drop stars for matches that ended more than 4 hours ago
    favs = favs.filter(function (id) { var pk = picks[id]; return !pk || Date.now() < Date.parse(pk.ko) + 4 * 3600000 || state[id]; });
    var list = Object.keys(state).map(function (k) { return state[k]; });
    var here = list.filter(function (m) { return !L.league || LG[m.lg] === L.league; });
    here.sort(function (a, b) { return (a.fin ? 1 : 0) - (b.fin ? 1 : 0) || a.id - b.id; });
    strip.textContent = '';
    if (here.length) {
      strip.appendChild(el('p', 'lv-h', 'Live now · updates about every 30 seconds'));
      var key = el('p', 'lv-key'); key.appendChild(el('i', 'sw')); key.appendChild(document.createTextNode(' Yellow highlight = one of our predicted scorers or booked players'));
      strip.appendChild(key);
      here.forEach(function (m) { strip.appendChild(box(m)); });
    }
    if (!here.length && L.url) {
      var nx = null, nowT = Date.now();
      Object.keys(picks).forEach(function (k) {
        var q = picks[k], t = Date.parse(q.ko);
        if (L.league && q.lg && q.lg !== L.league) return;
        if (t > nowT && (nx === null || t < nx)) nx = t;
      });
      var msg = 'No matches in play right now.';
      if (nx !== null) {
        var dd = new Date(nx), same = dd.toDateString() === new Date().toDateString();
        msg += ' Next kick-off: ' + (same ? 'today' : dd.toLocaleDateString('en-GB', { weekday: 'long' })) + ' at ' + dd.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) + '.';
      }
      strip.appendChild(el('p', 'lv-none', msg));
    }
    strip.hidden = !here.length && !strip.childNodes.length;
    if (mine) {
      mine.textContent = '';
      var fm = favs.map(function (id) { return state[id] || pre(id); }).filter(Boolean).filter(function (m) { return !m.pre || Date.parse(m.ko) - Date.now() <= 10 * 60000; });
      fm.sort(function (a, b) { return (a.pre ? 1 : 0) - (b.pre ? 1 : 0) || (a.pre ? Date.parse(a.ko) - Date.parse(b.ko) : 0); });
      if (fm.length) {
        mine.appendChild(el('p', 'lv-h', '★ My matches'));
        fm.forEach(function (m) { mine.appendChild(box(m)); });
      }
      mine.hidden = !fm.length;
    }
    document.querySelectorAll('.fav-btn').forEach(function (bt) {
      var on = isFav(bt.dataset.fav);
      bt.classList.toggle('on', on); bt.setAttribute('aria-pressed', on ? 'true' : 'false');
      bt.textContent = on ? '★ Tracking' : '☆ Track this match';
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-fav]'); if (!b) return;
    var id = String(b.dataset.fav), i = favs.indexOf(id);
    if (i > -1) favs.splice(i, 1); else favs.push(id);
    saveFavs(); render(); poll();
  });
  setInterval(function () { if (!document.hidden) render(); }, 60000);
  function windowOpen() {
    var now = Date.now();
    if (Object.keys(state).some(function (k) { return !state[k].fin; })) return true;
    return Object.keys(picks).some(function (k) { var t = Date.parse(picks[k].ko); return now > t - 10 * 60000 && now < t + 160 * 60000; });
  }
  // A match only counts as finished once it is plausibly over: a match that drops out of the feed
  // for a moment while it is still being played must keep showing as live, not FT.
  function canEnd(k) { var pk = picks[String(k)]; return !pk || Date.now() > Date.parse(pk.ko) + 108 * 60000; }
  function overdue(k) { var pk = picks[String(k)]; return !pk || Date.now() > Date.parse(pk.ko) + 125 * 60000; }
  function poll() {
    if (document.hidden || !windowOpen()) return;
    fetch(L.url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (!j || j.error) return;
      var seen = {};
      (j.matches || []).forEach(function (m) { seen[m.id] = 1; m.fin = false; m.t = Date.now(); if (!m.sx && state[m.id] && state[m.id].sx) m.sx = state[m.id].sx; state[m.id] = m; });
      Object.keys(state).forEach(function (k) { if (state[k].restored && !seen[k]) { if (canEnd(k)) state[k].fin = true; state[k].restored = false; } });
      Object.keys(state).forEach(function (k) { var m = state[k]; if (seen[k] || m.fin) { m.gone = 0; return; } m.gone = (m.gone || 0) + 1; if (canEnd(k) && (((m.el || 0) >= 85 || m.st === 'ET' || m.st === 'P') && m.gone >= 3 || m.gone >= 10 && overdue(k))) m.fin = true; });
      (j.matches || []).forEach(snap); try { localStorage.setItem(HKEY, JSON.stringify(hist)); } catch (e) {}
      persist(); render(); finalise();
    }).catch(function () {});
  }
  // A match leaves the live feed the moment it ends, so the last score we saw can be a goal short.
  // Ask the relay for the final score of matches we have marked finished (needs the updated relay; ignored by the old one).
  function finalise() {
    var now = Date.now(), ids = Object.keys(state).filter(function (k) { var m = state[k]; return m.fin && !m.final && !m.pre && (m.tries || 0) < 8 && now - (m.tryAt || 0) > 90000; }).slice(0, 20);
    if (!ids.length) return;
    ids.forEach(function (k) { state[k].tries = (state[k].tries || 0) + 1; state[k].tryAt = now; });
    fetch(L.url + (L.url.indexOf('?') > -1 ? '&' : '?') + 'ids=' + ids.join('-'), { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (!j) return;
      (j.matches || []).forEach(function (x) {
        var m = state[x.id];
        if (!m || ['FT', 'AET', 'PEN'].indexOf(x.st) < 0) return;
        m.hg = x.hg; m.ag = x.ag; m.ev = x.ev || m.ev; m.final = true;
      });
      persist(); render();
    }).catch(function () {});
  }
  restore(); render(); poll(); setInterval(poll, 30000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) poll(); });
})();
</script>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "b5e4f16d42364838bdb3fc7493edb4e2"}'></script><!-- End Cloudflare Web Analytics -->
</body>
</html>
""".replace("{", "{{").replace("}", "}}")
for _k in ("title", "desc", "css", "extra_css", "prefix", "sub", "nav", "chips", "body"):
    PAGE = PAGE.replace("{{" + _k + "}}", "{" + _k + "}")


if __name__ == "__main__":
    build()
