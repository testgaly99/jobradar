-- Migration 059: Ladezeiten (24.12.2026, Nutzerauftrag „alles muss immer schnell laden“). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Erst nach 048 (facetten_vorrat, ranking_katalog) und 057. Nicht erneut ausführen, wenn eine der Funktionen bewusst geändert wurde.
-- Messung 24.12. (pg_stat_statements seit 07.11., EXPLAIN ANALYZE live, Nano-Instanz: 96 MB Puffer, 518 MB Datenbank, jobs 85 MB Heap + 254 MB TOAST):
-- (1) ranking_katalog() 410 Aufrufe Ø 730 ms (Spitze 7 s): ranking_ausgabe_aktuell() lief für jede der 2.252 Firmen-Zeilen einzeln; als Menge 45 ms.
-- (2) ranking_stellen() (plpgsql) materialisierte jede Stelle der gewählten Listen samt Text und rief je Stelle und Zeile Funktionen auf
--     (Lateral + Policies); einzelne Aufrufe 1,5-2,3 s, am 23.12. 8-s-Abbruch der Listenansicht.
-- (3) Sortierung nach Passung: Unterabfrage je Zeile zwang zum Vollscan über ~24.000 Zeilen (Ø 1,1 s, Spitze 7,5 s).
-- (4) Detailseite: jobs.dublette_von ohne Index, Seq Scan über 51.000 Zeilen (Ø 1,3 s, Spitze 6,9 s).
-- (5) Gast-Zählung: Policy mit korreliertem exists je Zeile (24.000 Index-Zugriffe auf companies, Gäste brechen bei 3 s ab).
-- Lösung: drei Indizes, Gast-Policy als Mengen-Unterabfrage, stellen_passung als Left Join, aktuelle Ausgaben als Menge (eine neue Funktion),
-- Policies und Ranglisten-Funktionen darauf umgestellt, ranking_stellen/ranking_pendel_stellen als inlinefähige SQL-Funktionen.
begin;

-- ---------- 1. Indizes ----------
-- Detailseite: weitere Einträge derselben Stelle.
create index if not exists jobs_dublette_von_idx on public.jobs (dublette_von) where dublette_von is not null;
-- Listenansicht und Zählung ohne Filter: nur die Firma je Haupteintrag; Index-Only-Scan statt 10.800 Heap-Seiten (jede Zeile ~1,6 kB).
create index if not exists jobs_offen_firma_idx on public.jobs (unternehmen) where status = 'offen' and sichtbar and dublette_von is null;
-- Passung: beste Stellen zuerst aus dem Index des Kontos (Sortreihenfolge), dann je Treffer die Stelle nachschlagen.
create index if not exists cv_ergebnisse_passung_idx on public.cv_ergebnisse (owner_id, passung_sortwert, job_id) where job_id is not null;

-- ---------- 2. Gast-Policy ohne korreliertes exists (gleiche Regel wie 016) ----------
drop policy if exists jobs_select_anon on public.jobs;
create policy jobs_select_anon on public.jobs for select to anon using (
  sichtbar and status = 'offen' and unternehmen in (select c.name from public.companies c where c.fuer_alle)
);

