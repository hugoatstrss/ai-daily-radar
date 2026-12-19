## Mémoire & Économie de Contexte
- **Compression de mémoire inter-sessions (`claude-mem`) :** ne jamais réinjecter tout l'historique brut. Capturer les actions/décisions clés, les compresser sous forme structurée et n'injecter que ce qui est pertinent pour la tâche en cours.
- **Sobriété en tokens (`caveman`) :** filtrer/compresser les sorties d'outils (logs, gros JSON, pages web) avant de les envoyer au LLM, tout en conservant l'original accessible si l'agent a besoin d'un détail précis.

## Orchestration Multi-Agents
- **Séparation agent vs plateforme (`paperclip`) :** distinguer l'agent qui exécute une tâche de l'orchestrateur qui gère les objectifs, le suivi et la coordination entre plusieurs agents.

## Routage & Résilience IA (0 € / Faible coût)
- **Passerelle multi-fournisseurs avec fallback (`OmniRoute`) :** ne jamais dépendre d'un seul modèle ou d'un seul quota gratuit dans un script automatisé. Utiliser un point d'entrée unifié qui bascule automatiquement vers un autre fournisseur dès qu'une limite de taux (rate limit) ou de quota est atteinte.

## Optimisation de Contexte & Veille
- **Compression pré-LLM (`headroom` / `rtk`) :** compresser les JSON, logs et chunks RAG *avant* de les injecter dans le prompt du modèle pour économiser 20 à 90 % de tokens sans perdre l'information utile.
- **Veille multi-sources avec alertes (`TrendRadar`) :** coupler collecte périodique, filtrage par mots-clés/IA et canal de notification (Telegram/Slack/mail) pour ne pas avoir à ouvrir manuellement le dépôt chaque jour.
