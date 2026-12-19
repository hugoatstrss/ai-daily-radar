import datetime
import json
import os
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


def github_search(query, per_page=10):
    params = urllib.parse.urlencode({
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": per_page,
    })
    url = f"https://api.github.com/search/repositories?{params}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ai-daily-radar",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8")).get("items", [])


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
                    "pushed_at": repo["pushed_at"][:10],
                    "topics": [topic],
                }
            else:
                candidates[full_name]["topics"].append(topic)

    ranked = sorted(
        candidates.values(),
        key=lambda r: (r["stars"] + r["forks"] * 2),
        reverse=True,
    )[:20]

    lines = [
        f"# Radar IA quotidien — {today.isoformat()}",
        "",
        f"Dépôts filtrés depuis le **{since_date}** (minimum **{min_stars}** étoiles, hors exclusions).",
        "",
    ]

    if not ranked:
        lines.append("Aucun nouveau dépôt correspondant à tes critères aujourd'hui.")
    else:
        for i, r in enumerate(ranked, 1):
            topics_str = ", ".join(r["topics"])
            lines.append(
                f"### {i}. [{r['name']}]({r['url']}) — ⭐ {r['stars']} | 🍴 {r['forks']} | `{r['language']}`"
            )
            lines.append(f"- **Thèmes :** {topics_str} | **Dernier push :** {r['pushed_at']}")
            lines.append(f"- **Description :** {r['description']}")
            lines.append("")
            seen.add(r["name"])

    lines.extend([
        "---",
        "### Prompt prêt à copier-coller dans Claude (Agent Analyste & Méta)",
        "> Voici mon radar GitHub IA du jour. Résume les 5 projets les plus utiles/innovants en français, explique en une phrase ce que chacun apporte concrètement, et signale ceux qui te semblent être du simple buzz. Si je te réponds avec ceux que j'aime (👍) ou que j'écarte (👎), propose-moi une mise à jour de mon fichier `preferences.json`.",
    ])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    save_json(HISTORY_FILE, sorted(seen))
    print(f"Rapport généré avec {len(ranked)} nouveaux dépôts.")


if __name__ == "__main__":
    main()
