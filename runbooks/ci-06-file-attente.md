# Builds qui attendent sans démarrer

## Symptômes
- « Waiting for next available executor », « There are no nodes with the label ».

## Diagnostic
1. Lire la file d'attente de Jenkins et l'état des machines.

## Correction
- Label inexistant : corriger le bloc agent du Jenkinsfile.
- Tous les exécuteurs occupés : attendre, ou arrêter un build bloqué depuis plus de deux heures après accord de son auteur.
- Machine hors ligne : la relancer depuis la page Nœuds, une seule fois, puis prévenir l'équipe plateforme.
