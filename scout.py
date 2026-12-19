import base64
import datetime
import json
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
        "User-Agent": "ai-daily-radar-v2",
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
        # Nettoie les balises Markdown/HTML simples et compresse les espaces
        clean = re.sub(r"!\[.*?\]\(.*?\)", "", content)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean[:max_chars]
    except Exception:
        return ""


def compute_score(repo, readme, prefs):
    score = repo["stars"] + repo["forks"] * 2.5
    text = f"{repo['name']} {repo.get('description') or ''} {readme}".lower()

    # Bonus pour les signaux d'un outil concret et utilisable
    for kw in prefs.get("boost_keywords", ["mcp", "agent", "cli", "sdk", "workflow", "benchmark", "eval", "docker", "api"]):
        if kw.lower() in text:
            score += 40

    # Bonus si une licence open-source claire est présente
    if repo.get("license"):
        score += 30

    # Pénalité si le dépôt ressemble à une simple liste ou un guide sans code
    if "awesome" in repo["name"].lower() or "list of " in text:
        score *= 0.3

    return round(score, 1)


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
                    "pushed_at": repo["pushed_at"][:10],
                    "topics": [topic],
                }
            else:
                candidates[full_name]["topics"].append(topic)

    # Lecture des README et calcul du score uniquement sur les 30 meilleurs candidats
    prelim = sorted(candidates.values(), key=lambda r: r["stars"] + r["forks"] * 2, reverse=True)[:30]
    for r in prelim:
        readme = fetch_readme_excerpt(r["name"], max_chars=450)
        r["readme_excerpt"] = readme
        r["score"] = compute_score(r, readme, prefs)

    ranked = sorted(prelim, key=lambda r: r["score"], reverse=True)[:15]

    lines = [
        f"# Radar IA quotidien (V2) — {today.isoformat()}",
        "",
        f"Dépôts filtrés depuis le **{since_date}** (minimum **{min_stars}** étoiles, avec lecture du `README`).",
        "",
    ]

    if not ranked:
        lines.append("Aucun nouveau dépôt correspondant à tes critères aujourd'hui.")
    else:
        for i, r in enumerate(ranked, 1):
            topics_str = ", ".join(r["topics"])
            lines.append(
                f"### {i}. [{r['name']}]({r['url']}) — Score **{r['score']}** | ⭐ {r['stars']} | 🍴 {r['forks']} | `{r['language']}` | Licence: `{r['license']}`"
            )
            lines.append(f"- **Thèmes :** {topics_str} | **Dernier push :** {r['pushed_at']}")
            lines.append(f"- **Description :** {r['description']}")
            if r["readme_excerpt"]:
                lines.append(f"- **Extrait README :** {r['readme_excerpt']}…")
            lines.append("")
            seen.add(r["name"])

    lines.extend([
        "---",
        "### Prompt Agent Analyste & Méta (à copier-coller dans Claude / Gemini)",
        "> Analyse ce radar GitHub IA du jour. 1) Sélectionne les 3 à 5 projets les plus concrets et utiles (écarte le simple buzz). 2) Pour chacun, donne une entrée prête à coller dans mon `toolbox.md` (nom, lien, utilité exacte, cas d'usage). 3) Si un dépôt contient une bonne méthode ou architecture, extrais la règle générale pour mon `skills.md`. 4) Propose des ajustements précis à mon `preferences.json` (`topics`, `boost_keywords`, `exclude_keywords`).",
    ])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    save_json(HISTORY_FILE, sorted(seen))
    print(f"Rapport V2 généré avec {len(ranked)} nouveaux dépôts.")


if __name__ == "__main__":
    main()
