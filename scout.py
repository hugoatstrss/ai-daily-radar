import base64
import datetime
import json
import math
import os
import re
import urllib.parse
import urllib.request

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
PREFS_FILE = "preferences.json"
HISTORY_FILE = "seen_repos.json"
OUTPUT_FILE = "digest_du_jour.md"


def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def github_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ai-daily-radar-v3",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def github_search(query, per_page=10):
    params = urllib.parse.urlencode({
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": per_page,
    })
    url = f"https://api.github.com/search/repositories?{params}"
    return github_get(url).get("items", [])


def fetch_readme_excerpt(full_name, max_chars=500):
    try:
        url = f"https://api.github.com/repos/{full_name}/readme"
        data = github_get(url)
        content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="ignore")
        clean = re.sub(r"!\[.*?\]\(.*?\)", "", content)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean[:max_chars]
    except Exception:
        return ""


def compute_score_and_signals(repo, readme, prefs, today):
    stars = max(repo["stars"], 1)
    forks = repo["forks"]
    text = f"{repo['name']} {repo.get('description') or ''} {readme}".lower()
    signals = []

    # 1. Base logarithmique pour éviter que les géants écrasent tout
    popularity_base = math.log10(stars + 1) * 20

    # 2. Vélocité : étoiles par jour depuis la création
    try:
        created = datetime.date.fromisoformat(repo["created_at"])
        age_days = max((today - created).days, 1)
    except Exception:
        age_days = 365
    stars_per_day = stars / age_days
    velocity_score = min(stars_per_day * 1.5, 45)
    if age_days <= 90:
        signals.append(f"nouveau ({age_days} j)")
    if stars_per_day >= 10:
        signals.append(f"forte croissance ({stars_per_day:.1f} ⭐/j)")

    # 3. Engagement (ratio forks / stars)
    fork_ratio = forks / stars
    engagement_score = min(fork_ratio * 100, 20)
    if fork_ratio >= 0.15:
        signals.append("très forké")

    # 4. Bonus pour les mots-clés techniques (boost_keywords)
    boost_kws = prefs.get(
        "boost_keywords",
        ["memory", "orchestration", "harness", "proxy", "token", "mcp", "agent", "cli", "sdk", "workflow", "eval", "docker", "api"],
    )
    matched_kws = [kw for kw in boost_kws if kw.lower() in text]
    keyword_score = min(len(matched_kws) * 6, 30)
    if matched_kws:
        signals.append("mots-clés: " + ", ".join(matched_kws[:4]))

    # 5. Bonus licence open-source claire
    license_score = 0
    if repo["license"] not in ("Aucune", "NOASSERTION"):
        license_score = 8
        signals.append(f"licence {repo['license']}")

    total = popularity_base + velocity_score + engagement_score + keyword_score + license_score

    # 6. Pénalité si ça ressemble à une simple liste
    if "awesome" in repo["name"].lower() or "list of " in text:
        total *= 0.35
        signals.append("pénalité liste")

    return round(total, 1), signals


def is_excluded(repo, prefs):
    text = f"{repo['name']} {repo.get('description') or ''}".lower()
    for kw in prefs.get("exclude_keywords", []):
        if kw.lower() in text:
            return True
    if repo["full_name"] in prefs.get("disliked_repos", []):
        return True
    return False


def main():
    prefs = load_json(PREFS_FILE, {})
    seen = set(load_json(HISTORY_FILE, []))

    today = datetime.date.today()
    since_date = (today - datetime.timedelta(days=prefs.get("days_lookback", 7))).isoformat()
    min_stars = prefs.get("min_stars", 50)
    per_topic = prefs.get("max_results_per_topic", 10)

    candidates = {}

    for topic in prefs.get("topics", []):
        query = f"topic:{topic} stars:>={min_stars} pushed:>={since_date}"
        try:
            items = github_search(query, per_page=per_topic)
        except Exception as e:
            print(f"Erreur sur le topic {topic}: {e}")
            continue

        for repo in items:
            full_name = repo["full_name"]
            if full_name in seen or is_excluded(repo, prefs):
                continue
            if full_name not in candidates:
                candidates[full_name] = {
                    "name": full_name,
                    "url": repo["html_url"],
                    "description": (repo.get("description") or "Pas de description.").strip(),
                    "stars": repo["stargazers_count"],
                    "forks": repo["forks_count"],
                    "language": repo.get("language") or "N/A",
                    "license": (repo.get("license") or {}).get("spdx_id") or "Aucune",
                    "created_at": repo["created_at"][:10],
                    "pushed_at": repo["pushed_at"][:10],
                    "topics": [topic],
                }
            else:
                candidates[full_name]["topics"].append(topic)

    prelim = sorted(candidates.values(), key=lambda r: r["stars"] + r["forks"] * 2, reverse=True)[:30]
    for r in prelim:
        readme = fetch_readme_excerpt(r["name"], max_chars=450)
        r["readme_excerpt"] = readme
        score, signals = compute_score_and_signals(r, readme, prefs, today)
        r["score"] = score
        r["signals"] = signals

    ranked = sorted(prelim, key=lambda r: r["score"], reverse=True)[:15]

    lines = [
        f"# Radar IA quotidien (V3) — {today.isoformat()}",
        "",
        f"Dépôts filtrés depuis le **{since_date}** (minimum **{min_stars}** étoiles, scoring par **vélocité + fraîcheur + signaux README**).",
        "",
    ]

    if not ranked:
        lines.append("Aucun nouveau dépôt correspondant à tes critères aujourd'hui.")
    else:
        for i, r in enumerate(ranked, 1):
            topics_str = ", ".join(r["topics"])
            signals_str = " · ".join(r["signals"]) if r["signals"] else "aucun signal spécial"
            lines.append(
                f"### {i}. [{r['name']}]({r['url']}) — Score **{r['score']}** | ⭐ {r['stars']} | 🍴 {r['forks']} | `{r['language']}`"
            )
            lines.append(f"- **Thèmes :** {topics_str} | **Créé :** {r['created_at']} | **Dernier push :** {r['pushed_at']}")
            lines.append(f"- **Signaux clés :** {signals_str}")
            lines.append(f"- **Description :** {r['description']}")
            if r["readme_excerpt"]:
                lines.append(f"- **Extrait README :** {r['readme_excerpt']}…")
            lines.append("")
            seen.add(r["name"])

    lines.extend([
        "---",
        "### Prompt Agent Analyste & Méta (à copier-coller dans Claude / Gemini)",
        "> Analyse ce radar GitHub IA du jour. 1) Sélectionne les 3 à 5 projets les plus concrets et utiles (écarte le simple buzz). 2) Pour chacun, donne une entrée prête à coller dans mon `toolbox.md` (nom, lien, utilité exacte, cas d'usage). 3) Si un dépôt contient une bonne méthode ou architecture, extrais la règle générale pour mon `skills.md`. 4) Donne-moi le `preferences.json` complet mis à jour (`topics`, `boost_keywords`, `exclude_keywords`).",
    ])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    save_json(HISTORY_FILE, sorted(seen))
    print(f"Rapport V3 généré avec {len(ranked)} nouveaux dépôts.")


if __name__ == "__main__":
    main()