-- ---------- 3. stellen_passung als Left Join ----------
-- Gleiche Spalten und Werte wie 033 (cv_ergebnisse_job ist eindeutig je Konto und Stelle: keine Verdopplung; security_invoker bleibt).
-- Mit dem Filter passung_sortwert=not.is.null wird der Left Join zum Inner Join und der Planer liest cv_ergebnisse_passung_idx in
-- Sortreihenfolge; mit passung_sortwert=is.null liest er jobs_offen_neueste_idx und prüft je Zeile im Index cv_ergebnisse_job.
-- Die Website stellt beide Teile getrennt (web/lib/stellen-laden.ts); ohne den Filter bleibt es ein Vollscan wie bisher.
-- Neu anlegen statt ersetzen: j.* wird beim Anlegen festgeschrieben (027/033), und create or replace scheitert, sobald jobs seither
-- Spalten bekam. pendel_stellen (036) hängt am Typ der View und wird danach wortgleich neu angelegt.
drop function if exists public.pendel_stellen(integer, boolean);
-- 052 (PR #180, noch nicht live) hängt volltext(stellen_passung) an die View; die Integration legt sie in 060 neu an. Live vor 052: kein Effekt.
drop function if exists public.volltext(public.stellen_passung);
drop view if exists public.stellen_passung;
create view public.stellen_passung with (security_invoker = true) as
  select j.*, e.passung_sortwert
  from public.jobs j
  left join public.cv_ergebnisse e on e.job_id = j.id and e.owner_id = (select auth.uid());
revoke all on public.stellen_passung from public, anon, authenticated;
grant select on public.stellen_passung to authenticated, service_role;

create or replace function public.pendel_stellen(p_max integer, p_nur_bekannt boolean)
returns setof public.stellen_passung language sql stable security invoker as $$
  -- Ohne SET-Klausel inlinefähig: PostgREST-Filter/LIMIT greifen vor der vollständigen Materialisierung (036).
  select s.* from public.stellen_passung s
    where s.status = 'offen' and s.sichtbar and public.pendel_passt(s.id,p_max,p_nur_bekannt)
      and public.pendelfilter_gueltig(p_max,p_nur_bekannt)
$$;
revoke all on function public.pendel_stellen(integer,boolean) from public, anon, authenticated;
grant execute on function public.pendel_stellen(integer,boolean) to authenticated, service_role;

-- ---------- 4. Aktuelle Ausgaben als Menge ----------
-- Dieselben Regeln wie ranking_ausgabe_aktuell() (015): aktive Liste, freigegeben, im Zeitraum, höchstens 13 Monate, Admin-Ausgaben nur
-- für Admins (einmal geprüft), je Liste nur die neueste. Ohne Firmen-Sichtbarkeit; die prüfen die Aufrufer. Nur für Angemeldete ausführbar.
create or replace function public.ranking_ausgaben_aktuell()
returns table(id text, liste_id text, jahr integer, quelle_url text, lizenz text)
language sql stable security definer set search_path = '' as $$
  select a.id, a.liste_id, a.jahr, a.quelle_url, a.lizenz
  from public.ranking_ausgaben a join public.ranking_listen l on l.id = a.liste_id
  where l.aktiv and a.freigegeben and (a.sichtbarkeit <> 'admin' or (select public.ist_admin()))
    and a.veroeffentlicht_am <= current_date and current_date < a.gueltig_bis
    and current_date < (a.veroeffentlicht_am + interval '13 months')::date
    and not exists (
      select 1 from public.ranking_ausgaben neuer
      where neuer.liste_id = a.liste_id and neuer.freigegeben
        and (neuer.sichtbarkeit <> 'admin' or (select public.ist_admin()))
        and neuer.veroeffentlicht_am <= current_date
        and (neuer.jahr, neuer.veroeffentlicht_am, neuer.id) > (a.jahr, a.veroeffentlicht_am, a.id))
$$;
revoke all on function public.ranking_ausgaben_aktuell() from public, anon;
grant execute on function public.ranking_ausgaben_aktuell() to authenticated, service_role;

-- Einzelprüfung bleibt für bestehende Aufrufer, rechnet aber über dieselbe Menge (eine Wahrheit).
create or replace function public.ranking_ausgabe_aktuell(p_id text) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.ranking_ausgaben_aktuell() a where a.id = p_id);
$$;
revoke all on function public.ranking_ausgabe_aktuell(text) from public, anon, authenticated;
grant execute on function public.ranking_ausgabe_aktuell(text) to authenticated, service_role;

-- Policies (010/016): Mengen-Unterabfragen werden einmal je Abfrage gehasht statt Funktionsaufruf je Zeile. Gleiche Regeln.
drop policy if exists ranking_listen_lesen on public.ranking_listen;
create policy ranking_listen_lesen on public.ranking_listen for select to authenticated using (
  aktiv and id in (select a.liste_id from public.ranking_ausgaben_aktuell() a)
);
drop policy if exists ranking_ausgaben_lesen on public.ranking_ausgaben;
create policy ranking_ausgaben_lesen on public.ranking_ausgaben for select to authenticated using (
  id in (select a.id from public.ranking_ausgaben_aktuell() a)
);
-- firma_sichtbar(name) = Firma vorhanden und (fuer_alle oder eigene Zusatzfirma) = companies ∩ sichtbare_firmen().
drop policy if exists ranking_firmen_lesen on public.ranking_firmen;
create policy ranking_firmen_lesen on public.ranking_firmen for select to authenticated using (
  ausgabe_id in (select a.id from public.ranking_ausgaben_aktuell() a)
  and unternehmen in (select c.name from public.companies c where c.name in (select public.sichtbare_firmen()))
);

