# Disque plein sur une machine de build (no space left on device)

## Symptômes
- Le log contient « no space left on device », souvent bien avant la dernière ligne.
- La construction d'image Docker s'arrête ensuite avec un message trompeur : manifest incomplete, layer does not exist.

## Diagnostic
1. Chercher « no space left » dans tout le log, pas seulement à la fin.
2. Regarder le disque libre des machines (page Nœuds de Jenkins).

## Correction
- Règle de l'équipe : ne pas relancer directement, le disque est toujours plein. Lancer d'abord le job de maintenance `maintenance-nettoyage`, puis relancer le build. Action de l'agent : lancer_job avec {"job": "maintenance-nettoyage"}.
- Ne jamais supprimer /var/lib/docker à la main : les autres builds en cours seraient perdus.

## Prévention
- Le job `maintenance-nettoyage` tourne chaque dimanche. Deux incidents dans la semaine : demander un disque plus grand à l'équipe plateforme.
