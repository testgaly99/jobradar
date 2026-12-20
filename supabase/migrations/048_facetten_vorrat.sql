-- Migration 048: Facetten-Vorrat (Ladezeit der Stellenseite, 20.12.2026). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Erst nach 047 einspielen. 045 und 047 danach nie mehr ausführen (sie setzen facetten() auf die langsame Fassung zurück).
-- Künftige Facetten-Änderungen gehören in public.facetten_vorrat_auffrischen(); facetten() und ranking_katalog() lesen nur noch den Vorrat.
-- Bisher las jeder Seitenaufruf mehrmals die ganze Tabelle jobs (facetten(), ranking_katalog()); auf der kleinen Instanz brach das mit 57014 ab.
-- Jetzt rechnet public.facetten_vorrat_auffrischen() die Zahlen je Firma stündlich vor (pg_cron, Minute 7); gelesen wird nur die kleine Tabelle.
-- shortcut: Stellen-Änderungen erscheinen in den Zahlen bis zu 1 h später (die Liste bleibt live); Vorrat je Stunde komplett neu bauen reicht, solange
-- das Auffrischen unter ca. 5 s bleibt, danach inkrementell je Firma oder nach jedem Lauf der Pipeline anstoßen.
-- Schlüssel ist der Firmenname: companies.name ist Primärschlüssel (eindeutig), die Firmen-RLS bestimmt, wer welche Firma sieht.
begin;

create table if not exists public.facetten_vorrat (
  variante text not null check (variante in ('gast', 'konto', 'katalog')),
  unternehmen text not null,
  gruppe text not null,
  wert text not null,
  anzahl bigint not null,
  aufgefrischt_am timestamptz not null default now(),
  primary key (variante, unternehmen, gruppe, wert)
);
alter table public.facetten_vorrat enable row level security;
-- Supabase vergibt auf neue Tabellen automatisch alle Rechte an anon/authenticated: ausdrücklich zurücknehmen, nur Lesen freigeben.
revoke all on public.facetten_vorrat from public, anon, authenticated;
grant select on public.facetten_vorrat to anon, authenticated;
drop policy if exists facetten_vorrat_lesen on public.facetten_vorrat;
drop policy if exists facetten_vorrat_lesen_gast on public.facetten_vorrat;
drop policy if exists facetten_vorrat_lesen_konto on public.facetten_vorrat;
-- Gäste lesen nur die Gast-Zahlen (Konto-Facetten und Katalog bekommen bisher nur Angemeldete); die Firmen-RLS entscheidet über die Firmen.
create policy facetten_vorrat_lesen_gast on public.facetten_vorrat for select to anon
  using (variante = 'gast' and unternehmen in (select c.name from public.companies c));
create policy facetten_vorrat_lesen_konto on public.facetten_vorrat for select to authenticated
  using (unternehmen in (select c.name from public.companies c));

