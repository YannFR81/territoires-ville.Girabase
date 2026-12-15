# Serveur MCP de Girabase

Le serveur MCP permet à un agent (Claude, Antigravity, LM Studio, Jan…) de piloter Girabase : calcul de capacité d’un
giratoire avec le modèle de GIRABASE 4, projets `.gbs`, analyse d’un carrefour sur les données de l’IGN, conversions
de coordonnées et export KML. Il appelle directement le moteur Python, sans l’interface graphique.

**Différence voulue avec les autres portages :** le serveur de Girabase n’utilise pas le SDK `mcp`. Son transport
stdio (JSON-RPC 2.0) est écrit dans `serveur.py`, pour que `girabase-mcp.exe` et l’extension `girabase.mcpb` restent
sans dépendance (environ 9 Mo). Il suit pour le reste la structure commune ci-dessous : `socle.py` identique, outils
en fonctions pures, outil `a_propos`, mêmes règles de chemins et d’erreurs. Les schémas des paramètres, que le SDK
déduirait des signatures, sont écrits dans `schemas.py`.

## Installer et lancer

- **Exécutable** (Releases du dépôt) : `girabase-mcp.exe`, ou `girabase.mcpb` pour Claude Desktop (double-clic).
- **Depuis les sources** :

```
pip install -e .                  # dans girabase-python/ ; aucune dépendance pour le serveur
python -m girabase.serveur_mcp    # serveur en stdio (ou la commande girabase-mcp)
```

L’ancien nom `python -m girabase.mcp` (version 1.2.1) lance toujours le serveur.

## Déclarer le serveur

**Claude Code** (une fois, dans un terminal) :

```
claude mcp add girabase -- C:\Outils\Girabase\girabase-mcp.exe
```

**Claude Desktop** (`claude_desktop_config.json`, ou double-clic sur `girabase.mcpb`) et **Antigravity**
(`mcp_config.json`), section `mcpServers` :

```json
{
  "mcpServers": {
    "girabase": { "command": "C:\\Outils\\Girabase\\girabase-mcp.exe" }
  }
}
```

Depuis les sources : `"command": "C:\\chemin\\vers\\python.exe"` et `"args": ["-m", "girabase.serveur_mcp"]`,
avec un Python où Girabase est installé par `pip install -e .`.

## Outils

| Outil | Rôle | Internet |
|---|---|---|
| `a_propos` | Logiciel, version, origine CEREMA, auteur du portage, version du socle (commun à tous les serveurs) | non |
| `calculer_capacite` | Capacité, réserves, files, attentes, contrôles et conseils de Girabase 4 (giratoire en JSON ou `fichier_gbs`) | non |
| `lire_projet_gbs` | Projet `.gbs` (`chemin`) au format JSON d’échange | non |
| `ecrire_projet_gbs` | Projet `.gbs` à créer (`fichier`, `ecraser`) | non |
| `analyser_carrefour` | Giratoire existant ou carrefour plan d’après la BD TOPO : branches, angles, commune, coordonnées, giratoire prêt à calculer | oui (IGN) |
| `convertir_coordonnees` | WGS84, DMS, Lambert-93, CC42–CC50, UTM outre-mer | non |
| `rechercher_lieu` | Géocodage IGN d’une adresse ou d’un lieu | oui (IGN) |
| `exporter_kml` | Schéma géoréférencé en KML (`fichier`, `ecraser`) | non |

Les chemins sont absolus. Aucun fichier existant n’est remplacé sans `ecraser=true` (l’ancien nom `remplacer`, et
`fichier` pour `lire_projet_gbs`, sont encore acceptés). Les erreurs sont rendues en français, sans trace Python.

## Structure commune aux serveurs MCP des logiciels du CEREMA

Tous les portages de YannFR81 (Giration, StructUrb, Girabase…) ont la même structure, pour qu’un serveur se
duplique d’un logiciel à l’autre :

```
<paquet>/serveur_mcp/
  socle.py      identique dans chaque dépôt (VERSION_SOCLE en tête)
  outils.py     propre au logiciel : fonctions Python pures, sans import de mcp, qui rendent des dict ;
                la liste OUTILS à la fin ; erreurs prévues : ErreurOutil (message en français)
  serveur.py    fiche Logiciel (nom, version, origine, description, instructions, dépôt) et main()
  __main__.py   python -m <paquet>.serveur_mcp
tests/test_mcp.py   empreinte du socle, outils appelés en direct, puis à travers le SDK mcp
docs/mcp.md         ce plan : installer, déclarer, outils, structure commune
```

Conventions :

- SDK `mcp` 2.x (`MCPServer`), transport stdio ; dépendance facultative `[mcp]` ;
- noms des outils en français, sans préfixe (le client les range déjà sous le nom du serveur) ; la docstring de
  chaque fonction sert de description à l’agent ;
- paramètres communs : `chemin` (fichier d’entrée), `dossier_sortie`, `ecraser`, `systeme` (L93, CC42…CC50) ;
- résultats communs quand ils ont un sens : `verdict`, `mesures`, `alertes`, `fichiers`, `rapport` ;
- textes en français, apostrophe typographique ’.

### Mettre à jour le socle

La référence est `giration/serveur_mcp/socle.py`. Pour la changer :

1. modifier le fichier dans Giration et augmenter `VERSION_SOCLE` ;
2. calculer la nouvelle empreinte (SHA-256 du fichier avec des fins de ligne LF) et l’ajouter à `EMPREINTES_SOCLE`
   dans `tests/test_mcp.py` ;
3. recopier `socle.py` et le dictionnaire `EMPREINTES_SOCLE` dans les autres dépôts.

Le test `test_socle_copie_conforme` échoue si une copie a été retouchée ou n’a pas été mise à jour.
