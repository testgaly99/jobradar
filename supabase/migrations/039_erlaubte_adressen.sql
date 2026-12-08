-- Erlaubte Adressen: nur freigeschaltete Google-Adressen dürfen ein neues Konto anlegen.
-- Umsetzung als Supabase-Auth-Hook „Before User Created“ (Postgres-Funktion, im Dashboard zu aktivieren).
-- Schließt ab: ohne Zeile, bei unsichtbarer Tabelle, ohne E-Mail oder bei anderem Anbieter wird abgelehnt.
-- Pflege der Liste nur über den Service-Schlüssel (Admin-Seite), nie direkt aus dem Browser.
begin;

create table if not exists public.erlaubte_adressen (
  email text primary key check (email = lower(btrim(email)) and email like '%_@_%'),
  erlaubt_am timestamptz not null default now()
);

-- Genau eine Zeile: Schalter „Registrierung für alle offen“ (Vorgabe: geschlossen).
create table if not exists public.registrierung (
  id boolean primary key default true check (id),
  offen boolean not null default false
);
insert into public.registrierung default values on conflict do nothing;

alter table public.erlaubte_adressen enable row level security;
alter table public.registrierung enable row level security;

-- Der Hook läuft als supabase_auth_admin (ohne bypassrls) und braucht deshalb Lese-Policies.
drop policy if exists hook_liest on public.erlaubte_adressen;
create policy hook_liest on public.erlaubte_adressen for select to supabase_auth_admin using (true);
drop policy if exists hook_liest on public.registrierung;
create policy hook_liest on public.registrierung for select to supabase_auth_admin using (true);

revoke all on public.erlaubte_adressen, public.registrierung from public, anon, authenticated;
revoke all on public.erlaubte_adressen, public.registrierung from service_role;
revoke all on public.erlaubte_adressen, public.registrierung from supabase_auth_admin;
grant select on public.erlaubte_adressen, public.registrierung to supabase_auth_admin;
grant select, insert, delete on public.erlaubte_adressen to service_role;
grant select on public.registrierung to service_role;
grant usage on schema public to supabase_auth_admin;

-- Für die Website (auch ohne Anmeldung): ist die Registrierung für alle offen? Nur der Schalterwert, keine Adressen.
create or replace function public.registrierung_offen() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select offen from public.registrierung), false)
$$;
revoke execute on function public.registrierung_offen() from public;
grant execute on function public.registrierung_offen() to anon, authenticated;

-- Rückgängig: Hook im Dashboard ausschalten.
-- Bewusst ohne security definer: der Hook liest als supabase_auth_admin und fängt keine Fehler ab.
create or replace function public.hook_vor_neuem_konto(event jsonb) returns jsonb
language plpgsql stable set search_path = '' as $$
begin
  if (select offen from public.registrierung) then return '{}'::jsonb; end if;  -- keine Zeile/unsichtbar = null = geschlossen
  if event->'user'->'app_metadata'->>'provider' = 'google'
     and exists (select 1 from public.erlaubte_adressen where email = lower(btrim(event->'user'->>'email'))) then
    return '{}'::jsonb;
  end if;
  return jsonb_build_object('error', jsonb_build_object('http_code', 403, 'message', 'Diese Adresse ist nicht freigeschaltet.'));
end $$;
revoke execute on function public.hook_vor_neuem_konto(jsonb) from authenticated, anon, public;
grant execute on function public.hook_vor_neuem_konto(jsonb) to supabase_auth_admin;

commit;
