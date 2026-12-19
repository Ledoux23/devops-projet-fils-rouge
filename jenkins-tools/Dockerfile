FROM jenkins/jenkins:lts-jdk21

USER root

# Installer les utilitaires nécessaires
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       curl \
       ca-certificates \
       git \
       unzip \
       python3 \
       python3-venv \
    && rm -rf /var/lib/apt/lists/*

# Récupérer le Docker CLI depuis l'image officielle
COPY --from=docker:cli /usr/local/bin/docker /usr/local/bin/docker

# Installer kubectl, compatible avec notre cluster Minikube
RUN curl -fsSLo /usr/local/bin/kubectl \
    https://dl.k8s.io/release/v1.37.0/bin/linux/amd64/kubectl \
    && chmod +x /usr/local/bin/kubectl

# Créer le répertoire de configuration Kubernetes
RUN mkdir -p /var/jenkins_home/.kube \
    && chown -R jenkins:jenkins /var/jenkins_home

USER jenkins

# Plugins Jenkins
COPY --chown=jenkins:jenkins plugins.txt /usr/share/jenkins/ref/plugins.txt

RUN jenkins-plugin-cli \
    --plugin-file /usr/share/jenkins/ref/plugins.txt