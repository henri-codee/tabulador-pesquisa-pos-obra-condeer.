# Tabulador — Pesquisa de Satisfação Pós-Obra (CONDER)

Aplicação em Python e Streamlit para registrar, importar, analisar e tabular respostas da Pesquisa de Satisfação Pós-Obra de Contenção de Encostas, no contexto do Projeto Técnico Social (PTS).

## Funcionalidades

- Cadastro digital das questões do formulário.
- Persistência dos questionários em PostgreSQL pelo Supabase.
- Login para usuários previamente cadastrados no Supabase.
- Consulta e filtro por **localidade**; poligonal opcional como detalhamento.
- Importação de bases CSV e Excel diretamente para o banco.
- Extração assistida de respostas a partir de fotos das fichas, com localidade informada pelo operador e revisão obrigatória antes de salvar.
- Frequências absolutas e percentuais para perguntas objetivas.
- Tratamento de perguntas condicionais: Q2.1 somente entre respostas SIM na Q2; Q7.1 vinculada à participação na Q7.
- Tabulação de múltipla escolha na Q6.
- Gráficos interativos, respostas abertas e exportação Excel/CSV.

## Ferramentas e tecnologias

### Aplicação web — Python

- **Python**: linguagem usada no painel e no processamento das respostas.
- **Streamlit**: cria a interface web para login, cadastro, consulta, importação e visualização dos questionários.
- **pandas**: lê, organiza, valida e tabula os dados das pesquisas.
- **Plotly Express**: gera os gráficos interativos do painel.
- **openpyxl**: permite ler planilhas Excel e gerar relatórios `.xlsx`.
- **Supabase Python client**: conecta o painel ao Supabase para autenticar usuários e consultar ou gravar questionários.
- **Supabase / PostgreSQL**: banco de dados persistente; o Supabase também fornece autenticação e políticas de acesso.
- **Google Gemini (`google-genai`)**: interpreta fotos de fichas e sugere respostas estruturadas. As imagens são enviadas à API para análise e os resultados precisam ser conferidos antes de salvar.
- **CSV**: formato de arquivo aceito para importar questionários e exportar a base filtrada.

### Cliente móvel e multiplataforma — Flutter

- **Flutter**: framework usado para construir a interface do aplicativo em plataformas como Android, iOS, Web e desktop.
- **Dart**: linguagem de programação do cliente Flutter.
- **Material UI / Material 3**: componentes visuais e tema da interface Flutter.
- **flutter_test**: executa os testes automatizados da interface.
- **flutter_lints**: regras de análise estática para ajudar a encontrar problemas no código Dart.
- **CSV, Excel, path_provider e share_plus**: dependências declaradas para manipulação de arquivos, acesso a diretórios do dispositivo e compartilhamento. Essas funções ainda não estão integradas ao fluxo atual do aplicativo.

**Limitação do cliente Flutter:** no momento, as respostas ficam apenas na memória durante a execução. Login, persistência no Supabase, sincronização offline e envio de fotos ainda não foram conectados ao aplicativo móvel.

### Desenvolvimento e publicação

- **Git**: controla o histórico de alterações do código.
- **GitHub**: hospeda o repositório e permite compartilhar o código e suas versões.
- **Flutter CLI**: gerencia dependências (`flutter pub get`), análise (`flutter analyze`) e testes (`flutter test`).

## Estrutura

```text
.
├── app.py
├── processador.py
├── supabase_db.py
├── requirements.txt
├── README.md
├── supabase/
│   ├── schema.sql
│   └── README.md
└── data/
    └── modelo_respostas.csv
```

## Configuração rápida

1. Crie um projeto no Supabase.
2. Execute o script `supabase/schema.sql` no SQL Editor.
3. Crie/convide os usuários autorizados em **Authentication → Users**.
4. Configure `SUPABASE_URL` e `SUPABASE_ANON_KEY` nos Secrets do Streamlit.
5. Para leitura de fotos, configure também `GEMINI_API_KEY` (Google AI Studio).
6. Instale as dependências e execute:

```bash
pip install -r requirements.txt
streamlit run app.py
```

O passo a passo está em [supabase/README.md](supabase/README.md). A leitura de fotos usa o Gemini Vision; as imagens são enviadas à API para interpretação e as respostas extraídas precisam ser revisadas antes da gravação.

## Modelo de dados

A tabela `public.questionarios` guarda um identificador gerado pelo banco, a localidade, a poligonal opcional, as respostas e a data de criação. A localidade é a chave de consulta operacional do sistema. Os registros permanecem no banco após encerrar a sessão ou fechar o navegador.

## Critérios de tabulação

- Perguntas de escolha única: percentual sobre respostas não vazias e válidas daquela pergunta.
- Q2.1: considera apenas fichas em que Q2 foi respondida como SIM.
- Q6: cada benefício é contado no máximo uma vez por questionário; os percentuais usam fichas com ao menos um benefício informado.
- Categorias não previstas na Q6 são agrupadas em “Outros”.
- Campos abertos são apresentados para análise qualitativa, sem classificação automática.

## Segurança, privacidade e limitações

- O acesso ao banco exige autenticação Supabase.
- A chave pública/anon é usada no aplicativo; não coloque a chave `service_role` no Streamlit nem no GitHub.
- As políticas iniciais permitem leitura e inserção a qualquer usuário autenticado do projeto. Convide apenas pessoas autorizadas. Restrições por localidade/usuário ainda precisam ser definidas se forem necessárias.
- Antes de inserir dados reais, valide a hospedagem e o tratamento com a equipe responsável da CONDER, incluindo LGPD, perfis de acesso, backup e retenção. Evite dados identificáveis de moradores quando não forem necessários.

## Cliente móvel Flutter

O diretório `tabulador_conder/` contém um aplicativo Flutter para coleta e tabulação de pesquisas em dispositivos móveis ou desktop.

Funcionalidades atuais:

- Registro da localidade da obra.
- Avaliação geral da obra.
- Avaliação da sensação de segurança após a obra.
- Avaliação do atendimento da equipe social PTS.
- Indicadores de quantidade e percentual por resposta.

Limitação atual:

- Os questionários são mantidos apenas na memória do aplicativo.
- Persistência offline, sincronização com Supabase, login e envio de fotos ainda não estão conectados ao aplicativo Flutter.

Executar o cliente Flutter:

```bash
cd tabulador_conder
flutter pub get
flutter run
```

### APK Android para teste

Baixe o [APK do Tabulador CONDER](downloads/tabulador-conder-android.apk) para instalar e testar em um aparelho Android. Este APK usa assinatura de depuração e não está pronto para publicação na Google Play. Os questionários ainda ficam somente na memória do aplicativo.

**Importante:** o código e o schema foram publicados, mas o banco Supabase ainda precisa ser criado e configurado com credenciais pelo responsável autorizado. O aplicativo não foi validado em ambiente de produção.
