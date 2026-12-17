#!/bin/bash
set -e

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

STACK_NAME="npsanalyst"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"

echo "=== Cleaning up NPS Analyst deployment ==="
echo ""

echo "Deleting stack '$STACK_NAME'..."
sam delete \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --no-prompts

echo ""
echo "=== Cleanup complete. ==="
