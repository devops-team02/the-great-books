#!/usr/bin/env bash
set -euo pipefail

if [ ! -f /tmp/.env ]; then
  echo "ERROR: /tmp/.env not found!" >&2
  exit 1
fi

tr -d '\r' < /tmp/.env > /tmp/.env.lf
mv /tmp/.env.lf /tmp/.env

set -a
source /tmp/.env
set +a

: "${JENKINS_USER:?JENKINS_USER is required in .env}"
: "${JENKINS_PASS:?JENKINS_PASS is required in .env}"

echo "Installing dependencies, Java and Ansible"
apt-get update -y
apt-get install -y fontconfig openjdk-21-jre ansible git curl

echo iptables-persistent iptables-persistent/autosave_v4 boolean true | debconf-set-selections
echo iptables-persistent iptables-persistent/autosave_v6 boolean true | debconf-set-selections
DEBIAN_FRONTEND=noninteractive apt-get install -y iptables-persistent
echo "All dependencies have been installed successfully"

echo "Adding repo for Jenkins (not in basic Ubuntu package)"
rm -f /usr/share/keyrings/jenkins-keyring.asc
mkdir -p /etc/apt/keyrings
curl -fsSL https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key -o /etc/apt/keyrings/jenkins-keyring.asc

echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" | tee \
  /etc/apt/sources.list.d/jenkins.list > /dev/null

apt-get update -y
apt-get install -y jenkins

echo "Creating Ansible directory"
mkdir -p /etc/ansible

echo "Preparing SSH-directory and secrets for Jenkins"
mkdir -p /var/lib/jenkins/.ssh /var/lib/jenkins/secrets
cp /tmp/ansible_key /var/lib/jenkins/.ssh/ansible_key
cp /tmp/.env /var/lib/jenkins/secrets/.env
chown -R jenkins:jenkins /var/lib/jenkins/.ssh /var/lib/jenkins/secrets
chmod 700 /var/lib/jenkins/.ssh
chmod 600 /var/lib/jenkins/.ssh/ansible_key /var/lib/jenkins/secrets/.env

echo "Setting up firewall for Jenkins"
iptables -C INPUT -p tcp --dport 8080 -j ACCEPT 2>/dev/null || iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
netfilter-persistent save

echo "Skipping Jenkins setup wizard"
mkdir -p /etc/systemd/system/jenkins.service.d
cat << 'EOF' > /etc/systemd/system/jenkins.service.d/override.conf
[Service]
Environment="JAVA_OPTS=-Djava.awt.headless=true -Djenkins.install.runSetupWizard=false"
Environment="CASC_JENKINS_CONFIG=/var/lib/jenkins/jenkins.yaml"
EOF

echo "Installing Jenkins plugins"
PLUGIN_MANAGER_VERSION="2.13.2"
curl -fsSL "https://github.com/jenkinsci/plugin-installation-manager-tool/releases/download/${PLUGIN_MANAGER_VERSION}/jenkins-plugin-manager-${PLUGIN_MANAGER_VERSION}.jar" \
  -o /tmp/jenkins-plugin-manager.jar

java -jar /tmp/jenkins-plugin-manager.jar \
  --war /usr/share/java/jenkins.war \
  --plugin-download-directory /var/lib/jenkins/plugins \
  --plugins configuration-as-code job-dsl workflow-aggregator git credentials-binding ssh-agent ansible

rm -f /tmp/jenkins-plugin-manager.jar

echo "Setting up Jenkins configuration and a pipeline job"
cat << EOF > /var/lib/jenkins/jenkins.yaml
jenkins:
  securityRealm:
    local:
      allowsSignup: false
      users:
        - id: "${JENKINS_USER}"
          password: "${JENKINS_PASS}"
  authorizationStrategy:
    loggedInUsersCanDoAnything:
      allowAnonymousRead: false

credentials:
  system:
    domainCredentials:
      - credentials:
          - basicSSHUserPrivateKey:
              scope: GLOBAL
              id: "ansible-ssh-key"
              username: "vagrant"
              privateKeySource:
                directEntry:
                  privateKey: "\${readFile:/var/lib/jenkins/.ssh/ansible_key}"

jobs:
  - script: >
      pipelineJob('deploy-app') {
        triggers {
          scm('H/10 * * * *')
        }
        definition {
          cpsScm {
            scm {
              git {
                remote {
                  url('https://github.com/devops-team02/the-great-books.git')
                }
                branch('*/main')
              }
            }
            scriptPath('infrastructure/Jenkinsfile')
          }
        }
      }
EOF

chown -R jenkins:jenkins /var/lib/jenkins/plugins /var/lib/jenkins/jenkins.yaml

echo "Launching Jenkins"
systemctl daemon-reload
systemctl enable jenkins
systemctl restart jenkins

echo "Jenkins and Ansible successfully set up"
