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

commit;
