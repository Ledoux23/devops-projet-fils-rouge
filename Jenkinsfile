
pipeline {
    agent any

    environment {
        DOCKER_IMAGE = 'mtt2023/ic-webapp'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
                echo 'Code source recupere depuis GitHub'
            }
        }

        stage('Tests Flask') {
            steps {
                sh '''
                    set -eu
                    python3 -m venv .venv
                    .venv/bin/pip install -r requirements-dev.txt
                    .venv/bin/python -m pytest -v
                '''
            }
        }

        stage('Build Docker') {
            steps {
                script {
                    env.IMAGE_TAG = sh(
                        script: 'git rev-parse --short=12 HEAD',
                        returnStdout: true
                    ).trim()
                }

                sh '''
                    set -eu
                    docker build \
                        -t ${DOCKER_IMAGE}:${IMAGE_TAG} \
                        -t ${DOCKER_IMAGE}:latest .
                '''
            }
        }

        stage('Push Docker Hub') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKER_USER',
                        passwordVariable: 'DOCKER_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu

                        echo "$DOCKER_TOKEN" | docker login \
                            -u "$DOCKER_USER" \
                            --password-stdin

                        docker push ${DOCKER_IMAGE}:${IMAGE_TAG}
                        docker push ${DOCKER_IMAGE}:latest

                        docker logout
                    '''
                }
            }
        }

        stage('Deploy Kubernetes') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'kubernetes-jenkins-token',
                        variable: 'K8S_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu
                        umask 077

                        echo "=== Detection du port API Kubernetes ==="

                        API_PORT=$(docker port minikube 8443/tcp | head -n 1 | awk -F: '{gsub(/\r/, "", $NF); print $NF}')

                        if [ -z "$API_PORT" ]; then
                            echo "ERREUR : impossible de detecter le port API Kubernetes."
                            exit 1
                        fi

                        case "$API_PORT" in
                            *[!0-9]*)
                                echo "ERREUR : port API invalide."
                                exit 1
                                ;;
                        esac

                        echo "Port API Kubernetes detecte : $API_PORT"

                        KUBECONFIG_FILE=$(mktemp /tmp/jenkins-kubeconfig.XXXXXX)
                        trap 'rm -f "$KUBECONFIG_FILE"' EXIT

                        cat > "$KUBECONFIG_FILE" <<EOF
apiVersion: v1
kind: Config
clusters:
- name: minikube
  cluster:
    server: https://host.docker.internal:${API_PORT}
    certificate-authority: /var/jenkins_home/.kube/minikube-ca.crt
    tls-server-name: localhost
contexts:
- name: ic-group
  context:
    cluster: minikube
    user: jenkins-deployer
    namespace: ic-group
current-context: ic-group
users:
- name: jenkins-deployer
  user:
    token: ${K8S_TOKEN}
EOF

                        export KUBECONFIG="$KUBECONFIG_FILE"

                        echo "=== Verification de la connexion Kubernetes ==="
                        kubectl get deployment ic-webapp -n ic-group

                        echo "=== Deploiement de la nouvelle image ==="

                        kubectl set image deployment/ic-webapp \
                            ic-webapp=${DOCKER_IMAGE}:${IMAGE_TAG} \
                            -n ic-group

                        echo "=== Verification du rollout ==="

                        kubectl rollout status deployment/ic-webapp \
                            -n ic-group --timeout=180s

                        echo "=== Image actuellement deployee ==="

                        kubectl get deployment ic-webapp \
                            -n ic-group \
                            -o jsonpath='{.spec.template.spec.containers[0].image}'

                        echo ""
                        echo "=== Deploiement Kubernetes termine ==="
                    '''
                }
            }
        }
    }

    post {
        success {
            echo 'Pipeline CI/CD termine avec succes !'
        }

        failure {
            echo 'Echec du pipeline : verifier les logs Jenkins.'
        }

        always {
            cleanWs()
        }
    }
}
