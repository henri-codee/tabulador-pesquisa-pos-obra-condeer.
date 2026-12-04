# Tabulador — Pesquisa de Satisfação Pós-Obra (CONDER)

Aplicação em Python e Streamlit para registrar, importar, analisar e tabular respostas da Pesquisa de Satisfação Pós-Obra de Contenção de Encostas, no contexto do Projeto Técnico Social (PTS).

## Funcionalidades

- Cadastro digital das questões do formulário.
- Importação de bases CSV e Excel.
- Validação e padronização das colunas.
- Frequências absolutas e percentuais para perguntas objetivas.
- Tratamento de perguntas condicionais: Q2.1 somente entre respostas SIM na Q2; Q7.1 vinculada à participação na Q7.
- Tabulação de múltipla escolha na Q6, com percentual calculado sobre respondentes válidos.
- Gráficos interativos e visualização das respostas abertas.
- Exportação de base bruta e tabelas para Excel.

## Estrutura

```text
.
├── app.py
├── processador.py
├── requirements.txt
├── README.md
├── .gitignore
└── data/
    └── modelo_respostas.csv
```

## Executar localmente

Requer Python 3.10 ou superior.

```bash
git clone https://github.com/henri-codee/tabulador-pesquisa-pos-obra-condeer..git
cd tabulador-pesquisa-pos-obra-condeer.
python -m venv .venv
```

Ative o ambiente virtual:

- Windows: `.venv\\Scripts\\activate`
- Linux/macOS: `source .venv/bin/activate`

Instale as dependências e inicie:

```bash
pip install -r requirements.txt
streamlit run app.py
```

A aplicação abrirá no navegador indicado pelo Streamlit.

## Modelo de dados

O arquivo `data/modelo_respostas.csv` contém um exemplo inicial e o schema das 14 colunas correspondentes às perguntas e aos campos de identificação. Ele pode ser usado como base para importação.

| Campo | Descrição |
|---|---|
| `id_questionario` | Identificador da ficha |
| `localidade` | Poligonal ou bairro |
| `q1_tempo_residencia` | Tempo de residência |
| `q2_deslizamento` | Ocorrência de deslizamento |
| `q2_vitimas` | Vítimas, quando Q2 = SIM |
| `q3_como_soube` | Como soube do projeto |
| `q4_pontos_pos_neg` | Pontos positivos e negativos |
| `q5_melhorou_vida` | Percepção de melhoria |
| `q6_beneficios` | Benefícios separados por ponto e vírgula |
| `q7_participou_social` | Participação em atividade social |
| `q7_qual_atividade` | Atividade, quando Q7 = SIM |
| `q8_avaliacao_social` | Avaliação do trabalho social |
| `q8_porque` | Justificativa |
| `q9_sugestao_critica` | Sugestões ou críticas |

## Critérios de tabulação

- Perguntas de escolha única: o percentual usa como denominador as respostas não vazias e válidas daquela pergunta.
- Q2.1: considera apenas fichas em que Q2 foi respondida como SIM; respostas vazias e N/A não entram no denominador.
- Q6: cada benefício é contado no máximo uma vez por questionário. O percentual é calculado sobre fichas com ao menos um benefício informado; por ser múltipla escolha, a soma dos percentuais pode ultrapassar 100%.
- Categorias não previstas na lista da Q6 são agrupadas em “Outros”.
- Campos abertos são apresentados para análise qualitativa, sem classificação automática de conteúdo.

## Cuidados importantes

Esta versão mantém os registros cadastrados manualmente em memória durante a sessão do Streamlit. Para uso contínuo em produção, configure armazenamento persistente (por exemplo, banco de dados institucional) e rotina de backup.

Antes de inserir dados reais, valide o instrumento, as regras de tabulação e os denominadores com a equipe responsável pela pesquisa. Evite publicar bases com dados pessoais ou informações que permitam identificar moradores. Siga as orientações institucionais e a LGPD.

## Tecnologias

- Python
- pandas
- Streamlit
- Plotly
- openpyxl

## Responsabilidade

Ferramenta de apoio à organização e tabulação. A interpretação dos resultados e a validação metodológica permanecem sob responsabilidade da equipe técnica.
