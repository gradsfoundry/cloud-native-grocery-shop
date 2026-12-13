#!/bin/bash
# Deploys one commit of the shop on this server, from /opt/shop, once that commit is checked out.
# The pipeline runs it on both servers, through AWS Systems Manager:  bash deploy/deploy.sh COMMIT
set -euo pipefail
COMMIT=$1
ROLE=$(cat /etc/shop-role)        # shop or payments: written when the server was created
REGION=$(cat /etc/shop-region)
export PATH="$PATH:/snap/bin"     # where Ubuntu installs the AWS CLI

param() {
  aws ssm get-parameter --region "$REGION" --name "/shop/$1" --with-decryption --query Parameter.Value --output text
}
{
  echo "GITHUB_REPOSITORY=$(param repository)"
  echo "IMAGE_TAG=$COMMIT"
  echo "SHOP_URL=$(param url)"
  echo "SHOP_IP=$(param shop-ip)"
  echo "PAYMENTS_IP=$(param payments-ip)"
  if [ "$ROLE" = shop ]; then
    echo "POSTGRES_PASSWORD=$(param postgres-password)"
    echo "ORDERS_CLIENT_SECRET=$(param orders-client-secret)"
    echo "KEYCLOAK_ADMIN_PASSWORD=$(param keycloak-admin-password)"
    echo "GRAFANA_ADMIN_PASSWORD=$(param grafana-admin-password)"
  fi
} > deploy/.env
chmod 600 deploy/.env

docker compose -f "deploy/compose.$ROLE.yaml" pull --quiet
docker compose -f "deploy/compose.$ROLE.yaml" up -d --remove-orphans
docker compose -f "deploy/compose.$ROLE.yaml" ps
