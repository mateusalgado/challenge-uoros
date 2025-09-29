#!/bin/bash
# Script de teste do SDTI
# Verifica se todos os serviços estão funcionando

set -e

echo "🧪 Testando SDTI - Software-Defined Tax Intelligence"

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Função para testar endpoint
test_endpoint() {
    local url="$1"
    local name="$2"
    local expected_status="${3:-200}"
    
    echo -n "🔍 Testando $name... "
    
    if response=$(curl -s -o /dev/null -w "%{http_code}" "$url" 2>/dev/null); then
        if [ "$response" = "$expected_status" ]; then
            echo -e "${GREEN}✅ OK${NC}"
            return 0
        else
            echo -e "${RED}❌ Falhou (HTTP $response)${NC}"
            return 1
        fi
    else
        echo -e "${RED}❌ Falhou (conexão)${NC}"
        return 1
    fi
}

# Função para testar container
test_container() {
    local container="$1"
    local name="$2"
    
    echo -n "🔍 Testando $name... "
    
    if docker-compose ps "$container" | grep -q "Up"; then
        echo -e "${GREEN}✅ OK${NC}"
        return 0
    else
        echo -e "${RED}❌ Falhou${NC}"
        return 1
    fi
}

# Verificar se Docker está rodando
echo "🐳 Verificando Docker..."
if ! docker info &> /dev/null; then
    echo -e "${RED}❌ Docker não está rodando${NC}"
    exit 1
fi

# Verificar se docker-compose está disponível
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose não está instalado${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker está funcionando${NC}"

# Verificar status dos containers
echo ""
echo "📦 Verificando containers..."
test_container "sdti-api" "API SDTI"
test_container "postgres" "PostgreSQL"
test_container "redis" "Redis"
test_container "nginx" "Nginx"
test_container "prometheus" "Prometheus"
test_container "grafana" "Grafana"

# Aguardar um pouco para os serviços ficarem prontos
echo ""
echo "⏳ Aguardando serviços ficarem prontos..."
sleep 10

# Testar endpoints
echo ""
echo "🌐 Testando endpoints..."

# Testar API
test_endpoint "http://localhost:8000/" "API Root"
test_endpoint "http://localhost:8000/health" "API Health"
test_endpoint "http://localhost:8000/docs" "API Docs"

# Testar Nginx
test_endpoint "http://localhost/" "Nginx Root"
test_endpoint "http://localhost/health" "Nginx Health"

# Testar Prometheus
test_endpoint "http://localhost:9090/" "Prometheus"

# Testar Grafana
test_endpoint "http://localhost:3000/" "Grafana"

# Testar GraphQL
echo -n "🔍 Testando GraphQL... "
if curl -s -X POST http://localhost:8000/graphql \
    -H "Content-Type: application/json" \
    -d '{"query": "{ __schema { types { name } } }"}' \
    | grep -q "data"; then
    echo -e "${GREEN}✅ OK${NC}"
else
    echo -e "${RED}❌ Falhou${NC}"
fi

# Testar conectividade do banco
echo -n "🔍 Testando conexão com banco... "
if docker-compose exec -T postgres pg_isready -U sdti_user -d sdti &> /dev/null; then
    echo -e "${GREEN}✅ OK${NC}"
else
    echo -e "${RED}❌ Falhou${NC}"
fi

# Testar Redis
echo -n "🔍 Testando Redis... "
if docker-compose exec -T redis redis-cli ping | grep -q "PONG"; then
    echo -e "${GREEN}✅ OK${NC}"
else
    echo -e "${RED}❌ Falhou${NC}"
fi

# Mostrar logs de erro (se houver)
echo ""
echo "📋 Verificando logs de erro..."

# Verificar logs da API
if docker-compose logs sdti-api 2>&1 | grep -i error | head -5; then
    echo -e "${YELLOW}⚠️ Encontrados erros nos logs da API${NC}"
fi

# Verificar logs do banco
if docker-compose logs postgres 2>&1 | grep -i error | head -5; then
    echo -e "${YELLOW}⚠️ Encontrados erros nos logs do PostgreSQL${NC}"
fi

# Resumo final
echo ""
echo "📊 Resumo dos testes:"
echo "   • Containers: $(docker-compose ps --services | wc -l) serviços"
echo "   • API: http://localhost:8000"
echo "   • Nginx: http://localhost"
echo "   • Grafana: http://localhost:3000"
echo "   • Prometheus: http://localhost:9090"

echo ""
echo -e "${GREEN}🎉 Testes concluídos!${NC}"
echo ""
echo "💡 Para ver logs em tempo real: docker-compose logs -f"
echo "💡 Para parar o sistema: ./scripts/stop.sh"
echo "💡 Para fazer backup: ./scripts/backup.sh"
