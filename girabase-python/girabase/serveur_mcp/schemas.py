"""Schémas JSON des paramètres, titres et annotations des outils MCP de Girabase.

Le serveur de Girabase n'utilise pas le SDK ``mcp`` (``girabase-mcp.exe`` reste sans dépendance) : les schémas que
le SDK déduirait des signatures sont écrits ici, plus détaillés. La description de chaque outil est la docstring de
sa fonction dans ``outils.py``.
"""
from __future__ import annotations

SCHEMA_GIRATOIRE = {
    "type": "object",
    "description": "Giratoire au format d'échange de Girabase (voir l'exemple de la description de l'outil).",
    "properties": {
        "nom": {"type": "string"},
        "localisation": {"type": "string"},
        "milieu": {"type": "string", "enum": ["rase_campagne", "periurbain", "centre_ville"],
                   "description": "Environnement : il détermine les coefficients du calcul."},
        "anneau": {"type": "object", "properties": {
            "R": {"type": "number", "description": "Rayon de l'îlot central infranchissable (m), 0 = mini-giratoire"},
            "Bf": {"type": "number", "description": "Largeur de la bande franchissable (m)"},
            "LA": {"type": "number", "description": "Largeur de l'anneau (m)"}}},
        "branches": {"type": "array", "minItems": 3, "maxItems": 8, "items": {"type": "object", "properties": {
            "nom": {"type": "string"},
            "angle": {"type": "number", "description": "Angle en degrés depuis la branche 1, dans le sens de "
                                                       "giration (inverse des aiguilles d'une montre)"},
            "le4": {"type": "number", "description": "Largeur d'entrée à 4 m (m), défaut 3,5 ; 0 = sortie seule"},
            "le15": {"type": "number", "description": "Largeur d'entrée à 15 m (m), si entrée évasée"},
            "li": {"type": "number", "description": "Largeur de l'îlot séparateur (m), défaut 3"},
            "ls": {"type": "number", "description": "Largeur de sortie (m), défaut 4 ; 0 = entrée seule"},
            "evasee": {"type": "boolean"}, "rampe": {"type": "boolean", "description": "Rampe > 3 % en entrée"},
            "tad": {"type": "boolean", "description": "Voie directe de tourne-à-droite"}},
            "required": ["nom", "angle"]}},
        "periodes": {"type": "array", "items": {"type": "object", "properties": {
            "nom": {"type": "string"},
            "trafics_uvp": {"type": "array", "items": {"type": "array", "items": {"type": ["number", "null"]}},
                            "description": "Matrice origine-destination en uvp/h : ligne = branche d'entrée, "
                                           "colonne = branche de sortie (diagonale = demi-tours)"},
            "trafics_vl": {"type": "array", "description": "Matrice VL (véhicules/h), à la place de trafics_uvp"},
            "trafics_pl": {"type": "array", "description": "Matrice PL (véhicules/h)"},
            "trafics_2r": {"type": "array", "description": "Matrice deux-roues (véhicules/h)"},
            "pietons": {"type": "array", "items": {"type": "number"},
                        "description": "Piétons/h traversant chaque branche"}}}}},
    "required": ["branches"],
}

POSITION = {"type": "string", "description": "Coordonnées du carrefour : DMS de Google Maps "
                                             "(43°48'58.1\"N 2°10'11.2\"E), degrés décimaux (43.8161, 2.1698), "
                                             "Lambert-93 ou CC (X Y en mètres), UTM outre-mer avec la zone ou "
                                             "le code EPSG en tête (UTM 40S 342177 7639537), ou une adresse."}

_LECTURE = {"readOnlyHint": True, "openWorldHint": False}
_INTERNET = {"readOnlyHint": True, "openWorldHint": True}
_ECRITURE = {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": False}
_ECRASER = {"type": "boolean", "default": False, "description": "Remplacer un fichier existant"}

SCHEMAS: dict[str, dict] = {
    "a_propos": {
        "title": "À propos de Girabase",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": _LECTURE},
    "calculer_capacite": {
        "title": "Calculer la capacité d’un giratoire (Girabase 4)",
        "inputSchema": {"type": "object", "properties": {
            "giratoire": SCHEMA_GIRATOIRE,
            "fichier_gbs": {"type": "string", "description": "Chemin absolu d'un projet Girabase .gbs"}}},
        "annotations": _LECTURE},
    "lire_projet_gbs": {
        "title": "Lire un projet Girabase (.gbs)",
        "inputSchema": {"type": "object", "properties": {
            "chemin": {"type": "string", "description": "Chemin absolu du projet .gbs"}}, "required": ["chemin"]},
        "annotations": _LECTURE},
    "ecrire_projet_gbs": {
        "title": "Enregistrer un projet Girabase (.gbs)",
        "inputSchema": {"type": "object", "properties": {
            "fichier": {"type": "string", "description": "Chemin absolu du .gbs à créer"},
            "giratoire": SCHEMA_GIRATOIRE, "ecraser": _ECRASER},
            "required": ["fichier", "giratoire"]},
        "annotations": _ECRITURE},
    "analyser_carrefour": {
        "title": "Analyser un carrefour sur les données de l’IGN",
        "inputSchema": {"type": "object", "properties": {
            "position": POSITION,
            "milieu": {"type": "string", "enum": ["rase_campagne", "periurbain", "centre_ville"]},
            "LA": {"type": "number", "description": "Largeur d'anneau projetée (m), défaut 7"},
            "Bf": {"type": "number", "description": "Bande franchissable projetée (m), défaut 2"}},
            "required": ["position"]},
        "annotations": _INTERNET},
    "convertir_coordonnees": {
        "title": "Convertir des coordonnées (WGS84, Lambert-93, CC, UTM)",
        "inputSchema": {"type": "object", "properties": {
            "position": POSITION, "zone_cc": {"type": "integer", "minimum": 42, "maximum": 50}},
            "required": ["position"]},
        "annotations": _LECTURE},
    "rechercher_lieu": {
        "title": "Rechercher une adresse ou un lieu (géocodage IGN)",
        "inputSchema": {"type": "object", "properties": {
            "texte": {"type": "string"}, "limite": {"type": "integer", "minimum": 1, "maximum": 10}},
            "required": ["texte"]},
        "annotations": _INTERNET},
    "exporter_kml": {
        "title": "Exporter le schéma du giratoire en KML",
        "inputSchema": {"type": "object", "properties": {
            "fichier": {"type": "string", "description": "Chemin absolu du .kml à créer"},
            "site": {"type": "object", "description": "{lat, lon, R, Bf, LA, nom, branches: [{nom, azimut}]}",
                     "properties": {"lat": {"type": "number"}, "lon": {"type": "number"},
                                    "R": {"type": "number"}, "Bf": {"type": "number"}, "LA": {"type": "number"},
                                    "nom": {"type": "string"},
                                    "branches": {"type": "array", "items": {"type": "object"}}},
                     "required": ["lat", "lon", "branches"]},
            "ecraser": _ECRASER},
            "required": ["fichier", "site"]},
        "annotations": _ECRITURE},
}

# Anciens noms de paramètres (version 1.2.1), encore acceptés
ALIAS: dict[str, dict[str, str]] = {
    "lire_projet_gbs": {"fichier": "chemin"},
    "ecrire_projet_gbs": {"remplacer": "ecraser"},
    "exporter_kml": {"remplacer": "ecraser"},
}
