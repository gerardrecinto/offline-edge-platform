pipeline {
  agent any
  options { timeout(time: 30, unit: 'MINUTES') }
  stages {
    stage('test') { steps { sh 'make test' } }
    stage('offline install') { steps { sh 'make airgap' } }
  }
}
