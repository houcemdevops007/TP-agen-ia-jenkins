# Un test échoue

## Symptômes
- Le log contient Tests run, Failures: 1, expected but was, AssertionError.

## Diagnostic
1. Le test échouait-il déjà avant ? Comparer avec le dernier build réussi.
2. Le même test passe et échoue sans changement de code : c'est un test instable.

## Correction
- Ne pas relancer pour faire passer un test. L'auteur du dernier changement corrige, ou annule son commit s'il ne peut pas dans l'heure. Action de l'agent : aucune.
- Test instable confirmé (deux résultats différents sur le même commit) : ouvrir un ticket « flaky » et prévenir l'équipe du module.
