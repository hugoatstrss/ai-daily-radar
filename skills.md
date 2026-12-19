## Mémoire & Économie de Contexte
- **Compression de mémoire inter-sessions (`claude-mem`) :** ne jamais réinjecter tout l'historique brut. Capturer les actions/décisions clés, les compresser sous forme structurée et n'injecter que ce qui est pertinent pour la tâche en cours.
- **Sobriété en tokens (`caveman`) :** filtrer/compresser les sorties d'outils (logs, gros JSON, pages web) avant de les envoyer au LLM, tout en conservant l'original accessible si l'agent a besoin d'un détail précis.

## Orchestration Multi-Agents
- **Séparation agent vs plateforme (`paperclip`) :** distinguer l'agent qui exécute une tâche de l'orchestrateur qui gère les objectifs, le suivi et la coordination entre plusieurs agents.
