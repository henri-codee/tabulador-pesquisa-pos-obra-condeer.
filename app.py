"""Painel Streamlit para cadastro e tabulação da Pesquisa Pós-Obra CONDER."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from processador import COLUNAS_OBRIGATORIAS, gerar_relatorio_completo, preparar_base

ARQUIVO_MODELO = Path(__file__).parent / "data" / "modelo_respostas.csv"

st.set_page_config(
    page_title="Tabulador PTS — CONDER",
    page_icon="📊",
    layout="wide",
)

st.title("Pesquisa de Satisfação Pós-Obra")
st.caption("Contenção de Encostas | Projeto Técnico Social (PTS) — CONDER")


def ler_csv(arquivo) -> pd.DataFrame:
    """Lê CSV tentando codificações comuns em bases brasileiras."""
    ultimo_erro = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            arquivo.seek(0)
            return pd.read_csv(arquivo, encoding=encoding, sep=None, engine="python")
        except UnicodeDecodeError as erro:
            ultimo_erro = erro
    raise ultimo_erro or ValueError("Não foi possível ler o arquivo CSV.")


def carregar_base_upload(arquivo) -> pd.DataFrame:
    if arquivo.name.lower().endswith(".csv"):
        return preparar_base(ler_csv(arquivo))
    return preparar_base(pd.read_excel(arquivo))


if "df_dados" not in st.session_state:
    if ARQUIVO_MODELO.exists():
        st.session_state.df_dados = preparar_base(pd.read_csv(ARQUIVO_MODELO))
    else:
        st.session_state.df_dados = pd.DataFrame(columns=COLUNAS_OBRIGATORIAS)

with st.sidebar:
    st.header("Entrada de dados")
    arquivo = st.file_uploader("Importar base CSV ou Excel", type=["csv", "xlsx"])
    if arquivo is not None:
        try:
            base_importada = carregar_base_upload(arquivo)
            st.session_state.df_dados = base_importada
            st.success(f"{len(base_importada)} questionários carregados.")
        except Exception as erro:
            st.error(f"Não foi possível importar o arquivo: {erro}")

    st.divider()
    st.caption(
        "Os registros digitados ficam na memória da sessão. "
        "Exporte a base para guardar os dados."
    )

aba_analise, aba_cadastro, aba_abertas, aba_base = st.tabs([
    "Tabulação percentual",
    "Digitar ficha",
    "Respostas abertas",
    "Base de dados",
])

with aba_analise:
    df = preparar_base(st.session_state.df_dados)
    if df.empty:
        st.info("Importe uma planilha ou cadastre a primeira ficha.")
    else:
        total = len(df)
        q5 = df["q5_melhorou_vida"].astype("string").str.strip().str.upper()
        q8 = df["q8_avaliacao_social"].astype("string").str.strip().str.casefold()
        q5_validas = q5.isin(["SIM", "NÃO", "NAO"])
        q8_validas = q8.isin(["ótimo", "otimo", "bom", "regular", "ruim", "péssimo", "pessimo"])
        pct_melhoria = q5[q5_validas].isin(["SIM"]).mean() * 100 if q5_validas.any() else 0
        pct_social = q8[q8_validas].isin(["ótimo", "otimo", "bom"]).mean() * 100 if q8_validas.any() else 0

        m1, m2, m3 = st.columns(3)
        m1.metric("Questionários na base", total)
        m2.metric("Q5 — SIM", f"{pct_melhoria:.1f}%")
        m3.metric("Q8 — Ótimo + Bom", f"{pct_social:.1f}%")

        st.divider()
        tabelas = gerar_relatorio_completo(df)
        for titulo, tabela in tabelas.items():
            st.subheader(titulo)
            if tabela.empty:
                st.caption("Sem respostas válidas para esta pergunta.")
                continue
            c1, c2 = st.columns([1.15, 1])
            with c1:
                st.dataframe(tabela, use_container_width=True, hide_index=True)
            with c2:
                coluna_categoria = tabela.columns[0]
                coluna_percentual = tabela.columns[2]
                grafico = tabela[tabela[coluna_categoria].ne("TOTAL")]
                if not grafico.empty:
                    figura = px.bar(
                        grafico,
                        x=coluna_categoria,
                        y=coluna_percentual,
                        text=coluna_percentual,
                        labels={coluna_categoria: "", coluna_percentual: "Percentual (%)"},
                    )
                    figura.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                    figura.update_layout(height=320, margin=dict(t=20, b=20, l=10, r=10))
                    st.plotly_chart(figura, use_container_width=True)

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Base_Bruta", index=False)
            for nome, tabela in tabelas.items():
                nome_aba = nome[:31].replace("/", "-").replace(":", "-")
                tabela.to_excel(writer, sheet_name=nome_aba, index=False)

        st.download_button(
            "Baixar tabulação completa em Excel",
            data=buffer.getvalue(),
            file_name="Tabulacao_Pesquisa_Pos_Obra_CONDER.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

with aba_cadastro:
    st.subheader("Cadastrar nova ficha")
    with st.form("form_ficha", clear_on_submit=True):
        c1, c2 = st.columns(2)
        localidade = c1.text_input("Localidade / Poligonal")
        q1 = c2.text_input("1. Há quanto tempo reside na localidade?")

        c3, c4 = st.columns(2)
        q2 = c3.selectbox("2. Já ocorreu deslizamento/desmoronamento?", ["", "SIM", "NÃO"])
        q2_vit = c4.selectbox("2.1. Se sim, houve vítimas?", ["N/A", "SIM", "NÃO"])
        q3 = st.selectbox(
            "3. Como soube do projeto?",
            ["", "Cartaz", "Cartilha", "Reunião Informativa", "Outros"],
        )
        q4 = st.text_area("4. Pontos positivos e negativos durante a obra")
        q5 = st.radio("5. As obras melhoraram ou irão melhorar sua vida?", ["SIM", "NÃO"], horizontal=True)
        q6 = st.multiselect(
            "6. Benefícios a longo prazo (múltipla escolha)",
            ["Segurança", "Organização", "Limpeza", "Ambiental", "Outros"],
        )
        c5, c6 = st.columns(2)
        q7 = c5.selectbox("7. Participou de atividade do Projeto Social?", ["", "SIM", "NÃO"])
        q7_qual = c6.text_input("7.1. Qual atividade?")
        c7, c8 = st.columns(2)
        q8 = c7.selectbox("8. Avaliação do trabalho social", ["", "Ótimo", "Bom", "Regular", "Ruim", "Péssimo"])
        q8_pq = c8.text_input("8.1. Por quê?")
        q9 = st.text_area("9. Sugestão ou crítica")

        enviar = st.form_submit_button("Salvar questionário")
        if enviar:
            if not localidade.strip():
                st.error("Informe a localidade/poligonal.")
            else:
                base_atual = preparar_base(st.session_state.df_dados)
                ids = pd.to_numeric(base_atual["id_questionario"], errors="coerce")
                novo_id = int(ids.max()) + 1 if ids.notna().any() else 1
                nova_linha = {
                    "id_questionario": novo_id,
                    "localidade": localidade.strip(),
                    "q1_tempo_residencia": q1.strip(),
                    "q2_deslizamento": q2,
                    "q2_vitimas": q2_vit if q2 == "SIM" else "N/A",
                    "q3_como_soube": q3,
                    "q4_pontos_pos_neg": q4.strip(),
                    "q5_melhorou_vida": q5,
                    "q6_beneficios": ";".join(q6),
                    "q7_participou_social": q7,
                    "q7_qual_atividade": q7_qual.strip() if q7 == "SIM" else "",
                    "q8_avaliacao_social": q8,
                    "q8_porque": q8_pq.strip(),
                    "q9_sugestao_critica": q9.strip(),
                }
                st.session_state.df_dados = pd.concat(
                    [base_atual, pd.DataFrame([nova_linha])],
                    ignore_index=True,
                )
                st.success(f"Questionário #{novo_id} registrado nesta sessão.")

with aba_abertas:
    st.subheader("Sistematização das respostas abertas")
    base = preparar_base(st.session_state.df_dados)
    colunas_abertas = [
        "id_questionario", "localidade", "q1_tempo_residencia",
        "q4_pontos_pos_neg", "q7_qual_atividade", "q8_porque",
        "q9_sugestao_critica",
    ]
    st.dataframe(base[colunas_abertas], use_container_width=True, hide_index=True)

with aba_base:
    st.subheader("Base completa")
    base = preparar_base(st.session_state.df_dados)
    st.dataframe(base, use_container_width=True, hide_index=True)
    csv_bytes = base.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Baixar base em CSV",
        data=csv_bytes,
        file_name="base_pesquisa_pos_obra_CONDER.csv",
        mime="text/csv",
    )
