import pandas as pd
from langchain_core.tools import tool
from typing import Dict, Any, List
import re
from datetime import datetime


def formatar_data_brasileira(data_str: str) -> str:
    """
    Converte data para formato brasileiro DD/MM/AAAA
    """
    if not data_str or data_str == "Não informado":
        return data_str
    
    try:
        # Tenta diferentes formatos de entrada
        if '-' in data_str:  # AAAA-MM-DD ou similar
            if len(data_str) == 10:  # AAAA-MM-DD
                data_obj = datetime.strptime(data_str, '%Y-%m-%d')
                return data_obj.strftime('%d/%m/%Y')
        
        # Se já está em formato brasileiro, retorna como está
        if '/' in data_str and len(data_str) == 10:
            return data_str
            
        return data_str
    except:
        return data_str


def tem_normativo_valido(normativo: str) -> bool:
    """
    Verifica se há normativo válido usando verificação simples
    """
    if not normativo:
        return False
    
    normativo_lower = str(normativo).lower().strip()
    return normativo_lower not in ["nao", "não", "n/a", "na", "", "sem normativo", "inexistente"]


@tool
def carregar_excel(file_path: str) -> Dict[str, Any]:
    """
    Carrega arquivo Excel e retorna informações básicas
    
    Args:
        file_path: Caminho para o arquivo Excel
        
    Returns:
        Dict com dados do Excel e informações básicas
    """
    try:
        df = pd.read_excel(file_path)
        return {
            "sucesso": True,
            "dados": df.to_dict('records'),
            "colunas": df.columns.tolist(),
            "total_linhas": len(df),
            "dataframe": df
        }
    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e),
            "dados": [],
            "colunas": [],
            "total_linhas": 0
        }


