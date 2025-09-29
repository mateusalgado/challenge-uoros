#!/usr/bin/env python3
"""
Script to run all SDTI dashboards
"""

import subprocess
import time
import sys
import os
from pathlib import Path

def run_dashboard(script_path, port, name):
    """Runs a dashboard on a specific port."""
    try:
        print(f"🚀 Starting {name} on port {port}...")
        
        # Change to correct directory
        os.chdir(Path(__file__).parent)
        
        # Run streamlit
        process = subprocess.Popen([
            'streamlit', 'run', script_path,
            '--server.port', str(port),
            '--server.address', '0.0.0.0',
            '--server.headless', 'true'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        time.sleep(2)  # Wait for initialization
        
        if process.poll() is None:
            print(f"✅ {name} running at http://localhost:{port}")
            return process
        else:
            print(f"❌ Failed to start {name}")
            return None
            
    except Exception as e:
        print(f"❌ Error starting {name}: {e}")
        return None

def main():
    """Main function."""
    print("🎛️ SDTI Dashboards - Starting...")
    print("=" * 50)
    
    # Dashboards to run
    dashboards = [
        ("../dashboards/core_frontend.py", 8501, "Core Management"),
        ("../dashboards/udm_dashboard.py", 8502, "UDM Analysis"),
        ("../dashboards/dashboard_with_db.py", 8503, "Dashboard with DB"),
        ("../dashboards/dashboard_simples.py", 8504, "Dashboard Simples"),
    ]
    
    processes = []
    
    # Iniciar todos os dashboards
    for script, port, name in dashboards:
        process = run_dashboard(script, port, name)
        if process:
            processes.append((process, name, port))
    
    if not processes:
        print("❌ Nenhum dashboard foi iniciado com sucesso!")
        return
    
    print(f"\n🎉 {len(processes)} dashboards iniciados com sucesso!")
    print("\n🌐 URLs disponíveis:")
    for _, name, port in processes:
        print(f"  📊 {name}: http://localhost:{port}")
    
    print("\n⏹️  Pressione Ctrl+C para parar todos os dashboards")
    
    try:
        # Manter rodando
        while True:
            time.sleep(1)
            
            # Verificar se algum processo parou
            for process, name, port in processes[:]:
                if process.poll() is not None:
                    print(f"⚠️ {name} parou inesperadamente")
                    processes.remove((process, name, port))
            
            if not processes:
                print("❌ Todos os dashboards pararam!")
                break
                
    except KeyboardInterrupt:
        print("\n🛑 Parando todos os dashboards...")
        
        for process, name, port in processes:
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"✅ {name} parado")
            except:
                try:
                    process.kill()
                    print(f"🔪 {name} forçado a parar")
                except:
                    print(f"❌ Erro ao parar {name}")

if __name__ == "__main__":
    main()
