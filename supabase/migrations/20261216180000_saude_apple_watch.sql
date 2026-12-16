-- Apple Watch: batimentos e calorias do app Saúde chegam por um Atalho do iPhone (função saude)
alter table public.sessions add column if not exists saude jsonb;
alter table public.profiles add column if not exists saude_chave_hash text;
create unique index if not exists profiles_saude_chave_hash_key on public.profiles (saude_chave_hash) where saude_chave_hash is not null;

-- gera uma chave nova para o Atalho do iPhone; guarda só o hash e devolve a chave uma vez
create or replace function public.saude_gerar_chave()
returns text language plpgsql security definer set search_path = public, extensions as $$
declare k text;
begin
  if auth.uid() is null then raise exception 'sem login'; end if;
  k := translate(encode(extensions.gen_random_bytes(18), 'base64'), '+/=', '-_');
  update public.profiles set saude_chave_hash = encode(extensions.digest(k, 'sha256'), 'hex') where id = auth.uid();
  return k;
end $$;
revoke all on function public.saude_gerar_chave() from public, anon;
grant execute on function public.saude_gerar_chave() to authenticated;
