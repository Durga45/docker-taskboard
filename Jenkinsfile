pipeline {
    agent any

    stages {
        stage('Checkout check') {
            steps {
                sh 'git log -1 --oneline'
                sh 'ls -la'
            }
        }
    }
}