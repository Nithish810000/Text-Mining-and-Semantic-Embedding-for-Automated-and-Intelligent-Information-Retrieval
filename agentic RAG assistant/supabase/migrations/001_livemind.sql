create extension if not exists vector with schema extensions;
create extension if not exists pg_trgm with schema extensions;

create table public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  source_type text not null check (source_type in ('pdf', 'text', 'markdown')),
  source_url text,
  uploaded_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  metadata jsonb not null default '{}'::jsonb
);

create table public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.documents(id) on delete cascade,
  content text not null,
  embedding extensions.vector(1024),
  fts tsvector generated always as (to_tsvector('english', content)) stored,
  chunk_index integer not null,
  page_number integer,
  token_count integer not null default 0,
  metadata jsonb not null default '{}'::jsonb
);

create table public.conversations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null default 'New research',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  role text not null check (role in ('user', 'assistant', 'tool')),
  content text not null,
  created_at timestamptz not null default now()
);

create table public.tool_runs (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  tool_name text not null,
  input jsonb not null default '{}'::jsonb,
  output_summary text,
  status text not null check (status in ('running', 'complete', 'failed', 'skipped')),
  latency_ms integer,
  cost numeric(12, 8),
  created_at timestamptz not null default now()
);

create table public.feedback (
  id uuid primary key default gen_random_uuid(),
  message_id uuid not null references public.messages(id) on delete cascade,
  rating smallint check (rating in (-1, 1)),
  correction text,
  created_at timestamptz not null default now()
);

create index document_chunks_embedding_hnsw on public.document_chunks using hnsw (embedding extensions.vector_cosine_ops);
create index document_chunks_fts_gin on public.document_chunks using gin (fts);
create index documents_user_id_idx on public.documents(user_id);
alter table public.documents enable row level security;
alter table public.document_chunks enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.tool_runs enable row level security;
alter table public.feedback enable row level security;

create policy "Users own their documents" on public.documents for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users access chunks through owned documents" on public.document_chunks for all
  using (exists (select 1 from public.documents d where d.id = document_id and d.user_id = auth.uid()))
  with check (exists (select 1 from public.documents d where d.id = document_id and d.user_id = auth.uid()));
create policy "Users own their conversations" on public.conversations for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users access messages through conversations" on public.messages for all using (exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid()));
create policy "Users access tool runs through conversations" on public.tool_runs for all using (exists (select 1 from public.conversations c where c.id = conversation_id and c.user_id = auth.uid()));
create policy "Users access feedback through messages" on public.feedback for all using (exists (select 1 from public.messages m join public.conversations c on c.id = m.conversation_id where m.id = message_id and c.user_id = auth.uid()));

create or replace function public.hybrid_search_document_chunks(
  query_text text,
  query_embedding extensions.vector(1024),
  match_count integer default 8,
  semantic_weight real default .55,
  keyword_weight real default .35,
  freshness_weight real default .10
)
returns table (id uuid, document_id uuid, content text, page_number integer, title text, score real)
language sql stable security invoker
as $$
  with scored as (
    select c.id, c.document_id, c.content, c.page_number, d.title,
      (1 - (c.embedding <=> query_embedding)) * semantic_weight
      + ts_rank_cd(c.fts, websearch_to_tsquery('english', query_text)) * keyword_weight
      + exp(-extract(epoch from (now() - d.updated_at)) / 15552000) * freshness_weight as score
    from public.document_chunks c
    join public.documents d on d.id = c.document_id
    where d.user_id = auth.uid()
      and (c.fts @@ websearch_to_tsquery('english', query_text) or c.embedding is not null)
  )
  select * from scored order by score desc limit match_count;
$$;
