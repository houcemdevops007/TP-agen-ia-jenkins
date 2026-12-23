# Jeton de déploiement refusé (401 Unauthorized, token_expired)

## Symptômes
- L'étape de déploiement répond 401 Unauthorized ou token_expired.
- Le message contient essais_restants : le compte se bloque à zéro.

## Correction
- Règle de l'équipe : NE PAS relancer. Chaque essai avec un mauvais jeton est compté, et trois essais bloquent le compte de déploiement pour toute l'entreprise pendant 24 h. Action de l'agent : aucune.
- Le renouvellement est fait par l'équipe plateforme (canal #plateforme, délai 1 h). Donner le nom du jeton et la date d'expiration.
- Une fois le jeton remplacé dans les Credentials de Jenkins, relancer le job une seule fois.

## Prévention
- Les jetons expirent tous les 90 jours. Le calendrier est dans le tableau de l'équipe plateforme.
