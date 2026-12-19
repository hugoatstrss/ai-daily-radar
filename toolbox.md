## Agents & Orchestration
- **[paperclipai/paperclip](https://github.com/paperclipai/paperclip)** — Serveur Node.js + UI React open-source pour orchestrer des équipes d'agents IA et leur assigner des objectifs. *Cas d'usage :* piloter plusieurs agents spécialisés depuis une seule interface.
- **[zhayujie/CowAgent](https://github.com/zhayujie/CowAgent)** — Agent personnel et harness open-source (multi-modèle, multi-agent, MCP) avec mémoire long terme et base de connaissances locale. *Cas d'usage :* référence d'architecture ou assistant personnel auto-hébergé.
- **[sansan0/TrendRadar](https://github.com/sansan0/TrendRadar)** — Outil open-source de veille multi-plateformes (RSS, recherche web, MCP, Docker) avec filtrage IA et alertes push (Telegram, Slack, mail). *Cas d'usage :* référence directe ou brique complémentaire pour faire évoluer `ai-daily-radar`.

## Serveurs MCP & Connecteurs
- **[browser-use/browser-use](https://github.com/browser-use/browser-use)** — Infrastructure de navigateur furtif open-source pour agents IA (pilotage en Python). *Cas d'usage :* automatiser la navigation web, la collecte ou des tests sur des sites protégés.
- **[D4Vinci/Scrapling](https://github.com/D4Vinci/Scrapling)** — Framework Python de scraping web (HTTP rapide, rendu JS, navigateur furtif, rotation de proxies) livré avec CLI et serveur MCP. *Cas d'usage :* extraire des données propres de sites dynamiques pour alimenter un agent.

## Outils de Dev / Automatisation / Évaluation
- **[thedotmack/claude-mem](https://github.com/thedotmack/claude-mem)** — Mémoire persistante inter-sessions qui capture, compresse et réinjecte le contexte des agents (Claude Code, Gemini, Codex, etc.). *Cas d'usage :* éviter que l'IA perde le fil d'un projet à l'autre.
- **[JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman)** — Proxy local et skill pour réduire la taille des réponses et des sorties d'outils tout en gardant les originaux récupérables. *Cas d'usage :* économiser des tokens et des quotas sur les tâches d'agents longues.
- **[cheaper-inference/OmniRoute](https://github.com/cheaper-inference/OmniRoute)** — Passerelle IA open-source (API unique compatible OpenAI/Anthropic) qui agrège des dizaines de paliers gratuits avec routage intelligent, fallback sur quota et compression de tokens. *Cas d'usage :* brancher un LLM gratuit et résilient dans un script ou un agent sans payer d'API.
- **[headroomlabs-ai/headroom](https://github.com/headroomlabs-ai/headroom)** — Proxy/librairie/serveur MCP qui compresse les sorties d'outils, logs, fichiers et gros JSON avant qu'ils n'atteignent le LLM. *Cas d'usage :* réduire fortement la consommation de tokens sur les agents longs.
- **[mem0ai/mem0](https://github.com/mem0ai/mem0)** — Couche mémoire persistante prête pour la production pour agents et applications IA. *Cas d'usage :* donner une mémoire long terme fiable à un agent sans exploser le coût en tokens.
