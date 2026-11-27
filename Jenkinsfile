pipeline {
    agent any

    environment {
        DOCKERHUB_USER = 'dspandey'
    }

    stages {
        stage('Checkout check') {
            steps {
                sh 'git log -1 --oneline'
            }
        }

        stage('Docker check') {
            steps {
                sh 'docker version'
            }
        }

        stage('Build images') {
            steps {
                sh '''
                    TAG=$(git rev-parse --short HEAD)
                    echo "Building with tag: $TAG"
                    docker build -t $DOCKERHUB_USER/taskboard-api:$TAG ./backend
                    docker build -t $DOCKERHUB_USER/taskboard-web:$TAG ./frontend
                    docker images | grep $DOCKERHUB_USER
                '''
            }
        }
    }
}