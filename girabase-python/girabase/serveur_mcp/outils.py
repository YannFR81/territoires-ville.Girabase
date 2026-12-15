"""Outils MCP de Girabase : fonctions Python pures (sans ``mcp``), testables seules, qui rendent des dictionnaires.

La docstring de chaque fonction sert de description à l'assistant d'IA ; les schémas JSON des paramètres, les titres
et les annotations sont dans ``schemas.py`` (le serveur de Girabase n'utilise pas le SDK ``mcp``, pour que
``girabase-mcp.exe`` reste sans dépendance). Les erreurs prévues sont des ``ErreurOutil`` au message en français.
"""
from __future__ import annotations

import functools
from pathlib import Path
from typing import Any, Optional

from .. import gbs
from ..carto.conception import site_depuis_troncons
from ..carto.geoservices import (lire_commune, lire_recherche, lire_routes, url_commune, url_recherche,
                                 url_routes)
from ..carto.kml import exporter_kml as _ecrire_kml
from ..carto.projections import CC, analyser_saisie, en_metropole, format_dms, systeme_legal, zone_cc
from ..carto.site import BrancheSite, SiteCarto
from ..echange import DonneesInvalides, calcul_complet, giratoire_depuis_dict, giratoire_vers_dict
from .reseau import ClientGeoplateforme, ErreurReseau
from .socle import ErreurOutil, chemin_entree, dossier_sortie, fichiers_sortie

EXEMPLE = ('{"nom": "Giratoire D71 / D41", "milieu": "rase_campagne", "anneau": {"R": 5, "Bf": 2, "LA": 7}, '
           '"branches": [{"nom": "D71 Nord", "angle": 0}, {"nom": "D41 Ouest", "angle": 81}, '
           '{"nom": "D71 Sud", "angle": 186}, {"nom": "D41 Est", "angle": 270}], '
           '"periodes": [{"nom": "HPM", "trafics_uvp": [[0,120,300,80],[100,0,90,200],[280,60,0,70],[90,210,60,0]]}]}')


# ---------------------------------------------------------------------------------------------------- réseau
_client: Optional[ClientGeoplateforme] = None


def client() -> ClientGeoplateforme:
    """Client de la Géoplateforme de l'IGN, créé au premier usage."""
    global _client
    if _client is None:
        _client = ClientGeoplateforme()
    return _client


def utiliser_client(nouveau: Any) -> None:
    """Remplace le client réseau (tests hors ligne : objet avec ``obtenir_json(url)``)."""
    global _client
    _client = nouveau


# ---------------------------------------------------------------------------------------------------- utilitaires
def _erreurs_claires(fonction):
    """Erreurs du moteur et du réseau → ``ErreurOutil`` au message utile."""
    @functools.wraps(fonction)
    def outil(*args, **kwargs):
        try:
            return fonction(*args, **kwargs)
        except ErreurOutil:
            raise
        except DonneesInvalides as exc:
            raise ErreurOutil(str(exc)) from None
        except gbs.ErreurFichierGbs as exc:
            raise ErreurOutil(f"Projet .gbs illisible : {exc}") from None
        except ErreurReseau as exc:
            raise ErreurOutil(str(exc)) from None
    return outil


def _sortie(fichier: str, extension: str, ecraser: bool) -> Path:
    """Fichier à écrire : chemin absolu, extension attendue, dossier créé s'il manque, pas d'écrasement implicite."""
    if not fichier or not str(fichier).strip():
        raise ErreurOutil("Indiquez le chemin du fichier à écrire.")
    p = Path(str(fichier).strip().strip('"')).expanduser()
    if not p.is_absolute():
        raise ErreurOutil(f"Donnez un chemin absolu : « {fichier} ».")
    if p.suffix.lower() != extension:
        raise ErreurOutil(f"Extension attendue : {extension} (reçu : « {p.name} »).")
    dossier_sortie(p.parent)
    return fichiers_sortie([p], ecraser=ecraser)[0]


def _coordonnees(lat: float, lon: float, zone: Optional[int] = None) -> dict:
    d: dict[str, Any] = {"wgs84": {"lat": round(lat, 7), "lon": round(lon, 7), "dms": format_dms(lat, lon)}}
    leg = systeme_legal(lat, lon)
    if leg:
        d["systeme_legal"] = {"nom": leg.nom, "epsg": leg.epsg, "x": round(leg.x, 2), "y": round(leg.y, 2)}
    if en_metropole(lat, lon):
        z = zone or zone_cc(lat)
        x, y = CC[z].depuis_geo(lat, lon)
        d["cc"] = {"nom": f"RGF93 CC{z}", "epsg": 3900 + z, "x": round(x, 2), "y": round(y, 2)}
    return d