-- Logik wortgleich zu facetten() aus 047, zusätzlich je Firma gruppiert. 'konto' ohne Sperrliste und ohne Sichtbarkeit (beides beim Lesen).
create or replace function public.facetten_vorrat_auffrischen() returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.facetten_vorrat;

  insert into public.facetten_vorrat(variante, unternehmen, gruppe, wert, anzahl)
  with j as (
    select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
           j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
           j.remote or coalesce(j.gruppe_remote, false) remote, j.land
    from public.jobs j join public.companies c on c.name = j.unternehmen
    where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null
  ),
  r0 as (
    select unternehmen,
           case when grouping(groesse_klasse) = 0 then 'groesse' when grouping(erfahrungslevel) = 0 then 'level'
                when grouping(arbeitsmodell) = 0 then 'modell' when grouping(vertragsart) = 0 then 'vertrag'
                when grouping(abteilung) = 0 then 'bereich' when grouping(land) = 0 then 'land' else 'firma' end g,
           coalesce(groesse_klasse, erfahrungslevel, arbeitsmodell, vertragsart, abteilung, land) w, count(*) n
    from j
    group by grouping sets ((unternehmen, groesse_klasse), (unternehmen, erfahrungslevel), (unternehmen, arbeitsmodell),
                            (unternehmen, vertragsart), (unternehmen, abteilung), (unternehmen, land), (unternehmen))
  ),
  r as (
    select unternehmen, g, case when g = 'firma' then unternehmen else w end w, n from r0
    union all select unternehmen, 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by unternehmen, w
    union all select unternehmen, 'stadt', w, count(*) from j, unnest(j.staedte) w group by unternehmen, w
    union all select unternehmen, 'stadt', 'Remote', count(*) from j where remote group by unternehmen
  )
  select 'gast', unternehmen, g, w, sum(n) from r
  where w is not null and w <> '' and lower(w) <> 'unbekannt' group by unternehmen, g, w;

  insert into public.facetten_vorrat(variante, unternehmen, gruppe, wert, anzahl)
  with j as (
    select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
           j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
           j.remote or coalesce(j.gruppe_remote, false) remote, j.land,
           j.f_vertrieb, case j.f_fuehrung when true then 'mit' when false then 'ohne' end f_fuehrung,
           j.f_abschluss::text f_abschluss, c.eigentuemer, c.geschaeftsmodell, j.f_kundenbranche,
           j.f_remote_gebiet
    from public.jobs j join public.companies c on c.name = j.unternehmen
    where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null
  ),
  r0 as (
    select unternehmen,
           case when grouping(groesse_klasse) = 0 then 'groesse' when grouping(erfahrungslevel) = 0 then 'level'
                when grouping(arbeitsmodell) = 0 then 'modell' when grouping(vertragsart) = 0 then 'vertrag'
                when grouping(abteilung) = 0 then 'bereich' when grouping(land) = 0 then 'land'
                when grouping(f_vertrieb) = 0 then 'vertrieb' when grouping(f_fuehrung) = 0 then 'fuehrung'
                when grouping(f_abschluss) = 0 then 'abschluss' when grouping(geschaeftsmodell) = 0 then 'geschaeftsmodell'
                when grouping(f_remote_gebiet) = 0 then 'remote_gebiet' else 'firma' end g,
           coalesce(groesse_klasse, erfahrungslevel, arbeitsmodell, vertragsart, abteilung, land, f_vertrieb,
                    f_fuehrung, f_abschluss, geschaeftsmodell, f_remote_gebiet) w, count(*) n
    from j
    group by grouping sets ((unternehmen, groesse_klasse), (unternehmen, erfahrungslevel), (unternehmen, arbeitsmodell),
                            (unternehmen, vertragsart), (unternehmen, abteilung), (unternehmen, land), (unternehmen, f_vertrieb),
                            (unternehmen, f_fuehrung), (unternehmen, f_abschluss), (unternehmen, geschaeftsmodell),
                            (unternehmen, f_remote_gebiet), (unternehmen))
  ),
  r as (
    select unternehmen, g, case when g = 'firma' then unternehmen else w end w, n from r0
    union all select unternehmen, 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by unternehmen, w
    union all select unternehmen, 'stadt', w, count(*) from j, unnest(j.staedte) w group by unternehmen, w
    union all select unternehmen, 'stadt', 'Remote', count(*) from j where remote group by unternehmen
    union all select unternehmen, 'eigentuemer', w, count(*) from j, unnest(j.eigentuemer) w group by unternehmen, w
    union all select unternehmen, 'kundenbranche', w, count(*) from j, unnest(j.f_kundenbranche) w group by unternehmen, w
  )
  select 'konto', unternehmen, g, w, sum(n) from r
  where w is not null and w <> '' and lower(w) <> 'unbekannt' group by unternehmen, g, w;

  -- ranking_katalog(): offene sichtbare Stellen je aktiver Firma (wie 010, ohne Dubletten-Filter)
  insert into public.facetten_vorrat(variante, unternehmen, gruppe, wert, anzahl)
  select 'katalog', j.unternehmen, 'stellen', 'offen', count(*)
  from public.jobs j join public.companies c on c.name = j.unternehmen and c.aktiv
  where j.status = 'offen' and j.sichtbar group by j.unternehmen;
end $$;
revoke all on function public.facetten_vorrat_auffrischen() from public, anon, authenticated;
grant execute on function public.facetten_vorrat_auffrischen() to service_role;

