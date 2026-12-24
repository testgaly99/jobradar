-- Migration 060: Volltext-Ranking (24.12.2026, Integration von db-verkleinern/052 mit Ladezeiten/059). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Zweck: ranking_stellen/ranking_pendel_stellen bekommen den letzten Parameter p_volltext (Standard false); bei true liefert die Spalte text den Volltext
--   (Text oder Abschnittstext, volltext-Suche und Ausschlusswörter der Website), sonst j.text. Die Funktionen sind wortgleich zu 059 (inlinefähige SQL-Funktionen
--   ohne SET, Eingabeprüfung per ranking_filter_gueltig aus 059), nur mit dem Parameter; 052 legte sie früher als plpgsql neu an (= die 059-Ursachen).
-- Reihenfolge: nach 059 (und 052), vor dem Web-Deploy des Volltext-Codes; die alte Web-Version ruft mit 2 bzw. 4 Argumenten, der Standardwert greift.
--   059 nach 060 nie erneut ausführen (es würde die Fassungen ohne p_volltext als zweite Überladung zurückbringen → PGRST203); 036/041 ebenso nicht.
-- Setzt voraus: 052 (abschnitte_text, volltext(jobs)) und 059 (ranking_filter_gueltig, View stellen_passung ohne volltext(stellen_passung)).
-- volltext(stellen_passung) hängt am View-Typ und fällt mit dem `drop view` aus 059 weg; sie wird hier wortgleich zu 052 neu angelegt.
begin;

-- Erst die Fassungen ohne p_volltext entfernen (ranking_pendel_stellen zuerst, sie ruft ranking_stellen auf); beim Wiederholen sind sie schon weg.
drop function if exists public.ranking_pendel_stellen(text[], text[], integer, boolean);
drop function if exists public.ranking_stellen(text[], text[]);

create or replace function public.ranking_stellen(p_listen text[] default '{}', p_kategorien text[] default '{}', p_volltext boolean default false)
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
    j.erfahrungslevel, j.url, j.erstmals_gesehen,
    case when p_volltext then coalesce(nullif(j.text, ''), public.abschnitte_text(j.abschnitte)) else j.text end, j.land, c.groesse_klasse, c.kategorie,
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
revoke all on function public.ranking_stellen(text[], text[], boolean) from public, anon, authenticated;
grant execute on function public.ranking_stellen(text[], text[], boolean) to authenticated, service_role;

create or replace function public.ranking_pendel_stellen(p_listen text[], p_kategorien text[], p_max integer, p_nur_bekannt boolean, p_volltext boolean default false)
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
  select r.* from public.ranking_stellen(p_listen, p_kategorien, p_volltext) r
  where public.pendel_passt(r.id, p_max, p_nur_bekannt) and public.pendelfilter_gueltig(p_max, p_nur_bekannt)
$$;
revoke all on function public.ranking_pendel_stellen(text[], text[], integer, boolean, boolean) from public, anon, authenticated;
grant execute on function public.ranking_pendel_stellen(text[], text[], integer, boolean, boolean) to authenticated, service_role;

create or replace function public.volltext(j public.stellen_passung) returns text
language sql stable as $$
  select coalesce(nullif(j.text, ''), public.abschnitte_text(j.abschnitte), '')
$$;
revoke all on function public.volltext(public.stellen_passung) from public, anon;
grant execute on function public.volltext(public.stellen_passung) to authenticated, service_role;

commit;
