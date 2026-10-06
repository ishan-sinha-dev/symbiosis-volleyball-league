-- Run once in Supabase: SQL Editor -> New query -> paste -> Run
create table if not exists auction_state (
  id int primary key,
  data jsonb not null,
  updated_at timestamptz not null default now()
);
-- Row level security ON with no policies: the public (anon) key can read/write nothing.
-- Only the server, using the secret service key, can access this table.
alter table auction_state enable row level security;
