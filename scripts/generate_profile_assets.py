"""Generate futuristic 3D cyberpunk SVG assets from live GitHub profile data.

Fetches user profile, public repositories, recent events, and contribution
calendar data for ``adilkhan2300`` (or ``GITHUB_USERNAME`` env var), then
renders GitHub-compatible animated SVGs into ``assets/``.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import math
import os
import pathlib
import re
import urllib.error
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
USERNAME = os.environ.get("GITHUB_USERNAME", "adilkhan2300")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

PALETTE = {
    "bg": "#0B1011",
    "bg_deep": "#070B0C",
    "card": "#102B2A",
    "card_glass": "#0D2020",
    "primary": "#19D3C5",
    "primary_bright": "#5EEAD4",
    "secondary": "#0F766E",
    "accent": "#8B5CF6",
    "accent_bright": "#A78BFA",
    "emerald": "#10B981",
    "sky": "#38BDF8",
    "text": "#E5F7F5",
    "muted": "#8AB5B0",
    "border": "#1A4D4A",
}

FONT_SANS = "'Segoe UI', system-ui, -apple-system, BlinkMacSystemFont, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

CURATED_REPOS = [
    "Indian-equities-quant-dashboard",
    "hireflow-ai",
    "Marketiq-AI",
    "DeliverIQ-AI",
    "HR-Nexus-AI",
    "Plantwatch",
]

REPO_TAG_FALLBACKS = {
    "Indian-equities-quant-dashboard": ["Python", "Streamlit", "Pandas", "Plotly", "SciPy"],
    "hireflow-ai": ["Python", "Streamlit", "SQLite", "Gemini API", "Plotly"],
    "Marketiq-AI": ["Python", "Streamlit", "Scikit-learn", "SciPy", "SQLAlchemy"],
    "DeliverIQ-AI": ["Python", "Streamlit", "Scikit-learn", "Statsmodels", "Plotly"],
    "HR-Nexus-AI": ["Python", "Streamlit", "NumPy", "Plotly", "OpenAI"],
    "Plantwatch": ["JavaScript", "React", "Supabase", "Leaflet", "PWA"],
    "StockSense-AI": ["Python", "Streamlit", "Scikit-learn", "Statsmodels", "Plotly"],
    "ChainGuard-AI": ["Python", "Streamlit", "Scikit-learn", "SciPy", "Plotly"],
    "RevenueLens-AI": ["Python", "Streamlit", "Scikit-learn", "Pandas", "Plotly"],
    "execulens-ai": ["Python", "Streamlit", "Scikit-learn", "Statsmodels", "OpenAI"],
    "RETAIL-ANALYTICS-INSIGHTS-FROM-SALES-RATINGS-AND-CUSTOMER-EMOTIONS": [
        "Python",
        "Streamlit",
        "VADER",
        "Pandas",
        "Sentiment",
    ],
}

REPO_DESC_CLEAN = {
    "Indian-equities-quant-dashboard": "Dual-source Indian stock quant dashboard combining Screener.in fundamentals & Yahoo Finance technicals.",
    "hireflow-ai": "Autonomous multi-stage HR recruitment & employee onboarding agent with human-in-the-loop oversight.",
    "Marketiq-AI": "Intelligent marketing ROI & budget optimization platform modeling unit economics and diminishing returns.",
    "DeliverIQ-AI": "Enterprise delivery performance, delay prediction & logistics optimization platform for operations analytics.",
    "HR-Nexus-AI": "Autonomous multi-agent recruitment & employee onboarding governance system with interactive analytics.",
    "Plantwatch": "Progressive Web App for plant cataloging, real-time monitoring, and diagnostics backed by Supabase.",
}


def http_get(url: str, accept: str = "application/vnd.github+json") -> bytes:
    """Perform an HTTP GET with optional GitHub bearer token."""
    headers = {
        "User-Agent": f"{USERNAME}-profile-generator/1.0",
        "Accept": accept,
    }
    if TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read()


def fetch_json(url: str) -> Any:
    """Fetch and parse a JSON endpoint."""
    return json.loads(http_get(url).decode("utf-8"))


def esc(text: Any) -> str:
    """Escape text for safe XML/SVG embedding."""
    return html.escape(str(text), quote=True)


def truncate(text: str, max_len: int) -> str:
    """Truncate text cleanly at word boundary."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rsplit(" ", 1)[0] + "…"


def fetch_contributions(username: str) -> dict[str, Any]:
    """Scrape public GitHub contributions calendar into daily counts and stats."""
    raw_html = http_get(
        f"https://github.com/users/{username}/contributions",
        accept="text/html",
    ).decode("utf-8", errors="ignore")

    cells = re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-\d+-\d+)"[^>]*data-level="(\d)"',
        raw_html,
    )
    if not cells:
        cells = re.findall(
            r'id="(contribution-day-component-\d+-\d+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"',
            raw_html,
        )
        cells = [(d, cid, lvl) for cid, d, lvl in cells]

    tips = dict(
        re.findall(
            r'for="(contribution-day-component-\d+-\d+)"[^>]*>(.*?)</tool-tip>',
            raw_html,
            re.S,
        )
    )

    daily: list[dict[str, Any]] = []
    for date_str, cid, lvl in cells:
        tip = tips.get(cid, "")
        m = re.search(r"(\d+)\s+contribution", tip)
        count = int(m.group(1)) if m else 0
        daily.append({"date": date_str, "count": count, "level": int(lvl)})

    daily.sort(key=lambda item: item["date"])

    # Group into 7-day columns aligned to Sunday..Saturday
    if daily:
        first_dt = dt.date.fromisoformat(daily[0]["date"])
        pad_start = (first_dt.weekday() + 1) % 7  # Sunday=0
        padded = ([{"date": "", "count": 0, "level": -1}] * pad_start) + daily
    else:
        padded = []

    weeks = [padded[i : i + 7] for i in range(0, len(padded), 7)]
    total = sum(d["count"] for d in daily)
    active_days = sum(1 for d in daily if d["count"] > 0)
    busiest = max(daily, key=lambda d: d["count"]) if daily else {"date": "N/A", "count": 0}

    # Current streak (allow today to still be 0 if yesterday was active)
    cur_streak = 0
    for idx, d in enumerate(reversed(daily)):
        if d["count"] > 0:
            cur_streak += 1
        elif idx == 0:
            continue
        else:
            break

    max_streak = 0
    run = 0
    for d in daily:
        if d["count"] > 0:
            run += 1
            max_streak = max(max_streak, run)
        else:
            run = 0

    return {
        "daily": daily,
        "weeks": weeks,
        "total": total,
        "active_days": active_days,
        "busiest": busiest,
        "current_streak": cur_streak,
        "max_streak": max_streak,
    }


