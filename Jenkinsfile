
pipeline {
    agent any

    stages {

        // 1. Checkout Source Code
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        // 2. Install Python Dependencies
        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv-ci
                    .venv-ci/bin/pip install -r app/requirements.txt
                    .venv-ci/bin/pip install pytest
                '''
            }
        }

        // 3. Run Unit Tests
        stage('Run Tests') {
            steps {
                sh '''
                    PYTHONPATH=. .venv-ci/bin/python -m pytest -v
                '''
            }
        }

        // 4. SonarQube Code Analysis (SAST)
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

        // 5. Build Docker Image
        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ai-devsecops:${BUILD_NUMBER} .
                '''
            }
        }

        // 6. Trivy Vulnerability Scan
        stage('Trivy Security Scan') {
            steps {
                sh '''
                    trivy image --severity HIGH,CRITICAL --exit-code 0 ai-devsecops:${BUILD_NUMBER}

                    trivy image --format json \
                      --output trivy-report.json \
                      ai-devsecops:${BUILD_NUMBER}

                    trivy image --severity CRITICAL --exit-code 1 ai-devsecops:${BUILD_NUMBER}
                '''
            }
        }

        // 7. AI Security Analysis
        stage('AI Security Analysis') {
            steps {
                sh '''
                    python3 ai_analyzer.py trivy-report.json
                '''
            }
        }

        // 8. Deploy Application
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

        // 9. OWASP ZAP DAST Scan
        stage('OWASP ZAP DAST Scan') {
            steps {
                sh '''
                    mkdir -p zap-output
                    chmod 777 zap-output

                    docker run --rm --network host \
                      -v "$WORKSPACE/zap-output:/zap/wrk/:rw" \
                      zaproxy/zap-stable:latest \
                      zap-baseline.py \
                      -t http://127.0.0.1:5001 \
                      -r zap-report.html \
                      -I

                    test -s zap-output/zap-report.html

                    cp zap-output/zap-report.html zap-report.html
                '''
            }
        }

        // 10. Push Docker Image to Docker Hub
        stage('Push Image to Docker Hub') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu

                        export DOCKER_CONFIG="$(mktemp -d)"

                        trap 'docker logout >/dev/null 2>&1 || true; rm -rf "$DOCKER_CONFIG"' EXIT

                        IMAGE_REPO="${DOCKERHUB_USERNAME}/ai-devsecops"

                        echo "$DOCKERHUB_TOKEN" | docker login \
                            --username "$DOCKERHUB_USERNAME" \
                            --password-stdin

                        docker tag ai-devsecops:${BUILD_NUMBER} \
                            ${IMAGE_REPO}:${BUILD_NUMBER}

                        docker tag ai-devsecops:${BUILD_NUMBER} \
                            ${IMAGE_REPO}:latest

                        docker push ${IMAGE_REPO}:${BUILD_NUMBER}

                        docker push ${IMAGE_REPO}:latest
                    '''
                }
            }
        }
    }

    // Archive Reports and Send Email Notifications
    post {
        always {
            archiveArtifacts artifacts: 'trivy-report.json, ai-security-report.md, zap-report.html',
                             allowEmptyArchive: true
        }

        success {
            emailext(
                to: 'shambhaviasole9@gmail.com',
                subject: "SUCCESS: ${env.JOB_NAME} - Build #${env.BUILD_NUMBER}",
                mimeType: 'text/html',
                body: """
                    <h2>Pipeline Successful!</h2>
                    <p>Your AI-Assisted DevSecOps Pipeline completed successfully.</p>
                    <p><b>Build:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> SUCCESS</p>
                    <p><b>Docker Hub:</b> shambhaviasole/ai-devsecops:${env.BUILD_NUMBER}</p>
                    <p><a href="${env.BUILD_URL}">View Jenkins Build</a></p>
                """
            )
        }

        failure {
            emailext(
                to: 'shambhaviasole9@gmail.com',
                subject: "FAILURE: ${env.JOB_NAME} - Build #${env.BUILD_NUMBER}",
                mimeType: 'text/html',
                body: """
                    <h2>Pipeline Failed!</h2>
                    <p>Your DevSecOps pipeline encountered an error.</p>
                    <p><b>Build:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> FAILURE</p>
                    <p><a href="${env.BUILD_URL}">View Jenkins Console Output</a></p>
                """
            )
        }

        unstable {
            emailext(
                to: 'shambhaviasole9@gmail.com',
                subject: "UNSTABLE: ${env.JOB_NAME} - Build #${env.BUILD_NUMBER}",
                mimeType: 'text/html',
                body: """
                    <h2>Pipeline Unstable!</h2>
                    <p>Your pipeline completed with an unstable status.</p>
                    <p><b>Build:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> UNSTABLE</p>
                    <p><a href="${env.BUILD_URL}">View Jenkins Build</a></p>
                """
            )
        }
    }
}
