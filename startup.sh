#!/bin/bash

# Startup Script for HVAC Predictive Maintenance System
# This script automates the deployment process

set -e

echo "======================================================"
echo "HVAC Predictive Maintenance System - Startup Script"
echo "======================================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Check if Docker is installed
echo "Checking prerequisites..."
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed"
    echo "Please install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi
print_success "Docker is installed"

if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi
print_success "Docker Compose is installed"

# Check if .env file exists
echo ""
echo "Checking configuration..."
if [ ! -f .env ]; then
    print_warning ".env file not found. Creating from template..."
    cp .env.example .env
    print_info "Please edit .env file and update SECRET_KEY and other settings"
    print_info "Generate a secure key with: python3 -c 'import secrets; print(secrets.token_urlsafe(64))'"
    echo ""
    read -p "Press Enter after updating .env file to continue..."
fi
print_success "Configuration file exists"

# Create necessary directories
echo ""
echo "Creating directories..."
mkdir -p data models logs results predictions backups
print_success "Directories created"

# Check if services are already running
echo ""
echo "Checking for running services..."
if docker-compose ps | grep -q "Up"; then
    print_warning "Services are already running"
    read -p "Do you want to restart them? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Stopping existing services..."
        docker-compose down
    else
        print_info "Keeping existing services running"
        exit 0
    fi
fi

# Build images
echo ""
echo "Building Docker images (this may take several minutes)..."
docker-compose build --no-cache
if [ $? -eq 0 ]; then
    print_success "Docker images built successfully"
else
    print_error "Failed to build Docker images"
    exit 1
fi

# Start services
echo ""
echo "Starting services..."
docker-compose up -d

# Wait for services to be healthy
echo ""
echo "Waiting for services to be healthy..."
sleep 10

# Check backend health
echo "Checking backend..."
for i in {1..30}; do
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        print_success "Backend is healthy"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Backend failed to start"
        echo "Check logs with: docker-compose logs backend"
        exit 1
    fi
    sleep 2
done

# Check frontend health
echo "Checking frontend..."
for i in {1..30}; do
    if curl -f http://localhost:8501/_stcore/health > /dev/null 2>&1; then
        print_success "Frontend is healthy"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Frontend failed to start"
        echo "Check logs with: docker-compose logs frontend"
        exit 1
    fi
    sleep 2
done

# Check database health
echo "Checking database..."
if docker-compose exec postgres pg_isready -U postgres > /dev/null 2>&1; then
    print_success "Database is healthy"
else
    print_error "Database is not responding"
    echo "Check logs with: docker-compose logs postgres"
    exit 1
fi

# Success!
echo ""
echo "======================================================"
print_success "System started successfully!"
echo "======================================================"
echo ""
echo "Access the application at:"
echo "  Frontend:    http://localhost:8501"
echo "  Backend API: http://localhost:8000"
echo "  API Docs:    http://localhost:8000/docs"
echo ""
echo "Useful commands:"
echo "  View logs:        docker-compose logs -f"
echo "  Stop services:    docker-compose down"
echo "  Restart:          docker-compose restart"
echo ""
echo "Or use the Makefile:"
echo "  make logs     - View logs"
echo "  make down     - Stop services"
echo "  make restart  - Restart services"
echo "  make help     - See all commands"
echo ""
print_info "First time? Register a new account at http://localhost:8501"
echo ""

# Optionally open browser
read -p "Open frontend in browser? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if command -v xdg-open &> /dev/null; then
        xdg-open http://localhost:8501
    elif command -v open &> /dev/null; then
        open http://localhost:8501
    else
        print_info "Please open http://localhost:8501 in your browser"
    fi
fi

echo ""
print_success "Startup complete!"