def _position(texte: str) -> tuple[float, float, str]:
    if not texte or not str(texte).strip():
        raise ErreurOutil("Position manquante.")
    coord = analyser_saisie(str(texte))
    if coord:
        return coord
    lieux = lire_recherche(client().obtenir_json(url_recherche(str(texte), 1)))
    if not lieux:
        raise ErreurOutil(f"Lieu introuvable : « {texte} ».")
    return lieux[0].lat, lieux[0].lon, f"adresse : {lieux[0].libelle}"


# ---------------------------------------------------------------------------------------------------- calcul
@_erreurs_claires
def calculer_capacite(giratoire: Optional[dict] = None, fichier_gbs: str = "") -> dict:
    """Calcule, pour chaque période de trafic, la capacité de chaque entrée, la réserve de capacité (uvp/h et %),
    les files d'attente moyenne et maximale et les temps d'attente, avec le modèle de GIRABASE 4 (CERTU/CEREMA)
    reproduit à l'identique, ainsi que les contrôles, recommandations et conseils du logiciel. Donner soit
    « giratoire » (format JSON), soit « fichier_gbs » (chemin absolu d'un projet Girabase existant). Exemple de
    giratoire : """
    if fichier_gbs:
        g = gbs.lire(chemin_entree(fichier_gbs, [".gbs"]))
    elif giratoire:
        g = giratoire_depuis_dict(giratoire)
    else:
        raise ErreurOutil("Donner « giratoire » (format JSON) ou « fichier_gbs ».")
    if g.milieu is None:
        raise ErreurOutil("Préciser le milieu : rase_campagne, periurbain ou centre_ville.")
    return calcul_complet(g)


calculer_capacite.__doc__ += EXEMPLE


@_erreurs_claires
def lire_projet_gbs(chemin: str) -> dict:
    """Lit un projet Girabase (.gbs de Girabase 4 ou du portage Python ; chemin absolu) et le renvoie au format JSON
    d'échange (géométrie, branches, périodes et matrices de trafic)."""
    return giratoire_vers_dict(gbs.lire(chemin_entree(chemin, [".gbs"])))


@_erreurs_claires
def ecrire_projet_gbs(fichier: str, giratoire: dict, ecraser: bool = False) -> dict:
    """Écrit un giratoire (format JSON d'échange) dans un projet .gbs (chemin absolu), qui s'ouvre dans Girabase
    (portage Python et Girabase 4). Un fichier existant n'est remplacé qu'avec ecraser=True."""
    g = giratoire_depuis_dict(giratoire or {})
    p = _sortie(fichier, ".gbs", ecraser)
    gbs.ecrire(g, p)
    return {"fichiers": [str(p)], "branches": g.n, "periodes": len(g.periodes),
            "message": "Projet enregistré ; il s’ouvre dans Girabase."}


# ---------------------------------------------------------------------------------------------------- coordonnées
@_erreurs_claires
def convertir_coordonnees(position: str, zone_cc: Optional[int] = None) -> dict:
    """Convertit une position donnée en DMS, degrés décimaux, Lambert-93, CC42 à CC50 ou UTM outre-mer vers WGS84
    (décimal et DMS), RGF93 Lambert-93 et CC en métropole, ou le système légal UTM outre-mer. Calcul local, sans
    Internet."""
    coord = analyser_saisie(str(position or ""))
    if not coord:
        raise ErreurOutil("Format non reconnu : DMS (43°48'58.1\"N 2°10'11.2\"E), décimal (43.8161, 2.1698), "
                          "Lambert-93 ou CC (X Y en mètres), UTM outre-mer (UTM 40S X Y ou EPSG:2975 X Y).")
    lat, lon, systeme = coord
    if zone_cc is not None and int(zone_cc) not in CC:
        raise ErreurOutil("zone_cc : de 42 à 50.")
    return {"format_reconnu": systeme, **_coordonnees(lat, lon, int(zone_cc) if zone_cc else None)}


@_erreurs_claires
def rechercher_lieu(texte: str, limite: int = 5) -> dict:
    """Recherche une commune, une adresse ou un lieu-dit en France avec le géocodage de la Géoplateforme de l'IGN.
    Nécessite Internet."""
    lieux = lire_recherche(client().obtenir_json(url_recherche(str(texte or ""), int(limite or 5))))
    return {"lieux": [{"libelle": l.libelle, "type": l.type, "commune": l.commune, "insee": l.insee,
                       **_coordonnees(l.lat, l.lon)} for l in lieux],
            "sources": "Géocodage de la Géoplateforme (IGN, BAN), Licence Ouverte Etalab 2.0"}


