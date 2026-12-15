"""Serveur MCP de Girabase : fiche du logiciel, liste des outils et transport stdio (JSON-RPC 2.0, un message JSON
par ligne).

Structure commune aux portages des logiciels du CEREMA (voir ``socle.py`` et ``docs/mcp.md``), avec une différence
voulue : pas de SDK ``mcp``, pour que ``girabase-mcp.exe`` reste sans dépendance. Le transport implémente le strict
nécessaire de la spécification : initialize, notifications/initialized, ping, tools/list et tools/call. Les erreurs
sont rendues comme le fait ``socle.proteger`` : message en français, jamais de trace Python.
"""
from __future__ import annotations

import inspect
import json
import sys
import traceback
from pathlib import Path
from typing import Any, Callable, Optional, TextIO

from .. import DEVISE, __version__
from .outils import OUTILS
from .schemas import ALIAS, SCHEMAS
from .socle import ErreurOutil, Logiciel, a_propos, json_propre

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")

LOGICIEL = Logiciel(
    nom="Girabase",
    version=__version__,
    origine="GIRABASE 4 du CERTU / CETE de l’Ouest (Visual Basic 6), code publié par le CEREMA sous GPL v3",
    description="Capacité des carrefours giratoires : réserve de capacité, files et attentes avec le modèle de "
                "GIRABASE 4, projets .gbs, analyse d’un carrefour sur les données de l’IGN, coordonnées et KML.",
    instructions=(
        f"Girabase {__version__} — portage Python de GIRABASE 4 (CERTU/CEREMA, licence GPL v3) : capacité des "
        "carrefours giratoires. Démarche type : analyser_carrefour (position) → compléter le « giratoire » renvoyé "
        "avec le milieu et les trafics → calculer_capacite → ecrire_projet_gbs / exporter_kml. Les résultats "
        "reproduisent ceux de Girabase 4 ; la géométrie issue de la BD TOPO est une proposition à vérifier sur plan "
        "topographique. Citer la mention « sources » (IGN, Licence Ouverte Etalab 2.0) dans les documents produits. "
        "Les chemins de fichiers sont absolus ; aucun fichier n’est remplacé sans ecraser=true."),
    depot="https://github.com/YannFR81/territoires-ville.Girabase",
    complements={"devise": DEVISE},
)
INSTRUCTIONS = LOGICIEL.instructions


def _a_propos() -> dict:
    """Logiciel servi (Girabase), version, origine CEREMA, auteur du portage et version du socle MCP commun."""
    return a_propos(LOGICIEL)


_a_propos.__name__ = "a_propos"
FONCTIONS: dict[str, Callable] = {f.__name__: f for f in [_a_propos, *OUTILS]}


def liste_outils() -> list[dict]:
    """Définitions des outils (tools/list) : nom, titre, description (docstring), schéma et annotations."""
    return [{"name": nom, "title": SCHEMAS[nom]["title"], "description": inspect.cleandoc(f.__doc__ or ""),
             "inputSchema": SCHEMAS[nom]["inputSchema"], "annotations": SCHEMAS[nom]["annotations"]}
            for nom, f in FONCTIONS.items()]


def appeler(nom: str, arguments: dict) -> Any:
    """Appelle un outil ; ``ErreurOutil`` au message en français si l'appel échoue (comme ``socle.proteger``)."""
    fonction = FONCTIONS[nom]
    args = {ALIAS.get(nom, {}).get(k, k): v for k, v in arguments.items()}
    acceptes = inspect.signature(fonction).parameters
    inconnus = sorted(set(args) - set(acceptes))
    if inconnus:
        raise ErreurOutil(f"Paramètre(s) inconnu(s) pour {nom} : {', '.join(inconnus)} "
                          f"(attendu : {', '.join(acceptes) or 'aucun'}).")
    manquants = [p.name for p in acceptes.values() if p.default is inspect.Parameter.empty and p.name not in args]
    if manquants:
        raise ErreurOutil(f"Paramètre(s) obligatoire(s) manquant(s) pour {nom} : {', '.join(manquants)}.")
    try:
        return json_propre(fonction(**args))
    except (ErreurOutil, ValueError, KeyError) as exc:
        message = exc.args[0] if exc.args else str(exc)
        raise ErreurOutil(str(message)) from exc
    except OSError as exc:
        raise ErreurOutil(f"Fichier inaccessible : {exc.filename or ''} ({exc.strerror or exc})") from exc
    except Exception as exc:
        _journal(traceback.format_exc())
        derniere = traceback.extract_tb(exc.__traceback__)[-1]
        raise ErreurOutil(f"Erreur interne de {LOGICIEL.nom} ({type(exc).__name__} : {exc}, "
                          f"{Path(derniere.filename).name}:{derniere.lineno}). Signalez-la à {LOGICIEL.auteur}.") \
            from exc


def _journal(texte: str) -> None:
    print(f"[girabase-mcp] {texte}", file=sys.stderr, flush=True)       # stdout est réservé au protocole


