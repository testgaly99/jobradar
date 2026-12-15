-- Migration 042: Gäste sehen keine Dubletten (Q869). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- anon darf die Spalte dublette_von lesen (nur zum Filtern "is null"; Q130-Spalten bleiben sonst gesperrt), und der
-- Gast-Zweig von facetten() zählt wie der Angemeldeten-Zweig nur Haupteinträge. Funktion sonst wortgleich 033.
begin;
grant select (dublette_von) on public.jobs to anon;

-- ---------- facetten(): Gäste wie 005, Angemeldete mit neuen Gruppen, nur Haupteinträge, ohne gesperrte Firmen ----------
-- plpgsql statt sql: PostgreSQL plant nur den ausgeführten Zweig, der Gast-Zweig berührt so keine Spalte, die anon nicht
-- lesen darf. Dubletten zählen über den Haupteintrag mit den Städten der ganzen Gruppe (wie der Stadt-Filter der Website).
-- Schlüssel wie die Adresse der Website: fuehrung "mit"/"ohne", abschluss "1".."4".
create or replace function public.facetten() returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare erg jsonb;
begin
  if auth.uid() is null or current_user = 'anon' then  -- doppelt: die Rolle allein reicht, Gäste nie in den neuen Zweig
    with j as (
      select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
             j.abteilung, j.unternehmen, j.staedte, j.remote, j.land
      from public.jobs j join public.companies c on c.name = j.unternehmen
      where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null  -- 042: Gäste ohne Dubletten
    ),
    r as (
      select 'groesse' g, groesse_klasse w, count(*) n from j group by 2
      union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
      union all select 'level', erfahrungslevel, count(*) from j group by 2
      union all select 'modell', arbeitsmodell, count(*) from j group by 2
      union all select 'vertrag', vertragsart, count(*) from j group by 2
      union all select 'bereich', abteilung, count(*) from j group by 2
      union all select 'firma', unternehmen, count(*) from j group by 2
      union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
      union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
      union all select 'land', land, count(*) from j group by 2
    )
    select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
    from (select g, jsonb_object_agg(w, n) o from r
          where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
    return erg;
  end if;
  with j as (
    select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
           j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
           j.remote or coalesce(j.gruppe_remote, false) remote, j.land,
           j.f_vertrieb, j.f_fuehrung, j.f_abschluss, c.eigentuemer, c.geschaeftsmodell, j.f_kundenbranche,
           j.f_remote_gebiet
    from public.jobs j join public.companies c on c.name = j.unternehmen
    where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null
      and not exists (select 1 from public.sperrliste s where s.owner_id = auth.uid() and s.unternehmen = j.unternehmen)
  ),
  r as (
    select 'groesse' g, groesse_klasse w, count(*) n from j group by 2
    union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
    union all select 'level', erfahrungslevel, count(*) from j group by 2
    union all select 'modell', arbeitsmodell, count(*) from j group by 2
    union all select 'vertrag', vertragsart, count(*) from j group by 2
    union all select 'bereich', abteilung, count(*) from j group by 2
    union all select 'firma', unternehmen, count(*) from j group by 2
    union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
    union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
    union all select 'land', land, count(*) from j group by 2
    union all select 'vertrieb', f_vertrieb, count(*) from j group by 2
    union all select 'fuehrung', case f_fuehrung when true then 'mit' when false then 'ohne' end, count(*) from j group by 2
    union all select 'abschluss', f_abschluss::text, count(*) from j group by 2
    union all select 'eigentuemer', w, count(*) from j, unnest(j.eigentuemer) w group by w
    union all select 'geschaeftsmodell', geschaeftsmodell, count(*) from j group by 2
    union all select 'kundenbranche', w, count(*) from j, unnest(j.f_kundenbranche) w group by w
    union all select 'remote_gebiet', f_remote_gebiet, count(*) from j group by 2
  )
  select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
  from (select g, jsonb_object_agg(w, n) o from r
        where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
  return erg;
end $$;
grant execute on function public.facetten() to anon, authenticated;
commit;
