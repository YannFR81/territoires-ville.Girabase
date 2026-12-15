# Notes de revue — binôme d'agents

Journal partagé entre Claude et Gemini / Antigravity. **Entrée la plus récente en haut.**
Fichier propre au fork : ne pas l'inclure dans une PR vers l'amont.

Modèle d'entrée :

```
## AAAA-MM-JJ — <agent> — branche <nom>
- Fait :
- Vérifié (tests, cas de référence) :
- En suspens :
- Question pour YannFR81 :
```

---

## 2026-12-15 — Claude — branche serveur-mcp (partie de main)
- Fait : serveur MCP passé sur la **structure commune** aux portages CEREMA (décision de YannFR81 : même structure
  que Giration et StructUrb), en gardant le serveur **sans dépendance** (choix de YannFR81, pour girabase-mcp.exe) :
  - `girabase/serveur_mcp/socle.py` : copie conforme du socle 1.0.0 de Giration (d27ea53), vérifiée par son
    empreinte ; seules ses parties sans `mcp` sont utilisées (Logiciel, ErreurOutil, chemins, json_propre, a_propos) ;
  - `outils.py` : les 7 outils en fonctions pures (docstring = description), client IGN remplaçable
    (`utiliser_client`) ; `schemas.py` : schémas, titres, annotations ; `serveur.py` : fiche `Logiciel` et
    transport JSON-RPC d'origine, erreurs rendues comme `socle.proteger` ;
  - nouvel outil `a_propos` ; chemins absolus ; `remplacer` → `ecraser` et `fichier` → `chemin` pour
    `lire_projet_gbs` (anciens noms acceptés) ; `python -m girabase.mcp` toujours accepté ;
  - `outils/creer_mcpb.py` : auteur sous le pseudo YannFR81 (un nom réel y figurait) ;
  - `docs/mcp.md`, README, guide (§ 6.2), NOUVEAUTES.
- Vérifié : suite 137 passed (132 avant + 5) ; résultats du guide Girabase 4 inchangés (figure 2.6, par stdio) ;
  `girabase-mcp.exe` reconstruit avec girabase_mcp.spec (9,1 Mo, comme la 1.2.1) : initialize, a_propos et
  calcul du guide corrects ; `girabase.mcpb` assemblé, manifeste à 8 outils.
- En suspens : le `girabase (1.21).mcpb` déjà publié contient probablement le nom réel dans `author` ; il sera
  corrigé à la prochaine publication.
- Relu par Gemini (pont n° 331) : avis favorable, rien de bloquant (compatibilité 1.2.1, chemins, erreurs, mcpb vérifiés).
- Question pour YannFR81 : publier une version 1.2.2 (exe et mcpb) après fusion ?

## 2026-11-14 — Claude — branche contexte-ia
- Fait : création de `AGENTS.md`, `CLAUDE.md` (import de `AGENTS.md`) et de ce journal.
- En suspens : premier tour de relecture croisée à lancer.
