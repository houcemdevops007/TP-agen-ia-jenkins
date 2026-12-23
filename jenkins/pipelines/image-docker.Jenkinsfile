pipeline {
  agent any
  stages {
    stage('Préparer')   { steps { sh '/opt/demo/image-docker.sh preparer' } }
    stage('Construire') { steps { sh '/opt/demo/image-docker.sh construire' } }
    stage('Pousser')    { steps { echo 'docker push' } }
  }
}
