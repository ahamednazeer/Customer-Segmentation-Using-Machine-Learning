# Docker Setup for Customer Segmentation Application

This document provides instructions for running the Customer Segmentation application using Docker.

## Prerequisites

- Docker (version 20.10 or later)
- Docker Compose (version 2.0 or later)

## Quick Start

### 1. Clone and Setup

```bash
# Navigate to the project directory
cd "Customer Segmentation Using Machine Learning"

# Copy environment file and customize if needed
cp .env.example .env
```

### 2. Production Deployment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

The application will be available at:
- Frontend: http://localhost
- Backend API: http://localhost:8000
- Health check: http://localhost:8000/health

### 3. Development Mode

For development with hot reloading:

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Stop development environment
docker-compose -f docker-compose.dev.yml down
```

Development URLs:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000

## Architecture

### Services

1. **Backend (Flask)**
   - Python 3.11 with Flask framework
   - Machine learning capabilities with scikit-learn
   - SQLite database for user data
   - File upload and processing
   - JWT authentication

2. **Frontend (React)**
   - Node.js 18 with React 18
   - Vite for build tooling
   - Bootstrap for styling
   - Plotly for data visualization
   - Nginx for production serving

### Volumes

- `backend_data`: Persistent storage for SQLite database
- `backend_uploads`: User uploaded files
- `backend_exports`: Generated export files

### Network

- `customer-segmentation-network`: Bridge network for service communication

## Configuration

### Environment Variables

Create a `.env` file from `.env.example` and customize:

```bash
# JWT Secret (REQUIRED - change in production)
CS_JWT_SECRET=your-super-secret-jwt-key-change-in-production

# Database URL
CS_DB_URL=sqlite:///./data/app.db

# Directory paths
CS_UPLOAD_DIR=./uploads
CS_EXPORT_DIR=./exports
```

### Database Options

#### SQLite (Default)
```bash
CS_DB_URL=sqlite:///./data/app.db
```

#### PostgreSQL
```bash
CS_DB_URL=postgresql://username:password@postgres:5432/customer_segmentation
```

#### MySQL
```bash
CS_DB_URL=mysql://username:password@mysql:3306/customer_segmentation
```

## Management Commands

### View Service Status
```bash
docker-compose ps
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Execute Commands in Containers
```bash
# Backend shell
docker-compose exec backend bash

# Frontend shell
docker-compose exec frontend sh
```

### Rebuild Services
```bash
# Rebuild all services
docker-compose build

# Rebuild specific service
docker-compose build backend
docker-compose build frontend

# Rebuild and restart
docker-compose up -d --build
```

### Data Management
```bash
# Backup database
docker-compose exec backend cp /app/data/app.db /app/exports/backup.db

# View uploaded files
docker-compose exec backend ls -la /app/uploads/

# View export files
docker-compose exec backend ls -la /app/exports/
```

## Troubleshooting

### Common Issues

1. **Port conflicts**
   ```bash
   # Check what's using the ports
   lsof -i :80
   lsof -i :8000
   
   # Change ports in docker-compose.yml if needed
   ```

2. **Permission issues**
   ```bash
   # Fix file permissions
   sudo chown -R $USER:$USER .
   ```

3. **Build failures**
   ```bash
   # Clean build cache
   docker system prune -a
   
   # Rebuild from scratch
   docker-compose build --no-cache
   ```

4. **Database issues**
   ```bash
   # Reset database
   docker-compose down -v
   docker-compose up -d
   ```

### Health Checks

Both services include health checks:

```bash
# Check service health
docker-compose ps

# Manual health check
curl http://localhost:8000/health
curl http://localhost/
```

### Performance Tuning

1. **Memory limits**
   ```yaml
   # Add to docker-compose.yml services
   deploy:
     resources:
       limits:
         memory: 1G
       reservations:
         memory: 512M
   ```

2. **CPU limits**
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '0.5'
   ```

## Security Considerations

1. **Change default JWT secret**
   - Update `CS_JWT_SECRET` in `.env`
   - Use a strong, random key in production

2. **File upload security**
   - Files are encrypted at rest
   - 50MB upload limit configured

3. **Network security**
   - Services communicate on isolated Docker network
   - Only necessary ports exposed

4. **Database security**
   - SQLite file stored in Docker volume
   - Consider using PostgreSQL for production

## Production Deployment

### Recommended Production Setup

1. **Use external database**
   ```bash
   CS_DB_URL=postgresql://user:pass@db-server:5432/customer_segmentation
   ```

2. **Use secrets management**
   ```bash
   # Use Docker secrets or external secret management
   CS_JWT_SECRET_FILE=/run/secrets/jwt_secret
   ```

3. **Add reverse proxy**
   ```yaml
   # Add Traefik or nginx proxy for SSL termination
   ```

4. **Enable monitoring**
   ```yaml
   # Add Prometheus, Grafana for monitoring
   ```

5. **Backup strategy**
   ```bash
   # Regular database backups
   # Volume backups for uploaded files
   ```

## Development

### Hot Reloading

Development mode includes:
- Backend: Flask debug mode with auto-reload
- Frontend: Vite dev server with HMR
- Volume mounts for source code

### Debugging

```bash
# Backend debugging
docker-compose -f docker-compose.dev.yml exec backend python -m pdb src/app.py

# View backend logs
docker-compose -f docker-compose.dev.yml logs -f backend
```

## Support

For issues and questions:
1. Check the logs: `docker-compose logs -f`
2. Verify health checks: `docker-compose ps`
3. Check the main README.md for application-specific help