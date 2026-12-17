-- Dieta: plano de refeições no perfil e o que foi feito em cada dia
alter table public.profiles add column if not exists dieta jsonb;
alter table public.profiles add column if not exists dieta_avisos jsonb;
create table if not exists public.dieta_dias (
  user_id uuid not null references auth.users(id) on delete cascade,
  dia date not null,
  marcas jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, dia)
);
alter table public.dieta_dias enable row level security;
create policy "dieta_dias dono le" on public.dieta_dias for select using (auth.uid() = user_id);
create policy "dieta_dias dono insere" on public.dieta_dias for insert with check (auth.uid() = user_id);
create policy "dieta_dias dono altera" on public.dieta_dias for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "dieta_dias dono apaga" on public.dieta_dias for delete using (auth.uid() = user_id);
