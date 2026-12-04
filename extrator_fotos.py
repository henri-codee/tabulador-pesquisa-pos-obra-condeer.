"""Extração assistida de questionários fotografados usando Gemini Vision."""
from __future__ import annotations

import json
import os

import streamlit as st
from google import genai
from google.genai import types

CAMPOS = [
    "q1_tempo_residencia", "q2_deslizamento", "q2_vitimas",
    "q3_como_soube", "q4_pontos_pos_neg", "q5_melhorou_vida",
    "q6_beneficios", "q7_participou_social", "q7_qual_atividade",
    "q8_avaliacao_social", "q8_porque", "q9_sugestao_critica",
]

ESQUEMA = {
    "type": "OBJECT",
    "properties": {
        "q1_tempo_residencia": {"type": "STRING"},
        "q2_deslizamento": {"type": "STRING", "enum": ["SIM", "NÃO", ""]},
        "q2_vitimas": {"type": "STRING", "enum": ["SIM", "NÃO", "N/A", ""]},
        "q3_como_soube": {"type": "STRING"},
        "q4_pontos_pos_neg": {"type": "STRING"},
        "q5_melhorou_vida": {"type": "STRING", "enum": ["SIM", "NÃO", ""]},
        "q6_beneficios": {"type": "ARRAY", "items": {"type": "STRING"}},
        "q7_participou_social": {"type": "STRING", "enum": ["SIM", "NÃO", ""]},
        "q7_qual_atividade": {"type": "STRING"},
        "q8_avaliacao_social": {"type": "STRING"},
        "q8_porque": {"type": "STRING"},
        "q9_sugestao_critica": {"type": "STRING"},
        "observacoes_conferencia": {"type": "STRING"},
    },
    "required": CAMPOS + ["observacoes_conferencia"],
}


def chave_disponivel() -> bool:
    try:
        return bool(st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY"))
    except Exception:
        return bool(os.getenv("GEMINI_API_KEY"))


def extrair_ficha(imagem_bytes: bytes, mime_type: str) -> dict:
    try:
        chave = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY"))
    except Exception:
        chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        raise RuntimeError("Configure GEMINI_API_KEY nos Secrets do Streamlit.")
    cliente = genai.Client(api_key=chave)
    instrucao = """
Você está lendo uma fotografia de uma ficha impressa intitulada
'Pesquisa de Satisfação Pós Obra de Contenção de Encostas' da CONDER.
Extraia somente as respostas manuscritas e as opções efetivamente marcadas.
Não copie os enunciados impressos como se fossem respostas.
Para caixas de seleção, marque uma opção somente se houver evidência visual clara
de X, preenchimento, visto ou marca. Se estiver duvidoso, deixe em branco e
explique em observacoes_conferencia. Não adivinhe escrita ilegível: transcreva
o trecho legível e sinalize a dúvida.
Q2.1 só deve ser SIM/NÃO se Q2 for SIM; caso contrário use N/A.
Q7.1 só deve ser preenchida se Q7 for SIM.
Q6 é múltipla escolha: retorne uma lista com as opções marcadas dentre
Segurança, Organização, Limpeza, Ambiental e Outros.
Q3 pode ser Cartaz, Cartilha, Reunião Informativa ou Outros.
Q8 pode ser Ótimo, Bom, Regular, Ruim ou Péssimo.
Se não houver resposta legível, use string vazia.
Retorne apenas os campos do esquema. A localidade será informada separadamente
pelo operador e não deve ser inferida da imagem.
"""
    parte = types.Part.from_bytes(data=imagem_bytes, mime_type=mime_type)
    resposta = cliente.models.generate_content(
        model="gemini-3.8-flash",
        contents=[instrucao, parte],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ESQUEMA,
            temperature=0,
        ),
    )
    dados = json.loads(resposta.text)
    dados["q6_beneficios"] = ";".join(dados.get("q6_beneficios") or [])
    return dados
