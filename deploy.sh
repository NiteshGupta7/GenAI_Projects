#!/bin/bash
set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

STACK_NAME="npsanalyst"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"

# Must match "Architectures" in template.yaml
export DOCKER_DEFAULT_PLATFORM="linux/arm64"

cd "$(dirname "$0")"

echo "=== Deploying NPS Analyst to AWS Lambda ==="
echo ""

echo "Checking prerequisites..."
for cmd in sam docker aws; do
  command -v "$cmd" >/dev/null || { echo "ERROR: '$cmd' is not installed"; exit 1; }
done
docker info >/dev/null 2>&1 || { echo "ERROR: Docker is not running. Start Docker Desktop."; exit 1; }

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null) || {
  echo "ERROR: AWS credentials not configured. Run 'aws configure' first."; exit 1; }

echo "  Account: $ACCOUNT_ID"
echo "  Region:  $REGION"
echo "  Arch:    arm64"
echo "  SAM CLI: $(sam --version)"
echo ""

echo "Step 1: Building the container image..."
rm -rf .aws-sam
sam build --use-container --template-file template.yaml
echo ""

echo "Step 2: Pushing the image to ECR and deploying the stack..."
sam deploy \
  --template-file .aws-sam/build/template.yaml \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --capabilities CAPABILITY_IAM \
  --resolve-s3 \
  --resolve-image-repos \
  --no-confirm-changeset \
  --no-fail-on-empty-changeset
echo ""

echo "=== Deployment complete ==="
API_ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" \
  --output text)
echo "API Endpoint: $API_ENDPOINT"