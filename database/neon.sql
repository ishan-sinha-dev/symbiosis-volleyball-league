-- Neon needs no manual step: the server creates this table by itself on first start.
-- It is kept here for reference, and for creating the table by hand if you ever want to.
create table if not exists auction_state (
  id int primary key,           -- 0 = the list of events, 1 and up = one row per event
  data jsonb not null,          -- everything about that event: players, bids, teams, results, logins
  updated_at timestamptz not null default now()
);
