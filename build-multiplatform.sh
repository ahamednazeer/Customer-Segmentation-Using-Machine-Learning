#!/bin/bash

# Multi-platform build script for Customer Segmentation App
# This script builds Docker images for both AMD64 and ARM64 architectures

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
REGISTRY=${REGISTRY:-""}
TAG=${TAG:-"latest"}
PLATFORMS="linux/amd64,linux/arm64"

echo -e "${BLUE}🚀 Starting multi-platform build for Customer Segmentation App${NC}"
echo -e "${YELLOW}Platforms: ${PLATFORMS}${NC}"
echo -e "${YELLOW}Tag: ${TAG}${NC}"

# Check if buildx is available
if ! docker buildx version > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker buildx is not available. Please install Docker Desktop or enable buildx.${NC}"
    exit 1
fi

# Create and use a new builder instance if it doesn't exist
BUILDER_NAME="multiplatform-builder"
if ! docker buildx inspect $BUILDER_NAME > /dev/null 2>&1; then
    echo -e "${YELLOW}📦 Creating new buildx builder: $BUILDER_NAME${NC}"
    docker buildx create --name $BUILDER_NAME --use --bootstrap
else
    echo -e "${GREEN}✅ Using existing buildx builder: $BUILDER_NAME${NC}"
    docker buildx use $BUILDER_NAME
fi

# Function to build and optionally push image
build_image() {
    local context=$1
    local dockerfile=$2
    local image_name=$3
    local push_flag=$4
    
    echo -e "${BLUE}🔨 Building $image_name...${NC}"
    
    if [ "$push_flag" = "true" ]; then
        docker buildx build \
            --platform $PLATFORMS \
            --file $context/$dockerfile \
            --tag $image_name:$TAG \
            --push \
            $context
    else
        docker buildx build \
            --platform $PLATFORMS \
            --file $context/$dockerfile \
            --tag $image_name:$TAG \
            --load \
            $context
    fi
    
    echo -e "${GREEN}✅ Successfully built $image_name${NC}"
}

# Parse command line arguments
PUSH=false
BUILD_BACKEND=true
BUILD_FRONTEND=true
BUILD_DEV=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --push)
            PUSH=true
            shift
            ;;
        --backend-only)
            BUILD_FRONTEND=false
            shift
            ;;
        --frontend-only)
            BUILD_BACKEND=false
            shift
            ;;
        --dev)
            BUILD_DEV=true
            shift
            ;;
        --registry)
            REGISTRY="$2"
            shift 2
            ;;
        --tag)
            TAG="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo "Options:"
            echo "  --push              Push images to registry after building"
            echo "  --backend-only      Build only backend image"
            echo "  --frontend-only     Build only frontend image"
            echo "  --dev               Build development images"
            echo "  --registry REGISTRY Set registry prefix for images"
            echo "  --tag TAG           Set tag for images (default: latest)"
            echo "  --help              Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}❌ Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# Set image names
if [ -n "$REGISTRY" ]; then
    BACKEND_IMAGE="$REGISTRY/customer-segmentation-backend"
    FRONTEND_IMAGE="$REGISTRY/customer-segmentation-frontend"
else
    BACKEND_IMAGE="customer-segmentation-backend"
    FRONTEND_IMAGE="customer-segmentation-frontend"
fi

# Build backend
if [ "$BUILD_BACKEND" = "true" ]; then
    build_image "backend" "Dockerfile" "$BACKEND_IMAGE" "$PUSH"
fi

# Build frontend
if [ "$BUILD_FRONTEND" = "true" ]; then
    if [ "$BUILD_DEV" = "true" ]; then
        build_image "frontend" "Dockerfile.dev" "$FRONTEND_IMAGE-dev" "$PUSH"
    else
        build_image "frontend" "Dockerfile" "$FRONTEND_IMAGE" "$PUSH"
    fi
fi

echo -e "${GREEN}🎉 Multi-platform build completed successfully!${NC}"

if [ "$PUSH" = "false" ]; then
    echo -e "${YELLOW}💡 Images built locally. Use --push flag to push to registry.${NC}"
fi

echo -e "${BLUE}📋 Built images:${NC}"
if [ "$BUILD_BACKEND" = "true" ]; then
    echo -e "  • $BACKEND_IMAGE:$TAG"
fi
if [ "$BUILD_FRONTEND" = "true" ]; then
    if [ "$BUILD_DEV" = "true" ]; then
        echo -e "  • $FRONTEND_IMAGE-dev:$TAG"
    else
        echo -e "  • $FRONTEND_IMAGE:$TAG"
    fi
fi