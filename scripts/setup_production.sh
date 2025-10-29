#!/bin/bash

# Queel Production Setup Script
# This script sets up the production environment for Queel

set -e  # Exit on any error

echo "🚀 Setting up Queel Production Environment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root for security reasons"
   exit 1
fi

# Check system requirements
print_status "Checking system requirements..."

# Check Python version
if ! command -v python3.9 &> /dev/null && ! command -v python3.10 &> /dev/null && ! command -v python3.11 &> /dev/null; then
    print_error "Python 3.9+ is required but not installed"
    exit 1
fi

# Check Docker
if ! command -v docker &> /dev/null; then
    print_warning "Docker not found. Some services may need manual setup"
fi

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    print_warning "Docker Compose not found. Some services may need manual setup"
fi

print_success "System requirements check completed"

# Create project directories
print_status "Creating project directories..."
mkdir -p logs
mkdir -p data/postgres
mkdir -p data/qdrant
mkdir -p data/redis
mkdir -p backups
mkdir -p monitoring
print_success "Directories created"

# Setup Python environment
print_status "Setting up Python virtual environment..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    print_success "Virtual environment created"
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
source .venv/bin/activate
print_success "Virtual environment activated"

# Upgrade pip and install dependencies
print_status "Installing Python dependencies..."
pip install --upgrade pip
pip install -e .
print_success "Dependencies installed"

# Setup environment configuration
print_status "Setting up environment configuration..."
if [ ! -f ".env" ]; then
    cp env.production.example .env
    print_warning "Created .env file from template. Please update with your actual configuration!"
    print_warning "Important: Update JWT_SECRET, database passwords, and API keys in .env"
else
    print_warning ".env file already exists. Please verify configuration."
fi

# Setup database
print_status "Setting up database..."
if command -v docker &> /dev/null; then
    # Start PostgreSQL with Docker
    docker run -d \
        --name queel-postgres \
        -e POSTGRES_DB=queel_prod \
        -e POSTGRES_USER=queel \
        -e POSTGRES_PASSWORD=change_this_password \
        -p 5432:5432 \
        -v $(pwd)/data/postgres:/var/lib/postgresql/data \
        postgres:15
    
    print_success "PostgreSQL started with Docker"
    
    # Wait for database to be ready
    print_status "Waiting for database to be ready..."
    sleep 10
    
    # Run database migrations
    print_status "Running database migrations..."
    alembic upgrade head
    print_success "Database migrations completed"
else
    print_warning "Docker not available. Please setup PostgreSQL manually and run: alembic upgrade head"
fi

# Setup Qdrant vector database
print_status "Setting up Qdrant vector database..."
if command -v docker &> /dev/null; then
    docker run -d \
        --name queel-qdrant \
        -p 6333:6333 \
        -v $(pwd)/data/qdrant:/qdrant/storage \
        qdrant/qdrant
    
    print_success "Qdrant started with Docker"
else
    print_warning "Docker not available. Please setup Qdrant manually"
fi

# Setup Redis
print_status "Setting up Redis..."
if command -v docker &> /dev/null; then
    docker run -d \
        --name queel-redis \
        -p 6379:6379 \
        -v $(pwd)/data/redis:/data \
        redis:7-alpine redis-server --appendonly yes
    
    print_success "Redis started with Docker"
else
    print_warning "Docker not available. Please setup Redis manually"
fi

# Create systemd service file
print_status "Creating systemd service file..."
cat > queel.service << EOF
[Unit]
Description=Queel Agentic AI System
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=$(whoami)
WorkingDirectory=$(pwd)
Environment=PATH=$(pwd)/.venv/bin
ExecStart=$(pwd)/.venv/bin/uvicorn queel.api.enhanced_api:create_enhanced_app --factory --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

print_success "Systemd service file created: queel.service"
print_warning "To install the service, run: sudo cp queel.service /etc/systemd/system/ && sudo systemctl enable queel"

# Create monitoring setup
print_status "Setting up monitoring..."
cat > monitoring/prometheus.yml << EOF
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'queel'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 5s
EOF

print_success "Prometheus configuration created"

# Create backup script
print_status "Creating backup script..."
cat > scripts/backup.sh << 'EOF'
#!/bin/bash

# Queel Backup Script
BACKUP_DIR="./backups"
DATE=$(date +%Y%m%d_%H%M%S)

echo "Starting backup at $(date)"

# Backup database
echo "Backing up PostgreSQL database..."
docker exec queel-postgres pg_dump -U queel queel_prod > "$BACKUP_DIR/db_backup_$DATE.sql"

# Backup Qdrant data
echo "Backing up Qdrant data..."
tar -czf "$BACKUP_DIR/qdrant_backup_$DATE.tar.gz" ./data/qdrant/

# Backup Redis data
echo "Backing up Redis data..."
docker exec queel-redis redis-cli BGSAVE
sleep 5
cp ./data/redis/dump.rdb "$BACKUP_DIR/redis_backup_$DATE.rdb"

# Clean old backups (keep last 7 days)
find "$BACKUP_DIR" -name "*backup*" -mtime +7 -delete

echo "Backup completed at $(date)"
EOF

chmod +x scripts/backup.sh
print_success "Backup script created: scripts/backup.sh"

# Create health check script
print_status "Creating health check script..."
cat > scripts/health_check.sh << 'EOF'
#!/bin/bash

# Queel Health Check Script
API_URL="http://localhost:8000"

echo "Checking Queel system health..."

# Check API health
response=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/health")
if [ "$response" = "200" ]; then
    echo "✅ API is healthy"
else
    echo "❌ API is not responding (HTTP $response)"
    exit 1
fi

# Check database
if docker exec queel-postgres pg_isready -U queel > /dev/null 2>&1; then
    echo "✅ PostgreSQL is healthy"
else
    echo "❌ PostgreSQL is not responding"
    exit 1
fi

# Check Qdrant
if curl -s "$API_URL/health" | grep -q "vector_store.*healthy"; then
    echo "✅ Qdrant is healthy"
else
    echo "❌ Qdrant is not responding"
    exit 1
fi

# Check Redis
if docker exec queel-redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis is healthy"
else
    echo "❌ Redis is not responding"
    exit 1
fi

echo "🎉 All systems are healthy!"
EOF

chmod +x scripts/health_check.sh
print_success "Health check script created: scripts/health_check.sh"

# Final instructions
print_success "🎉 Queel production setup completed!"
echo ""
print_warning "IMPORTANT NEXT STEPS:"
echo "1. Update .env file with your actual configuration (database passwords, API keys, etc.)"
echo "2. Update JWT_SECRET and other security keys in .env"
echo "3. Configure your firewall to allow necessary ports (8000, 5432, 6333, 6379)"
echo "4. Set up SSL/TLS certificates for production"
echo "5. Configure your domain and reverse proxy (nginx/Apache)"
echo ""
print_status "To start the application:"
echo "  source .venv/bin/activate"
echo "  uvicorn queel.api.enhanced_api:create_enhanced_app --factory --host 0.0.0.0 --port 8000"
echo ""
print_status "To run health checks:"
echo "  ./scripts/health_check.sh"
echo ""
print_status "To create backups:"
echo "  ./scripts/backup.sh"
echo ""
print_status "For monitoring, access:"
echo "  - API Health: http://localhost:8000/health"
echo "  - Metrics: http://localhost:8000/metrics"
echo "  - API Docs: http://localhost:8000/docs"
echo ""
print_warning "Remember to secure your production environment!"
