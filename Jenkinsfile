// ============================================================
// Jenkinsfile — CI/CD Pipeline
// Flow: Git push → Jenkins builds Docker images → pushes to ECR → deploys to EC2
// ============================================================

pipeline {

    // run on any available Jenkins agent
    agent any

    // ── Environment Variables ─────────────────────────────────
    environment {
        AWS_REGION      = "us-east-1"                          // your AWS region
        ECR_REGISTRY    = "123456789.dkr.ecr.us-east-1.amazonaws.com"  // your ECR URL
        API_IMAGE       = "${ECR_REGISTRY}/fastapi-api"        // backend image name in ECR
        FRONTEND_IMAGE  = "${ECR_REGISTRY}/fastapi-frontend"   // frontend image name in ECR
        EC2_HOST        = "ec2-user@your-ec2-public-ip"        // your EC2 instance
        SSH_CRED_ID     = "ec2-ssh-key"                        // Jenkins credential ID for EC2 key
        AWS_CRED_ID     = "aws-credentials"                    // Jenkins credential ID for AWS
    }

    // ── Stages ───────────────────────────────────────────────
    stages {

        // 1. Clone source code from git
        stage("Checkout") {
            steps {
                checkout scm   // pulls latest code from the configured git repo
            }
        }

        // 2. Run basic checks (add pytest here when you have tests)
        stage("Test") {
            steps {
                sh """
                    python3 -m venv venv
                    source venv/bin/activate
                    pip install -r requirments.txt
                    echo "Tests passed (add pytest commands here)"
                """
            }
        }

        // 3. Build Docker images for backend and frontend
        stage("Build Docker Images") {
            steps {
                sh """
                    docker build -t ${API_IMAGE}:${BUILD_NUMBER} -t ${API_IMAGE}:latest .
                    docker build -t ${FRONTEND_IMAGE}:${BUILD_NUMBER} -t ${FRONTEND_IMAGE}:latest ./frontend
                """
                // BUILD_NUMBER — Jenkins auto-increments this for every build
            }
        }

        // 4. Push images to AWS ECR (Elastic Container Registry)
        stage("Push to ECR") {
            steps {
                withAWS(credentials: "${AWS_CRED_ID}", region: "${AWS_REGION}") {
                    sh """
                        // authenticate Docker to ECR
                        aws ecr get-login-password --region ${AWS_REGION} | \
                            docker login --username AWS --password-stdin ${ECR_REGISTRY}

                        // push both images with build number tag and latest tag
                        docker push ${API_IMAGE}:${BUILD_NUMBER}
                        docker push ${API_IMAGE}:latest
                        docker push ${FRONTEND_IMAGE}:${BUILD_NUMBER}
                        docker push ${FRONTEND_IMAGE}:latest
                    """
                }
            }
        }

        // 5. SSH into EC2 and deploy the new containers
        stage("Deploy to EC2") {
            steps {
                sshagent(credentials: ["${SSH_CRED_ID}"]) {
                    sh """
                        ssh -o StrictHostKeyChecking=no ${EC2_HOST} '

                            // authenticate EC2 Docker with ECR
                            aws ecr get-login-password --region ${AWS_REGION} | \
                                docker login --username AWS --password-stdin ${ECR_REGISTRY}

                            // pull the latest images from ECR
                            docker pull ${API_IMAGE}:latest
                            docker pull ${FRONTEND_IMAGE}:latest

                            // stop and remove old containers
                            docker stop fastapi_api fastapi_frontend || true
                            docker rm   fastapi_api fastapi_frontend || true

                            // start new containers with the updated images
                            docker run -d --name fastapi_api \
                                --env-file /home/ec2-user/.env \
                                -p 8000:8000 \
                                --restart always \
                                ${API_IMAGE}:latest

                            docker run -d --name fastapi_frontend \
                                -p 80:80 \
                                --restart always \
                                ${FRONTEND_IMAGE}:latest

                            echo "Deployment complete!"
                        '
                    """
                }
            }
        }
    }

    // ── Post Actions ─────────────────────────────────────────
    post {
        success {
            echo "Pipeline succeeded — build #${BUILD_NUMBER} deployed to EC2"
        }
        failure {
            echo "Pipeline FAILED at stage: ${STAGE_NAME} — check logs above"
        }
        always {
            // remove local Docker images to keep Jenkins disk clean
            sh "docker rmi ${API_IMAGE}:${BUILD_NUMBER} ${FRONTEND_IMAGE}:${BUILD_NUMBER} || true"
        }
    }
}
