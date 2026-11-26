"""Chat em português para consultar o inventário de GPUs com IBM Granite."""

import json
import os
from pathlib import Path
import sqlite3

import streamlit as st
from dotenv import load_dotenv
from ibm_watsonx_ai import Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from streamlit.errors import StreamlitSecretNotFoundError

from consulta_sqlite import BANCO, consultar
from entrada_sqlite import criar_banco


load_dotenv(Path(__file__).with_name(".env"))

VARIAVEIS_WATSONX = (
    "WATSONX_URL",
    "WATSONX_PROJECT_ID",
    "WATSONX_API_KEY",
    "WATSONX_MODEL_ID",
)

SQL_INVENTARIO = """
SELECT modelo, quantidade, memoria_gb
FROM gpus
ORDER BY modelo
"""

INSTRUCOES = """
Você é um assistente de IA com IBM Granite. Sua função é ajudar a consultar
um inventário simulado de GPUs.

Responda à última mensagem do usuário em português brasileiro. Entenda
abreviações, erros de digitação e formas diferentes de pedir a mesma coisa.
Use o histórico recente para entender referências como "e a H100?".

Use o inventário desta mensagem de sistema como fonte dos dados.
Cada registro representa um modelo. A quantidade indica unidades disponíveis
na simulação. A memória é em GB por unidade. Para perguntas sobre totais,
use os valores de total_modelos e total_unidades fornecidos no contexto.

Você pode listar, filtrar e comparar os registros conforme a pergunta.
Se faltar um critério que mude a resposta, faça uma pergunta curta para
esclarecer. Se um dado não estiver disponível, explique qual informação
falta. Não invente especificações, preços ou disponibilidade futura.

Se perguntarem quem você é ou o que você faz, apresente-se naturalmente.
Comece pela resposta direta e use listas quando facilitarem a leitura.
"""


def obter_config(nome):
    """Lê a configuração do ambiente local ou dos Secrets do Streamlit."""
    valor = os.getenv(nome)
    if valor:
        return valor

    try:
        return str(st.secrets[nome])
    except (KeyError, StreamlitSecretNotFoundError):
        return ""


@st.cache_resource
def criar_modelo():
    """Inicializa o cliente watsonx.ai com as configurações locais."""
    return ModelInference(
        model_id=obter_config("WATSONX_MODEL_ID"),
        credentials=Credentials(
            url=obter_config("WATSONX_URL"),
            api_key=obter_config("WATSONX_API_KEY"),
        ),
        project_id=obter_config("WATSONX_PROJECT_ID"),
    )


def carregar_inventario():
    """Lê os registros atuais e calcula os totais que acompanham a tabela."""
    gpus = consultar(SQL_INVENTARIO)
    return {
        "gpus": gpus,
        "total_modelos": len(gpus),
        "total_unidades": sum(gpu["quantidade"] for gpu in gpus),
    }


def responder(mensagens, inventario):
    """Pede ao Granite uma resposta baseada nos dados e na conversa."""
    dados = json.dumps(inventario, ensure_ascii=False)
    contexto = {
        "role": "system",
        "content": f"{INSTRUCOES}\n\nInventário atual:\n{dados}",
    }

    retorno = criar_modelo().chat(
        messages=[contexto, *mensagens],
        params={"temperature": 0.3, "max_tokens": 768},
    )
    conteudo = retorno["choices"][0]["message"]["content"]

    if not isinstance(conteudo, str) or not conteudo.strip():
        raise ValueError("O Granite retornou uma resposta vazia.")

    return conteudo.strip()


def main():
    st.set_page_config(page_title="Inventário de GPUs")
    st.title("Assistente de IA para Inventário de GPUs")
    st.caption("Pergunte sobre modelos, unidades disponíveis e memória por GPU.")

    if not BANCO.is_file():
        criar_banco()

    faltantes = [nome for nome in VARIAVEIS_WATSONX if not obter_config(nome)]
    if faltantes:
        st.error("Configure no `.env` ou nos Secrets do Streamlit: " + ", ".join(faltantes))
        st.stop()

    historico = st.session_state.setdefault("mensagens", [])
    for mensagem in historico:
        with st.chat_message(mensagem["role"]):
            st.markdown(mensagem["content"])

    pergunta = st.chat_input("Ex.: Quais GPUs temos?", max_chars=1000)
    if not pergunta or not pergunta.strip():
        return

    usuario = {"role": "user", "content": pergunta.strip()}
    with st.chat_message("user"):
        st.markdown(usuario["content"])

    with st.chat_message("assistant"):
        with st.spinner("Consultando o inventário..."):
            try:
                inventario = carregar_inventario()
            except (sqlite3.Error, ValueError) as erro:
                st.error(f"Falha ao ler o inventário ({type(erro).__name__}).")
                return

            try:
                resposta = responder([*historico[-6:], usuario], inventario)
            except Exception as erro:
                st.error(f"Falha ao chamar o Granite ({type(erro).__name__}).")
                return

        st.markdown(resposta)

    historico.extend([usuario, {"role": "assistant", "content": resposta}])


if __name__ == "__main__":
    main()