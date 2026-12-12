-- Aviso de fim do descanso por notificação: o app marca a hora e a Edge Function notificar envia.
create table if not exists public.descanso_aviso (
  user_id uuid primary key references auth.users(id) on delete cascade,
  fim timestamptz not null,
  texto text,
  token uuid not null,
  criado timestamptz not null default now()
);
alter table public.descanso_aviso enable row level security;
-- sem políticas: só a função (service role) lê e escreve
