# Configuração do banco Supabase

O aplicativo usa PostgreSQL hospedado no Supabase. Os questionários são persistidos na tabela `public.questionarios` e consultados pelo campo **localidade**.

## 1. Criar o projeto

1. Crie um projeto no [Supabase](https://supabase.com/).
2. Aguarde a criação do banco PostgreSQL.
3. No painel, abra **SQL Editor**.
4. Copie e execute todo o conteúdo do arquivo `supabase/schema.sql`.

O script cria a tabela, índices e políticas de segurança (RLS). As consultas e gravações são permitidas somente a usuários autenticados.

## 2. Criar os usuários autorizados

No painel Supabase, abra **Authentication → Users** e convide/crie os usuários que poderão acessar o tabulador. O aplicativo não oferece cadastro público. Compartilhe as credenciais somente com pessoas autorizadas pela instituição.

A política inicial permite que qualquer usuário autenticado nesse projeto consulte e insira todos os questionários. Portanto, use apenas contas de uma equipe de confiança. Se for necessário restringir cada usuário a localidades específicas, será preciso definir essa regra institucional antes de ampliar o acesso.

## 3. Configurar as credenciais no Streamlit

No Supabase, abra **Project Settings → API** e copie:
- Project URL;
- chave pública/anon (não use a chave `service_role`).

No ambiente do Streamlit, configure os Secrets:

```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_ANON_KEY = "SUA_CHAVE_PUBLICA_ANON"
```

Em execução local, crie `.streamlit/secrets.toml` com o mesmo conteúdo. Esse arquivo já está no `.gitignore`; nunca o envie ao GitHub.

## 4. Instalar e executar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Entre com o e-mail e a senha de um usuário criado no Supabase.

## 5. Como os dados ficam organizados

- **Localidade** é o filtro principal de consulta.
- **Poligonal** é um campo opcional para detalhar a área dentro da localidade.
- Cada questionário recebe um identificador sequencial gerado pelo banco.
- Os filtros afetam indicadores, tabelas, respostas abertas e arquivos exportados.
- A importação CSV/Excel grava as fichas no banco; o identificador importado é substituído pelo identificador gerado pelo banco.

## Cuidados antes de usar dados reais

Este repositório contém uma configuração técnica inicial, não uma autorização institucional para armazenar dados. Antes de inserir respostas reais, valide com a CONDER a hospedagem permitida, os responsáveis pelo tratamento, os perfis de acesso, a política de backup e retenção, e quais informações podem ser armazenadas. Evite inserir nomes, telefones, endereços residenciais ou outros dados que identifiquem moradores quando não forem necessários. As respostas abertas também podem conter dados pessoais e devem ser tratadas com cuidado.

O projeto Supabase e suas credenciais precisam ser criados/configurados pelo responsável autorizado. O código no GitHub, sozinho, não cria o banco nem publica o aplicativo.

## 6. Ativar extração de fichas por fotografia

A aba **Importar por fotos** usa o Gemini Vision para interpretar fotografias de fichas preenchidas e estruturar as respostas.

1. Crie uma chave de API no [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Adicione também este segredo no Streamlit:

```toml
GEMINI_API_KEY = "SUA_CHAVE_GEMINI"
```

3. No aplicativo, abra **Importar por fotos**, selecione as imagens e informe a localidade.
4. Clique em **Ler respostas das fotos**.
5. Revise e corrija os campos identificados e só então confirme a gravação no banco.

A localidade é informada pelo usuário e aplicada às imagens do lote; o sistema não tenta deduzi-la pela foto. A imagem é enviada à API Gemini para interpretação e não é armazenada como arquivo no banco pelo aplicativo. A extração pode errar marcações, manuscritos ou fotos desfocadas: a conferência humana é obrigatória.

**Privacidade:** o envio da imagem a um serviço externo de IA é um tratamento/compartilhamento de dados que deve ser avaliado e autorizado pela instituição antes do uso com fichas reais. Não envie imagens que contenham dados pessoais desnecessários ou informações sensíveis sem a devida autorização e salvaguardas.


## 7. Preparar o banco para o aplicativo móvel offline (Android/iOS)

A migração móvel é separada para não interromper o painel Streamlit existente.

1. Primeiro, execute `supabase/schema.sql` em um projeto novo, conforme as etapas anteriores.
2. Depois, execute todo o arquivo `supabase/mobile_schema.sql` no SQL Editor.
3. Confira se foram criadas as tabelas `localidades`, `dispositivos`, `fotografias` e `historico_sincronizacao`.
4. Confira se a tabela `questionarios` recebeu `sync_id` e `localidade_id`.
5. O bucket privado `conder-pesquisas` será criado para armazenar as imagens originais.

### Regras do aplicativo móvel

- Cadastros de localidades exigem nome, município e UF.
- Localidades são compartilhadas com todos os usuários autenticados da equipe.
- A combinação nome + município + UF é protegida contra duplicidade, ignorando diferenças de maiúsculas/minúsculas e espaços repetidos.
- O aplicativo gera UUIDs no aparelho para identificar registros e evitar duplicações durante reenvios.
- Cada pesquisa móvel deve guardar `localidade_id` e também preencher a coluna antiga `localidade` enquanto o painel Streamlit utilizar esse campo textual.
- Fotografias originais são enviadas ao bucket privado; a tabela `fotografias` guarda apenas metadados e o caminho do arquivo.
- O aplicativo deve manter os dados locais até confirmar que o registro e, quando aplicável, a foto foram recebidos pelo servidor.
- A equipe autenticada pode consultar localidades, questionários e fotografias; a edição de localidades e questionários fica restrita ao usuário criador.
- Cada usuário administra somente os próprios dispositivos e consulta/registra somente o próprio histórico de sincronização.
- Para enviar fotos ao Storage, o aplicativo deve usar um caminho cuja primeira pasta seja o UUID do usuário autenticado (por exemplo: `<UUID_DO_USUARIO>/<UUID_DA_PESQUISA>/<arquivo>.jpg`). O bucket é privado.
- O painel legado pode continuar inserindo questionários sem `criado_por` durante a transição; esses registros não ficam editáveis pelas políticas móveis até serem atribuídos corretamente.

### Atenção à migração dos dados antigos

Os questionários já existentes são preservados. A coluna `localidade_id` fica inicialmente vazia nos registros antigos porque o banco atual não contém município e UF suficientes para associá-los com segurança. Faça a associação dessas fichas às localidades corretas depois de confirmar os municípios; não invente essa informação.

A migração prepara o banco, mas não cria o projeto Supabase, não configura credenciais e não significa que a sincronização móvel já esteja operacional. Essas etapas serão realizadas e testadas na implementação Flutter.
