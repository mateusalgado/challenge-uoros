#!/bin/bash
# Script de teste do SDTI em modo produção
# Testa todas as funcionalidades da API

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🧪 Testando SDTI - Software-Defined Tax Intelligence (Modo Produção)${NC}"
echo ""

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

# Função para testar endpoint com dados
test_endpoint_data() {
    local url="$1"
    local name="$2"
    
    echo -n "🔍 Testando $name... "
    
    if response=$(curl -s "$url" 2>/dev/null); then
        if echo "$response" | grep -q "data\|message\|status\|connectors\|trr\|Sincronização\|iniciada"; then
            echo -e "${GREEN}✅ OK${NC}"
            return 0
        else
            echo -e "${RED}❌ Falhou (dados inválidos)${NC}"
            return 1
        fi
    else
        echo -e "${RED}❌ Falhou (conexão)${NC}"
        return 1
    fi
}

# Verificar se o servidor está rodando
echo -e "${BLUE}📡 Verificando servidor...${NC}"
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo -e "${RED}❌ Servidor não está rodando. Execute ./scripts/start_production.sh primeiro.${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Servidor está rodando${NC}"
echo ""

# Testar endpoints básicos
echo -e "${BLUE}🌐 Testando endpoints básicos...${NC}"
test_endpoint "http://localhost:8000/" "API Root"
test_endpoint "http://localhost:8000/health" "Health Check"
test_endpoint "http://localhost:8000/docs" "Documentação Swagger"
test_endpoint "http://localhost:8000/redoc" "Documentação ReDoc"
echo ""

# Testar endpoints de dados
echo -e "${BLUE}📊 Testando endpoints de dados...${NC}"
test_endpoint_data "http://localhost:8000/connectors" "Lista de Conectores"
test_endpoint_data "http://localhost:8000/data/unified?limit=5" "Dados Unificados"
test_endpoint_data "http://localhost:8000/metrics/trr?start_date=2024-01-01&end_date=2024-12-31" "Tax Risk Ratio"
echo ""

# Testar sincronização
echo -e "${BLUE}🔄 Testando sincronização...${NC}"
test_endpoint_data "http://localhost:8000/sync" "Sincronização de Sistemas"
echo ""

# Testar GraphQL
echo -e "${BLUE}🔍 Testando GraphQL...${NC}"
echo -n "🔍 Testando GraphQL... "
if curl -s -X POST http://localhost:8000/graphql \
    -H "Content-Type: application/json" \
    -d '{"query": "{ __schema { types { name } } }"}' \
    | grep -q "data"; then
    echo -e "${GREEN}✅ OK${NC}"
else
    echo -e "${RED}❌ Falhou${NC}"
fi
echo ""

# Mostrar dados de exemplo
echo -e "${BLUE}📋 Dados de exemplo:${NC}"
echo ""
echo -e "${YELLOW}📊 Conectores disponíveis:${NC}"
curl -s http://localhost:8000/connectors | python3 -c "
import json, sys
data = json.load(sys.stdin)
for conn in data['connectors']:
    status = '✅' if conn['connected'] else '❌'
    print(f'   {status} {conn[\"name\"]} ({conn[\"type\"]})')
"

echo ""
echo -e "${YELLOW}📈 Tax Risk Ratio:${NC}"
curl -s "http://localhost:8000/metrics/trr?start_date=2024-01-01&end_date=2024-12-31" | python3 -c "
import json, sys
data = json.load(sys.stdin)
print(f'   TRR: {data[\"trr\"]:.4f}')
print(f'   Status: {data[\"alert\"][\"risk_level\"]}')
print(f'   Mensagem: {data[\"alert\"][\"message\"]}')
"

echo ""
echo -e "${YELLOW}📊 Dados unificados (primeiros 3 registros):${NC}"
curl -s "http://localhost:8000/data/unified?limit=3" | python3 -c "
import json, sys
data = json.load(sys.stdin)
print(f'   Total de registros: {data[\"count\"]}')
for i, record in enumerate(data['data'][:3]):
    print(f'   {i+1}. {record[\"description\"]} - {record[\"amount\"]} ({record[\"source_system\"]})')
"

echo ""
echo -e "${GREEN}🎉 Todos os testes concluídos com sucesso!${NC}"
echo ""
echo -e "${BLUE}📊 Resumo dos serviços:${NC}"
echo "   • API: http://localhost:8000"
echo "   • Documentação: http://localhost:8000/docs"
echo "   • GraphQL: http://localhost:8000/graphql"
echo "   • Health Check: http://localhost:8000/health"
echo ""
echo -e "${BLUE}💡 Comandos úteis:${NC}"
echo "   • Parar servidor: pkill -f uvicorn"
echo "   • Ver logs: tail -f logs/sdti.log"
echo "   • Reiniciar: ./scripts/start_production.sh"
