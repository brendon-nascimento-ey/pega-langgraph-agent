from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from nodes import (
    State,
    extrair_e_separar_clientes,
    gerar_respostas_por_regra_negocio,
    formatar_saida_final,
    deve_continuar_processamento,
    verificar_respostas_geradas
)
import pandas as pd
from tools import limpar_dados_excel
from typing import List, Dict, Any


def criar_grafo_pega():
    """
    Cria e configura o grafo LangGraph simplificado com apenas 3 nós essenciais
    """
    # Criar o grafo
    workflow = StateGraph(State)
    
    # Adicionar apenas 3 nós essenciais
    workflow.add_node("extrair_clientes", extrair_e_separar_clientes)
    workflow.add_node("gerar_respostas", gerar_respostas_por_regra_negocio)
    workflow.add_node("formatar_saida", formatar_saida_final)
    
    # Definir fluxo linear simples
    workflow.add_edge(START, "extrair_clientes")
    
    # Roteamento condicional após extração
    workflow.add_conditional_edges(
        "extrair_clientes",
        deve_continuar_processamento,
        {
            "gerar_respostas": "gerar_respostas",
            "fim": END
        }
    )
    
    # Roteamento condicional após geração de respostas
    workflow.add_conditional_edges(
        "gerar_respostas",
        verificar_respostas_geradas,
        {
            "formatar_saida": "formatar_saida",
            "fim": END
        }
    )
    
    workflow.add_edge("formatar_saida", END)
    
    # Configurar memória
    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    
    return app


def processar_excel_pega(df: pd.DataFrame) -> pd.DataFrame:
    """
    Função principal para processar o Excel das manifestações PEGA com LangGraph simplificado
    
    Args:
        df: DataFrame com dados do Excel
        
    Returns:
        DataFrame com coluna "Resposta" adicionada
    """
    try:
        print("🚀 Iniciando processamento com LangGraph simplificado...")
        
        # Limpar dados
        df_limpo = limpar_dados_excel(df)
        dados_excel = df_limpo.to_dict('records')
        
        # Criar grafo simplificado
        app = criar_grafo_pega()
        
        # Estado inicial simplificado
        estado_inicial = {
            "dados_excel": dados_excel,
            "clientes_processados": {},
            "respostas_por_cliente": {},
            "dataframe_final": {}
        }
        
        print(f"📊 Processando {len(dados_excel)} manifestações com 3 nós...")
        
        # Executar grafo
        config = {"configurable": {"thread_id": "pega_processing_simples"}}
        resultado_final = None
        
        for estado in app.stream(estado_inicial, config):
            resultado_final = estado
            print(f"   🔄 Executando: {list(estado.keys())}")
        
        # Extrair resultado final
        if resultado_final and "formatar_saida" in resultado_final:
            ultimo_estado = resultado_final["formatar_saida"]
            dataframe_final = ultimo_estado["dataframe_final"]
            
            if "erro" in dataframe_final:
                print(f"❌ Erro no processamento: {dataframe_final['erro']}")
                df["Resposta"] = f"Erro: {dataframe_final['erro']}"
                return df
            
            # Reconstruir DataFrame
            df_final = pd.DataFrame(dataframe_final["dados"])
            
        else:
            print("❌ Erro: resultado final não encontrado")
            df["Resposta"] = "Erro: processamento incompleto"
            return df
        
        print("✅ Processamento LangGraph simplificado concluído!")
        return df_final
        
    except Exception as e:
        print(f"❌ Erro durante processamento LangGraph: {str(e)}")
        df["Resposta"] = f"Erro no processamento: {str(e)}"
        return df