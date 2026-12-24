
pipeline {
    agent any

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv-ci
                    .venv-ci/bin/pip install -r app/requirements.txt
                    .venv-ci/bin/pip install pytest
                '''
            }
        }

        stage('Run Tests') {
            steps {
                sh '''
                    PYTHONPATH=. .venv-ci/bin/python -m pytest -v
                '''
            }
        }

        stage('SonarQube Analysis') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('SonarQube') {
                        sh """
                            ${scannerHome}/bin/sonar-scanner \
                              -Dsonar.projectKey=AI-DevSecOps \
                              -Dsonar.projectName=AI-DevSecOps \
                              -Dsonar.sources=app \
                              -Dsonar.tests=tests \
                              -Dsonar.sourceEncoding=UTF-8
                        """
                    }
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ai-devsecops:${BUILD_NUMBER} .
                '''
            }
        }

        stage('Trivy Security Scan') {
            steps {
                sh '''
                    trivy image --severity HIGH,CRITICAL --exit-code 0 ai-devsecops:${BUILD_NUMBER}

                    trivy image --format json --output trivy-report.json ai-devsecops:${BUILD_NUMBER}

                    trivy image --severity CRITICAL --exit-code 1 ai-devsecops:${BUILD_NUMBER}
                '''
            }
        }

        stage('AI Security Analysis') {
            steps {
                sh '''
                    python3 ai_analyzer.py trivy-report.json
                '''
            }
        }

        stage('Deploy Application') {
            steps {
                sh '''
                    docker rm -f devsecops-jenkins || true

                    docker run -d \
                      --name devsecops-jenkins \
                      -p 5001:5000 \
                      ai-devsecops:${BUILD_NUMBER}

                    sleep 5

                    curl --fail http://localhost:5001/health
                '''
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'trivy-report.json, ai-security-report.md',
                             allowEmptyArchive: true
        }
    }
}
