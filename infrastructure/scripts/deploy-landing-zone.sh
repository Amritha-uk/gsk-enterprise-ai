#!/usr/bin/env bash
# Deploys the GSK Enterprise AI Platform landing zone for a given environment.
# Usage: ./deploy-landing-zone.sh <dev|test|uat|prod> [--what-if]
set -euo pipefail

ENVIRONMENT="${1:?Usage: deploy-landing-zone.sh <dev|test|uat|prod> [--what-if]}"
MODE="${2:-apply}"

SUBSCRIPTION_ID="60640afb-b98e-4a20-a585-c43527289a71"
MANAGEMENT_GROUP_ID="f925cb5d-7c65-4b54-a7b0-b29866a47797"
LOCATION="uksouth"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BICEP_DIR="${SCRIPT_DIR}/../bicep"

echo "== GSK Enterprise AI Platform — Landing Zone Deployment =="
echo "Environment:       ${ENVIRONMENT}"
echo "Subscription:      ${SUBSCRIPTION_ID}"
echo "Management Group:  ${MANAGEMENT_GROUP_ID}"
echo "Location:          ${LOCATION}"

az account set --subscription "${SUBSCRIPTION_ID}"

echo ""
echo "-- Step 1: Management group governance policies --"
az deployment mg validate \
  --management-group-id "${MANAGEMENT_GROUP_ID}" \
  --location "${LOCATION}" \
  --template-file "${BICEP_DIR}/policies/management-group-policies.bicep" \
  --parameters managementGroupId="${MANAGEMENT_GROUP_ID}"

if [[ "${MODE}" != "--what-if" ]]; then
  az deployment mg create \
    --management-group-id "${MANAGEMENT_GROUP_ID}" \
    --location "${LOCATION}" \
    --template-file "${BICEP_DIR}/policies/management-group-policies.bicep" \
    --parameters managementGroupId="${MANAGEMENT_GROUP_ID}"
fi

echo ""
echo "-- Step 2: Subscription-scoped landing zone (${ENVIRONMENT}) --"
DEPLOYMENT_NAME="gsk-eaip-${ENVIRONMENT}-$(date -u +%Y%m%dT%H%M%SZ 2>/dev/null || echo run)"

if [[ "${MODE}" == "--what-if" ]]; then
  az deployment sub what-if \
    --name "${DEPLOYMENT_NAME}" \
    --location "${LOCATION}" \
    --template-file "${BICEP_DIR}/main.bicep" \
    --parameters "${BICEP_DIR}/environments/${ENVIRONMENT}.bicepparam"
else
  az deployment sub create \
    --name "${DEPLOYMENT_NAME}" \
    --location "${LOCATION}" \
    --template-file "${BICEP_DIR}/main.bicep" \
    --parameters "${BICEP_DIR}/environments/${ENVIRONMENT}.bicepparam" \
    --confirm-with-what-if
fi

echo ""
echo "Deployment complete. Retrieve outputs with:"
echo "  az deployment sub show --name ${DEPLOYMENT_NAME} --query properties.outputs"
