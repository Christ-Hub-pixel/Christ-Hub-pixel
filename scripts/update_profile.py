import collections
import datetime
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

USERNAME = "Christ-Hub-pixel"
MONTHS_FR = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
LANG_PALETTE = [
    ("#f4d77a", "#f5da82"),
    ("#e11d2e", "#ff8590"),
    ("#e59838", "#f0b25c"),
    ("#34d399", "#6ee7b7"),
    ("#c8bfb0", "#c8bfb0"),
]


def get_season(dt: datetime.datetime):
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
        flakes = [(184, "s-fall-2", "-1.8s"), (418, "s-fall-1", "-5.2s"), (664, "s-fall-3", "-3.3s")]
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


def fetch_json(url: str, headers: dict):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_total_contributions(username: str) -> int | None:
    try:
        req = urllib.request.Request(
            f"https://github.com/users/{username}/contributions",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
        m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", page)
        if m:
            return int(m.group(1).replace(",", ""))
    except Exception as e:
        print(f"Skipping contributions scrape: {e}")
    return None


def fmt_date_fr(iso_str: str) -> str:
    d = (iso_str or "")[:10]
    if len(d) == 10:
        y, m, day = d.split("-")
        return f"{day} {MONTHS_FR[int(m) - 1]} {y}"
    return "Récent"


def build_languages_svg(lang_bytes: collections.Counter):
    top = lang_bytes.most_common(5)
    total = sum(v for _, v in top) or 1
    circumference = 201.06
    offset = 0.0
    donut_lines = ['\n  <g transform="rotate(-90 598 232)" fill="none" stroke-width="9" stroke-linecap="butt">']
    bar_lines = [""]
    y_text_start = 155
    for idx, (lang, val) in enumerate(top):
        pct = max(1, round(val * 100 / total))
        seg = (val / total) * circumference
        stroke_col, txt_col = LANG_PALETTE[idx % len(LANG_PALETTE)]
        donut_lines.append(
            f'    <circle cx="598" cy="232" r="32" stroke="{stroke_col}" stroke-dasharray="{seg:.1f} 202" stroke-dashoffset="{-offset:.1f}"/>'
        )
        offset += seg
        yt = y_text_start + idx * 36
        yb = yt + 5
        bar_w = max(16, min(180, round(180 * (pct / 100.0))))
        safe_lang = html.escape(lang[:18])
        bar_lines.append(
            f'  <text x="656" y="{yt}" fill="#fff9eb" class="sans" font-size="11" font-weight="600">{safe_lang}</text>\n'
            f'  <text x="836" y="{yt}" text-anchor="end" fill="{txt_col}" class="mono" font-size="10" font-weight="700">{pct}%</text>\n'
            f'  <rect x="656" y="{yb}" width="180" height="6" rx="3" fill="#1b181f"/>\n'
            f'  <rect x="656" y="{yb}" width="{bar_w}" height="6" rx="3" fill="{stroke_col}"/>\n'
            f'  <g clip-path="url(#barClip{idx + 1})"><rect class="glint-{idx + 1}" x="656" y="{yb}" width="44" height="6" fill="url(#barGlint)"/></g>'
        )
    donut_lines.append("  </g>\n  ")
    return "\n".join(donut_lines), "\n\n".join(bar_lines) + "\n  "


def extract_live_activity(events: list, repos: list) -> list[tuple[str, str]]:
    """Combine real public GitHub events with recently pushed repos (deduplicated)."""
    items = []
    seen = set()
    event_labels = {
        "PushEvent": "Push",
        "CreateEvent": "Nouveau",
        "PullRequestEvent": "PR",
        "ReleaseEvent": "Release",
        "IssuesEvent": "Issue",
        "WatchEvent": "Star",
    }
    for ev in events:
        repo_full = ev.get("repo", {}).get("name", "")
        repo_name = repo_full.split("/")[-1]
        if not repo_name or repo_name == USERNAME or repo_name in seen:
            continue
        etype = event_labels.get(ev.get("type", ""), "Activité")
        date_str = fmt_date_fr(ev.get("created_at", ""))
        items.append((repo_name[:26], f"{etype} · {date_str}"))
        seen.add(repo_name)
        if len(items) == 3:
            return items

    for r in repos:
        name = r.get("name", "")
        if not name or name == USERNAME or name in seen:
            continue
        lang = r.get("language") or "Code"
        items.append((name[:26], f"{lang} · {fmt_date_fr(r.get('pushed_at', ''))}"))
        seen.add(name)
        if len(items) == 3:
            break
    return items


def save_validated(path: str, content: str):
    ET.fromstring(content)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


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

    headers = {"User-Agent": "GitHub-Actions-Profile-Automation"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    # Fetch live GitHub data
    total_contrib = fetch_total_contributions(USERNAME)
    pub_repos = None
    followers = None
    stars = None
    repos = []
    events = []
    lang_bytes = collections.Counter()

    try:
        user = fetch_json(f"https://api.github.com/users/{USERNAME}", headers)
        pub_repos = user.get("public_repos")
        followers = user.get("followers")
        repos = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?sort=pushed&per_page=100", headers)
        stars = sum(r.get("stargazers_count", 0) for r in repos)
        events = fetch_json(f"https://api.github.com/users/{USERNAME}/events/public?per_page=30", headers)

        # Fetch language bytes from top 15 non-fork repos (keeps API calls fast & light)
        for r in [x for x in repos if not x.get("fork") and x.get("name") != USERNAME][:15]:
            lurl = r.get("languages_url")
            if lurl:
                try:
                    ldata = fetch_json(lurl, headers)
                    for k, v in ldata.items():
                        lang_bytes[k] += v
                except Exception:
                    pass
    except Exception as e:
        print(f"Skipping part of GitHub API sync: {e}")

    # 1. hero-banner.svg
    hero_path = os.path.join(repo_root, "assets", "hero-banner.svg")
    hero = open(hero_path, encoding="utf-8").read()
    hero = replace_marker(hero, "SEASON_EFFECT", season_svg)
    hero = replace_marker(hero, "SEASON_LABEL", html.escape(season_upper))
    if pub_repos is not None and total_contrib is not None:
        hero = replace_marker(hero, "HERO_STATS", f"{pub_repos} REPOS · {total_contrib}+")
    save_validated(hero_path, hero)

    # 2. bento-about.svg
    about_path = os.path.join(repo_root, "assets", "bento-about.svg")
    about = open(about_path, encoding="utf-8").read()
    about = replace_marker(about, "CLOCK", current_time)
    save_validated(about_path, about)

    # 3. bento-stats.svg
    stats_path = os.path.join(repo_root, "assets", "bento-stats.svg")
    stats = open(stats_path, encoding="utf-8").read()
    if total_contrib is not None:
        stats = replace_marker(stats, "KPI_CONTRIB", str(total_contrib))
    if pub_repos is not None:
        stats = replace_marker(stats, "KPI_REPOS", f"{pub_repos} publics")
    if followers is not None:
        stats = replace_marker(stats, "KPI_FOLLOWERS", str(followers))
    if stars is not None:
        stats = replace_marker(stats, "KPI_STARS", str(stars))
    if lang_bytes:
        donut_xml, bars_xml = build_languages_svg(lang_bytes)
        stats = replace_marker(stats, "LANG_DONUT", donut_xml)
        stats = replace_marker(stats, "LANG_BARS", bars_xml)
        stats = replace_marker(stats, "LANG_COUNT", f"{len(lang_bytes)}")
    save_validated(stats_path, stats)

    # 4. bento-live-activity.svg
    live_path = os.path.join(repo_root, "assets", "bento-live-activity.svg")
    live = open(live_path, encoding="utf-8").read()
    live = replace_marker(live, "LIVE_CLOCK", current_time)
    live = replace_marker(live, "SMART_STATUS", html.escape(smart_status))
    live = replace_marker(live, "LIVE_SEASON", html.escape(season_short))
    for idx, (rname, rmeta) in enumerate(extract_live_activity(events, repos), 1):
        live = replace_marker(live, f"ACT_{idx}_NAME", html.escape(rname))
        live = replace_marker(live, f"ACT_{idx}_META", html.escape(rmeta))
    save_validated(live_path, live)

    # 5. cta-all-repos.svg & contact-github.svg
    if pub_repos is not None:
        cta_path = os.path.join(repo_root, "assets", "cta-all-repos.svg")
        cta = open(cta_path, encoding="utf-8").read()
        cta = replace_marker(cta, "CTA_REPOS", f"{pub_repos} PUBLICS ↗")
        save_validated(cta_path, cta)

        gh_path = os.path.join(repo_root, "assets", "contact-github.svg")
        gh = open(gh_path, encoding="utf-8").read()
        gh = replace_marker(gh, "CONTACT_REPOS", f"{pub_repos} dépôts publics")
        save_validated(gh_path, gh)

    print(
        f"FULL SYNC OK | contrib={total_contrib} repos={pub_repos} followers={followers} "
        f"stars={stars} langs={len(lang_bytes)} season={season_upper} time={current_time}"
    )


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    update_all(root)
