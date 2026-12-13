#!/bin/bash
# Runs once, when the server is first started: installs Docker, and gets the shop's code.
set -euo pipefail
apt-get update -q
apt-get install -y -q docker.io docker-compose-v2 git
snap install aws-cli --classic
echo "${role}" > /etc/shop-role
echo "${region}" > /etc/shop-region
git clone https://github.com/${repository}.git /opt/shop
