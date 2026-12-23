pipeline {
  agent any
  stages {
    stage('Compiler') { steps { sh '/opt/demo/tests-panier.sh compiler' } }
    stage('Tests')    { steps { sh '/opt/demo/tests-panier.sh tester' } }
    stage('Publier')  { steps { echo 'mvn deploy' } }
  }
}