def ensure_avatar_data_uri(avatar_url: str) -> str:
    """Cache avatar locally and return base64 data URI for self-contained SVGs."""
    avatar_path = ROOT / "assets" / "profile" / "avatar.jpg"
    avatar_path.parent.mkdir(parents=True, exist_ok=True)
    if not avatar_path.exists() or avatar_path.stat().st_size < 1000:
        data = http_get(f"{avatar_url}&s=240" if "?" in avatar_url else f"{avatar_url}?s=240", accept="image/*")
        avatar_path.write_bytes(data)
    b64 = base64.b64encode(avatar_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def common_defs() -> str:
    """Shared SVG gradients, filters, and grid patterns."""
    return f"""
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B0C"/>
      <stop offset="55%" stop-color="#0B1011"/>
      <stop offset="100%" stop-color="#0D1D1D"/>
    </linearGradient>
    <linearGradient id="cardGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#123130" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#0B1B1B" stop-opacity="0.92"/>
    </linearGradient>
    <linearGradient id="neonTeal" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#19D3C5"/>
      <stop offset="50%" stop-color="#5EEAD4"/>
      <stop offset="100%" stop-color="#8B5CF6"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#E5F7F5"/>
      <stop offset="60%" stop-color="#5EEAD4"/>
      <stop offset="100%" stop-color="#19D3C5"/>
    </linearGradient>
    <radialGradient id="glowTeal" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#19D3C5" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#19D3C5" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowViolet" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#8B5CF6" stop-opacity="0"/>
    </radialGradient>
    <filter id="neonGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="3.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="cyberGrid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#133836" stroke-width="0.7" stroke-opacity="0.45"/>
    </pattern>
  </defs>"""


def hud_corners(x: float, y: float, w: float, h: float, color: str = "#19D3C5", size: float = 14) -> str:
    """Return cyberpunk corner bracket SVG paths."""
    x2, y2 = x + w, y + h
    return (
        f'<path d="M {x} {y+size} L {x} {y} L {x+size} {y} '
        f'M {x2-size} {y} L {x2} {y} L {x2} {y+size} '
        f'M {x} {y2-size} L {x} {y2} L {x+size} {y2} '
        f'M {x2-size} {y2} L {x2} {y2} L {x2} {y2-size}" '
        f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
    )


def generate_hero(user: dict[str, Any], avatar_uri: str) -> str:
    """Build hero-identity.svg with avatar, neon rings, bio, badges, and 3D polyhedron."""
    badges = ["Python", "HTML", "CSS", "JavaScript", "MySQL", "Power BI", "AI & GenAI"]
    badge_elems = []
    bx = 290
    by = 282
    for i, label in enumerate(badges):
        bw = 26 + len(label) * 7.8
        delay = f"{i * 0.35:.2f}s"
        accent = "#8B5CF6" if label == "AI & GenAI" else "#19D3C5"
        badge_elems.append(
            f'<g class="badge" style="animation-delay:{delay}">'
            f'<rect x="{bx}" y="{by}" width="{bw:.1f}" height="28" rx="8" fill="#0F2928" stroke="{accent}" stroke-opacity="0.65" stroke-width="1.2"/>'
            f'<circle cx="{bx+12}" cy="{by+14}" r="3" fill="{accent}"/>'
            f'<text x="{bx+21}" y="{by+18}" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="#E5F7F5">{esc(label)}</text>'
            f"</g>"
        )
        bx += bw + 10

    # Futuristic 3D wireframe cube + nested octahedron on the right
    cx, cy = 1040, 196
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="390" viewBox="0 0 1200 390" role="img" aria-label="Adil Khan Developer Identity">
  {common_defs()}
  <clipPath id="avatarClip">
    <circle cx="152" cy="192" r="76"/>
  </clipPath>
  <style>
    .pulse {{ animation: pulseGlow 3.2s ease-in-out infinite; }}
    .float3d {{ animation: floatY 5.5s ease-in-out infinite; }}
    .badge {{ animation: badgePulse 4s ease-in-out infinite; }}
    @keyframes pulseGlow {{
      0%, 100% {{ opacity: 0.55; }}
      50% {{ opacity: 1; }}
    }}
    @keyframes floatY {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-10px); }}
    }}
    @keyframes badgePulse {{
      0%, 100% {{ opacity: 0.88; }}
      50% {{ opacity: 1; }}
    }}
  </style>

  <!-- Canvas -->
  <rect width="1200" height="390" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="390" rx="20" fill="url(#cyberGrid)"/>
  <circle cx="160" cy="195" r="220" fill="url(#glowTeal)"/>
  <circle cx="1040" cy="190" r="210" fill="url(#glowViolet)"/>
  <rect x="14" y="14" width="1172" height="362" rx="16" fill="url(#cardGrad)" stroke="#1A4D4A" stroke-width="1.4"/>
  {hud_corners(14, 14, 1172, 362, "#19D3C5", 18)}

  <!-- Top Telemetry Bar -->
  <circle cx="44" cy="44" r="5" fill="#19D3C5" class="pulse"/>
  <text x="58" y="48" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="1.8" fill="#19D3C5">CYBER_PROFILE // NODE.2300 // ACTIVE</text>
  <text x="1154" y="48" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="#8AB5B0">REPOS: {user.get('public_repos', 0)} · FOLLOWERS: {user.get('followers', 0)} · STATUS: BUILDING</text>
  <line x1="36" y1="62" x2="1164" y2="62" stroke="#184744" stroke-width="1"/>

  <!-- Avatar with Animated Neon Rings -->
  <g>
    <circle cx="152" cy="192" r="96" fill="none" stroke="#19D3C5" stroke-width="1.5" stroke-opacity="0.35" stroke-dasharray="14 8 4 8">
      <animateTransform attributeName="transform" type="rotate" from="0 152 192" to="360 152 192" dur="22s" repeatCount="indefinite"/>
    </circle>
    <circle cx="152" cy="192" r="88" fill="none" stroke="#8B5CF6" stroke-width="2" stroke-opacity="0.7" stroke-dasharray="44 18 12 18">
      <animateTransform attributeName="transform" type="rotate" from="360 152 192" to="0 152 192" dur="14s" repeatCount="indefinite"/>
    </circle>
    <circle cx="152" cy="192" r="80" fill="none" stroke="url(#neonTeal)" stroke-width="3" filter="url(#neonGlow)"/>
    <image href="{avatar_uri}" x="76" y="116" width="152" height="152" clip-path="url(#avatarClip)" preserveAspectRatio="xMidYMid slice"/>
    <rect x="88" y="294" width="128" height="24" rx="12" fill="#0B1B1B" stroke="#19D3C5" stroke-width="1.2"/>
    <circle cx="104" cy="306" r="4" fill="#10B981" class="pulse"/>
    <text x="115" y="310" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="#E5F7F5">@adilkhan2300</text>
  </g>

  <!-- Identity Copy -->
  <g>
    <text x="290" y="108" font-family="{FONT_MONO}" font-size="12.5" letter-spacing="2.2" fill="#8B5CF6">DEVELOPER IDENTITY // DATA &amp; AI ARCHITECT</text>
    <text x="290" y="162" font-family="{FONT_SANS}" font-size="52" font-weight="800" fill="url(#titleGrad)" letter-spacing="-0.8">Adil Khan</text>
    <rect x="290" y="176" width="590" height="2" fill="url(#neonTeal)" opacity="0.75"/>
    <text x="290" y="206" font-family="{FONT_SANS}" font-size="16" font-weight="600" fill="#5EEAD4">Student | Aspiring Business Analyst | UI/UX Designer | Python &amp; MySQL Learner</text>
    <text x="290" y="230" font-family="{FONT_SANS}" font-size="14.5" fill="#CBE7E4">Exploring AI &amp; Data Analytics — crafting data-driven digital products, predictive models, and interfaces.</text>
    <text x="290" y="262" font-family="{FONT_MONO}" font-size="11.5" fill="#8AB5B0">$ stack --core --active</text>
    {"".join(badge_elems)}
  </g>

  <!-- Futuristic Floating 3D Isometric Cube Core -->
  <g class="float3d">
    <ellipse cx="{cx}" cy="316" rx="68" ry="14" fill="#19D3C5" fill-opacity="0.14"/>
    <circle cx="{cx}" cy="{cy}" r="88" fill="none" stroke="#19D3C5" stroke-opacity="0.22" stroke-dasharray="6 6">
      <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="26s" repeatCount="indefinite"/>
    </circle>
    <ellipse cx="{cx}" cy="{cy}" rx="98" ry="34" fill="none" stroke="#8B5CF6" stroke-opacity="0.48" stroke-width="1.3" transform="rotate(-24 {cx} {cy})"/>
    <ellipse cx="{cx}" cy="{cy}" rx="98" ry="34" fill="none" stroke="#19D3C5" stroke-opacity="0.48" stroke-width="1.3" transform="rotate(24 {cx} {cy})"/>

    <!-- Outer Isometric Cube -->
    <polygon points="{cx},{cy-62} {cx+54},{cy-31} {cx},{cy} {cx-54},{cy-31}" fill="#19D3C5" fill-opacity="0.24" stroke="#5EEAD4" stroke-width="1.6"/>
    <polygon points="{cx-54},{cy-31} {cx},{cy} {cx},{cy+62} {cx-54},{cy+31}" fill="#0F766E" fill-opacity="0.45" stroke="#19D3C5" stroke-width="1.6"/>
    <polygon points="{cx+54},{cy-31} {cx},{cy} {cx},{cy+62} {cx+54},{cy+31}" fill="#102B2A" fill-opacity="0.72" stroke="#8B5CF6" stroke-width="1.6"/>

    <!-- Inner Glowing Core -->
    <polygon points="{cx},{cy-28} {cx+24},{cy-14} {cx},{cy} {cx-24},{cy-14}" fill="#5EEAD4" fill-opacity="0.85" filter="url(#neonGlow)"/>
    <polygon points="{cx-24},{cy-14} {cx},{cy} {cx},{cy+28} {cx-24},{cy+14}" fill="#19D3C5" fill-opacity="0.78"/>
    <polygon points="{cx+24},{cy-14} {cx},{cy} {cx},{cy+28} {cx+24},{cy+14}" fill="#8B5CF6" fill-opacity="0.78"/>

    <!-- Orbiting Telemetry Dots -->
    <circle cx="{cx-76}" cy="{cy-40}" r="4.5" fill="#5EEAD4" filter="url(#neonGlow)" class="pulse"/>
    <circle cx="{cx+78}" cy="{cy+32}" r="4.5" fill="#A78BFA" filter="url(#neonGlow)" class="pulse"/>
    <text x="{cx}" y="344" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="#8AB5B0">ISO_CORE // 3D.HUD</text>
  </g>
