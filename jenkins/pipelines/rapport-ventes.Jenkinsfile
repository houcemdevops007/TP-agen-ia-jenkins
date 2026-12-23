pipeline {
  agent any
  parameters { string(name: 'VERSION_JAVA', defaultValue: '21', description: 'Version de Java') }
  stages {
    stage('Rapport') { steps { sh '/opt/demo/rapport-ventes.sh' } }
  }
}
