// ============================================================
// Jenkinsfile — CI/CD Pipeline
// Flow: Git push → Jenkins builds Docker image → deploys on EC2
// Secrets stored in Jenkins Credentials (never in code or .env files)
// ============================================================

pipeline {
    agent any

    // timestamps()              — prefix every log line with a timestamp
    // disableConcurrentBuilds() — prevent two builds running at the same time
    options { timestamps(); disableConcurrentBuilds() }

    environment {
        APP_CONTAINER = 'fastapi-students'      // name of the running Docker container
        IMAGE_NAME    = 'fastapi-students'      // local Docker image name
        APP_PORT      = '8000'                  // port exposed on EC2
    }

    stages {

        // 1. Pull latest code from GitHub
        stage('Checkout') {
            steps { checkout scm }
        }

        // 2. Build Docker image and tag it with build number + latest
        stage('Build Docker Image') {
            steps {
                sh '''
                    set -eu
                    docker build --pull -t ${IMAGE_NAME}:${BUILD_NUMBER} .
                    docker tag  ${IMAGE_NAME}:${BUILD_NUMBER} ${IMAGE_NAME}:latest
                '''
                // --pull      → always pull the base image to get security patches
                // BUILD_NUMBER → auto-incremented by Jenkins (1, 2, 3 ...)
            }
        }

        // 3. Syntax check — catches import errors before deploying
        stage('Test Application Syntax') {
            steps {
                sh 'docker run --rm ${IMAGE_NAME}:${BUILD_NUMBER} python -m compileall -q main.py'
                // compileall -q → compiles .py to bytecode; exits non-zero if syntax error
            }
        }

        // 4. Deploy the new container on EC2
        stage('Deploy to EC2') {
            steps {
                // withCredentials — reads secrets from Jenkins Credentials store
                // credentialsId must match the ID set in Jenkins → Manage Credentials
                // variable       — the secret is injected as this environment variable
                withCredentials([
                    string(credentialsId: 'mongodb-uri',   variable: 'MONGODB_URI'),
                    string(credentialsId: 'secret-key',    variable: 'SECRET_KEY'),
                    string(credentialsId: 'cors-origins',  variable: 'CORS_ORIGINS')
                ]) {
                    sh '''
                        set -eu
                        set +x        # hide secret values from Jenkins console log

                        # umask 077 → new files are readable only by owner (protects .deploy.env)
                        umask 077

                        # write secrets to a temp env file (deleted in post section)
                        printf 'MONGODB_URI=%s\\nSECRET_KEY=%s\\nCORS_ORIGINS=%s\\n' \
                            "$MONGODB_URI" "$SECRET_KEY" "$CORS_ORIGINS" > .deploy.env

                        # stop and remove old container (|| true = dont fail if not running)
                        docker rm -f "$APP_CONTAINER" >/dev/null 2>&1 || true

                        # start new container with the fresh image
                        docker run -d \
                            --name "$APP_CONTAINER" \
                            --restart unless-stopped \
                            --env-file .deploy.env \
                            -p "${APP_PORT}:8000" \
                            "${IMAGE_NAME}:${BUILD_NUMBER}"

                        # readiness check — poll GET / up to 20 times (60 seconds total)
                        READY=0
                        for attempt in $(seq 1 20); do
                            if curl --fail --silent http://127.0.0.1:${APP_PORT}/ >/dev/null; then
                                READY=1; break
                            fi
                            sleep 3
                        done

                        # if still not ready → print logs, tear down, fail the build
                        if [ "$READY" -ne 1 ]; then
                            echo "Readiness check failed after 60 seconds."
                            docker logs "$APP_CONTAINER" || true
                            docker rm -f "$APP_CONTAINER" || true
                            exit 1
                        fi

                        echo "Deployment successful — container is running on port ${APP_PORT}"
                    '''
                }
            }
        }
    }

    // ── Post Actions — always run regardless of success or failure ──
    post {
        always {
            // delete the temp env file so secrets are never left on disk
            sh 'rm -f .deploy.env || true'
        }
        success {
            echo "Build #${BUILD_NUMBER} deployed successfully"
        }
        failure {
            echo "Build #${BUILD_NUMBER} FAILED — check logs above"
            // optional: add email/Slack notification here
        }
    }
}
