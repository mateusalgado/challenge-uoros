#!/usr/bin/env python3
"""
Demonstração completa do SDTI
Mostra como usar o sistema completo com dados locais
"""

import sys
import os
import pandas as pd
from datetime import datetime, timedelta

# Adicionar src ao path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.core.orchestrator import SDTIOrchestrator
from src.utils.config import load_config
from src.utils.logger import setup_logging

def demo_completo():
    """Demonstração completa do SDTI."""
    
    print("🚀 SDTI - Software-Defined Tax Intelligence")
    print("=" * 50)
    
    # Configurar logging
    setup_logging()
    
    # Carregar configurações
    print("\n📋 Carregando configurações...")
    config = load_config()
    print("✅ Configurações carregadas")
    
    # Inicializar orquestrador
    print("\n🔧 Inicializando orquestrador...")
    orchestrator = SDTIOrchestrator(config)
    print("✅ Orquestrador inicializado")
    
    # Conectar sistemas
    print("\n🔌 Conectando sistemas...")
    connection_results = orchestrator.connect_all()
    
    connected_count = sum(1 for success in connection_results.values() if success)
    print(f"✅ {connected_count}/{len(connection_results)} sistemas conectados")
    
    for name, success in connection_results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {name}")
    
    if connected_count == 0:
        print("❌ Nenhum sistema conectado. Verifique as configurações.")
        return
    
    # Sincronizar dados
    print("\n📊 Sincronizando dados...")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    query_params = {
        "start_date": start_date,
        "end_date": end_date
    }
    
    system_data = orchestrator.sync_all_systems(query_params)
    
    print("📈 Resultados da sincronização:")
    total_records = 0
    for system, df in system_data.items():
        record_count = len(df)
        total_records += record_count
        print(f"  {system}: {record_count} registros")
    
    print(f"✅ Total: {total_records} registros sincronizados")
    
    # Obter dados unificados
    print("\n🔄 Obtendo dados unificados...")
    unified_data = orchestrator.get_unified_data(query_params)
    
    if not unified_data.empty:
        print(f"✅ Dados unificados: {len(unified_data)} registros")
        print(f"📊 Sistemas: {', '.join(unified_data['source_system'].unique())}")
        print(f"💰 Valor total: €{unified_data['amount'].sum():,.2f}")
        print(f"📅 Período: {unified_data['date'].min()} a {unified_data['date'].max()}")
    else:
        print("⚠️  Nenhum dado unificado encontrado")
    
    # Calcular TRR
    print("\n📊 Calculando Tax Risk Ratio...")
    trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
    alert = orchestrator.check_tax_risk_alert(start_date, end_date)
    
    print(f"📈 TRR: {trr:.4f}")
    print(f"🚨 Alerta: {alert['message']}")
    print(f"⚠️  Nível de risco: {alert['risk_level']}")
    
    # Mostrar estatísticas
    if not unified_data.empty:
        print("\n📊 Estatísticas dos Dados:")
        print(f"  📈 Valor médio por transação: €{unified_data['amount'].mean():,.2f}")
        print(f"  📊 Maior transação: €{unified_data['amount'].max():,.2f}")
        print(f"  📉 Menor transação: €{unified_data['amount'].min():,.2f}")
        
        if 'type' in unified_data.columns:
            types = [str(t) for t in unified_data['type'].unique() if pd.notna(t)]
            print(f"  🏷️  Tipos de transação: {', '.join(types)}")
        
        # Análise por sistema
        print("\n🔍 Análise por Sistema:")
        system_analysis = unified_data.groupby('source_system').agg({
            'amount': ['sum', 'count', 'mean'],
            'id': 'count'
        }).round(2)
        
        for system in system_analysis.index:
            total = system_analysis.loc[system, ('amount', 'sum')]
            count = system_analysis.loc[system, ('amount', 'count')]
            mean = system_analysis.loc[system, ('amount', 'mean')]
            print(f"  {system}: €{total:,.2f} total, {count} transações, €{mean:,.2f} média")
    
    # Status dos conectores
    print("\n🔌 Status dos Conectores:")
    status = orchestrator.get_connector_status()
    for name, info in status.items():
        connected = "✅" if info['connected'] else "❌"
        last_sync = info['last_sync'] or "Nunca"
        print(f"  {connected} {name}: {info['info'].get('type', 'unknown')} - Última sync: {last_sync}")
    
    # Exportar dados
    print("\n💾 Exportando dados...")
    if not unified_data.empty:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"sdti_export_{timestamp}.csv"
        unified_data.to_csv(filename, index=False)
        print(f"✅ Dados exportados para: {filename}")
    
    # Desconectar sistemas
    print("\n🔌 Desconectando sistemas...")
    disconnect_results = orchestrator.disconnect_all()
    
    disconnected_count = sum(1 for success in disconnect_results.values() if success)
    print(f"✅ {disconnected_count}/{len(disconnect_results)} sistemas desconectados")
    
    print("\n🎉 Demonstração concluída!")
    print("\n📊 Para visualizar os dados no dashboard:")
    print("   python run_dashboard.py")
    print("   Acesse: http://localhost:8501")
    
    print("\n🔧 Para usar comandos individuais:")
    print("   python -m src.main sync --days 30")
    print("   python -m src.main trr --days 30")
    print("   python -m src.main test-connectors")

if __name__ == "__main__":
    demo_completo()
