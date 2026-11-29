#!/usr/bin/env bash
set -euo pipefail

echo "Cleaning up and locking default vagrant user..."

rm -f /etc/sudoers.d/vagrant

rm -rf /home/vagrant/.ssh

passwd -l vagrant || true

nohup bash -c "sleep 3 && pkill -u vagrant || true && userdel -r vagrant || true" >/dev/null 2>&1 &

echo "Vagrant user successfully locked and scheduled for deletion."