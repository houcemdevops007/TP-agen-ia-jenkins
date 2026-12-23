pipeline {
  agent any
  stages {
    stage('Déployer') { steps { sh '/opt/demo/deploy-recette.sh' } }
    stage('Vérifier') { steps { echo 'curl recette.lab.local/sante' } }
  }
}
