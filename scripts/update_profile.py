import datetime
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET


def get_season(dt: datetime.datetime):
    """Return (key, upper_label, short_desc) for the 4 classic seasons."""
    m = dt.month
    if m in (12, 1, 2):
        return ("winter", "HIVER", "Hiver - Flocons")
    if m in (3, 4, 5):
        return ("spring", "PRINTEMPS", "Printemps - Pétales")
    if m in (6, 7, 8):
        return ("summer", "ÉTÉ", "Été - Lueur solaire")
    return ("autumn", "AUTOMNE", "Automne - Feuilles")


def build_season_effect_svg(season_key: str) -> str:
    if season_key == "winter":
        # 14 crisp falling snow grains & delicate crystal flakes across 860x268 hero
        grains = [
            (72, 1.9, "s-fall-1", "0s", "0.75"),
            (148, 2.5, "s-fall-2", "-2.4s", "0.85"),
            (215, 1.6, "s-fall-3", "-5.1s", "0.65"),
            (296, 2.2, "s-fall-1", "-3.7s", "0.8"),
            (378, 1.8, "s-fall-2", "-6.2s", "0.7"),
            (452, 2.8, "s-fall-3", "-1.3s", "0.85"),
            (534, 1.7, "s-fall-1", "-4.8s", "0.65"),
            (618, 2.4, "s-fall-2", "-2.9s", "0.8"),
            (704, 1.9, "s-fall-3", "-5.8s", "0.75"),
            (786, 2.6, "s-fall-1", "-0.9s", "0.85"),
            (832, 1.5, "s-fall-2", "-4.1s", "0.6"),
        ]
        flakes = [
            (184, "s-fall-2", "-1.8s"),
            (418, "s-fall-1", "-5.2s"),
            (664, "s-fall-3", "-3.3s"),
        ]
        parts = ['<g class="season-layer" aria-hidden="true">']
        for x, r, cls, delay, op in grains:
            parts.append(
                f'      <circle class="{cls}" style="animation-delay:{delay}" cx="{x}" cy="-12" r="{r}" fill="#eef6ff" opacity="{op}"/>'
            )
        for x, cls, delay in flakes:
            parts.append(
                f'      <g class="{cls}" style="animation-delay:{delay}" stroke="#dceeff" stroke-width="1.1" stroke-linecap="round" opacity="0.72">'
                f'<line x1="{x}" y1="-16" x2="{x}" y2="-8"/>'
                f'<line x1="{x - 4}" y1="-12" x2="{x + 4}" y2="-12"/>'
                f'<line x1="{x - 2.8}" y1="-14.8" x2="{x + 2.8}" y2="-9.2"/>'
                f'<line x1="{x + 2.8}" y1="-14.8" x2="{x - 2.8}" y2="-9.2"/>'
                f'</g>'
            )
        parts.append("    </g>")
        return "\n".join(parts)

    if season_key == "spring":
        petals = [
            (95, "s-fall-1", "0s", "#fbcfe8"),
            (210, "s-fall-2", "-2.5s", "#f9a8d4"),
            (340, "s-fall-3", "-4.8s", "#fde68a"),
            (465, "s-fall-1", "-1.4s", "#fbcfe8"),
            (590, "s-fall-2", "-3.9s", "#f9a8d4"),
            (715, "s-fall-3", "-6.1s", "#fde68a"),
            (810, "s-fall-1", "-2.1s", "#fbcfe8"),
        ]
        parts = ['<g class="season-layer" aria-hidden="true">']
        for x, cls, delay, col in petals:
            parts.append(
                f'      <ellipse class="{cls}" style="animation-delay:{delay}" cx="{x}" cy="-12" rx="4.2" ry="2.2" fill="{col}" opacity="0.72"/>'
            )
        parts.append("    </g>")
        return "\n".join(parts)

    if season_key == "summer":
        sparks = [
            (110, "s-rise-1", "0s", "#fde68a"),
            (245, "s-rise-2", "-2.2s", "#f4d77a"),
            (390, "s-rise-1", "-4.5s", "#fff6d6"),
            (520, "s-rise-2", "-1.3s", "#f5da82"),
            (675, "s-rise-1", "-3.4s", "#fde68a"),
            (795, "s-rise-2", "-5.1s", "#fff6d6"),
        ]
        parts = [
            '<g class="season-layer" aria-hidden="true">',
            '      <circle class="glow-breathe" cx="760" cy="36" r="110" fill="#f5da82" opacity="0.09"/>',
        ]
        for x, cls, delay, col in sparks:
            parts.append(
                f'      <circle class="{cls}" style="animation-delay:{delay}" cx="{x}" cy="276" r="2.2" fill="{col}" opacity="0.75"/>'
            )
        parts.append("    </g>")
        return "\n".join(parts)

    # autumn
    leaves = [
        (88, "s-fall-1", "0s", "#e59838"),
        (195, "s-fall-2", "-2.7s", "#e11d2e"),
        (325, "s-fall-3", "-5.0s", "#d4af37"),
        (458, "s-fall-1", "-1.6s", "#e59838"),
        (582, "s-fall-2", "-4.1s", "#e11d2e"),
        (710, "s-fall-3", "-6.0s", "#d4af37"),
        (805, "s-fall-1", "-3.1s", "#e59838"),
    ]
    parts = ['<g class="season-layer" aria-hidden="true">']
    for x, cls, delay, col in leaves:
        parts.append(
            f'      <path class="{cls}" style="animation-delay:{delay}" d="M{x} -16 Q{x + 5} -12 {x} -7 Q{x - 5} -12 {x} -16 Z" fill="{col}" opacity="0.78"/>'
        )
    parts.append("    </g>")
    return "\n".join(parts)


