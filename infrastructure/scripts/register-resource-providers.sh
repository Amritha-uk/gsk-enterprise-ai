#!/usr/bin/env bash
# Registers all Azure resource providers used by the GSK Enterprise AI Platform.
# Run once per subscription before the first landing-zone deployment.
set -euo pipefail

SUBSCRIPTION_ID="${1:-60640afb-b98e-4a20-a585-c43527289a71}"

echo "Setting subscription context to ${SUBSCRIPTION_ID}"
az account set --subscription "${SUBSCRIPTION_ID}"

PROVIDERS=(
  Microsoft.App
  Microsoft.Web
  Microsoft.CognitiveServices
  Microsoft.MachineLearningServices
  Microsoft.Search
  Microsoft.DocumentDB
  Microsoft.DBforPostgreSQL
  Microsoft.Cache
  Microsoft.Storage
  Microsoft.KeyVault
  Microsoft.Network
  Microsoft.ServiceBus
  Microsoft.EventGrid
  Microsoft.ApiManagement
  Microsoft.ContainerRegistry
  Microsoft.OperationalInsights
  Microsoft.Insights
  Microsoft.ManagedIdentity
  Microsoft.Cdn
  Microsoft.PolicyInsights
  Microsoft.Authorization
)

for provider in "${PROVIDERS[@]}"; do
  echo "Registering ${provider}..."
  az provider register --namespace "${provider}" --wait
done

echo "All resource providers registered for subscription ${SUBSCRIPTION_ID}."
