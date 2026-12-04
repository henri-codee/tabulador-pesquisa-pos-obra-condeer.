"""Rotinas de validação e tabulação estatística da pesquisa CONDER."""

from __future__ import annotations

import pandas as pd

COLUNAS_OBRIGATORIAS = [
    "id_questionario", "localidade", "q1_tempo_residencia",
    "q2_deslizamento", "q2_vitimas", "q3_como_soube",
    "q4_pontos_pos_neg", "q5_melhorou_vida", "q6_beneficios",
    "q7_participou_social", "q7_qual_atividade",
    "q8_avaliacao_social", "q8_porque", "q9_sugestao_critica",
]

CATEGORIAS_Q6 = ["Segurança", "Organização", "Limpeza", "Ambiental", "Outros"]


def preparar_base(df: pd.DataFrame) -> pd.DataFrame:
    """Garante as colunas esperadas sem descartar campos adicionais."""
    base = df.copy()
    for coluna in COLUNAS_OBRIGATORIAS:
        if coluna not in base.columns:
            base[coluna] = pd.NA
    return base


def tabular_simples(
    df: pd.DataFrame,
    coluna: str,
    categorias_fixas: list[str] | None = None,
) -> pd.DataFrame:
    """Calcula frequência e percentual sobre respostas não vazias."""
    if coluna not in df.columns:
        return pd.DataFrame(columns=["Categoria", "Frequência (n)", "Percentual (%)"])

    serie = df[coluna].dropna().astype(str).str.strip()
    serie = serie[serie.ne("") & serie.str.upper().ne("N/A")]
    total_validos = len(serie)

    if total_validos == 0:
        return pd.DataFrame(columns=["Categoria", "Frequência (n)", "Percentual (%)"])

    contagem = serie.value_counts()
    if categorias_fixas is not None:
        extras = [item for item in contagem.index if item not in categorias_fixas]
        contagem = contagem.reindex(categorias_fixas, fill_value=0)
        if extras:
            contagem.loc["Outros / não padronizados"] = sum(
                int(serie.eq(item).sum()) for item in extras
            )

    resultado = pd.DataFrame({
        "Categoria": contagem.index,
        "Frequência (n)": contagem.values,
        "Percentual (%)": (contagem.values / total_validos * 100).round(2),
    })
    total = pd.DataFrame({
        "Categoria": ["TOTAL"],
        "Frequência (n)": [total_validos],
        "Percentual (%)": [100.00],
    })
    return pd.concat([resultado, total], ignore_index=True)


def tabular_multipla_escolha(
    df: pd.DataFrame,
    coluna: str,
    categorias_fixas: list[str],
) -> pd.DataFrame:
    """Conta cada opção no máximo uma vez por ficha; base = respondentes válidos."""
    if coluna not in df.columns:
        return pd.DataFrame(columns=["Benefício", "Menções (n)", "% dos Respondentes"])

    respostas = df[coluna].dropna().astype(str).str.strip()
    respostas = respostas[respostas.ne("") & respostas.str.upper().ne("N/A")]
    respostas_por_ficha = []
    for resposta in respostas:
        itens = {item.strip() for item in resposta.split(";") if item.strip()}
        if itens:
            respostas_por_ficha.append(itens)

    total_respondentes = len(respostas_por_ficha)
    if total_respondentes == 0:
        return pd.DataFrame(columns=["Benefício", "Menções (n)", "% dos Respondentes"])

    contagens = {categoria: 0 for categoria in categorias_fixas}
    for itens in respostas_por_ficha:
        desconhecidos = itens.difference(categorias_fixas)
        for item in itens.intersection(contagens):
            contagens[item] += 1
        if desconhecidos:
            contagens["Outros"] += 1

    return pd.DataFrame({
        "Benefício": list(contagens.keys()),
        "Menções (n)": list(contagens.values()),
        "% dos Respondentes": [
            round(valor / total_respondentes * 100, 2)
            for valor in contagens.values()
        ],
    })


def gerar_relatorio_completo(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Gera tabelas objetivas, respeitando os universos condicionais."""
    base = preparar_base(df)
    q2 = base["q2_deslizamento"].astype("string").str.strip().str.upper()
    q7 = base["q7_participou_social"].astype("string").str.strip().str.upper()
    base_q2_sim = base.loc[q2.eq("SIM")]
    base_q7_sim = base.loc[q7.eq("SIM")]

    return {
        "Q1 - Tempo de Residência": tabular_simples(base, "q1_tempo_residencia"),
        "Q2 - Ocorrência de Deslizamento": tabular_simples(
            base, "q2_deslizamento", ["SIM", "NÃO"]
        ),
        "Q2.1 - Houve Vítimas (Q2 = SIM)": tabular_simples(
            base_q2_sim, "q2_vitimas", ["SIM", "NÃO"]
        ),
        "Q3 - Como Soube do Projeto": tabular_simples(
            base, "q3_como_soube",
            ["Cartaz", "Cartilha", "Reunião Informativa", "Outros"],
        ),
        "Q5 - Obras Melhoraram/Melhorarão a Vida": tabular_simples(
            base, "q5_melhorou_vida", ["SIM", "NÃO"]
        ),
        "Q6 - Benefícios a Longo Prazo (Múltipla Escolha)": tabular_multipla_escolha(
            base, "q6_beneficios", CATEGORIAS_Q6
        ),
        "Q7 - Participou de Atividade do Projeto Social": tabular_simples(
            base, "q7_participou_social", ["SIM", "NÃO"]
        ),
        "Q7.1 - Atividade (Q7 = SIM)": tabular_simples(
            base_q7_sim, "q7_qual_atividade"
        ),
        "Q8 - Avaliação do Trabalho Social": tabular_simples(
            base, "q8_avaliacao_social",
            ["Ótimo", "Bom", "Regular", "Ruim", "Péssimo"],
        ),
    }
