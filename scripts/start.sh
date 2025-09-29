#!/bin/bash
# SDTI startup script
# Starts all necessary services

set -e

echo "🚀 Starting SDTI - Software-Defined Tax Intelligence"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create file .env if it does not exist
if [ ! -f .env ]; then
    echo "📝 Criando arquivo .env from template..."
    cp env.example .env
    echo "✅ Arquivo .env criado. Por favor, ajuste as configurações conforme necessário."
fi

# Criar diretórios necessários
echo "📁 Criando diretórios necessários..."
mkdir -p logs data ssl

# Definir permissões
echo "🔐 Configurando permissões..."
chmod 755 logs data
chmod 644 .env

# Parar containers existentes (se houver)
echo "🛑 Parando containers existentes..."
docker-compose down --remove-orphans

# Construir imagens
echo "🔨 Construindo imagens Docker..."
docker-compose build --no-cache

# Iniciar services
echo "🚀 Starting services..."
docker-compose up -d

# Aguardar services ficarem prontos
echo "⏳ Waiting services ficarem prontos..."
sleep 30

# Verificar status dos services
echo "🔍 Checking status dos services..."
docker-compose ps

# Verificar saúde da API
echo "🏥 Checking saúde da API..."
for i in {1..10}; do
    if curl -f http://localhost:8000/health &> /dev/null; then
        echo "✅ API está funcionando!"
        break
    else
        echo "⏳ Waiting API... (tentativa $i/10)"
        sleep 10
    fi
done

# Mostrar informações de acesso
echo ""
echo "🎉 SDTI iniciado com sucesso!"
echo ""
echo "📊 Serviços available:"
echo "   • API: http://localhost:8000"
echo "   • Documentação: http://localhost:8000/docs"
echo "   • GraphQL: http://localhost:8000/graphql"
echo "   • Nginx: http://localhost"
echo "   • Grafana: http://localhost:3000 (admin/admin)"
echo "   • Prometheus: http://localhost:9090"
echo ""
echo "📋 Comandos úteis:"
echo "   • Ver logs: docker-compose logs -f"
echo "   • Parar: docker-compose down"
echo "   • Reiniciar: docker-compose restart"
echo "   • Status: docker-compose ps"
echo ""
echo "🔧 Para configurar conectores, edite o arquivo config/config.yaml"
echo ""

# Mostrar logs em tempo real (opcional)
if [ "$1" = "--logs" ]; then
    echo "📝 Mostrando logs em tempo real (Ctrl+C para sair)..."
    docker-compose logs -f
fi
