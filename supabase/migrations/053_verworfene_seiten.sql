-- Migration 053 (Plan „Datenbank verkleinern“, Task 9; Q984/Q988): „nein“-Stellen löschen statt ausblenden und
-- verworfene Seiten mit kurzem Schlüssel merken.
-- Reihenfolge: nach 052. Mehrfach ausführbar. Die alte Tabelle verworfene_stellen wird hier NICHT gelöscht (Migration 054, Task 11,
-- nach Sicherungsprüfung); 053 liest sie nur, um die neue zu füllen.
-- Nicht erneut ausführen entfällt: der zweite Lauf ändert 0 Zeilen (Füllung ersetzt nur mit neuerem Datum).
begin;

create table if not exists public.verworfene_seiten (
  firma text not null,
  schluessel bigint not null,
  verworfen_am date not null default current_date,
  primary key (firma, schluessel)
);
alter table public.verworfene_seiten enable row level security;
-- Keine Policy: RLS sperrt zusätzlich; service_role umgeht RLS.
revoke all on public.verworfene_seiten from public, anon, authenticated;

-- Fingerabdruck einer Seiten-Kennung: erste 8 Byte von sha256, vorzeichenbehaftet (gleich wie scraper/db.py abdruck)
create or replace function public.abdruck(p text) returns bigint
  language sql immutable strict set search_path = '' as $$
  select ('x' || left(encode(sha256(convert_to(p, 'UTF8')), 'hex'), 16))::bit(64)::bigint
$$;
revoke execute on function public.abdruck(text) from public, anon, authenticated;
grant execute on function public.abdruck(text) to service_role;

-- Indexe für die Fremdschlüssel-Aktionen beim Löschen von jobs: ohne sie scannt Postgres je gelöschter Stelle jobs bzw. die
-- Kindtabellen komplett (3.575 Löschungen × 46.000 Zeilen reißen das Zeitlimit von 8 s). Alle klein und teilweise (nur Zeilen mit Wert).
-- applications_job_idx gibt es schon (001); die Primärschlüssel von pendelzeiten/digest_versand und cv_ergebnisse_job beginnen mit owner_id.
create index if not exists jobs_dublette_von_idx on public.jobs (dublette_von) where dublette_von is not null;
create index if not exists cv_ergebnisse_job_id_idx on public.cv_ergebnisse (job_id) where job_id is not null;
create index if not exists pendelzeiten_job_id_idx on public.pendelzeiten (job_id);
create index if not exists digest_versand_job_id_idx on public.digest_versand (job_id);

-- Füllung aus der alten Tabelle (falls vorhanden): neuestes Datum je Schlüssel, nie ein älteres über ein neueres
do $$ begin
  if to_regclass('public.verworfene_stellen') is not null then
    insert into public.verworfene_seiten as v (firma, schluessel, verworfen_am)
      select firma, public.abdruck(ext_id), max(verworfen_am) from public.verworfene_stellen group by 1, 2
    on conflict (firma, schluessel) do update set verworfen_am = excluded.verworfen_am
      where v.verworfen_am < excluded.verworfen_am;
  end if;
end $$;

-- Nachtlauf: offene „nein“-Stellen ohne Bewerbung löschen (nicht Whitelist, nur eigene Kennung „Firma:…“) und die
-- Seite merken; die übrigen „nein“ werden wie bisher ausgeblendet. cv_ergebnisse, pendelzeiten und digest_versand gehen per
-- Fremdschlüssel (cascade) mit, dublette_von und applications.job_id werden per Fremdschlüssel (set null) leer.
create or replace function public.nein_loeschen() returns integer
  language plpgsql security definer set search_path = '' as $$
declare n integer;
begin
  with weg as (
    delete from public.jobs j
    where j.studium = 'nein' and j.status = 'offen'
      and j.unternehmen is not null and left(j.id, length(j.unternehmen) + 1) = j.unternehmen || ':'
      and not public.whitelist_wirksam(j.unternehmen)
      and not exists (select 1 from public.applications a where a.job_id = j.id)
    returning j.unternehmen, j.id
  ), gemerkt as (
    insert into public.verworfene_seiten as v (firma, schluessel, verworfen_am)
      select unternehmen, public.abdruck(substr(id, length(unternehmen) + 2)), current_date from weg
    on conflict (firma, schluessel) do update set verworfen_am = excluded.verworfen_am
    returning 1
  )
  select count(*) into n from weg;
  perform public.nein_ausblenden();
  return n;
end $$;
revoke execute on function public.nein_loeschen() from public, anon, authenticated;
grant execute on function public.nein_loeschen() to service_role;

-- Häkchen des Admins (Fassung aus 011, Rechte unverändert): bei wirksamer Whitelist zusätzlich die verworfenen Seiten
-- der Firma löschen, damit der nächste Lauf sie neu lädt.
create or replace function public.whitelist_setzen(p_firma text, p_wert boolean) returns integer
  language plpgsql set search_path = '' as $$
declare n integer;
begin
  update public.companies set whitelist = p_wert where name = p_firma;
  if not found then raise exception 'Firma unbekannt'; end if;
  if public.whitelist_wirksam(p_firma) then
    delete from public.verworfene_seiten where firma = p_firma;
    update public.jobs set sichtbar = true
      where unternehmen = p_firma and studium = 'nein' and status = 'offen' and not sichtbar;
  else
    update public.jobs set sichtbar = false
      where unternehmen = p_firma and studium = 'nein' and status = 'offen' and sichtbar;
  end if;
  get diagnostics n = row_count;
  return n;
end $$;
revoke execute on function public.whitelist_setzen(text, boolean) from public, anon, authenticated;
grant execute on function public.whitelist_setzen(text, boolean) to service_role;

commit;