@tool
def agrupar_manifestacoes_por_cliente(dados: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Agrupa manifestações por cliente com lógica melhorada de identificação
    
    Args:
        dados: Lista de dicionários com dados das manifestações
        
    Returns:
        Dict com manifestações agrupadas por cliente
    """
    try:
        clientes_agrupados = {}
        cliente_atual = None
        
        for i, manifestacao in enumerate(dados):
            caso = manifestacao.get("Caso", "")
            
            # Se o caso está vazio ou é NaN, usar o cliente anterior
            if pd.isna(caso) or caso == "" or caso == "nan":
                if cliente_atual is not None:
                    caso = cliente_atual
                else:
                    # Se não há cliente anterior, tentar identificar por outros meios
                    proposta = manifestacao.get("Número das Propostas", "")
                    if proposta:
                        # Extrair parte base da proposta para identificar cliente
                        base_proposta = proposta.split('/')[0].strip() if '/' in str(proposta) else str(proposta)[:4]
                        caso = f"Cliente_Proposta_{base_proposta}"
                    else:
                        caso = f"Cliente_Linha_{i+1}"
            else:
                # Atualizar cliente atual se caso foi fornecido
                cliente_atual = caso
            
            # Limpar e normalizar o nome do cliente
            caso = str(caso).strip()
            
            if caso not in clientes_agrupados:
                clientes_agrupados[caso] = {
                    "cliente_id": caso,
                    "manifestacoes": [],
                    "normativos_encontrados": set(),
                    "tem_normativo_valido": False
                }
            
            # Adicionar manifestação ao cliente
            clientes_agrupados[caso]["manifestacoes"].append(manifestacao)
            
            # Verificar normativos
            normativo = manifestacao.get("Normativo Vigente", "")
            clientes_agrupados[caso]["normativos_encontrados"].add(normativo)
            
            # Verificar se tem normativo válido
            if tem_normativo_valido(normativo):
                clientes_agrupados[caso]["tem_normativo_valido"] = True
        
        # Converter sets para listas para serialização
        for cliente in clientes_agrupados.values():
            cliente["normativos_encontrados"] = list(cliente["normativos_encontrados"])
        
        print(f"📊 Agrupamento por cliente concluído:")
        for cliente_id, info in clientes_agrupados.items():
            print(f"   - {cliente_id}: {len(info['manifestacoes'])} manifestações")
        
        return {
            "sucesso": True,
            "clientes": clientes_agrupados
        }
        
    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e),
            "clientes": {}
        }


@tool
def consolidar_informacoes_cliente(manifestacoes_cliente: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Consolida informações de múltiplas manifestações de um cliente
    
    Args:
        manifestacoes_cliente: Lista de manifestações do mesmo cliente
        
    Returns:
        Dict com informações consolidadas do cliente
    """
    try:
        if not manifestacoes_cliente:
            return {"sucesso": False, "erro": "Nenhuma manifestação fornecida"}
        
        # Usar primeira manifestação como base
        base = manifestacoes_cliente[0]
        
        # Consolidar informações
        info_consolidada = {
            "caso": base.get("Caso", "Não informado"),
            
            # Propostas e títulos - contar únicos, não somar totais
            "quantidade_propostas_total": len(set([
                str(m.get("Número das Propostas", "")) 
                for m in manifestacoes_cliente if m.get("Número das Propostas")
            ])),
            "quantidade_titulos_total": sum([
                int(float(str(m.get("Quantidade de Títulos Totais", 1)).replace(',', '.') or 1)) 
                for m in manifestacoes_cliente
            ]),
            
            # Números das propostas - concatenar
            "numeros_propostas": ", ".join([
                str(m.get("Número das Propostas", "")) 
                for m in manifestacoes_cliente if m.get("Número das Propostas")
            ]),
            
            # Valores - somar
            "valor_total_pago": sum([
                float(str(m.get("Valor pago pelo título ", "0")).replace('R$', '').replace(',', '.').replace(' ', '') or 0)
                for m in manifestacoes_cliente
            ]),
            
            # Resgates - somar
            "resgate_total": sum([
                float(str(m.get("Resgate", "0")).replace('R$', '').replace(',', '.').replace(' ', '') or 0)
                for m in manifestacoes_cliente
            ]),
            
            # Usar informações da primeira manifestação para campos únicos
            "inicio_vigencia": base.get("Início de vigência", "Não informado"),
            "canal_contratacao": base.get("Canal de contratação", "Não informado"),
            "data_operacao": formatar_data_brasileira(base.get("Data do Resgate/Estorno/Paralisação do Débito", "Não informado")),
            "canal_operacao": base.get("Canal do Resgate/Estorno/Paralisação do Débito", "Não informado"),
            
            # Status e normativos - coletar únicos
            "status_titulos": list(set([
                str(m.get("Status do título ", "")) 
                for m in manifestacoes_cliente if m.get("Status do título ")
            ])),
            "normativos_vigentes": list(set([
                str(m.get("Normativo Vigente", "")) 
                for m in manifestacoes_cliente if m.get("Normativo Vigente")
            ]))
        }
        
        # Formatação final com vírgula brasileira
        info_consolidada.update({
            "quantidade_propostas": str(info_consolidada["quantidade_propostas_total"]),
            "numero_propostas": info_consolidada["numeros_propostas"],
            "quantidade_titulos": str(info_consolidada["quantidade_titulos_total"]),
            "valor_pago": f"R$ {info_consolidada['valor_total_pago']:.2f}".replace('.', ','),
            "resgate": f"R$ {info_consolidada['resgate_total']:.2f}".replace('.', ','),
            "status_titulo": ", ".join(info_consolidada["status_titulos"]),
            "normativo_vigente": ", ".join(info_consolidada["normativos_vigentes"]),
            "estorno": "Consolidado",
            "paralisacao_debito": "Consolidado"
        })
        
        return {
            "sucesso": True,
            "informacoes_consolidadas": info_consolidada
        }
        
    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e),
            "informacoes_consolidadas": {}
        }


