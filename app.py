"""Painel Streamlit com persistência no Supabase e consultas por localidade."""
from __future__ import annotations

import io
import pandas as pd
import plotly.express as px
import streamlit as st

from processador import gerar_relatorio_completo, preparar_base
from extrator_fotos import chave_disponivel, extrair_ficha
from supabase_db import (
    autenticar, configuracao_disponivel, criar_cliente, encerrar_sessao,
    inserir_questionario, inserir_questionarios, listar_localidades,
    consultar_questionarios,
)

st.set_page_config(page_title="Tabulador PTS — CONDER", page_icon="📊", layout="wide")
st.title("Pesquisa de Satisfação Pós-Obra")
st.caption("Contenção de Encostas | Projeto Técnico Social (PTS) — CONDER")


def ler_csv(arquivo) -> pd.DataFrame:
    ultimo_erro = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            arquivo.seek(0)
            return pd.read_csv(arquivo, encoding=encoding, sep=None, engine="python")
        except UnicodeDecodeError as erro:
            ultimo_erro = erro
    raise ultimo_erro or ValueError("Não foi possível ler o CSV.")


def carregar_upload(arquivo) -> pd.DataFrame:
    if arquivo.name.lower().endswith(".csv"):
        return preparar_base(ler_csv(arquivo))
    return preparar_base(pd.read_excel(arquivo))


def mostrar_login() -> None:
    st.info("Conecte-se para acessar o banco de dados persistente.")
    with st.form("login"):
        email = st.text_input("E-mail cadastrado no Supabase")
        senha = st.text_input("Senha", type="password")
        entrar = st.form_submit_button("Entrar")
    if entrar:
        try:
            cliente = criar_cliente()
            usuario = autenticar(cliente, email.strip(), senha)
            st.session_state.supabase_client = cliente
            st.session_state.usuario = usuario
            st.rerun()
        except Exception as erro:
            st.error(f"Não foi possível entrar. Confira suas credenciais. Detalhe: {erro}")


if not configuracao_disponivel():
    st.warning("O banco ainda não está conectado. Configure as credenciais do Supabase para habilitar o sistema.")
    st.markdown("Consulte **supabase/README.md** no repositório para criar o banco e configurar "
                "SUPABASE_URL e SUPABASE_ANON_KEY nos Secrets do Streamlit.")
    st.stop()

if "supabase_client" not in st.session_state:
    mostrar_login()
    st.stop()

cliente = st.session_state.supabase_client
with st.sidebar:
    st.caption(f"Conectado: {st.session_state.get('usuario', 'usuário autenticado')}")
    if st.button("Sair", use_container_width=True):
        try:
            encerrar_sessao(cliente)
        finally:
            st.session_state.pop("supabase_client", None)
            st.session_state.pop("usuario", None)
            st.rerun()
    st.header("Consultar por localidade")
    try:
        localidades = listar_localidades(cliente)
    except Exception as erro:
        st.error(f"Falha ao consultar localidades: {erro}")
        st.stop()
    escolha = st.selectbox("Localidade", ["Todas"] + localidades)
    arquivo = st.file_uploader("Importar fichas CSV ou Excel", type=["csv", "xlsx"])
    if arquivo is not None and st.button("Importar fichas para o banco"):
        try:
            importada = carregar_upload(arquivo)
            quantidade = inserir_questionarios(cliente, importada)
            st.success(f"{quantidade} fichas gravadas no banco.")
            st.rerun()
        except Exception as erro:
            st.error(f"Falha na importação: {erro}")

try:
    df = preparar_base(consultar_questionarios(cliente, escolha))
except Exception as erro:
    st.error(f"Não foi possível consultar o banco. Verifique o schema e as permissões: {erro}")
    st.stop()

st.caption(f"Filtro atual: **{escolha}** · {len(df)} questionário(s) encontrado(s).")
aba_analise, aba_cadastro, aba_fotos, aba_abertas, aba_base = st.tabs([
    "Tabulação percentual", "Cadastrar ficha", "Importar por fotos", "Respostas abertas", "Base de dados"
])

