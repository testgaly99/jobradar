-- Linksammlung: Markierung "neue Ausgabe" an stoebern_links, plus Firmen-Diagnose
-- (warum der Nachtlauf bei einer Firma keine Stellen findet). Nur Nachtlauf/Admin (Service-Schlüssel).
begin;

alter table public.stoebern_links
  add column if not exists neue_ausgabe_jahr int check (neue_ausgabe_jahr between 2000 and 2100),
  add column if not exists neue_ausgabe_seit date;

create table if not exists public.firmen_diagnose (
  name text primary key references public.companies(name) on update cascade on delete cascade,
  diagnose text not null check (diagnose in ('nur_javascript','kein_karriere_link','mehrere_portale',
    'andere_endung_ohne_stellen','nicht_erreichbar','keine_website','claude_nicht_eindeutig')),
  geaendert_am date not null default current_date
);

alter table public.firmen_diagnose enable row level security;
-- Keine Policy: RLS sperrt zusätzlich; service_role umgeht RLS.
revoke all on public.firmen_diagnose from public, anon, authenticated;
grant select, insert, update, delete on public.firmen_diagnose to service_role;

-- Ein PostgREST-Aufruf = eine Transaktion, damit Fehler nie halbe Monatsläufe hinterlassen.
create or replace function public.aktualisiere_linksammlung(p_aenderungen jsonb, p_neue jsonb)
returns void language plpgsql security invoker set search_path = '' as $$
declare z jsonb;
begin
  if jsonb_typeof(p_aenderungen) is distinct from 'array'
     or jsonb_typeof(p_neue) is distinct from 'array' then
    raise exception 'Link-Arrays erforderlich';
  end if;
  if jsonb_array_length(p_aenderungen) + jsonb_array_length(p_neue) > 40 then
    raise exception 'Zu viele Links';
  end if;
  for z in select value from jsonb_array_elements(p_aenderungen) loop
    if jsonb_typeof(z) is distinct from 'object' or not (z ? 'id')
       or z - array['id','url','titel','geprueft_am','neue_ausgabe_seit','neue_ausgabe_jahr'] <> '{}'::jsonb then
      raise exception 'Ungueltige Linkfelder';
    end if;
    update public.stoebern_links set
      url = case when z ? 'url' then z->>'url' else url end,
      titel = case when z ? 'titel' then z->>'titel' else titel end,
      geprueft_am = case when z ? 'geprueft_am' then (z->>'geprueft_am')::date else geprueft_am end,
      neue_ausgabe_seit = case when z ? 'neue_ausgabe_seit' then (z->>'neue_ausgabe_seit')::date else neue_ausgabe_seit end,
      neue_ausgabe_jahr = case when z ? 'neue_ausgabe_jahr' then (z->>'neue_ausgabe_jahr')::int else neue_ausgabe_jahr end
    where id = (z->>'id')::bigint;
    if not found then raise exception 'Unbekannter Link'; end if;
  end loop;
  for z in select value from jsonb_array_elements(p_neue) loop
    if jsonb_typeof(z) is distinct from 'object' or not (z ?& array['titel','url'])
       or z - array['titel','url'] <> '{}'::jsonb then
      raise exception 'Ungueltiger neuer Link';
    end if;
    insert into public.stoebern_links(titel,url,art)
      select z->>'titel', z->>'url', 'stoebern'
      where not exists (select 1 from public.stoebern_links where titel = z->>'titel');
  end loop;
end $$;
revoke all on function public.aktualisiere_linksammlung(jsonb,jsonb) from public, anon, authenticated;
grant execute on function public.aktualisiere_linksammlung(jsonb,jsonb) to service_role;

commit;
