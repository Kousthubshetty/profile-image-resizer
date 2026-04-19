#!/usr/bin/env bash
set -euo pipefail

CONFIG_FILE="config.json"
FUNCTION_NAME=$(jq -r '.lambda.function_name' "$CONFIG_FILE")
RUNTIME=$(jq -r '.lambda.runtime' "$CONFIG_FILE")
HANDLER=$(jq -r '.lambda.handler' "$CONFIG_FILE")
TIMEOUT=$(jq -r '.lambda.timeout' "$CONFIG_FILE")
MEMORY=$(jq -r '.lambda.memory_size' "$CONFIG_FILE")
REGION=$(jq -r '.lambda.region' "$CONFIG_FILE")
LAYER_ARN=$(jq -r '.layer.arn' "$CONFIG_FILE")

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_DIR=$(mktemp -d)

echo "==> Packaging Lambda function..."
cp "$SCRIPT_DIR/lambda_function.py" "$BUILD_DIR/"
cp "$SCRIPT_DIR/config.json" "$BUILD_DIR/"
cd "$BUILD_DIR"
zip -r function.zip lambda_function.py config.json

echo "==> Deploying to $FUNCTION_NAME ($REGION)..."
aws lambda update-function-code \
  --function-name "$FUNCTION_NAME" \
  --zip-file fileb://function.zip \
  --region "$REGION"

echo "==> Waiting for update to complete..."
aws lambda wait function-updated-v2 \
  --function-name "$FUNCTION_NAME" \
  --region "$REGION"

echo "==> Updating configuration..."
aws lambda update-function-configuration \
  --function-name "$FUNCTION_NAME" \
  --runtime "$RUNTIME" \
  --handler "$HANDLER" \
  --timeout "$TIMEOUT" \
  --memory-size "$MEMORY" \
  --layers "$LAYER_ARN" \
  --region "$REGION"

echo "==> Waiting for config update to complete..."
aws lambda wait function-updated-v2 \
  --function-name "$FUNCTION_NAME" \
  --region "$REGION"

rm -rf "$BUILD_DIR"

echo "==> Deployed successfully."
