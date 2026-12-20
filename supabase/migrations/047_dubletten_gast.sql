-- Migration 047: Gäste sehen keine Dubletten (Q869) und filtern über die Städte der Gruppe (Q953). Im Supabase SQL Editor
-- ausführen (mehrfach ausführbar). Enthält 045 vollständig. Ist 045 noch nicht eingespielt, genügt 047. 045 danach nie mehr ausführen
-- (es setzt den Gast-Zweig zurück). Künftige Änderungen an facetten() bauen auf 047 auf.
-- anon darf dublette_von, gruppe_staedte und gruppe_remote lesen (die Website nutzt dublette_von nur zum Filtern); Q130-Spalten bleiben sonst gesperrt.
-- Gast-Zweig von facetten(): wie 045, zusätzlich nur Haupteinträge und Städte/Remote der ganzen Gruppe. Angemeldeten-Zweig wortgleich 045.
-- Nach 048 nicht erneut ausführen: 047 würde facetten() auf die langsame Fassung (liest jobs) zurücksetzen.
do $$ begin
  if to_regclass('public.facetten_vorrat') is not null then
    raise exception '048 ist eingespielt: 045/047 nicht erneut ausführen (setzt facetten() auf die langsame Fassung zurück). Es wurde nichts geändert.';
  end if;
end $$;
begin;
grant select (dublette_von, gruppe_staedte, gruppe_remote) on public.jobs to anon;

create or replace function public.facetten() returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare erg jsonb;
begin
  if auth.uid() is null or current_user = 'anon' then  -- doppelt: die Rolle allein reicht, Gäste nie in den neuen Zweig
    with j as (
      select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
             j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
             j.remote or coalesce(j.gruppe_remote, false) remote, j.land
      from public.jobs j join public.companies c on c.name = j.unternehmen
      where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null  -- 047: Gäste ohne Dubletten
    ),
    r as (
      select case when grouping(groesse_klasse) = 0 then 'groesse' when grouping(erfahrungslevel) = 0 then 'level'
                  when grouping(arbeitsmodell) = 0 then 'modell' when grouping(vertragsart) = 0 then 'vertrag'
                  when grouping(abteilung) = 0 then 'bereich' when grouping(unternehmen) = 0 then 'firma'
                  else 'land' end g,
             coalesce(groesse_klasse, erfahrungslevel, arbeitsmodell, vertragsart, abteilung, unternehmen, land) w,
             count(*) n
      from j
      group by grouping sets ((groesse_klasse), (erfahrungslevel), (arbeitsmodell), (vertragsart), (abteilung), (unternehmen), (land))
      union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
      union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
      union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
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
           j.f_vertrieb, case j.f_fuehrung when true then 'mit' when false then 'ohne' end f_fuehrung,
           j.f_abschluss::text f_abschluss, c.eigentuemer, c.geschaeftsmodell, j.f_kundenbranche,
           j.f_remote_gebiet
    from public.jobs j join public.companies c on c.name = j.unternehmen
    where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null
      and not exists (select 1 from public.sperrliste s where s.owner_id = auth.uid() and s.unternehmen = j.unternehmen)
  ),
  r as (
    select case when grouping(groesse_klasse) = 0 then 'groesse' when grouping(erfahrungslevel) = 0 then 'level'
                when grouping(arbeitsmodell) = 0 then 'modell' when grouping(vertragsart) = 0 then 'vertrag'
                when grouping(abteilung) = 0 then 'bereich' when grouping(unternehmen) = 0 then 'firma'
                when grouping(land) = 0 then 'land' when grouping(f_vertrieb) = 0 then 'vertrieb'
                when grouping(f_fuehrung) = 0 then 'fuehrung' when grouping(f_abschluss) = 0 then 'abschluss'
                when grouping(geschaeftsmodell) = 0 then 'geschaeftsmodell' else 'remote_gebiet' end g,
           coalesce(groesse_klasse, erfahrungslevel, arbeitsmodell, vertragsart, abteilung, unternehmen, land, f_vertrieb,
                    f_fuehrung, f_abschluss, geschaeftsmodell, f_remote_gebiet) w,
           count(*) n
    from j
    group by grouping sets ((groesse_klasse), (erfahrungslevel), (arbeitsmodell), (vertragsart), (abteilung), (unternehmen),
                            (land), (f_vertrieb), (f_fuehrung), (f_abschluss), (geschaeftsmodell), (f_remote_gebiet))
    union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
    union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
    union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
    union all select 'eigentuemer', w, count(*) from j, unnest(j.eigentuemer) w group by w
    union all select 'kundenbranche', w, count(*) from j, unnest(j.f_kundenbranche) w group by w
  )
  select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
  from (select g, jsonb_object_agg(w, n) o from r
        where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
  return erg;
end $$;
grant execute on function public.facetten() to anon, authenticated;
commit;