-- ---------- 5. ranking_katalog, ranking_zuordnungen, ranking_kategorien auf die Menge umgestellt ----------
-- Wie 048, nur ranking_ausgabe_aktuell(a.id) je Zeile durch die Menge ersetzt.
create or replace function public.ranking_katalog()
returns table(id text, name text, anzahl bigint)
language sql stable security definer set search_path = '' as $$
  select l.id, l.name, coalesce(sum(v.anzahl), 0)::bigint
  from public.ranking_listen l
  join (select distinct a.liste_id, f.unternehmen
        from public.ranking_ausgaben_aktuell() a
        left join public.ranking_firmen f on f.ausgabe_id = a.id) lf on lf.liste_id = l.id
  left join (select c.name from public.companies c
             where c.aktiv and c.name in (select public.sichtbare_firmen())) c on c.name = lf.unternehmen
  left join public.facetten_vorrat v on v.variante = 'katalog' and v.unternehmen = c.name
  where auth.uid() is not null
  group by l.id, l.name
  order by l.name, l.id;
$$;
revoke all on function public.ranking_katalog() from public, anon, authenticated;
grant execute on function public.ranking_katalog() to authenticated, service_role;

-- Wie 010; Firmen-Sichtbarkeit weiter über die Policy ranking_firmen_lesen (invoker).
create or replace function public.ranking_zuordnungen(p_firmen text[])
returns table(unternehmen text, liste_id text, name text, jahr integer, rang integer, quelle_url text, lizenz text)
language sql stable security invoker set search_path = '' as $$
  select f.unternehmen, l.id, l.name, a.jahr, f.rang, a.quelle_url, a.lizenz
  from public.ranking_firmen f
  join public.ranking_ausgaben_aktuell() a on a.id = f.ausgabe_id
  join public.ranking_listen l on l.id = a.liste_id
  where f.unternehmen = any(p_firmen)
  order by f.unternehmen, l.name, l.id;
$$;
revoke all on function public.ranking_zuordnungen(text[]) from public, anon, authenticated;
grant execute on function public.ranking_zuordnungen(text[]) to authenticated, service_role;

-- Wie 016 (bewusst ohne Admin-Regel: nur Kategorien, nie Listenname oder Rang); firma_sichtbar(f.unternehmen) je Zeile ersetzt durch
-- die gleichwertige Menge (companies ist schon im Join).
create or replace function public.ranking_kategorien(p_firmen text[])
returns table(unternehmen text, kategorie text)
language sql stable security definer set search_path = '' as $$
  select distinct f.unternehmen, l.kategorie
  from public.ranking_firmen f join public.ranking_ausgaben a on a.id = f.ausgabe_id
  join public.ranking_listen l on l.id = a.liste_id join public.companies c on c.name = f.unternehmen
  where auth.uid() is not null and c.aktiv and f.unternehmen = any(p_firmen)
    and f.unternehmen in (select public.sichtbare_firmen())
    and l.aktiv and l.kategorie is not null and a.freigegeben
    and a.veroeffentlicht_am <= current_date and current_date < a.gueltig_bis
    and current_date < (a.veroeffentlicht_am + interval '13 months')::date
    and not exists (select 1 from public.ranking_ausgaben neuer
      where neuer.liste_id = a.liste_id and neuer.freigegeben and neuer.veroeffentlicht_am <= current_date
        and (neuer.jahr, neuer.veroeffentlicht_am, neuer.id) > (a.jahr, a.veroeffentlicht_am, a.id));
$$;
revoke all on function public.ranking_kategorien(text[]) from public, anon, authenticated;
grant execute on function public.ranking_kategorien(text[]) to authenticated;

