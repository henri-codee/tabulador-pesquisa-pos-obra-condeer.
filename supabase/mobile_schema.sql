-- Evolução do banco para o aplicativo móvel offline-first (Android/iOS).
-- Execute DEPOIS de supabase/schema.sql no SQL Editor do Supabase.
-- Esta migração é aditiva: preserva a tabela questionarios e os registros existentes.

create extension if not exists pgcrypto;

-- 1. Cadastro central de localidades, compartilhado por toda a equipe.
create table if not exists public.localidades (
    id uuid primary key default gen_random_uuid(),
    nome text not null,
    municipio text not null,
    uf char(2) not null,
    referencia text,
    criado_por uuid references auth.users(id) on delete set null,
    criado_em timestamptz not null default now(),
    atualizado_em timestamptz not null default now(),
    constraint localidades_nome_nao_vazio check (length(btrim(nome)) > 0),
    constraint localidades_municipio_nao_vazio check (length(btrim(municipio)) > 0),
    constraint localidades_uf_valida check (uf = upper(uf) and uf ~ '^[A-Z]{2}$')
);

-- Evita duplicidade por nome + município + UF, inclusive diferenças de caixa/espaços.
create unique index if not exists uq_localidades_nome_municipio_uf
    on public.localidades (
        lower(regexp_replace(btrim(nome), '\s+', ' ', 'g')),
        lower(regexp_replace(btrim(municipio), '\s+', ' ', 'g')),
        upper(btrim(uf))
    );

create index if not exists idx_localidades_municipio_uf
    on public.localidades (lower(municipio), uf);

-- 2. Dispositivos registrados por usuário. O UUID é gerado no próprio aplicativo.
create table if not exists public.dispositivos (
    id uuid primary key,
    usuario_id uuid not null references auth.users(id) on delete cascade,
    plataforma text not null check (plataforma in ('android', 'ios')),
    nome_aparelho text,
    criado_em timestamptz not null default now(),
    ultimo_acesso_em timestamptz not null default now()
);

create index if not exists idx_dispositivos_usuario
    on public.dispositivos (usuario_id);

-- 3. Amplia questionarios sem remover nem renomear colunas usadas pelo Streamlit.
alter table public.questionarios
    add column if not exists sync_id uuid;

update public.questionarios
set sync_id = gen_random_uuid()
where sync_id is null;

alter table public.questionarios
    alter column sync_id set default gen_random_uuid(),
    alter column sync_id set not null;

create unique index if not exists uq_questionarios_sync_id
    on public.questionarios (sync_id);

alter table public.questionarios
    add column if not exists localidade_id uuid references public.localidades(id) on delete restrict,
    add column if not exists criado_por uuid references auth.users(id) on delete set null,
    add column if not exists dispositivo_id uuid references public.dispositivos(id) on delete set null,
    add column if not exists atualizado_em timestamptz not null default now();

create index if not exists idx_questionarios_localidade_id
    on public.questionarios (localidade_id);

create index if not exists idx_questionarios_criado_por
    on public.questionarios (criado_por);

-- 4. Metadados das fotografias. O arquivo binário fica no Supabase Storage.
create table if not exists public.fotografias (
    id uuid primary key default gen_random_uuid(),
    questionario_id bigint not null references public.questionarios(id_questionario) on delete cascade,
    storage_path text not null unique,
    nome_arquivo text,
    mime_type text not null,
    tamanho_bytes bigint check (tamanho_bytes is null or tamanho_bytes >= 0),
    capturada_em timestamptz,
    enviada_por uuid references auth.users(id) on delete set null,
    criada_em timestamptz not null default now()
);

create index if not exists idx_fotografias_questionario
    on public.fotografias (questionario_id);

-- 5. Registro básico de operações de sincronização para diagnóstico.
create table if not exists public.historico_sincronizacao (
    id uuid primary key default gen_random_uuid(),
    usuario_id uuid not null references auth.users(id) on delete cascade,
    dispositivo_id uuid references public.dispositivos(id) on delete set null,
    entidade text not null check (entidade in ('localidade', 'questionario', 'fotografia')),
    entidade_id uuid not null,
    operacao text not null check (operacao in ('envio', 'recebimento')),
    resultado text not null check (resultado in ('sucesso', 'erro')),
    mensagem_erro text,
    ocorrido_em timestamptz not null default now()
);

create index if not exists idx_historico_sync_usuario_data
    on public.historico_sincronizacao (usuario_id, ocorrido_em desc);

-- 6. RLS: dados compartilhados para leitura, escrita restrita ao autor.
alter table public.localidades enable row level security;
alter table public.dispositivos enable row level security;
alter table public.questionarios enable row level security;
alter table public.fotografias enable row level security;
alter table public.historico_sincronizacao enable row level security;

