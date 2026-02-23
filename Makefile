# Makefile for HVAC Predictive Maintenance System
# Simplifies Docker operations

.PHONY: help build up down restart logs clean backup restore test health

help:
	@echo "HVAC Predictive Maintenance System - Docker Management"
	@echo ""
	@echo "Available commands:"
	@echo "  make build      - Build all Docker images"
	@echo "  make up         - Start all services"
	@echo "  make down       - Stop all services"
	@echo "  make restart    - Restart all services"
	@echo "  make logs       - View logs from all services"
	@echo "  make clean      - Remove containers, volumes, and images"
	@echo "  make backup     - Backup database"
	@echo "  make restore    - Restore database from backup"
	@echo "  make test       - Run health checks"
	@echo "  make health     - Check service health"
	@echo "  make shell-backend  - Access backend container shell"
	@echo "  make shell-frontend - Access frontend container shell"
	@echo "  make shell-db   - Access database shell"
	@echo "  make setup      - Initial setup (first time)"

setup:
	@echo "Setting up HVAC Predictive Maintenance System..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created .env file. Please update it with your settings."; \
	fi
	@mkdir -p data models logs results predictions
	@echo "Setup complete!"

build:
	@echo "Building Docker images..."
	docker-compose build --no-cache

up:
	@echo "Starting services..."
	docker-compose up -d
	@echo "Services started!"
	@echo "Frontend: http://localhost:8501"
	@echo "Backend API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

down:
	@echo "Stopping services..."
	docker-compose down

restart:
	@echo "Restarting services..."
	docker-compose restart

logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

logs-db:
	docker-compose logs -f postgres

clean:
	@echo "WARNING: This will remove all containers, volumes, and images!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker-compose down -v; \
		docker system prune -a -f; \
		echo "Cleanup complete!"; \
	fi

backup:
	@echo "Creating database backup..."
	@mkdir -p backups
	@docker-compose exec -T postgres pg_dump -U postgres hvac_maintenance > backups/backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Backup created in backups/ directory"

restore:
	@echo "Available backups:"
	@ls -1 backups/*.sql 2>/dev/null || echo "No backups found"
	@read -p "Enter backup filename to restore: " backup; \
	if [ -f "backups/$$backup" ]; then \
		docker-compose exec -T postgres psql -U postgres hvac_maintenance < "backups/$$backup"; \
		echo "Database restored successfully!"; \
	else \
		echo "Backup file not found!"; \
	fi

test:
	@echo "Running health checks..."
	@curl -f http://localhost:8000/health > /dev/null 2>&1 && echo "✓ Backend: Healthy" || echo "✗ Backend: Unhealthy"
	@curl -f http://localhost:8501/_stcore/health > /dev/null 2>&1 && echo "✓ Frontend: Healthy" || echo "✗ Frontend: Unhealthy"
	@docker-compose exec postgres pg_isready -U postgres > /dev/null 2>&1 && echo "✓ Database: Healthy" || echo "✗ Database: Unhealthy"

health:
	@echo "Service Health Status:"
	@docker-compose ps

shell-backend:
	docker-compose exec backend bash

shell-frontend:
	docker-compose exec frontend bash

shell-db:
	docker-compose exec postgres psql -U postgres -d hvac_maintenance

ps:
	docker-compose ps

stats:
	docker stats --no-stream

dev:
	@echo "Starting in development mode with logs..."
	docker-compose up

prod:
	@echo "Starting in production mode..."
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

update:
	@echo "Updating services..."
	docker-compose pull
	docker-compose up -d --build

install:
	@echo "Installing Docker and Docker Compose..."
	@curl -fsSL https://get.docker.com -o get-docker.sh
	@sudo sh get-docker.sh
	@sudo usermod -aG docker $$USER
	@echo "Installation complete! Please log out and log back in."
