"""
Family Weather — a daily, mobile-first dashboard.

Reads data.json (refreshed daily by a scheduled task) and shows one card per
location: current weather plus a single "highlight" line chosen by priority:
    1. holiday  (highest)
    2. news
    3. quote    (always-present fallback)

Hosted on Streamlit Community Cloud. No live API calls here — all content
comes from data.json so the page loads instantly and stays cheap/stable.
"""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

DATA_FILE = Path(__file__).parent / "data.json"

# -----------------------------------------------------------------------------
# Page config
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Family Weather",
    page_icon="🌤️",
    layout="centered",
    initial_sidebar_state="collapsed",
)


# -----------------------------------------------------------------------------
# Data loading
# -----------------------------------------------------------------------------
def load_data() -> dict:
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"last_updated": None, "locations": []}
    except json.JSONDecodeError:
        st.error("data.json is malformed — could not read today's update.")
        return {"last_updated": None, "locations": []}


def resolve_highlight(highlight: dict) -> dict:
    """Pick the single highest-priority highlight: holiday > news > quote."""
    if not highlight:
        return {"type": "none", "label": "", "icon": "", "title": "", "body": ""}

    holiday = highlight.get("holiday")
    if holiday and holiday.get("name"):
        return {
            "type": "holiday",
            "label": "Holiday",
            "icon": "🎉",
            "title": holiday.get("name", ""),
            "body": holiday.get("note", ""),
        }

    news = highlight.get("news")
    if news and news.get("headline"):
        return {
            "type": "news",
            "label": "News",
            "icon": "📰",
            "title": news.get("headline", ""),
            "body": news.get("summary", ""),
        }

    quote = highlight.get("quote")
    if quote and quote.get("text"):
        author = quote.get("author", "")
        return {
            "type": "quote",
            "label": "Quote",
            "icon": "💬",
            "title": f"“{quote.get('text', '')}”",
            "body": f"— {author}" if author else "",
        }

    return {"type": "none", "label": "", "icon": "", "title": "", "body": ""}


def local_time_str(tz_name: str) -> str:
    try:
        now = datetime.now(ZoneInfo(tz_name))
        return now.strftime("%a %b %d · %I:%M %p").replace(" 0", " ")
    except Exception:
        return ""


def updated_str(iso: str | None) -> str:
    if not iso:
        return "not yet updated"
    try:
        dt = datetime.fromisoformat(iso)
        return dt.strftime("%b %d, %Y · %I:%M %p %Z").strip()
    except ValueError:
        return iso


# -----------------------------------------------------------------------------
# Styling (mobile-first)
# -----------------------------------------------------------------------------
CSS = """
<style>
/* Tighten the default Streamlit padding for a real app feel on mobile */
.block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 560px; }
#MainMenu, footer, header { visibility: hidden; }

.app-title {
    font-size: 1.6rem; font-weight: 800; letter-spacing: -0.02em;
    margin: 0 0 0.1rem 0;
}
.app-sub { color: #6b7280; font-size: 0.85rem; margin: 0 0 1.1rem 0; }

.card {
    border-radius: 20px;
    padding: 18px 18px 16px 18px;
    margin-bottom: 16px;
    color: #0f172a;
    box-shadow: 0 6px 20px rgba(2, 6, 23, 0.10);
    border: 1px solid rgba(2, 6, 23, 0.05);
}
.card-head { display: flex; justify-content: space-between; align-items: flex-start; }
.loc-name { font-size: 1.18rem; font-weight: 750; line-height: 1.1; }
.loc-country { font-size: 0.8rem; color: #475569; margin-top: 2px; }
.loc-time { font-size: 0.74rem; color: #64748b; text-align: right; white-space: nowrap; }

.wx-row { display: flex; align-items: center; gap: 12px; margin: 12px 0 4px 0; }
.wx-icon { font-size: 2.6rem; line-height: 1; }
.wx-temp { font-size: 2.4rem; font-weight: 800; line-height: 1; }
.wx-cond { font-size: 0.9rem; color: #334155; font-weight: 600; }
.wx-hilo { font-size: 0.82rem; color: #475569; }

.wx-stats { display: flex; gap: 14px; flex-wrap: wrap; margin-top: 8px;
            font-size: 0.76rem; color: #475569; }
.wx-stats b { color: #0f172a; font-weight: 700; }

.divider { height: 1px; background: rgba(2,6,23,0.08); margin: 14px 0 12px 0; }

.chip {
    display: inline-block; font-size: 0.68rem; font-weight: 800;
    letter-spacing: 0.04em; text-transform: uppercase;
    padding: 3px 9px; border-radius: 999px; margin-bottom: 8px;
}
.chip.holiday { background: #fde68a; color: #92400e; }
.chip.news    { background: #bfdbfe; color: #1e3a8a; }
.chip.quote   { background: #ddd6fe; color: #5b21b6; }

.hl-title { font-size: 0.98rem; font-weight: 700; line-height: 1.35; }
.hl-body  { font-size: 0.85rem; color: #475569; margin-top: 4px; line-height: 1.4; }

.foot { text-align: center; color: #94a3b8; font-size: 0.74rem; margin-top: 8px; }
</style>
"""

