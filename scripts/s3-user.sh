#!/usr/bin/env bash
# Add one user to Meridian Bank's S3 storage (SeaweedFS) and hand its keys to a namespace.
# Usage: bash scripts/s3-user.sh <user> <namespace> <secret name> <action> [action ...]
# Example: bash scripts/s3-user.sh serving ai-serving models-s3 Read:models List:models
set -eu
USER_NAME=$1 NAMESPACE=$2 SECRET_NAME=$3
shift 3
ACTIONS=$(printf '%s\n' "$@" | jq -R . | jq -s -c .)
ACCESS=$(openssl rand -hex 8)
SECRET=$(openssl rand -hex 20)

# 1. Read the current user list, drop any old entry with this name, add the new one
CONFIG=$(kubectl get secret seaweedfs-s3-config -n ai-data -o jsonpath='{.data.seaweedfs_s3_config}' | base64 -d \
  | jq -c --arg n "$USER_NAME" --arg a "$ACCESS" --arg s "$SECRET" --argjson acts "$ACTIONS" \
      '.identities |= (map(select(.name != $n)) + [{name: $n, credentials: [{accessKey: $a, secretKey: $s}], actions: $acts}])')
kubectl create secret generic seaweedfs-s3-config -n ai-data \
  --from-literal=seaweedfs_s3_config="$CONFIG" --dry-run=client -o yaml | kubectl apply -f -

# 2. Give the keys to the namespace that uses them, under the standard S3 names
kubectl create secret generic "$SECRET_NAME" -n "$NAMESPACE" \
  --from-literal=AWS_ACCESS_KEY_ID="$ACCESS" --from-literal=AWS_SECRET_ACCESS_KEY="$SECRET" \
  --dry-run=client -o yaml | kubectl apply -f -

# 3. SeaweedFS reads its user list at start, so restart it
kubectl rollout restart deployment/seaweedfs-all-in-one -n ai-data
kubectl rollout status deployment/seaweedfs-all-in-one -n ai-data --timeout=180s
echo "User $USER_NAME can now: $*  (keys in Secret $NAMESPACE/$SECRET_NAME)"
