# Mauvaise version de Java (UnsupportedClassVersionError)

## Symptômes
- class file version 65.0 alors que Java reconnaît jusqu'à 55.0. Version 65 = Java 21, 61 = Java 17, 55 = Java 11.

## Correction
- Le job a été lancé avec un mauvais paramètre VERSION_JAVA. Relancer avec la valeur du dernier build réussi. Action de l'agent : relancer avec {"VERSION_JAVA": "…"}.
- Si aucun build réussi n'existe avec une autre valeur, demander à l'équipe du projet.