# Soft weather-themed gradient backgrounds keyed by condition
CARD_GRADIENTS = {
    "clear":   "linear-gradient(135deg, #fef9c3 0%, #fde68a 100%)",
    "cloud":   "linear-gradient(135deg, #f1f5f9 0%, #cbd5e1 100%)",
    "rain":    "linear-gradient(135deg, #dbeafe 0%, #93c5fd 100%)",
    "fog":     "linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%)",
    "snow":    "linear-gradient(135deg, #ffffff 0%, #e0f2fe 100%)",
    "default": "linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%)",
}


def gradient_for(condition: str) -> str:
    c = (condition or "").lower()
    if "fog" in c or "mist" in c or "haze" in c:
        return CARD_GRADIENTS["fog"]
    if "rain" in c or "drizzle" in c or "shower" in c or "storm" in c:
        return CARD_GRADIENTS["rain"]
    if "snow" in c or "sleet" in c:
        return CARD_GRADIENTS["snow"]
    if "cloud" in c or "overcast" in c:
        return CARD_GRADIENTS["cloud"]
    if "clear" in c or "sun" in c:
        return CARD_GRADIENTS["clear"]
    return CARD_GRADIENTS["default"]


# -----------------------------------------------------------------------------
# Render
# -----------------------------------------------------------------------------
def render_card(loc: dict) -> str:
    wx = loc.get("weather", {}) or {}
    hl = resolve_highlight(loc.get("highlight", {}))
    grad = gradient_for(wx.get("condition", ""))
    ltime = local_time_str(loc.get("timezone", ""))

    stats = []
    if wx.get("feels_like_c") is not None:
        stats.append(f"Feels <b>{wx['feels_like_c']}°</b>")
    if wx.get("humidity") is not None:
        stats.append(f"Humidity <b>{wx['humidity']}%</b>")
    if wx.get("wind_kph") is not None:
        stats.append(f"Wind <b>{wx['wind_kph']} km/h</b>")
    if wx.get("precip_chance") is not None:
        stats.append(f"Rain <b>{wx['precip_chance']}%</b>")
    stats_html = " · ".join(stats)

    hl_html = ""
    if hl["type"] != "none":
        body = f'<div class="hl-body">{hl["body"]}</div>' if hl["body"] else ""
        hl_html = f"""
        <div class="divider"></div>
        <span class="chip {hl['type']}">{hl['icon']} {hl['label']}</span>
        <div class="hl-title">{hl['title']}</div>
        {body}
        """

    return f"""
    <div class="card" style="background:{grad};">
      <div class="card-head">
        <div>
          <div class="loc-name">{loc.get('emoji','')} {loc.get('name','')}</div>
          <div class="loc-country">{loc.get('country','')}</div>
        </div>
        <div class="loc-time">{ltime}</div>
      </div>
      <div class="wx-row">
        <div class="wx-icon">{wx.get('icon','')}</div>
        <div>
          <div class="wx-temp">{wx.get('temp_c','--')}°</div>
        </div>
        <div style="margin-left:auto; text-align:right;">
          <div class="wx-cond">{wx.get('condition','')}</div>
          <div class="wx-hilo">H {wx.get('high_c','--')}°  ·  L {wx.get('low_c','--')}°</div>
        </div>
      </div>
      <div class="wx-stats">{stats_html}</div>
      {hl_html}
    </div>
    """


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    data = load_data()

    today = datetime.now().strftime("%A, %B %d")
    st.markdown(
        f'<div class="app-title">🌤️ Family Weather</div>'
        f'<div class="app-sub">{today}</div>',
        unsafe_allow_html=True,
    )

    locations = data.get("locations", [])
    if not locations:
        st.info("No location data yet. The daily update will populate this page.")
        return

    cards_html = "".join(render_card(loc) for loc in locations)
    st.markdown(cards_html, unsafe_allow_html=True)

    st.markdown(
        f'<div class="foot">Updated {updated_str(data.get("last_updated"))}</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