@tool
def verificar_normativo_valido(normativo: str) -> Dict[str, Any]:
    """
    Verifica se o normativo é válido (diferente de "nao")
    
    Args:
        normativo: String do normativo a ser verificado
        
    Returns:
        Dict indicando se o normativo é válido
    """
    try:
        if not tem_normativo_valido(normativo):
            return {
                "valido": False,
                "normativo": normativo,
                "motivo": "Normativo não especificado ou inválido"
            }
        
        return {
            "valido": True,
            "normativo": normativo,
            "motivo": "Normativo válido encontrado"
        }
        
    except Exception as e:
        return {
            "valido": False,
            "normativo": normativo,
            "motivo": f"Erro ao verificar normativo: {str(e)}"
        }


def limpar_dados_excel(df: pd.DataFrame) -> pd.DataFrame:
    """
    Limpa e prepara o DataFrame do Excel
    
    Args:
        df: DataFrame original
        
    Returns:
        DataFrame limpo
    """
    try:
        # Remove linhas completamente vazias
        df_limpo = df.dropna(how='all')
        
        # Preenche valores NaN com string vazia
        df_limpo = df_limpo.fillna("")
        
        # Remove espaços extras dos nomes das colunas
        df_limpo.columns = df_limpo.columns.str.strip()
        
        return df_limpo
        
    except Exception as e:
        print(f"Erro ao limpar dados: {str(e)}")
        return df


def expandir_respostas_por_manifestacao(df_original: pd.DataFrame, respostas_por_cliente: Dict[str, str]) -> pd.DataFrame:
    """
    Expande as respostas geradas por cliente para cada manifestação individual
    com lógica melhorada para associar respostas
    
    Args:
        df_original: DataFrame original com todas as manifestações
        respostas_por_cliente: Dict com caso -> resposta
        
    Returns:
        DataFrame com resposta para cada manifestação
    """
    try:
        df_com_resposta = df_original.copy()
        
        # Aplicar a mesma lógica de identificação usada no agrupamento
        cliente_atual = None
        casos_normalizados = []
        
        for i, row in df_com_resposta.iterrows():
            caso = row.get("Caso", "")
            
            # Se o caso está vazio ou é NaN, usar o cliente anterior
            if pd.isna(caso) or caso == "" or str(caso).lower() == "nan":
                if cliente_atual is not None:
                    caso = cliente_atual
                else:
                    # Se não há cliente anterior, tentar identificar por outros meios
                    proposta = row.get("Número das Propostas", "")
                    if proposta:
                        # Extrair parte base da proposta para identificar cliente
                        base_proposta = proposta.split('/')[0].strip() if '/' in str(proposta) else str(proposta)[:4]
                        caso = f"Cliente_Proposta_{base_proposta}"
                    else:
                        caso = f"Cliente_Linha_{i+1}"
            else:
                # Atualizar cliente atual se caso foi fornecido
                cliente_atual = caso
            
            casos_normalizados.append(str(caso).strip())
        
        # Adicionar coluna temporária com casos normalizados
        df_com_resposta["_caso_normalizado"] = casos_normalizados
        
        # Mapear respostas usando casos normalizados
        df_com_resposta["Resposta"] = df_com_resposta["_caso_normalizado"].map(respostas_por_cliente)
        
        # Preencher respostas não encontradas
        df_com_resposta["Resposta"] = df_com_resposta["Resposta"].fillna("Resposta não gerada para este cliente")
        
        # Remover coluna temporária
        df_com_resposta = df_com_resposta.drop("_caso_normalizado", axis=1)
        
        print(f"✅ Respostas expandidas para {len(df_com_resposta)} manifestações")
        
        return df_com_resposta
        
    except Exception as e:
        print(f"Erro ao expandir respostas: {str(e)}")
        df_original["Resposta"] = "Erro ao gerar resposta"
        return df_original