-- facetten(): liest nur den Vorrat; gleiches JSON wie 047. Zweige und Sichtbarkeit wie bisher (Firmen-RLS über den Join auf companies).
create or replace function public.facetten() returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare erg jsonb;
begin
  if auth.uid() is null or current_user = 'anon' then  -- doppelt: die Rolle allein reicht, Gäste nie in den neuen Zweig
    select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
    from (select s.gruppe g, jsonb_object_agg(s.wert, s.n) o
          from (select v.gruppe, v.wert, sum(v.anzahl)::bigint n
                from public.facetten_vorrat v join public.companies c on c.name = v.unternehmen and c.aktiv
                where v.variante = 'gast' group by v.gruppe, v.wert) s
          group by s.gruppe) t;
    return erg;
  end if;
  select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
  from (select s.gruppe g, jsonb_object_agg(s.wert, s.n) o
        from (select v.gruppe, v.wert, sum(v.anzahl)::bigint n
              from public.facetten_vorrat v join public.companies c on c.name = v.unternehmen and c.aktiv
              where v.variante = 'konto'
                and not exists (select 1 from public.sperrliste sp where sp.owner_id = auth.uid() and sp.unternehmen = v.unternehmen)
              group by v.gruppe, v.wert) s
        group by s.gruppe) t;
  return erg;
end $$;
grant execute on function public.facetten() to anon, authenticated;

-- ranking_katalog(): je Liste die Summe der Vorratszahlen ihrer aktuellen, sichtbaren, aktiven Firmen (jede Firma einmal je Liste).
-- security definer (wie ranking_kategorien in 016): als invoker prüfte die Policy ranking_firmen_lesen (016) für jede der Zeilen
-- ranking_ausgabe_aktuell() und firma_sichtbar() einzeln (lokal 370 ms bei 1.500 Zeilen). Dieselbe Sichtbarkeit steht hier selbst:
-- nur Angemeldete (auth.uid()), nur aktuelle Ausgaben (ranking_ausgabe_aktuell enthält aktive Liste + freigegeben), Firmen aus
-- sichtbare_firmen() (einmal berechnet, wie in 043) und aktiv. Ausführbar bleibt die Funktion nur für authenticated/service_role.
create or replace function public.ranking_katalog()
returns table(id text, name text, anzahl bigint)
language sql stable security definer set search_path = '' as $$
  select l.id, l.name, coalesce(sum(v.anzahl), 0)::bigint
  from public.ranking_listen l
  join (select distinct a.liste_id, f.unternehmen
        from public.ranking_ausgaben a
        left join public.ranking_firmen f on f.ausgabe_id = a.id
        where public.ranking_ausgabe_aktuell(a.id)) lf on lf.liste_id = l.id
  left join (select c.name from public.companies c
             where c.aktiv and c.name in (select public.sichtbare_firmen())) c on c.name = lf.unternehmen
  left join public.facetten_vorrat v on v.variante = 'katalog' and v.unternehmen = c.name
  where auth.uid() is not null
  group by l.id, l.name
  order by l.name, l.id;
$$;
revoke all on function public.ranking_katalog() from public, anon, authenticated;
grant execute on function public.ranking_katalog() to authenticated, service_role;

-- pg_cron nur, wenn verfügbar (lokale Tests ohne pg_cron laufen trotzdem). Vorhandene Jobs gleichen Namens werden ersetzt.
do $$ begin
  if exists (select 1 from pg_catalog.pg_available_extensions where name = 'pg_cron') then
    begin
      create extension if not exists pg_cron;
      perform cron.unschedule(jobid) from cron.job where jobname in ('facetten-vorrat', 'facetten-vorrat-aufraeumen');
      perform cron.schedule('facetten-vorrat', '7 * * * *', 'select public.facetten_vorrat_auffrischen()');
      perform cron.schedule('facetten-vorrat-aufraeumen', '37 3 * * *',
        $c$delete from cron.job_run_details where end_time < now() - interval '7 days'$c$);
    exception when others then
      raise warning 'pg_cron konnte nicht eingerichtet werden (%): Vorrat stündlich anders auffrischen', sqlerrm;
    end;
  else
    raise notice 'pg_cron nicht verfügbar: facetten_vorrat_auffrischen() manuell oder per Zeitplan aufrufen';
  end if;
end $$;

select public.facetten_vorrat_auffrischen();
commit;