-- ---------- 6. ranking_stellen inlinefähig ----------
-- Eingabeprüfung aus 041, ausgelagert; wirft 22023 wie bisher.
create or replace function public.ranking_filter_gueltig(p_listen text[], p_kategorien text[]) returns boolean
language plpgsql stable security invoker set search_path = '' as $$
begin
  if p_listen is null or p_kategorien is null
     or cardinality(p_listen) > 100 or cardinality(p_kategorien) > 8
     or cardinality(p_listen) + cardinality(p_kategorien) = 0
     or (cardinality(p_listen) > 0 and array_ndims(p_listen) <> 1)
     or (cardinality(p_kategorien) > 0 and array_ndims(p_kategorien) <> 1)
     or array_position(p_listen, null) is not null or array_position(p_kategorien, null) is not null then
    raise exception using errcode = '22023', message = 'Bitte gültige Listen oder Kategorien auswählen.';
  end if;
  if exists (select 1 from unnest(p_kategorien) k where k not in
      ('Top-Arbeitgeber', 'Beliebt bei Studierenden', 'Große Unternehmen', 'Börsennotiert', 'Innovation', 'Wachstum & Startups', 'Top-Gehalt Tech', 'Bayern')) then
    raise exception using errcode = '22023', message = 'Unbekannte Ranglisten-Kategorie.';
  end if;
  if exists (select 1 from unnest(p_listen) gewaehlt(id)
             where not exists (select 1 from public.ranking_ausgaben_aktuell() a where a.liste_id = gewaehlt.id)) then
    raise exception using errcode = '22023', message = 'Eine ausgewählte Liste ist unbekannt oder nicht mehr verfügbar.';
  end if;
  return true;
end $$;
revoke all on function public.ranking_filter_gueltig(text[], text[]) from public, anon;
grant execute on function public.ranking_filter_gueltig(text[], text[]) to authenticated, service_role;

-- Gleiche Signatur, Spalten und Ergebnismenge wie 041 (036 ruft sie auf). Als SQL-Funktion ohne SET-Klausel wird sie wie pendel_stellen
-- (036) in die PostgREST-Abfrage eingebaut: Filter, Sortierung und LIMIT greifen direkt auf jobs, nichts wird vorab materialisiert.
-- Unterschiede zu 041: die Firmen der gewählten Listen kommen als Menge (Hash-Join statt Lateral je Stelle), der Kategorie-Test ebenso.
-- Die Eingabeprüfung steht wie pendelfilter_gueltig in 036 nur mit Parametern im WHERE: Postgres zieht sie als One-Time Filter vor den
-- Scan, sie wirft 22023 also auch ohne Treffer (ein Aufruf je Abfrage, nicht je Zeile).
create or replace function public.ranking_stellen(p_listen text[] default '{}', p_kategorien text[] default '{}')
returns table(
  id text, unternehmen text, titel text, ort text, staedte text[], remote boolean,
  arbeitsmodell text, vertragsart text, abteilung text, erfahrungslevel text, url text,
  erstmals_gesehen date, text text, land text, groesse_klasse text, kategorie text[],
  companies jsonb, rang integer, deutsch_stufe smallint, passung_sortwert integer,
  f_gehalt_min integer, f_gehalt_max integer, f_erfahrung smallint, f_abschluss smallint, f_fuehrung boolean,
  f_vertrieb text, f_buerotage smallint, f_remote_gebiet text, f_workation boolean, f_befristet boolean,
  f_urlaubstage smallint, f_variabel boolean, f_vermittler boolean, f_kundenbranche text[], f_ghost text[],
  f_schaetz_min integer, f_schaetz_max integer, f_schaetz_quelle text, f_schaetz_anzahl smallint,
  dublette_von text, gruppe_staedte text[], gruppe_remote boolean,
  mitarbeitende_ca integer, eigentuemer text[], geschaeftsmodell text
)
language sql stable security invoker as $$
  select j.id, j.unternehmen, j.titel, j.ort, j.staedte, j.remote, j.arbeitsmodell, j.vertragsart, j.abteilung,
    j.erfahrungslevel, j.url, j.erstmals_gesehen, j.text, j.land, c.groesse_klasse, c.kategorie,
    jsonb_build_object('groesse_klasse', c.groesse_klasse, 'kategorie', c.kategorie, 'groesse_rang', c.groesse_rang,
      'groesse_sort', c.groesse_sort, 'mitarbeitende_ca', c.mitarbeitende_ca, 'eigentuemer', c.eigentuemer,
      'geschaeftsmodell', c.geschaeftsmodell),
    case when (select count(distinct g) from unnest(p_listen) g) = 1 then z.rang else null::integer end,
    j.deutsch_stufe,
    (select e.passung_sortwert from public.cv_ergebnisse e where e.owner_id = auth.uid() and e.job_id = j.id),
    j.f_gehalt_min, j.f_gehalt_max, j.f_erfahrung, j.f_abschluss, j.f_fuehrung, j.f_vertrieb, j.f_buerotage,
    j.f_remote_gebiet, j.f_workation, j.f_befristet, j.f_urlaubstage, j.f_variabel, j.f_vermittler, j.f_kundenbranche,
    j.f_ghost, j.f_schaetz_min, j.f_schaetz_max, j.f_schaetz_quelle, j.f_schaetz_anzahl, j.dublette_von,
    j.gruppe_staedte, j.gruppe_remote, c.mitarbeitende_ca, c.eigentuemer, c.geschaeftsmodell
  from public.jobs j
  join public.companies c on c.name = j.unternehmen and c.aktiv
  left join (select f.unternehmen, min(f.rang) as rang
             from public.ranking_firmen f join public.ranking_ausgaben_aktuell() a on a.id = f.ausgabe_id
             where a.liste_id = any(p_listen)
             group by f.unternehmen) z on z.unternehmen = j.unternehmen
  -- Nur Parameter, keine Spalten: Postgres wertet die Prüfung einmal vor dem Scan aus (One-Time Filter), auch ohne Treffer.
  where public.ranking_filter_gueltig(p_listen, p_kategorien) and j.status = 'offen' and j.sichtbar
    and (cardinality(p_listen) = 0 or z.unternehmen is not null)
    and (cardinality(p_kategorien) = 0 or j.unternehmen in (
      select k.unternehmen
      from public.ranking_kategorien((select array_agg(c2.name) from public.companies c2 where c2.aktiv)) k
      where k.kategorie = any(p_kategorien)))
