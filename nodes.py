from typing import Dict, Any, TypedDict, List
import pandas as pd
from langchain_openai import AzureChatOpenAI
from tools import (
    agrupar_manifestacoes_por_cliente,
    consolidar_informacoes_cliente,
    verificar_normativo_valido,
    expandir_respostas_por_manifestacao
)
from prompts import PROMPT_RESPOSTA_COM_NORMATIVO, PROMPT_RESPOSTA_SEM_NORMATIVO
from config import llm


# Estado simplificado do grafo
class State(TypedDict):
    dados_excel: List[Dict[str, Any]]
    clientes_processados: Dict[str, Dict[str, Any]]
    respostas_por_cliente: Dict[str, str]
    dataframe_final: Dict[str, Any]


def extrair_e_separar_clientes(state: State) -> State:
    """
    Nó 1: Extrai informações e separa manifestações por cliente
    """
    print("� Extraindo informações e separando por cliente...")
    
    # Agrupar manifestações por cliente
    resultado_agrupamento = agrupar_manifestacoes_por_cliente.invoke({
        "dados": state["dados_excel"]
    })
    
    if not resultado_agrupamento["sucesso"]:
        return {
            **state,
            "clientes_processados": {},
            "respostas_por_cliente": {"erro": f"Erro no agrupamento: {resultado_agrupamento['erro']}"}
        }
    
    clientes = resultado_agrupamento["clientes"]
    clientes_processados = {}
    
    print(f"📊 Encontrados {len(clientes)} clientes")
    
    # Para cada cliente, consolidar informações
    for cliente_id, cliente_info in clientes.items():
        try:
            # Consolidar informações do cliente
            resultado_consolidacao = consolidar_informacoes_cliente.invoke({
                "manifestacoes_cliente": cliente_info["manifestacoes"]
            })
            
            if resultado_consolidacao["sucesso"]:
                info_consolidada = resultado_consolidacao["informacoes_consolidadas"]
                tem_normativo = cliente_info.get("tem_normativo_valido", False)
                
                clientes_processados[cliente_id] = {
                    "info_consolidada": info_consolidada,
                    "tem_normativo": tem_normativo
                }
                
                print(f"   ✅ Cliente {cliente_id} processado")
            else:
                print(f"   ❌ Erro ao consolidar cliente {cliente_id}")
                
        except Exception as e:
            print(f"   ❌ Erro ao processar cliente {cliente_id}: {str(e)}")
    
    return {
        **state,
        "clientes_processados": clientes_processados
    }


def gerar_respostas_por_regra_negocio(state: State) -> State:
    """
    Nó 2: Gera respostas baseado na regra de negócio (com/sem normativo)
    """
    
    respostas_por_cliente = {}
    erros_conexao = []
    
    print("🤖 Iniciando geração de respostas...")
    
    # Verificar se LLM está disponível
    if llm is None:
        print("⚠️  LLM não configurado - usando respostas de fallback")
        
        for cliente_id, dados_cliente in state["clientes_processados"].items():
            info_consolidada = dados_cliente["info_consolidada"]
            tem_normativo = dados_cliente["tem_normativo"]
            
            # Gerar resposta de fallback estruturada
            resposta_fallback = gerar_resposta_fallback(info_consolidada, tem_normativo)
            respostas_por_cliente[cliente_id] = resposta_fallback
            print(f"   🔄 Cliente {cliente_id}: resposta de fallback gerada")
    
    else:
        # Tentar usar LLM normal
        for cliente_id, dados_cliente in state["clientes_processados"].items():
            try:
                info_consolidada = dados_cliente["info_consolidada"]
                tem_normativo = dados_cliente["tem_normativo"]
                
                # Aplicar regra de negócio: escolher template baseado no normativo
                if tem_normativo:
                    prompt_formatado = PROMPT_RESPOSTA_COM_NORMATIVO.format(**info_consolidada)
                    tipo_resposta = "com normativo"
                else:
                    prompt_formatado = PROMPT_RESPOSTA_SEM_NORMATIVO.format(**info_consolidada)
                    tipo_resposta = "sem normativo"
                
                print(f"   🔄 Gerando resposta para {cliente_id} ({tipo_resposta})...")
                
                # Tentar gerar resposta com retry
                try:
                    resposta = llm.invoke(prompt_formatado)
                    respostas_por_cliente[cliente_id] = resposta.content
                    print(f"   ✅ Cliente {cliente_id}: resposta gerada com sucesso")
                    
                except Exception as connection_error:
                    erro_msg = str(connection_error)
                    print(f"   ❌ Erro de conexão para {cliente_id}: {erro_msg}")
                    erros_conexao.append(f"{cliente_id}: {erro_msg}")
                    
                    # Resposta de fallback para problemas de conexão
                    resposta_fallback = gerar_resposta_fallback(info_consolidada, tem_normativo, erro_msg)
                    respostas_por_cliente[cliente_id] = resposta_fallback
                    print(f"   🔄 Resposta de fallback aplicada para {cliente_id}")
                
            except Exception as e:
                erro_geral = str(e)
                print(f"   ❌ Erro geral ao processar cliente {cliente_id}: {erro_geral}")
                resposta_fallback = gerar_resposta_fallback(dados_cliente["info_consolidada"], dados_cliente["tem_normativo"], erro_geral)
                respostas_por_cliente[cliente_id] = resposta_fallback
    
    total_respostas = len(respostas_por_cliente)
    total_erros = len(erros_conexao)
    
    print(f"🎯 Geração de respostas concluída:")
    print(f"   - Total de clientes: {len(state['clientes_processados'])}")
    print(f"   - Respostas geradas: {total_respostas}")
    print(f"   - Erros de conexão: {total_erros}")
    
    if erros_conexao:
        print("⚠️  Erros de conexão detectados:")
        for erro in erros_conexao[:3]:  # Mostrar apenas os primeiros 3
            print(f"   - {erro}")
        if len(erros_conexao) > 3:
            print(f"   - ... e mais {len(erros_conexao) - 3} erros")
    
    return {
        **state,
        "respostas_por_cliente": respostas_por_cliente
    }