-- Localidades: toda a equipe autenticada consulta; somente o criador edita.
drop policy if exists "Equipe autenticada consulta localidades" on public.localidades;
create policy "Equipe autenticada consulta localidades"
    on public.localidades for select to authenticated using (true);
drop policy if exists "Equipe autenticada cria localidades" on public.localidades;
create policy "Equipe autenticada cria localidades"
    on public.localidades for insert to authenticated with check (criado_por = (select auth.uid()));
drop policy if exists "Equipe autenticada atualiza localidades" on public.localidades;
drop policy if exists "Criador atualiza sua localidade" on public.localidades;
create policy "Criador atualiza sua localidade"
    on public.localidades for update to authenticated
    using (criado_por = (select auth.uid()))
    with check (criado_por = (select auth.uid()));

-- Dispositivos: cada usuário administra somente os próprios aparelhos.
drop policy if exists "Usuário consulta seus dispositivos" on public.dispositivos;
create policy "Usuário consulta seus dispositivos"
    on public.dispositivos for select to authenticated
    using (usuario_id = (select auth.uid()));
drop policy if exists "Usuário registra seus dispositivos" on public.dispositivos;
create policy "Usuário registra seus dispositivos"
    on public.dispositivos for insert to authenticated
    with check (usuario_id = (select auth.uid()));
drop policy if exists "Usuário atualiza seus dispositivos" on public.dispositivos;
create policy "Usuário atualiza seus dispositivos"
    on public.dispositivos for update to authenticated
    using (usuario_id = (select auth.uid()))
    with check (usuario_id = (select auth.uid()));

-- Questionários: leitura compartilhada. Novos registros móveis devem informar o autor.
-- criado_por NULL é aceito temporariamente para compatibilidade com o painel legado.
drop policy if exists "Usuários autenticados consultam questionários" on public.questionarios;
drop policy if exists "Equipe autenticada consulta questionários" on public.questionarios;
create policy "Equipe autenticada consulta questionários"
    on public.questionarios for select to authenticated using (true);
drop policy if exists "Usuários autenticados cadastram questionários" on public.questionarios;
drop policy if exists "Usuários autenticados cadastram questionários" on public.questionarios;
create policy "Usuários autenticados cadastram questionários"
    on public.questionarios for insert to authenticated
    with check (criado_por is null or criado_por = (select auth.uid()));
drop policy if exists "Usuários autenticados atualizam questionários" on public.questionarios;
drop policy if exists "Criador atualiza seu questionário" on public.questionarios;
create policy "Criador atualiza seu questionário"
    on public.questionarios for update to authenticated
    using (criado_por = (select auth.uid()))
    with check (criado_por = (select auth.uid()));

-- Fotografias: equipe consulta; cada usuário registra somente em seu próprio nome.
drop policy if exists "Equipe autenticada consulta fotografias" on public.fotografias;
create policy "Equipe autenticada consulta fotografias"
    on public.fotografias for select to authenticated using (true);
drop policy if exists "Equipe autenticada registra fotografias" on public.fotografias;
create policy "Usuário registra suas fotografias"
    on public.fotografias for insert to authenticated
    with check (enviada_por = (select auth.uid()));

-- Histórico de sincronização: cada usuário consulta e registra seu próprio histórico.
drop policy if exists "Usuário consulta seu histórico de sincronização" on public.historico_sincronizacao;
create policy "Usuário consulta seu histórico de sincronização"
    on public.historico_sincronizacao for select to authenticated
    using (usuario_id = (select auth.uid()));
drop policy if exists "Usuário registra seu histórico de sincronização" on public.historico_sincronizacao;
create policy "Usuário registra seu histórico de sincronização"
    on public.historico_sincronizacao for insert to authenticated
    with check (usuario_id = (select auth.uid()));

-- 7. Bucket privado para fotos originais. Não tornar público.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'conder-pesquisas',
    'conder-pesquisas',
    false,
    15728640,
    array['image/jpeg', 'image/png', 'image/webp']
)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Equipe autenticada consulta fotos CONDER" on storage.objects;
create policy "Equipe autenticada consulta fotos CONDER"
    on storage.objects for select to authenticated
    using (bucket_id = 'conder-pesquisas');

drop policy if exists "Equipe autenticada envia fotos CONDER" on storage.objects;
drop policy if exists "Usuário envia fotos CONDER em sua pasta" on storage.objects;
create policy "Usuário envia fotos CONDER em sua pasta"
    on storage.objects for insert to authenticated
    with check (
        bucket_id = 'conder-pesquisas'
        and (storage.foldername(name))[1] = (select auth.uid())::text
    );

comment on table public.localidades is 'Localidades compartilhadas pela equipe do aplicativo móvel CONDER.';
comment on table public.fotografias is 'Metadados de fotos armazenadas no bucket privado conder-pesquisas.';
comment on column public.questionarios.sync_id is 'UUID estável gerado no dispositivo para sincronização idempotente.';