</svg>"""


def generate_typing_banner() -> str:
    """Build animated cyberpunk terminal typing SVG."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="66" viewBox="0 0 1200 66" role="img" aria-label="Animated Terminal Introduction">
  {common_defs()}
  <style>
    .line1 {{ animation: type1 12s steps(68, end) infinite; }}
    .line2 {{ animation: type2 12s steps(68, end) infinite; }}
    .cursor {{ animation: blink 0.9s step-end infinite; }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes type1 {{
      0% {{ width: 0; opacity: 1; }}
      35% {{ width: 820px; opacity: 1; }}
      46% {{ width: 820px; opacity: 1; }}
      50% {{ width: 0; opacity: 0; }}
      100% {{ width: 0; opacity: 0; }}
    }}
    @keyframes type2 {{
      0%, 50% {{ width: 0; opacity: 0; }}
      51% {{ width: 0; opacity: 1; }}
      85% {{ width: 820px; opacity: 1; }}
      96% {{ width: 820px; opacity: 1; }}
      100% {{ width: 0; opacity: 0; }}
    }}
  </style>
  <clipPath id="clipL1"><rect class="line1" x="280" y="14" width="820" height="38"/></clipPath>
  <clipPath id="clipL2"><rect class="line2" x="280" y="14" width="820" height="38"/></clipPath>

  <rect width="1200" height="66" rx="12" fill="#0B1516" stroke="#1A4D4A" stroke-width="1.3"/>
  <circle cx="24" cy="33" r="5" fill="#19D3C5"/>
  <circle cx="42" cy="33" r="5" fill="#8B5CF6"/>
  <circle cx="60" cy="33" r="5" fill="#0F766E"/>
  <text x="82" y="38" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" fill="#19D3C5">adil@cyberdeck:~$</text>

  <g clip-path="url(#clipL1)">
    <text x="280" y="38" font-family="{FONT_MONO}" font-size="14" fill="#E5F7F5">Turning raw datasets into executive insights, AI agents &amp; interactive UX.</text>
  </g>
  <g clip-path="url(#clipL2)">
    <text x="280" y="38" font-family="{FONT_MONO}" font-size="14" fill="#5EEAD4">Python · MySQL · Power BI · Streamlit · GenAI · UI/UX Design Systems</text>
  </g>
  <rect x="1156" y="23" width="9" height="19" rx="2" fill="#19D3C5" class="cursor"/>
</svg>"""


def _iso_point(col: int, row: int, origin_x: float, origin_y: float, dx: float, dy: float) -> tuple[float, float]:
    """Project (week col, weekday row) into 2D isometric coordinates."""
    x = origin_x + (col - row) * dx
    y = origin_y + (col + row) * dy
    return x, y


def _cube_height(count: int, max_count: int) -> float:
    """Map contribution count to crisp isometric tower height."""
    if count <= 0:
        return 4.0
    # Logarithmic/sqrt blend keeps 1..12 visible and peak days dramatic
    norm = math.log1p(count) / math.log1p(max(max_count, 1))
    return 14.0 + (norm ** 1.15) * 126.0


def _cube_colors(count: int, level: int) -> tuple[str, str, str, str]:
    """Return (top, left, right, stroke) colors for an isometric contribution cube."""
    if count <= 0:
        return ("#102828", "#0A1919", "#071212", "#163837")
    if level == 1 or count <= 2:
        return ("#148A80", "#0F766E", "#0A4F4A", "#19D3C5")
    if level == 2 or count <= 5:
        return ("#19D3C5", "#11998E", "#0D6A63", "#5EEAD4")
    if level == 3 or count <= 10:
        return ("#5EEAD4", "#19D3C5", "#0F766E", "#99F6E4")
    return ("#A78BFA", "#19D3C5", "#0F766E", "#E5F7F5")


def generate_contribution_city(contrib: dict[str, Any]) -> str:
    """Build the 3D isometric contribution city SVG ('The City I Built This Year')."""
    weeks = contrib["weeks"]
    daily = contrib["daily"]
    max_count = max((d["count"] for d in daily), default=1)
    busiest = contrib["busiest"]

    dx, dy = 10.4, 4.5
    origin_x, origin_y = 360.0, 136.0

    # Isometric base platform
    n_weeks = max(len(weeks), 53)
    p0 = _iso_point(-1, -1, origin_x, origin_y + 10, dx, dy)
    p1 = _iso_point(n_weeks, -1, origin_x, origin_y + 10, dx, dy)
    p2 = _iso_point(n_weeks, 7, origin_x, origin_y + 10, dx, dy)
    p3 = _iso_point(-1, 7, origin_x, origin_y + 10, dx, dy)

    cubes_svg: list[str] = []
    peak_coords: tuple[float, float] | None = None

    # Painter's algorithm: render back-to-front by (col + row)
    cells = []
    for col, week in enumerate(weeks):
        for row, day in enumerate(week):
            if day["level"] == -1:
                continue
            cells.append((col + row, col, row, day))
    cells.sort(key=lambda item: (item[0], item[1]))

    for _, col, row, day in cells:
        cnt = day["count"]
        lvl = day["level"]
        h = _cube_height(cnt, max_count)
        cx, cy = _iso_point(col, row, origin_x, origin_y, dx, dy)
        top_c, left_c, right_c, stroke_c = _cube_colors(cnt, lvl)
        w = dx * 0.84
        d = dy * 0.84

        # Base bottom center is (cx, cy); top center is (cx, cy - h)
        ty = cy - h
        top_poly = f"{cx:.1f},{ty-d:.1f} {cx+w:.1f},{ty:.1f} {cx:.1f},{ty+d:.1f} {cx-w:.1f},{ty:.1f}"
        left_poly = f"{cx-w:.1f},{ty:.1f} {cx:.1f},{ty+d:.1f} {cx:.1f},{cy+d:.1f} {cx-w:.1f},{cy:.1f}"
        right_poly = f"{cx+w:.1f},{ty:.1f} {cx:.1f},{ty+d:.1f} {cx:.1f},{cy+d:.1f} {cx+w:.1f},{cy:.1f}"

        stroke_op = "0.7" if cnt > 0 else "0.45"
        cubes_svg.append(
            f'<g>'
            f'<polygon points="{left_poly}" fill="{left_c}" stroke="{stroke_c}" stroke-width="0.45" stroke-opacity="{stroke_op}"/>'
            f'<polygon points="{right_poly}" fill="{right_c}" stroke="{stroke_c}" stroke-width="0.45" stroke-opacity="{stroke_op}"/>'
            f'<polygon points="{top_poly}" fill="{top_c}" stroke="{stroke_c}" stroke-width="0.55" stroke-opacity="0.9"/>'
            f"</g>"
        )

        if day["date"] == busiest["date"] and cnt > 0:
            peak_coords = (cx, ty - d)

    beacon_svg = ""
    if peak_coords:
        px, py = peak_coords
        beacon_svg = f"""
  <g>
    <line x1="{px:.1f}" y1="{py:.1f}" x2="{px:.1f}" y2="{py-48:.1f}" stroke="#A78BFA" stroke-width="1.6" stroke-dasharray="3 3"/>
    <circle cx="{px:.1f}" cy="{py-52:.1f}" r="5" fill="#A78BFA" filter="url(#neonGlow)"/>
    <circle cx="{px:.1f}" cy="{py-52:.1f}" r="11" fill="none" stroke="#19D3C5" stroke-width="1.2" opacity="0.75">
      <animate attributeName="r" values="6;16;6" dur="2.8s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.9;0.1;0.9" dur="2.8s" repeatCount="indefinite"/>
    </circle>
    <rect x="{px+12:.1f}" y="{py-70:.1f}" width="188" height="32" rx="8" fill="#0B1B1B" stroke="#8B5CF6" stroke-width="1.3"/>
    <text x="{px+22:.1f}" y="{py-50:.1f}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="#E5F7F5">PEAK: {busiest['count']} · {busiest['date']}</text>
  </g>"""

    # Bottom 4 KPI HUD cards
    kpis = [
        ("TOTAL CONTRIBUTIONS", f"{contrib['total']:,}", "Last 365 days", "#19D3C5"),
        ("ACTIVE DAYS", f"{contrib['active_days']}", "Days with commits", "#5EEAD4"),
        ("CURRENT STREAK", f"{contrib['current_streak']}d", f"Best streak: {contrib['max_streak']}d", "#8B5CF6"),
        ("BUSIEST DAY", f"{busiest['count']}", f"on {busiest['date']}", "#38BDF8"),
    ]
    kpi_svg = []
    for i, (label, val, sub, color) in enumerate(kpis):
        kx = 38 + i * 284
        ky = 434
        kpi_svg.append(
            f'<g>'
            f'<rect x="{kx}" y="{ky}" width="268" height="78" rx="12" fill="#0D2222" stroke="{color}" stroke-opacity="0.55" stroke-width="1.3"/>'
            f'<rect x="{kx}" y="{ky}" width="4" height="78" rx="2" fill="{color}"/>'
            f'<text x="{kx+18}" y="{ky+23}" font-family="{FONT_MONO}" font-size="10.5" letter-spacing="1.2" fill="#8AB5B0">{esc(label)}</text>'
            f'<text x="{kx+18}" y="{ky+52}" font-family="{FONT_SANS}" font-size="25" font-weight="800" fill="#E5F7F5">{esc(val)}</text>'
            f'<text x="{kx+250}" y="{ky+52}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{color}">{esc(sub)}</text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="540" viewBox="0 0 1200 540" role="img" aria-label="The City I Built This Year 3D GitHub Contributions">
  {common_defs()}
  <style>
    .cityDrift {{ animation: cityFloat 7s ease-in-out infinite; }}
    @keyframes cityFloat {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-5px); }}
    }}
  </style>

  <rect width="1200" height="540" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="540" rx="20" fill="url(#cyberGrid)"/>
  <ellipse cx="600" cy="270" rx="460" ry="170" fill="url(#glowTeal)"/>
  <ellipse cx="780" cy="210" rx="260" ry="130" fill="url(#glowViolet)"/>
  <rect x="14" y="14" width="1172" height="512" rx="16" fill="url(#cardGrad)" fill-opacity="0.72" stroke="#1A4D4A" stroke-width="1.4"/>
  {hud_corners(14, 14, 1172, 512, "#19D3C5", 18)}

  <!-- Header -->
  <text x="40" y="48" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="2" fill="#19D3C5">ISOMETRIC_CITY // 3D CONTRIBUTION SKYLINE</text>
  <text x="40" y="78" font-family="{FONT_SANS}" font-size="28" font-weight="800" fill="#E5F7F5">The City I Built This Year</text>

  <!-- Legend -->
  <g transform="translate(886, 44)">
    <text x="0" y="12" font-family="{FONT_MONO}" font-size="11" fill="#8AB5B0">INTENSITY:</text>
    <rect x="82" y="2" width="14" height="14" rx="3" fill="#102828" stroke="#1A4D4A"/>
    <rect x="102" y="2" width="14" height="14" rx="3" fill="#0F766E"/>
    <rect x="122" y="2" width="14" height="14" rx="3" fill="#19D3C5"/>
    <rect x="142" y="2" width="14" height="14" rx="3" fill="#5EEAD4"/>
    <rect x="162" y="2" width="14" height="14" rx="3" fill="#A78BFA"/>
    <text x="186" y="12" font-family="{FONT_MONO}" font-size="11" fill="#5EEAD4">PEAK TOWER</text>
  </g>

  <!-- 3D Isometric City Grid -->
  <g class="cityDrift">
    <polygon points="{p0[0]:.1f},{p0[1]:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="#081415" fill-opacity="0.88" stroke="#19D3C5" stroke-opacity="0.35" stroke-width="1.2"/>
    {"".join(cubes_svg)}
    {beacon_svg}
  </g>

  <!-- Telemetry KPI Cards -->
  {"".join(kpi_svg)}
</svg>"""


def generate_contribution_city_topview(contrib: dict[str, Any]) -> str:
    """Build an aerial top-down architectural blueprint view of the 3D contribution city."""
    weeks = contrib["weeks"]
    daily = contrib["daily"]
    max_count = max((d["count"] for d in daily), default=1)
    busiest = contrib["busiest"]

    start_x, start_y = 92.0, 108.0
    step = 20.0
    size = 15.0

    # Month markers from the first non-empty day of each week
    month_labels: list[str] = []
    last_month = ""
    for col, week in enumerate(weeks):
        first_valid = next((d["date"] for d in week if d.get("date")), "")
        if not first_valid:
            continue
        m_abbr = dt.date.fromisoformat(first_valid).strftime("%b").upper()
        if m_abbr != last_month:
            last_month = m_abbr
            mx = start_x + col * step
            month_labels.append(
                f'<text x="{mx:.1f}" y="{start_y - 12:.1f}" font-family="{FONT_MONO}" font-size="10.5" fill="#8AB5B0">{m_abbr}</text>'
            )

    day_labels = [(1, "MON"), (3, "WED"), (5, "FRI")]
    row_labels = [
        f'<text x="76" y="{start_y + r * step + 11.5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="#8AB5B0">{lbl}</text>'
        for r, lbl in day_labels
    ]

    blocks_svg: list[str] = []
    peak_center: tuple[float, float] | None = None

    for col, week in enumerate(weeks):
        for row, day in enumerate(week):
            if day["level"] == -1:
                continue
            cnt = day["count"]
            lvl = day["level"]
            bx = start_x + col * step
            by = start_y + row * step
            top_c, left_c, right_c, stroke_c = _cube_colors(cnt, lvl)

            if cnt <= 0:
                blocks_svg.append(
                    f'<rect x="{bx:.1f}" y="{by:.1f}" width="{size}" height="{size}" rx="3" '
                    f'fill="#0D2020" stroke="#153938" stroke-width="0.7"/>'
                )
            else:
                norm = math.log1p(cnt) / math.log1p(max(max_count, 1))
                elev = 2.0 + norm * 7.5
                rx = bx - elev * 0.55
                ry = by - elev * 0.55
                # Cast architectural elevation shadow & side extrusion
                blocks_svg.append(
                    f'<g>'
                    f'<rect x="{bx + 1.5:.1f}" y="{by + 1.5:.1f}" width="{size}" height="{size}" rx="3" fill="#04090A" fill-opacity="0.8"/>'
                    f'<rect x="{bx:.1f}" y="{by:.1f}" width="{size}" height="{size}" rx="3" fill="{right_c}" stroke="{left_c}" stroke-width="0.6"/>'
                    f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{size}" height="{size}" rx="3" fill="{top_c}" stroke="{stroke_c}" stroke-width="1"/>'
                    f'<rect x="{rx + 3.5:.1f}" y="{ry + 3.5:.1f}" width="{size - 7:.1f}" height="{size - 7:.1f}" rx="1.5" fill="none" stroke="#0B1011" stroke-opacity="0.35" stroke-width="0.8"/>'
                    f'</g>'
                )
                if day["date"] == busiest["date"]:
                    peak_center = (rx + size / 2.0, ry + size / 2.0)

    radar_svg = ""
    if peak_center:
        px, py = peak_center
        radar_svg = f"""
  <g>
    <circle cx="{px:.1f}" cy="{py:.1f}" r="14" fill="none" stroke="#A78BFA" stroke-width="1.6">
      <animate attributeName="r" values="9;22;9" dur="2.6s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.95;0.15;0.95" dur="2.6s" repeatCount="indefinite"/>
    </circle>
    <circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="#E5F7F5" filter="url(#neonGlow)"/>
    <rect x="{min(px + 18, 960):.1f}" y="{max(py - 28, 86):.1f}" width="186" height="26" rx="7" fill="#0B1B1B" stroke="#8B5CF6" stroke-width="1.2"/>
    <text x="{min(px + 28, 970):.1f}" y="{max(py - 11, 103):.1f}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="#E5F7F5">PEAK: {busiest['count']} · {busiest['date']}</text>
  </g>"""

    grid_w = len(weeks) * step
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="304" viewBox="0 0 1200 304" role="img" aria-label="Aerial Top View of GitHub Contribution City">
  {common_defs()}
  <linearGradient id="scanSweep" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#19D3C5" stop-opacity="0"/>
    <stop offset="50%" stop-color="#19D3C5" stop-opacity="0.22"/>
    <stop offset="100%" stop-color="#19D3C5" stop-opacity="0"/>
  </linearGradient>

  <rect width="1200" height="304" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="304" rx="20" fill="url(#cyberGrid)"/>
  <rect x="14" y="14" width="1172" height="276" rx="16" fill="url(#cardGrad)" fill-opacity="0.72" stroke="#1A4D4A" stroke-width="1.4"/>
  {hud_corners(14, 14, 1172, 276, "#8B5CF6", 16)}

  <text x="40" y="46" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="2" fill="#8B5CF6">AERIAL_TOP_VIEW // ORTHOGONAL ROOFTOP BLUEPRINT (90° NADIR)</text>
  <text x="40" y="72" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="#E5F7F5">City Top View — District Grid</text>
  <text x="1160" y="64" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="#8AB5B0">{len(weeks)} WEEKS × 7 DAYS · TOTAL: {contrib['total']} · ACTIVE: {contrib['active_days']}d</text>

  <rect x="{start_x - 10:.1f}" y="{start_y - 6:.1f}" width="{grid_w + 16:.1f}" height="{7 * step + 8:.1f}" rx="10" fill="#071314" stroke="#164240" stroke-width="1"/>
  {"".join(month_labels)}
  {"".join(row_labels)}
  {"".join(blocks_svg)}

  <!-- Subtle Radar Scan Sweep -->
  <rect x="{start_x:.1f}" y="{start_y - 4:.1f}" width="64" height="{7 * step + 4:.1f}" fill="url(#scanSweep)">
    <animate attributeName="x" values="{start_x:.1f};{start_x + grid_w - 64:.1f};{start_x:.1f}" dur="9s" repeatCount="indefinite"/>
  </rect>
  {radar_svg}
</svg>"""


def generate_profile_signal(user: dict[str, Any], repos: list[dict[str, Any]], contrib: dict[str, Any]) -> str:
    """Build 4-card live GitHub statistics dashboard ('Profile Signal')."""
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    pub_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)
    contributions = contrib["total"]

    cards = [
        ("STARS EARNED", total_stars, "Across public repos", "#19D3C5", min(max(total_stars * 18, 18), 100), "★"),
        ("CONTRIBUTIONS", contributions, "Trailing 12 months", "#8B5CF6", min(max(int(contributions / 5), 25), 100), "◈"),
        ("PUBLIC REPOS", pub_repos, "AI · Analytics · Web", "#10B981", min(max(pub_repos * 3, 25), 100), "⌘"),
        ("FOLLOWERS", followers, "GitHub network", "#38BDF8", min(max(followers * 10, 20), 100), "◎"),
    ]

    card_svgs = []
    for i, (title, value, sub, color, pct, icon) in enumerate(cards):
        cx = 36 + i * 285
        cy = 82
        bar_w = 232 * (pct / 100.0)
        card_svgs.append(
            f'<g>'
            f'<rect x="{cx}" y="{cy}" width="270" height="142" rx="14" fill="#0D2222" stroke="{color}" stroke-opacity="0.6" stroke-width="1.4"/>'
            f'<circle cx="{cx+238}" cy="{cy+30}" r="16" fill="{color}" fill-opacity="0.14" stroke="{color}" stroke-opacity="0.5"/>'
            f'<text x="{cx+238}" y="{cy+35}" text-anchor="middle" font-family="{FONT_SANS}" font-size="16" fill="{color}">{icon}</text>'
            f'<text x="{cx+20}" y="{cy+32}" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="1.4" fill="#8AB5B0">{esc(title)}</text>'
            f'<text x="{cx+20}" y="{cy+78}" font-family="{FONT_SANS}" font-size="38" font-weight="800" fill="#E5F7F5">{value:,}</text>'
            f'<text x="{cx+20}" y="{cy+102}" font-family="{FONT_MONO}" font-size="11" fill="{color}">{esc(sub)}</text>'
            f'<rect x="{cx+20}" y="{cy+118}" width="230" height="6" rx="3" fill="#071313"/>'
            f'<rect x="{cx+20}" y="{cy+118}" width="{bar_w:.1f}" height="6" rx="3" fill="{color}" filter="url(#neonGlow)"/>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="252" viewBox="0 0 1200 252" role="img" aria-label="Profile Signal Live GitHub Statistics">
  {common_defs()}
  <rect width="1200" height="252" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="252" rx="20" fill="url(#cyberGrid)"/>
  <rect x="14" y="14" width="1172" height="224" rx="16" fill="url(#cardGrad)" fill-opacity="0.72" stroke="#1A4D4A" stroke-width="1.3"/>
  {hud_corners(14, 14, 1172, 224, "#19D3C5", 16)}

  <text x="38" y="46" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="2" fill="#19D3C5">TELEMETRY_MATRIX // LIVE GITHUB METRICS</text>
  <text x="38" y="68" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="#E5F7F5">Profile Signal</text>
  <text x="1162" y="54" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="#8AB5B0">SYNC: AUTOMATED · SOURCE: api.github.com</text>

  {"".join(card_svgs)}
</svg>"""


def generate_project_card(repo: dict[str, Any], idx: int) -> str:
    """Build an individual clickable terminal-style glassmorphism SVG card for a repo."""
    name = repo["name"]
    lang = repo.get("language") or "Python"
    stars = repo.get("stargazers_count", 0)
    updated = (repo.get("pushed_at") or "")[:10]
    desc = REPO_DESC_CLEAN.get(name) or repo.get("description") or "Data & AI platform repository."
    desc = truncate(desc, 112)
    tags = REPO_TAG_FALLBACKS.get(name, [lang, "GitHub"])[:4]
    accents = ["#19D3C5", "#8B5CF6", "#10B981", "#38BDF8", "#5EEAD4", "#A78BFA"]
    accent = accents[idx % len(accents)]
    featured_badge = " ★ FEATURED" if idx == 0 else ""

    # Wrap description into 2 lines cleanly
    words = desc.split()
    line1, line2 = "", ""
    for w in words:
        if len(line1) + len(w) + 1 <= 56:
            line1 = (line1 + " " + w).strip()
        else:
            line2 = (line2 + " " + w).strip()
    line2 = truncate(line2, 56)

    tag_svgs = []
    tx = 24
    for t in tags:
        tw = 18 + len(t) * 7.2
        tag_svgs.append(
            f'<rect x="{tx}" y="172" width="{tw:.1f}" height="24" rx="6" fill="#0B191A" stroke="{accent}" stroke-opacity="0.55"/>'
            f'<text x="{tx+9}" y="188" font-family="{FONT_MONO}" font-size="11" fill="#E5F7F5">{esc(t)}</text>'
        )
        tx += tw + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="580" height="218" viewBox="0 0 580 218" role="img" aria-label="{esc(name)} project card">
  {common_defs()}
  <rect width="580" height="218" rx="16" fill="url(#bgGrad)"/>
  <rect x="2" y="2" width="576" height="214" rx="15" fill="url(#cardGrad)" stroke="{accent}" stroke-opacity="0.58" stroke-width="1.5"/>
  {hud_corners(8, 8, 564, 202, accent, 12)}

  <!-- Terminal Header -->
  <rect x="2" y="2" width="576" height="36" rx="15" fill="#0A1B1C"/>
  <circle cx="24" cy="20" r="4.5" fill="#19D3C5"/>
  <circle cx="39" cy="20" r="4.5" fill="#8B5CF6"/>
  <circle cx="54" cy="20" r="4.5" fill="#0F766E"/>
  <text x="72" y="24" font-family="{FONT_MONO}" font-size="11.5" fill="#8AB5B0">~/landmarks/{esc(truncate(name, 26))}</text>
  <text x="556" y="24" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{accent}">{esc(lang)}{featured_badge}</text>

  <!-- Title & Stats -->
  <text x="24" y="68" font-family="{FONT_SANS}" font-size="20" font-weight="800" fill="#E5F7F5">{esc(truncate(name, 36))}</text>
  <text x="556" y="68" text-anchor="end" font-family="{FONT_MONO}" font-size="12" fill="#5EEAD4">★ {stars} · {esc(updated)}</text>

  <!-- Description -->
  <text x="24" y="102" font-family="{FONT_SANS}" font-size="13.5" fill="#CBE7E4">{esc(line1)}</text>
  <text x="24" y="124" font-family="{FONT_SANS}" font-size="13.5" fill="#CBE7E4">{esc(line2)}</text>

  <!-- Terminal Command Hint -->
  <text x="24" y="154" font-family="{FONT_MONO}" font-size="11" fill="#8AB5B0">$ open https://github.com/{USERNAME}/{esc(name)}</text>

  <!-- Tech Tags -->
  {"".join(tag_svgs)}
</svg>"""


def generate_activity_timeline(repos: list[dict[str, Any]], events: list[dict[str, Any]]) -> str:
    """Build dynamic Activity Timeline SVG from recent events & repo pushes."""
    items: list[tuple[str, str, str, str]] = []
    seen_repos: set[str] = set()

    for ev in events:
        rname = ev.get("repo", {}).get("name", "").split("/")[-1]
        if not rname or rname in seen_repos:
            continue
        seen_repos.add(rname)
        date_str = (ev.get("created_at") or "")[:10]
        ev_type = ev.get("type", "PushEvent").replace("Event", "")
        items.append((date_str, f"{ev_type} → {rname}", "Recent public GitHub event", "#19D3C5"))
        if len(items) >= 3:
            break

    for r in repos:
        rname = r["name"]
        if rname in seen_repos or rname == USERNAME:
            continue
        seen_repos.add(rname)
        date_str = (r.get("pushed_at") or "")[:10]
        lang = r.get("language") or "Code"
        items.append((date_str, f"Updated {rname}", f"Primary stack: {lang}", "#8B5CF6" if len(items) % 2 else "#10B981"))
        if len(items) >= 6:
            break

    rows = []
    for i, (dstr, title, detail, color) in enumerate(items):
        y = 92 + i * 40
        rows.append(
            f'<g>'
            f'<circle cx="58" cy="{y}" r="6" fill="{color}" filter="url(#neonGlow)"/>'
            f'<text x="82" y="{y+4}" font-family="{FONT_MONO}" font-size="12" fill="{color}">{esc(dstr)}</text>'
            f'<text x="188" y="{y+4}" font-family="{FONT_SANS}" font-size="14" font-weight="700" fill="#E5F7F5">{esc(truncate(title, 44))}</text>'
            f'<text x="1156" y="{y+4}" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="#8AB5B0">{esc(detail)}</text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="338" viewBox="0 0 1200 338" role="img" aria-label="GitHub Activity Timeline">
  {common_defs()}
  <rect width="1200" height="338" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="338" rx="20" fill="url(#cyberGrid)"/>
  <rect x="14" y="14" width="1172" height="310" rx="16" fill="url(#cardGrad)" fill-opacity="0.72" stroke="#1A4D4A" stroke-width="1.3"/>
  {hud_corners(14, 14, 1172, 310, "#19D3C5", 16)}

  <text x="38" y="46" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="2" fill="#19D3C5">ACTIVITY_TIMELINE // git log --graph --recent</text>
  <text x="38" y="68" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="#E5F7F5">Recent GitHub Activity</text>
  <line x1="58" y1="92" x2="58" y2="292" stroke="#19D3C5" stroke-opacity="0.35" stroke-width="2" stroke-dasharray="4 4"/>

  {"".join(rows)}
</svg>"""


def generate_developer_journey() -> str:
    """Build Developer Journey visual timeline SVG."""
    milestones = [
        ("01 // FOUNDATION", "Computer Science", "Engineering", "#19D3C5"),
        ("02 // STRATEGY", "MBA – General", "Management", "#5EEAD4"),
        ("03 // SPECIALIZATION", "Marketing &", "Data Science & AI", "#8B5CF6"),
        ("04 // CRAFT", "UI/UX Design", "Human-Centered UX", "#38BDF8"),
        ("05 // ANALYTICS", "Business Analysis", "KPIs & Decisions", "#10B981"),
        ("06 // FRONTIER", "AI & Automation", "Autonomous Agents", "#A78BFA"),
    ]

    nodes = []
    for i, (tag, line1, line2, color) in enumerate(milestones):
        nx = 112 + i * 194
        ny = 160 if i % 2 == 0 else 212
        card_y = 92 if i % 2 == 0 else 224
        nodes.append(
            f'<g>'
            f'<line x1="{nx}" y1="186" x2="{nx}" y2="{ny}" stroke="{color}" stroke-width="2"/>'
            f'<circle cx="{nx}" cy="186" r="8" fill="#0B1011" stroke="{color}" stroke-width="3" filter="url(#neonGlow)"/>'
            f'<rect x="{nx-86}" y="{card_y}" width="172" height="68" rx="11" fill="#0D2222" stroke="{color}" stroke-opacity="0.65" stroke-width="1.3"/>'
            f'<text x="{nx}" y="{card_y+19}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{color}">{esc(tag)}</text>'
            f'<text x="{nx}" y="{card_y+39}" text-anchor="middle" font-family="{FONT_SANS}" font-size="13.5" font-weight="700" fill="#E5F7F5">{esc(line1)}</text>'
            f'<text x="{nx}" y="{card_y+56}" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.5" fill="#8AB5B0">{esc(line2)}</text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="320" viewBox="0 0 1200 320" role="img" aria-label="Developer Journey Timeline">
  {common_defs()}
  <rect width="1200" height="320" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="320" rx="20" fill="url(#cyberGrid)"/>
  <rect x="14" y="14" width="1172" height="292" rx="16" fill="url(#cardGrad)" fill-opacity="0.72" stroke="#1A4D4A" stroke-width="1.3"/>
  {hud_corners(14, 14, 1172, 292, "#8B5CF6", 16)}

  <text x="38" y="46" font-family="{FONT_MONO}" font-size="11.5" letter-spacing="2" fill="#8B5CF6">TRAJECTORY_VECTOR // INTERDISCIPLINARY PATH</text>
  <text x="38" y="68" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="#E5F7F5">Developer Journey</text>

  <line x1="70" y1="186" x2="1130" y2="186" stroke="url(#neonTeal)" stroke-width="3" stroke-opacity="0.75"/>
  {"".join(nodes)}
</svg>"""


def generate_connect_card(title: str, handle: str, subtitle: str, accent: str, badge: str) -> str:
    """Build clickable social connection SVG card."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="580" height="118" viewBox="0 0 580 118" role="img" aria-label="{esc(title)}">
  {common_defs()}
  <rect width="580" height="118" rx="16" fill="url(#bgGrad)"/>
  <rect x="2" y="2" width="576" height="114" rx="15" fill="url(#cardGrad)" stroke="{accent}" stroke-opacity="0.65" stroke-width="1.5"/>
  {hud_corners(8, 8, 564, 102, accent, 11)}
  <rect x="24" y="27" width="64" height="64" rx="14" fill="#0A1B1C" stroke="{accent}" stroke-width="1.4"/>
  <text x="56" y="66" text-anchor="middle" font-family="{FONT_MONO}" font-size="22" font-weight="800" fill="{accent}">{esc(badge)}</text>
  <text x="108" y="46" font-family="{FONT_MONO}" font-size="11" letter-spacing="1.5" fill="{accent}">{esc(title.upper())}</text>
  <text x="108" y="72" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="#E5F7F5">{esc(handle)}</text>
  <text x="108" y="94" font-family="{FONT_SANS}" font-size="13" fill="#8AB5B0">{esc(subtitle)}</text>
  <text x="548" y="66" text-anchor="end" font-family="{FONT_MONO}" font-size="14" font-weight="700" fill="{accent}">CONNECT →</text>
</svg>"""


def main() -> None:
    """Fetch live GitHub data (or read local snapshot) and regenerate all SVG assets."""
    import sys

    snapshot_path = ROOT / "assets" / "stats" / "profile-data.json"
    if "--from-snapshot" in sys.argv and snapshot_path.exists():
        snap = json.loads(snapshot_path.read_text(encoding="utf-8"))
        contrib_daily = snap["contributions"]["daily"]
        first_dt = dt.date.fromisoformat(contrib_daily[0]["date"])
        pad_start = (first_dt.weekday() + 1) % 7
        padded = ([{"date": "", "count": 0, "level": -1}] * pad_start) + contrib_daily
        contrib = {
            **snap["contributions"],
            "weeks": [padded[i : i + 7] for i in range(0, len(padded), 7)],
        }
        (ROOT / "assets" / "stats" / "contribution-city-3d.svg").write_text(
            generate_contribution_city(contrib), encoding="utf-8"
        )
        (ROOT / "assets" / "stats" / "contribution-city-topview.svg").write_text(
            generate_contribution_city_topview(contrib), encoding="utf-8"
        )
        print("Regenerated 3D + Top-View city SVGs from local snapshot.")
        return

    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")
    events = fetch_json(f"https://api.github.com/users/{USERNAME}/events/public?per_page=30")
    contrib = fetch_contributions(USERNAME)
    avatar_uri = ensure_avatar_data_uri(user["avatar_url"])

    (ROOT / "assets" / "banners").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "animations").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "stats").mkdir(parents=True, exist_ok=True)

    (ROOT / "assets" / "banners" / "hero-identity.svg").write_text(
        generate_hero(user, avatar_uri), encoding="utf-8"
    )
    (ROOT / "assets" / "animations" / "typing-intro.svg").write_text(
        generate_typing_banner(), encoding="utf-8"
    )
    (ROOT / "assets" / "stats" / "contribution-city-3d.svg").write_text(
        generate_contribution_city(contrib), encoding="utf-8"
    )
    (ROOT / "assets" / "stats" / "contribution-city-topview.svg").write_text(
        generate_contribution_city_topview(contrib), encoding="utf-8"
    )
    (ROOT / "assets" / "stats" / "profile-signal.svg").write_text(
        generate_profile_signal(user, repos, contrib), encoding="utf-8"
    )
    (ROOT / "assets" / "stats" / "activity-timeline.svg").write_text(
        generate_activity_timeline(repos, events), encoding="utf-8"
    )
    (ROOT / "assets" / "banners" / "developer-journey.svg").write_text(
        generate_developer_journey(), encoding="utf-8"
    )
    (ROOT / "assets" / "banners" / "connect-github.svg").write_text(
        generate_connect_card(
            "GitHub Profile",
            "@adilkhan2300",
            "Explore {0} repositories in AI, Quant & Analytics".format(user.get("public_repos", 0)),
            "#19D3C5",
            "</>",
        ),
        encoding="utf-8",
    )
    (ROOT / "assets" / "banners" / "connect-linkedin.svg").write_text(
        generate_connect_card(
            "LinkedIn Network",
            "in/adilkhan2300",
            "Business Analysis · MBA · Product & UI/UX",
            "#8B5CF6",
            "in",
        ),
        encoding="utf-8",
    )

    repo_map = {r["name"]: r for r in repos}
    for idx, rname in enumerate(CURATED_REPOS):
        repo_obj = repo_map.get(rname)
        if repo_obj:
            slug = f"landmark-{idx+1}.svg"
            (ROOT / "assets" / "stats" / slug).write_text(
                generate_project_card(repo_obj, idx), encoding="utf-8"
            )

    # Also write a compact live JSON snapshot for the optional hosted 3D web portfolio
    snapshot = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "user": {
            "login": user["login"],
            "name": (user.get("name") or "Adil Khan").strip(),
            "bio": user.get("bio"),
            "public_repos": user.get("public_repos", 0),
            "followers": user.get("followers", 0),
            "stars": sum(r.get("stargazers_count", 0) for r in repos),
        },
        "contributions": {
            "total": contrib["total"],
            "active_days": contrib["active_days"],
            "current_streak": contrib["current_streak"],
            "max_streak": contrib["max_streak"],
            "busiest": contrib["busiest"],
            "daily": contrib["daily"],
        },
        "landmarks": [
            {
                "name": repo_map[r]["name"],
                "url": repo_map[r]["html_url"],
                "language": repo_map[r].get("language") or "Python",
                "stars": repo_map[r].get("stargazers_count", 0),
                "updated": (repo_map[r].get("pushed_at") or "")[:10],
                "description": REPO_DESC_CLEAN.get(r) or repo_map[r].get("description") or "",
                "tags": REPO_TAG_FALLBACKS.get(r, []),
            }
            for r in CURATED_REPOS
            if r in repo_map
        ],
    }
    (ROOT / "assets" / "stats" / "profile-data.json").write_text(
        json.dumps(snapshot, indent=2), encoding="utf-8"
    )
    (ROOT / "docs").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "profile-data.json").write_text(
        json.dumps(snapshot, indent=2), encoding="utf-8"
    )
    print(f"Generated all SVG assets for @{USERNAME} (contributions={contrib['total']}, repos={user['public_repos']}).")


if __name__ == "__main__":
    main()