def gerar_resposta_fallback(info_consolidada: dict, tem_normativo: bool, erro_msg: str = None) -> str:
    """
    Gera uma resposta de fallback estruturada quando a IA não está disponível
    """
    
    caso = info_consolidada.get('caso', 'Cliente')
    propostas = info_consolidada.get('numero_propostas', 'Não informado')
    valor_pago = info_consolidada.get('valor_pago', 'Não informado')
    resgate = info_consolidada.get('resgate', 'Não informado')
    inicio_vigencia = info_consolidada.get('inicio_vigencia', 'Não informado')
    
    if tem_normativo:
        normativo = info_consolidada.get('normativo_vigente', 'Normativo aplicável')
        resposta = f"""
Prezado(a) {caso},

Em atenção à sua manifestação sobre os produtos PEGA, informamos:

INFORMAÇÕES DA MANIFESTAÇÃO:
• Propostas: {propostas}
• Valor pago: {valor_pago}
• Resgate disponível: {resgate}
• Início de vigência: {inicio_vigencia}

POSICIONAMENTO:
Com base no normativo vigente ({normativo}), sua solicitação está sendo analisada conforme as regras contratuais estabelecidas.

PRÓXIMOS PASSOS:
• Nossa equipe realizará análise detalhada do seu caso
• Retornaremos com posicionamento específico em até 5 dias úteis
• Caso necessário, solicitaremos documentação adicional

Para dúvidas, entre em contato através dos nossos canais oficiais.

Atenciosamente,
Equipe PEGA
        """.strip()
    else:
        resposta = f"""
Prezado(a) {caso},

Em atenção à sua manifestação sobre os produtos PEGA, informamos:

INFORMAÇÕES DA MANIFESTAÇÃO:
• Propostas: {propostas}
• Valor pago: {valor_pago}
• Resgate disponível: {resgate}
• Início de vigência: {inicio_vigencia}

POSICIONAMENTO:
Sua solicitação está em análise. Como não identificamos normativo específico aplicável, realizaremos avaliação individualizada do caso.

PRÓXIMOS PASSOS:
• Análise detalhada será realizada por nossa equipe especializada
• Retorno com posicionamento em até 7 dias úteis
• Eventualmente, poderemos solicitar documentação complementar

Para esclarecimentos adicionais, utilize nossos canais de atendimento.

Atenciosamente,
Equipe PEGA
        """.strip()
    
    if erro_msg:
        resposta += f"\n\n[Nota técnica: Resposta gerada automaticamente devido a: {erro_msg[:100]}...]"
    
    return resposta


def formatar_saida_final(state: State) -> State:
    """
    Nó 3: Formata a saída final expandindo respostas para todas as manifestações
    """
    print("📋 Formatando saída final...")
    
    try:
        # Converter dados_excel de volta para DataFrame
        df_original = pd.DataFrame(state["dados_excel"])
        
        # Expandir respostas para manifestações individuais
        df_final = expandir_respostas_por_manifestacao(df_original, state["respostas_por_cliente"])
        
        # Converter para dict para armazenar no state
        dataframe_final = {
            "dados": df_final.to_dict('records'),
            "colunas": df_final.columns.tolist(),
            "total_linhas": len(df_final)
        }
        
        print(f"✅ Saída formatada: {len(df_final)} manifestações com respostas")
        
        return {
            **state,
            "dataframe_final": dataframe_final
        }
        
    except Exception as e:
        print(f"❌ Erro ao formatar saída: {str(e)}")
        return {
            **state,
            "dataframe_final": {"erro": str(e)}
        }


# Função para verificar se o processamento deve continuar
def deve_continuar_processamento(state: State) -> str:
    """Determina o próximo nó do workflow"""
    if not state["clientes_processados"]:
        return "fim"  # Se não há clientes processados, terminar
    return "gerar_respostas"


def verificar_respostas_geradas(state: State) -> str:
    """Verifica se as respostas foram geradas e decide o próximo passo"""
    if not state["respostas_por_cliente"]:
        return "fim"  # Se não há respostas, terminar
    return "formatar_saida"