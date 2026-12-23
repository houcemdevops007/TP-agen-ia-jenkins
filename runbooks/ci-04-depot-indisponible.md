# Dépôt de dépendances indisponible (npm, Maven, 502, 503, timeout)

## Symptômes
- E503, 502 Bad Gateway, upstream connect error, connection timed out pendant npm ci ou mvn.

## Correction
- Panne passagère du proxy npm.lab.local : relancer une fois. Action de l'agent : relancer.
- Deuxième échec de suite : ne plus relancer, prévenir l'équipe plateforme. Le proxy redémarre chaque nuit entre 2 h et 2 h 15.

## Prévention
- Les builds de nuit ne doivent pas démarrer entre 2 h et 2 h 30.
