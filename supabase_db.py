"""Acesso autenticado ao Supabase para persistência dos questionários."""
from __future__ import annotations

import os
from typing import Any

import pandas as pd
import streamlit as st
from supabase import Client, create_client

CAMPOS_QUESTIONARIO = [
    "localidade", "poligonal", "q1_tempo_residencia", "q2_deslizamento",
    "q2_vitimas", "q3_como_soube", "q4_pontos_pos_neg",
    "q5_melhorou_vida", "q6_beneficios", "q7_participou_social",
    "q7_qual_atividade", "q8_avaliacao_social", "q8_porque",
    "q9_sugestao_critica",
]


def configuracao_disponivel() -> bool:
    try:
        return bool(st.secrets.get("SUPABASE_URL") and st.secrets.get("SUPABASE_ANON_KEY"))
    except Exception:
        return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_ANON_KEY"))


def criar_cliente() -> Client:
    try:
        url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL"))
        chave = st.secrets.get("SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY"))
    except Exception:
        url = os.getenv("SUPABASE_URL")
        chave = os.getenv("SUPABASE_ANON_KEY")
    if not url or not chave:
        raise RuntimeError("Configure SUPABASE_URL e SUPABASE_ANON_KEY.")
    return create_client(url, chave)


def autenticar(cliente: Client, email: str, senha: str) -> str:
    resposta = cliente.auth.sign_in_with_password({"email": email, "password": senha})
    return resposta.user.email or email


def encerrar_sessao(cliente: Client) -> None:
    cliente.auth.sign_out()


def consultar_questionarios(cliente: Client, localidade: str | None = None) -> pd.DataFrame:
    consulta = cliente.table("questionarios").select("*").order("id_questionario")
    if localidade and localidade != "Todas":
        consulta = consulta.eq("localidade", localidade)
    resposta = consulta.execute()
    return pd.DataFrame(resposta.data)


def listar_localidades(cliente: Client) -> list[str]:
    resposta = cliente.table("questionarios").select("localidade").execute()
    nomes = sorted({
        str(item.get("localidade", "")).strip()
        for item in resposta.data
        if str(item.get("localidade", "")).strip()
    })
    return nomes


def inserir_questionarios(cliente: Client, dados: pd.DataFrame) -> int:
    """Insere fichas e deixa o banco gerar os identificadores."""
    if dados.empty:
        return 0
    registros: list[dict[str, Any]] = []
    for _, linha in dados.iterrows():
        registro = {}
        for campo in CAMPOS_QUESTIONARIO:
            valor = linha.get(campo)
            if pd.isna(valor) if not isinstance(valor, (list, dict)) else False:
                valor = None
            elif valor is not None:
                valor = str(valor).strip()
            registro[campo] = valor
        if not registro.get("localidade"):
            raise ValueError("Toda ficha precisa ter uma localidade.")
        registros.append(registro)
    cliente.table("questionarios").insert(registros).execute()
    return len(registros)


def inserir_questionario(cliente: Client, registro: dict[str, Any]) -> int:
    dados = {campo: registro.get(campo) for campo in CAMPOS_QUESTIONARIO}
    resposta = cliente.table("questionarios").insert(dados).execute()
    return int(resposta.data[0]["id_questionario"])