def replace_marker(text: str, marker: str, value: str) -> str:
    return re.sub(
        rf"<!-- {marker}_START -->.*?<!-- {marker}_END -->",
        f"<!-- {marker}_START -->{value}<!-- {marker}_END -->",
        text,
        flags=re.DOTALL,
    )


def update_all(repo_root: str):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    current_time = now_utc.strftime("%H:%M GMT")
    hour = now_utc.hour
    if 8 <= hour < 18:
        smart_status = "EN SESSION · IIT & CODE"
    elif 18 <= hour < 23:
        smart_status = "MODE PROJETS & VEILLE IA"
    else:
        smart_status = "REPOS · RÉPONSE DEMAIN"

    season_key, season_upper, season_short = get_season(now_utc)
    season_svg = build_season_effect_svg(season_key)

    # 1. Update hero-banner.svg (season effect + season eyebrow label)
    hero_path = os.path.join(repo_root, "assets", "hero-banner.svg")
    with open(hero_path, "r", encoding="utf-8") as f:
        hero = f.read()
    hero = replace_marker(hero, "SEASON_EFFECT", season_svg)
    hero = replace_marker(hero, "SEASON_LABEL", html.escape(season_upper))
    ET.fromstring(hero)
    with open(hero_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(hero)

    # 2. Update bento-about.svg clock
    about_path = os.path.join(repo_root, "assets", "bento-about.svg")
    with open(about_path, "r", encoding="utf-8") as f:
        about = f.read()
    about = replace_marker(about, "CLOCK", current_time)
    ET.fromstring(about)
    with open(about_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(about)

    # 3. Update bento-live-activity.svg clock, smart status, season, and recent repos
    live_path = os.path.join(repo_root, "assets", "bento-live-activity.svg")
    with open(live_path, "r", encoding="utf-8") as f:
        live = f.read()
    live = replace_marker(live, "LIVE_CLOCK", current_time)
    live = replace_marker(live, "SMART_STATUS", html.escape(smart_status))
    live = replace_marker(live, "LIVE_SEASON", html.escape(season_short))

    headers = {"User-Agent": "GitHub-Actions-Profile-Intelligence"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    months_fr = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]

    try:
        u_req = urllib.request.Request("https://api.github.com/users/Christ-Hub-pixel", headers=headers)
        user = json.loads(urllib.request.urlopen(u_req, timeout=15).read().decode())
        r_req = urllib.request.Request("https://api.github.com/users/Christ-Hub-pixel/repos?sort=pushed&per_page=100", headers=headers)
        repos = json.loads(urllib.request.urlopen(r_req, timeout=15).read().decode())

        stars = sum(r.get("stargazers_count", 0) for r in repos)
        pub_repos = user.get("public_repos", 20)
        followers = user.get("followers", 39)

        stats_path = os.path.join(repo_root, "assets", "bento-stats.svg")
        with open(stats_path, "r", encoding="utf-8") as f:
            stats = f.read()
        stats = replace_marker(stats, "KPI_REPOS", f"{pub_repos} publics")
        stats = replace_marker(stats, "KPI_FOLLOWERS", str(followers))
        stats = replace_marker(stats, "KPI_STARS", str(stars))
        ET.fromstring(stats)
        with open(stats_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(stats)

        recent = [r for r in repos if r.get("name") != "Christ-Hub-pixel"][:3]
        for idx, r in enumerate(recent, 1):
            name = html.escape(r["name"][:26])
            lang = html.escape(r.get("language") or "Code")
            pushed = r.get("pushed_at", "")[:10]
            if len(pushed) == 10:
                y, m, d = pushed.split("-")
                date_str = f"{d} {months_fr[int(m) - 1]} {y}"
            else:
                date_str = "Récent"
            live = replace_marker(live, f"ACT_{idx}_NAME", name)
            live = replace_marker(live, f"ACT_{idx}_META", f"{lang} · {date_str}")
    except Exception as e:
        print(f"Skipping API sync: {e}")

    ET.fromstring(live)
    with open(live_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(live)

    print(f"PROFILE SYNCED: time={current_time}, season={season_upper}, status={smart_status}")


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    update_all(root)
