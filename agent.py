import streamlit as st
import pandas as pd
from io import BytesIO
from uuid import uuid4
from graph import processar_excel_pega

AGENT_NAME = "agente_PEGA"


# ================================
# ✅ ESTADO DO CHAT
# ================================
def initialize_chat_state():
    """Inicializa os estados necessários no session_state"""
    if f"{AGENT_NAME}_chat_history" not in st.session_state:
        st.session_state[f"{AGENT_NAME}_chat_history"] = []
    if f"{AGENT_NAME}_thread_id" not in st.session_state:
        st.session_state[f"{AGENT_NAME}_thread_id"] = str(uuid4())
    if "response_id" not in st.session_state:
        st.session_state['response_id'] = str(uuid4())


def reset_chat_state():
    """Reseta o estado do chat"""
    st.session_state[f"{AGENT_NAME}_chat_history"] = []
    st.session_state[f"{AGENT_NAME}_thread_id"] = str(uuid4())
    st.session_state['response_id'] = str(uuid4())


# ================================
# ✅ ESTADO DE DADOS PROCESSADOS
# ================================
if "processed_data" not in st.session_state:
    st.session_state["processed_data"] = None


# ================================
# ✅ INTERFACE PRINCIPAL
# ================================
def build_page(is_authenticated: bool):
    if is_authenticated:

        st.set_page_config(page_title="Agente PEGA", layout="wide")

        st.title("📊 Agente PEGA")

        st.markdown("Faça o upload de um arquivo Excel para processar.")

        # Upload do arquivo
        uploaded_file = st.file_uploader(
            "Selecione o arquivo Excel:",
            type=["xlsx"]
        )

        if uploaded_file is not None:
            try:
                df_original = pd.read_excel(uploaded_file)
                st.success("Arquivo carregado com sucesso ✅")

                st.dataframe(df_original.head())

                # Botão de processamento
                if st.button("🚀 Processar", type="primary"):
                    with st.spinner("Processando..."):
                        try:
                            df_processado = processar_excel_pega(df_original)

                            st.session_state["processed_data"] = df_processado

                            st.success("✅ Processamento concluído!")

                        except Exception as e:
                            st.error(f"❌ Erro no processamento: {str(e)}")

            except Exception as e:
                st.error(f"Erro ao ler arquivo: {str(e)}")

        # ================================
        # ✅ RESULTADO
        # ================================
        if st.session_state["processed_data"] is not None:

            df_resultado = st.session_state["processed_data"]

            st.subheader("📄 Resultado")
            st.dataframe(df_resultado)

            # Download
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df_resultado.to_excel(writer, index=False, sheet_name='Resultado')

            st.download_button(
                label="⬇️ Baixar Resultado",
                data=output.getvalue(),
                file_name=f"resultado_pega_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            # Limpar
            if st.button("🧹 Limpar"):
                reset_chat_state()
                st.session_state["processed_data"] = None
                st.rerun()

    else:
        st.error("🔒 Por favor, faça login para acessar a aplicação")

initialize_chat_state()

is_authenticated = True

build_page(is_authenticated)