# ---------------------------------------------------------------------------------------------------- carte
@_erreurs_claires
def analyser_carrefour(position: str, milieu: str = "", LA: float = 7.0, Bf: float = 2.0) -> dict:
    """À partir de coordonnées (ou d'une adresse), lit la BD TOPO de l'IGN : giratoire existant (centre, rayon de
    l'anneau, R/Bf/LA proposés) ou carrefour plan, branches avec numéro de route, nom de voie, azimut, orientation
    Nord/Est/Sud/Ouest et angle Girabase, commune, coordonnées WGS84 / Lambert-93 / CC (ou UTM outre-mer). Renvoie
    aussi un « giratoire » prêt pour calculer_capacite (ajouter les trafics). Nécessite Internet. Données IGN sous
    Licence Ouverte Etalab 2.0 : reprendre la mention « sources » dans les documents produits."""
    lat, lon, origine = _position(position)
    troncons = lire_routes(client().obtenir_json(url_routes(lat, lon, 150)))
    site, nature = site_depuis_troncons(troncons, lat, lon, float(LA), float(Bf))
    try:
        site.commune = lire_commune(client().obtenir_json(url_commune(site.lat, site.lon))) or site.commune
    except Exception:                        # commune facultative
        pass
    ordre = site.ordre_girabase()
    resultat: dict[str, Any] = {
        "position_donnee": {"lat": lat, "lon": lon, "format": origine},
        "nature": {"giratoire": "giratoire existant", "carrefour": "carrefour plan",
                   "aucun": "aucun carrefour de la BD TOPO à moins de 40 m"}[nature],
        "commune": {"nom": site.commune.nom, "insee": site.commune.insee} if site.commune.nom else None,
        "centre": _coordonnees(site.lat, site.lon),
        "branches": [{"numero": k + 1, "nom": b.nom, "route": b.numero, "voie": b.nom_voie,
                      "azimut_deg": round(b.azimut, 1), "orientation": b.orientation,
                      "angle_girabase_deg": round(angle, 1)} for k, (b, angle) in enumerate(ordre)],
        "sources": site.sources}
    if site.rayon_axe_bdtopo:
        resultat["anneau_existant"] = {
            "rayon_axe_m": site.rayon_axe_bdtopo,
            "Rg_estime_m": round(site.rayon_axe_bdtopo + site.LA / 2, 1),
            "remarque": "La BD TOPO décrit l’axe de l’anneau : Rg ≈ rayon de l’axe + LA/2, à vérifier."}
    resultat["anneau_propose"] = {"R": site.R, "Bf": site.Bf, "LA": site.LA, "Rg": site.Rg}
    if len(ordre) >= 3:
        g = site.vers_giratoire()
        if milieu:
            from ..echange import _milieu
            g.milieu = _milieu(milieu)
        d = giratoire_vers_dict(g)
        d["periodes"] = [{"nom": "HPM", "trafics_uvp": [[None] * g.n for _ in range(g.n)]}]
        resultat["giratoire"] = d
        resultat["etape_suivante"] = ("Renseigner « milieu » et les matrices de trafic, puis appeler "
                                      "calculer_capacite avec ce « giratoire ».")
    resultat["site"] = {"lat": site.lat, "lon": site.lon, "R": site.R, "Bf": site.Bf, "LA": site.LA,
                        "nom": site.nom_propose(), "sources": site.sources,
                        "branches": [{"nom": b.nom, "azimut": round(b.azimut, 2), "route": b.numero,
                                      "voie": b.nom_voie} for b, _ in ordre]}
    return resultat


@_erreurs_claires
def exporter_kml(fichier: str, site: dict, ecraser: bool = False) -> dict:
    """Écrit un fichier KML (Google Earth, QGIS, Géoportail ; chemin absolu) : centre, îlot central, bande
    franchissable, anneau, axes des branches, bords de chaussée et îlots séparateurs. Accepte le « site » renvoyé
    par analyser_carrefour, éventuellement modifié. Un fichier existant n'est remplacé qu'avec ecraser=True."""
    d = site or {}
    try:
        s = SiteCarto(nom=str(d.get("nom", "")), lat=float(d["lat"]), lon=float(d["lon"]),
                      R=float(d.get("R", 6)), Bf=float(d.get("Bf", 2)), LA=float(d.get("LA", 7)),
                      sources=str(d.get("sources", "")))
        for b in d.get("branches") or []:
            s.branches.append(BrancheSite(str(b.get("nom") or "Branche"), float(b["azimut"]) % 360,
                                          str(b.get("route", "")), str(b.get("voie", ""))))
    except (KeyError, TypeError, ValueError) as exc:
        raise ErreurOutil(f"« site » incomplet : {exc}. Attendu : lat, lon, branches [{{nom, azimut}}].") from None
    p = _sortie(fichier, ".kml", ecraser)
    s.choisir_branche1_nord()
    _ecrire_kml(s, p)
    return {"fichiers": [str(p)], "branches": len(s.branches),
            "message": "KML écrit (Google Earth, QGIS, Géoportail)."}


OUTILS = [calculer_capacite, lire_projet_gbs, ecrire_projet_gbs, analyser_carrefour, convertir_coordonnees,
          rechercher_lieu, exporter_kml]
