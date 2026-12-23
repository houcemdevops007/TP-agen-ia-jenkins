pipeline {
  agent any
  stages {
    stage('Installer') { steps { sh '/opt/demo/dependances-web.sh' } }
    stage('Compiler')  { steps { echo 'npm run build' } }
  }
}