$$;
revoke all on function public.ranking_stellen(text[], text[]) from public, anon, authenticated;
grant execute on function public.ranking_stellen(text[], text[]) to authenticated, service_role;

-- Wie 036, als SQL-Funktion (ranking_stellen wird darin ebenfalls eingebaut); Pendelprüfung je Zeile wie pendel_stellen.
create or replace function public.ranking_pendel_stellen(p_listen text[], p_kategorien text[], p_max integer, p_nur_bekannt boolean)
returns table(
  id text, unternehmen text, titel text, ort text, staedte text[], remote boolean,
  arbeitsmodell text, vertragsart text, abteilung text, erfahrungslevel text, url text,
  erstmals_gesehen date, text text, land text, groesse_klasse text, kategorie text[],
  companies jsonb, rang integer, deutsch_stufe smallint, passung_sortwert integer,
  f_gehalt_min integer, f_gehalt_max integer, f_erfahrung smallint, f_abschluss smallint, f_fuehrung boolean,
  f_vertrieb text, f_buerotage smallint, f_remote_gebiet text, f_workation boolean, f_befristet boolean,
  f_urlaubstage smallint, f_variabel boolean, f_vermittler boolean, f_kundenbranche text[], f_ghost text[],
  f_schaetz_min integer, f_schaetz_max integer, f_schaetz_quelle text, f_schaetz_anzahl smallint,
  dublette_von text, gruppe_staedte text[], gruppe_remote boolean,
  mitarbeitende_ca integer, eigentuemer text[], geschaeftsmodell text
)
language sql stable security invoker as $$
  select r.* from public.ranking_stellen(p_listen, p_kategorien) r
  where public.pendel_passt(r.id, p_max, p_nur_bekannt) and public.pendelfilter_gueltig(p_max, p_nur_bekannt)
$$;
revoke all on function public.ranking_pendel_stellen(text[], text[], integer, boolean) from public, anon, authenticated;
grant execute on function public.ranking_pendel_stellen(text[], text[], integer, boolean) to authenticated, service_role;

commit;