class ServeurMCP:
    def traiter(self, message: dict) -> Optional[dict]:
        """Réponse JSON-RPC à un message (None pour une notification)."""
        ident = message.get("id")
        methode = message.get("method")
        if methode is None:                      # réponse d'un client : rien à faire
            return None
        params = message.get("params")
        try:
            if not isinstance(methode, str):
                raise _ErreurRPC(-32600, "Requête invalide : « method » doit être une chaîne.")
            if params is None:
                params = {}
            elif not isinstance(params, dict):
                raise _ErreurRPC(-32602, "Paramètres invalides : « params » doit être un objet JSON.")
            resultat = self._executer(methode, params)
        except _ErreurRPC as exc:
            return None if ident is None else {"jsonrpc": "2.0", "id": ident,
                                               "error": {"code": exc.code, "message": exc.message}}
        if ident is None:
            return None
        return {"jsonrpc": "2.0", "id": ident, "result": resultat}

    def _executer(self, methode: str, params: dict) -> Any:
        if methode == "initialize":
            demandee = params.get("protocolVersion")
            return {"protocolVersion": demandee if demandee in VERSIONS else VERSIONS[0],
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": LOGICIEL.nom.lower(), "title": "Girabase (portage Python de GIRABASE 4)",
                                   "version": LOGICIEL.version},
                    "instructions": LOGICIEL.instructions}
        if methode.startswith("notifications/"):
            return None
        if methode == "ping":
            return {}
        if methode == "tools/list":
            return {"tools": liste_outils()}
        if methode == "tools/call":
            nom, arguments = params.get("name", ""), params.get("arguments")
            if not isinstance(nom, str):
                raise _ErreurRPC(-32602, "Paramètres invalides : « name » doit être une chaîne.")
            if arguments is None:
                arguments = {}
            elif not isinstance(arguments, dict):
                raise _ErreurRPC(-32602, "Paramètres invalides : « arguments » doit être un objet JSON.")
            return self._appel_outil(nom, arguments)
        raise _ErreurRPC(-32601, f"Méthode inconnue : {methode}")

    def _appel_outil(self, nom: str, arguments: dict) -> dict:
        if nom not in FONCTIONS:
            raise _ErreurRPC(-32602, f"Outil inconnu : {nom}")
        try:
            donnees = appeler(nom, arguments)
        except ErreurOutil as exc:
            return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        texte = json.dumps(donnees, ensure_ascii=False, indent=1)
        return {"content": [{"type": "text", "text": texte}], "structuredContent": donnees, "isError": False}


class _ErreurRPC(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _traiter_sans_risque(serveur: ServeurMCP, message: Any) -> Optional[dict]:
    """Traite un message sans jamais interrompre la boucle : toute anomalie devient une erreur JSON-RPC."""
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Requête invalide"}}
    ident = message.get("id")
    if not isinstance(ident, (str, int, float, type(None))) or isinstance(ident, bool):
        ident = None
    try:
        return serveur.traiter(message)
    except Exception as exc:                     # filet de sécurité : le serveur reste disponible
        _journal(traceback.format_exc())
        if "method" not in message or ident is None:
            return None
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32603, "message": f"Erreur interne : {exc}"}}


def boucle(entree: TextIO, sortie: TextIO, serveur: Optional[ServeurMCP] = None) -> None:
    serveur = serveur or ServeurMCP()
    for ligne in entree:
        ligne = ligne.strip()
        if not ligne:
            continue
        try:
            message = json.loads(ligne)
        except ValueError:
            reponse = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON invalide"}}
        else:
            if isinstance(message, list):        # lot JSON-RPC (anciennes versions du protocole)
                reponses = [r for r in (_traiter_sans_risque(serveur, m) for m in message) if r]
                reponse = reponses or None
            else:
                reponse = _traiter_sans_risque(serveur, message)
        if reponse is not None:
            sortie.write(json.dumps(reponse, ensure_ascii=False) + "\n")
            sortie.flush()


def main(argv: Optional[list[str]] = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--version" in argv:
        print(f"girabase-mcp {__version__}")
        return 0
    if "--aide" in argv or "--help" in argv:
        print("Serveur MCP de Girabase (stdio). À déclarer dans le client d'IA, par exemple Claude Desktop :\n"
              '  "mcpServers": {"girabase": {"command": "C:\\\\Outils\\\\girabase-mcp.exe"}}\n'
              "Outils : " + ", ".join(FONCTIONS))
        return 0
    # Entrées/sorties en UTF-8, fins de ligne « \n » (Windows) ; journal en UTF-8 sur stderr
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    entree = open(sys.stdin.fileno(), "r", encoding="utf-8", closefd=False)
    sortie = open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    _journal(f"Girabase {__version__} prêt ({len(FONCTIONS)} outils).")
    try:
        boucle(entree, sortie)
    except KeyboardInterrupt:
        pass
    return 0
