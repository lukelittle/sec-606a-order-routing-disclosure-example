#!/bin/bash
set -e

# Build and push Docker container to ECR
# Usage: ./scripts/build-and-push.sh [aws-region] [ecr-repo-url]

AWS_REGION=${1:-us-east-1}
ECR_REPO_URL=${2:-}

# Get git commit hash
GIT_COMMIT=$(git rev-parse --short HEAD)
echo "Building container for commit: $GIT_COMMIT"

# Build Docker image
echo "Building Docker image..."
docker build \
  --build-arg GIT_COMMIT=$GIT_COMMIT \
  -t sec-606a-batch:$GIT_COMMIT \
  -t sec-606a-batch:latest \
  .

echo "✓ Docker image built successfully"

# If ECR repo URL provided, push to ECR
if [ -n "$ECR_REPO_URL" ]; then
  echo "Authenticating with ECR..."
  aws ecr get-login-password --region $AWS_REGION | \
    docker login --username AWS --password-stdin $ECR_REPO_URL
  
  echo "Tagging image for ECR..."
  docker tag sec-606a-batch:$GIT_COMMIT $ECR_REPO_URL:$GIT_COMMIT
  docker tag sec-606a-batch:latest $ECR_REPO_URL:latest
  
  echo "Pushing to ECR..."
  docker push $ECR_REPO_URL:$GIT_COMMIT
  docker push $ECR_REPO_URL:latest
  
  echo "✓ Image pushed to ECR: $ECR_REPO_URL:$GIT_COMMIT"
else
  echo "⚠ No ECR repo URL provided, skipping push"
  echo "To push to ECR, run:"
  echo "  ./scripts/build-and-push.sh $AWS_REGION <ecr-repo-url>"
fi

echo ""
echo "Image tags:"
echo "  - sec-606a-batch:$GIT_COMMIT"
echo "  - sec-606a-batch:latest"
if [ -n "$ECR_REPO_URL" ]; then
  echo "  - $ECR_REPO_URL:$GIT_COMMIT"
  echo "  - $ECR_REPO_URL:latest"
fi