with aba_analise:
    if df.empty:
        st.info("Ainda não há questionários nesta localidade. Cadastre ou importe fichas.")
    else:
        q5 = df["q5_melhorou_vida"].astype("string").str.strip().str.upper()
        q8 = df["q8_avaliacao_social"].astype("string").str.strip().str.casefold()
        validas5 = q5.isin(["SIM", "NÃO", "NAO"])
        validas8 = q8.isin(["ótimo", "otimo", "bom", "regular", "ruim", "péssimo", "pessimo"])
        p5 = q5[validas5].eq("SIM").mean() * 100 if validas5.any() else 0
        p8 = q8[validas8].isin(["ótimo", "otimo", "bom"]).mean() * 100 if validas8.any() else 0
        m1, m2, m3 = st.columns(3)
        m1.metric("Questionários", len(df))
        m2.metric("Q5 — SIM", f"{p5:.1f}%")
        m3.metric("Q8 — Ótimo + Bom", f"{p8:.1f}%")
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
                cat, pct = tabela.columns[0], tabela.columns[2]
                grafico = tabela[tabela[cat].ne("TOTAL")]
                if not grafico.empty:
                    fig = px.bar(grafico, x=cat, y=pct, text=pct,
                                 labels={cat: "", pct: "Percentual (%)"})
                    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                    fig.update_layout(height=320, margin=dict(t=20, b=20, l=10, r=10))
                    st.plotly_chart(fig, use_container_width=True)
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Base_Bruta", index=False)
            for nome, tabela in tabelas.items():
                tabela.to_excel(writer, sheet_name=nome[:31].replace("/", "-"), index=False)
        st.download_button("Baixar relatório da consulta em Excel", buffer.getvalue(),
                           file_name="Tabulacao_Pesquisa_Pos_Obra_CONDER.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

with aba_cadastro:
    st.subheader("Cadastrar nova ficha")
    with st.form("form_ficha", clear_on_submit=True):
        localidade = st.text_input("Localidade *", value=escolha if escolha != "Todas" else "")
        poligonal = st.text_input("Poligonal (opcional)")
        c1, c2 = st.columns(2)
        q1 = c1.text_input("1. Há quanto tempo reside na localidade?")
        q2 = c2.selectbox("2. Já ocorreu deslizamento/desmoronamento?", ["", "SIM", "NÃO"])
        q2_vit = st.selectbox("2.1. Se sim, houve vítimas?", ["N/A", "SIM", "NÃO"])
        q3 = st.selectbox("3. Como soube do projeto?", ["", "Cartaz", "Cartilha", "Reunião Informativa", "Outros"])
        q4 = st.text_area("4. Pontos positivos e negativos durante a obra")
        q5 = st.radio("5. As obras melhoraram ou irão melhorar sua vida?", ["SIM", "NÃO"], horizontal=True)
        q6 = st.multiselect("6. Benefícios a longo prazo", ["Segurança", "Organização", "Limpeza", "Ambiental", "Outros"])
        c3, c4 = st.columns(2)
        q7 = c3.selectbox("7. Participou de atividade do Projeto Social?", ["", "SIM", "NÃO"])
        q7_qual = c4.text_input("7.1. Qual atividade?")
        c5, c6 = st.columns(2)
        q8 = c5.selectbox("8. Avaliação do trabalho social", ["", "Ótimo", "Bom", "Regular", "Ruim", "Péssimo"])
        q8_pq = c6.text_input("8.1. Por quê?")
        q9 = st.text_area("9. Sugestão ou crítica")
        salvar = st.form_submit_button("Salvar no banco de dados")
    if salvar:
        if not localidade.strip():
            st.error("Informe a localidade.")
        else:
            registro = {
                "localidade": localidade.strip(), "poligonal": poligonal.strip() or None,
                "q1_tempo_residencia": q1.strip(), "q2_deslizamento": q2,
                "q2_vitimas": q2_vit if q2 == "SIM" else "N/A",
                "q3_como_soube": q3, "q4_pontos_pos_neg": q4.strip(),
                "q5_melhorou_vida": q5, "q6_beneficios": ";".join(q6),
                "q7_participou_social": q7,
                "q7_qual_atividade": q7_qual.strip() if q7 == "SIM" else "",
                "q8_avaliacao_social": q8, "q8_porque": q8_pq.strip(),
                "q9_sugestao_critica": q9.strip(),
            }
            try:
                novo_id = inserir_questionario(cliente, registro)
                st.success(f"Questionário #{novo_id} salvo permanentemente.")
                st.rerun()
            except Exception as erro:
                st.error(f"Não foi possível salvar: {erro}")

with aba_abertas:
    st.subheader("Respostas abertas")
    colunas = ["id_questionario", "localidade", "poligonal", "q1_tempo_residencia",
               "q4_pontos_pos_neg", "q7_qual_atividade", "q8_porque", "q9_sugestao_critica"]
    st.dataframe(df.reindex(columns=colunas), use_container_width=True, hide_index=True)

with aba_base:
    st.subheader("Base de questionários da consulta")
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button("Baixar base filtrada em CSV", df.to_csv(index=False).encode("utf-8-sig"),
                       file_name="base_pesquisa_pos_obra_CONDER.csv", mime="text/csv")


with aba_fotos:
    st.subheader("Extrair questionários de fotografias")
    st.write("Envie fotos das fichas preenchidas. Antes de processar, informe a localidade à qual todas as imagens enviadas pertencem.")
    localidade_fotos = st.text_input("De qual localidade são estas pesquisas? *", key="localidade_fotos")
    fotos = st.file_uploader(
        "Selecionar fotos das fichas",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
        key="upload_fotos_questionarios",
    )
    if not chave_disponivel():
        st.warning("Para ativar a leitura inteligente das imagens, configure GEMINI_API_KEY nos Secrets do Streamlit.")
    if fotos and st.button("Ler respostas das fotos", disabled=not (localidade_fotos.strip() and chave_disponivel())):
        extraidas = []
        erros = []
        barra = st.progress(0)
        for indice, foto in enumerate(fotos):
            try:
                mime = foto.type or "image/jpeg"
                dados = extrair_ficha(foto.getvalue(), mime)
                dados["localidade"] = localidade_fotos.strip()
                dados["poligonal"] = ""
                dados["arquivo_origem"] = foto.name
                extraidas.append(dados)
            except Exception as erro:
                erros.append(f"{foto.name}: {erro}")
            barra.progress((indice + 1) / len(fotos))
        st.session_state["fichas_extraidas_fotos"] = extraidas
        st.session_state["erros_extracao_fotos"] = erros
        st.success(f"{len(extraidas)} ficha(s) lida(s). Confira os campos antes de salvar.")
        if erros:
            for mensagem in erros:
                st.error(mensagem)

    pendentes = st.session_state.get("fichas_extraidas_fotos", [])
    if pendentes:
        st.info("Revise e corrija as respostas abaixo. Campos em branco podem indicar escrita ilegível ou marcação duvidosa.")
        revisao = pd.DataFrame(pendentes)
        colunas_revisao = [
            "arquivo_origem", "localidade", "poligonal", "q1_tempo_residencia",
            "q2_deslizamento", "q2_vitimas", "q3_como_soube",
            "q4_pontos_pos_neg", "q5_melhorou_vida", "q6_beneficios",
            "q7_participou_social", "q7_qual_atividade", "q8_avaliacao_social",
            "q8_porque", "q9_sugestao_critica", "observacoes_conferencia",
        ]
        editavel = st.data_editor(
            revisao.reindex(columns=colunas_revisao),
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            key="editor_fichas_fotos",
        )
        if st.button("Confirmar e salvar fichas no banco", type="primary"):
            try:
                registros = []
                for _, linha in editavel.iterrows():
                    registro = linha.to_dict()
                    registro.pop("arquivo_origem", None)
                    registro.pop("observacoes_conferencia", None)
                    registro["localidade"] = localidade_fotos.strip() or registro.get("localidade", "")
                    registros.append(registro)
                quantidade = inserir_questionarios(cliente, pd.DataFrame(registros))
                st.session_state.pop("fichas_extraidas_fotos", None)
                st.success(f"{quantidade} questionário(s) salvo(s) no banco.")
                st.rerun()
            except Exception as erro:
                st.error(f"Não foi possível salvar as fichas: {erro}")
