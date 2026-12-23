-- Migration 052 – Volltext über Abschnitte (Plan „Datenbank verkleinern“, Task 7)
-- Zweck: Seit Task 6 steht bei Stellen mit Abschnitten text = NULL. public.volltext(zeile) liefert den durchsuchbaren Anzeigentext:
--   coalesce(nullif(text,''), Abschnitte, ''). PostgREST bietet jede Funktion „zeile → Wert“ im Schema public als berechnetes Feld an
--   (?volltext=ilike.*sap*), die Website sucht und schließt Wörter damit über Text und Abschnitte aus (web/lib/filter.ts).
-- Reihenfolge: nach 051 (und Task 6 im Code). Mehrfach ausführbar. Keine Daten werden geändert.
-- 036/041 nach 052 nie erneut ausführen (zweite Überladung `ranking_stellen` → PGRST203).
-- Rechte: wie die Spalte text (Migration 007) nur für angemeldete Konten und service_role; Gäste bekommen 42501.
begin;

-- Nur für die Suche (R8): alle Titel und Punkte stehen wörtlich darin (Anführungszeichen als " zurück, Zeilenumbrüche/Backslashes bleiben JSON-escaped),
-- Reihenfolge und Trenner folgen NICHT dem Format R1 von Python als_text. Nur eingebaute C-Funktionen, keine Unterabfrage je Zeile.
-- Ohne "set search_path": nur dann kann PostgreSQL die SQL-Funktionen in die Abfrage einsetzen (Inlining); sicher, weil sie nicht security definer sind
-- und nur voll qualifizierte bzw. pg_catalog-Namen benutzen. $[*].* nimmt lax alle Werte der Abschnitt-Objekte (auch unerwartete Schlüssel: harmlos,
-- nur etwas mehr Suchtext); Nicht-Objekte im Array liefern nichts.
create or replace function public.abschnitte_text(a jsonb) returns text
language sql immutable as $$
  select case when pg_catalog.jsonb_typeof(a) = 'array'
    then nullif(pg_catalog.replace(pg_catalog.jsonb_path_query_array(a, '$[*].*')::text, '\"', '"'), '[]') end
$$;

create or replace function public.volltext(j public.jobs) returns text
language sql stable as $$
  select coalesce(nullif(j.text, ''), public.abschnitte_text(j.abschnitte), '')
$$;

create or replace function public.volltext(j public.stellen_passung) returns text
language sql stable as $$
  select coalesce(nullif(j.text, ''), public.abschnitte_text(j.abschnitte), '')
$$;

revoke all on function public.abschnitte_text(jsonb), public.volltext(public.jobs), public.volltext(public.stellen_passung) from public, anon;
grant execute on function public.abschnitte_text(jsonb), public.volltext(public.jobs), public.volltext(public.stellen_passung) to authenticated, service_role;

-- ranking_stellen genau wie 041; Änderungen (R9/R9b): neuer letzter Parameter p_volltext (Standard false) und Spalte text = Text oder Abschnittstext,
-- aber nur bei p_volltext = true. Grund: die Ranking-Funktionen haben einen anonymen Rückgabetyp ohne abschnitte (kein volltext()), und den
-- Abschnittstext aus dem gepackten JSON zu bauen kostet je Zeile Zeit; ohne Suche (jeder Seitenaufruf) soll es entfallen. Die Website setzt
-- p_volltext nur bei Volltextsuche/Ausschlusswörtern. ranking_pendel_stellen (036) reicht den Schalter durch.
-- Reihenfolge live: 052 vor dem Web-Deploy; die alte Web-Version ruft mit 2 bzw. 4 Argumenten, der Standardwert greift.
-- Neue Signaturen: erst die alten Fassungen entfernen (ranking_pendel_stellen zuerst, sie ruft ranking_stellen auf).
drop function if exists public.ranking_pendel_stellen(text[],text[],integer,boolean);
drop function if exists public.ranking_stellen(text[],text[]);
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
language plpgsql stable security invoker set search_path = '' as $$
declare eine_liste boolean;
begin
  if p_listen is null or p_kategorien is null
     or cardinality(p_listen)>100 or cardinality(p_kategorien)>8
     or cardinality(p_listen)+cardinality(p_kategorien)=0
     or (cardinality(p_listen)>0 and array_ndims(p_listen)<>1)
     or (cardinality(p_kategorien)>0 and array_ndims(p_kategorien)<>1)
     or array_position(p_listen,null) is not null or array_position(p_kategorien,null) is not null then
    raise exception using errcode='22023', message='Bitte gültige Listen oder Kategorien auswählen.';
  end if;
  if exists(select 1 from unnest(p_kategorien) k where k not in
      ('Top-Arbeitgeber','Beliebt bei Studierenden','Große Unternehmen','Börsennotiert','Innovation','Wachstum & Startups','Top-Gehalt Tech','Bayern')) then
    raise exception using errcode='22023', message='Unbekannte Ranglisten-Kategorie.';
  end if;
  if exists(select 1 from unnest(p_listen) gewaehlt(id)
    where not exists(select 1 from public.ranking_listen l join public.ranking_ausgaben a on a.liste_id=l.id
                      where l.id=gewaehlt.id and public.ranking_ausgabe_aktuell(a.id))) then
    raise exception using errcode='22023', message='Eine ausgewählte Liste ist unbekannt oder nicht mehr verfügbar.';
  end if;
  select count(distinct g.id)=1 into eine_liste from unnest(p_listen) g(id);
  return query
    select j.id,j.unternehmen,j.titel,j.ort,j.staedte,j.remote,j.arbeitsmodell,j.vertragsart,j.abteilung,
      j.erfahrungslevel,j.url,j.erstmals_gesehen,case when p_volltext then coalesce(nullif(j.text,''),public.abschnitte_text(j.abschnitte)) else j.text end,j.land,c.groesse_klasse,c.kategorie,
      jsonb_build_object('groesse_klasse',c.groesse_klasse,'kategorie',c.kategorie,'groesse_rang',c.groesse_rang,
        'groesse_sort',c.groesse_sort,'mitarbeitende_ca',c.mitarbeitende_ca,'eigentuemer',c.eigentuemer,
        'geschaeftsmodell',c.geschaeftsmodell),
      case when eine_liste then zuordnung.rang else null::integer end,j.deutsch_stufe,
      (select e.passung_sortwert from public.cv_ergebnisse e
        where e.owner_id = auth.uid() and e.job_id = j.id),
      j.f_gehalt_min,j.f_gehalt_max,j.f_erfahrung,j.f_abschluss,j.f_fuehrung,j.f_vertrieb,j.f_buerotage,
      j.f_remote_gebiet,j.f_workation,j.f_befristet,j.f_urlaubstage,j.f_variabel,j.f_vermittler,j.f_kundenbranche,
      j.f_ghost,j.f_schaetz_min,j.f_schaetz_max,j.f_schaetz_quelle,j.f_schaetz_anzahl,j.dublette_von,
      j.gruppe_staedte,j.gruppe_remote,c.mitarbeitende_ca,c.eigentuemer,c.geschaeftsmodell
    from public.jobs j join public.companies c on c.name=j.unternehmen and c.aktiv
    join lateral (
      select count(*) anzahl,min(f.rang) rang from public.ranking_firmen f
      join public.ranking_ausgaben a on a.id=f.ausgabe_id
      where f.unternehmen=j.unternehmen and a.liste_id=any(p_listen) and public.ranking_ausgabe_aktuell(a.id)
    ) zuordnung on cardinality(p_listen)=0 or zuordnung.anzahl>0
    where j.status='offen' and j.sichtbar
      and (cardinality(p_kategorien)=0 or exists(
        select 1 from public.ranking_kategorien(array[j.unternehmen]) k where k.kategorie=any(p_kategorien)
      ));
end $$;
revoke all on function public.ranking_stellen(text[],text[],boolean) from public, anon, authenticated;
grant execute on function public.ranking_stellen(text[],text[],boolean) to authenticated, service_role;

create or replace function public.ranking_pendel_stellen(p_listen text[],p_kategorien text[],p_max integer,p_nur_bekannt boolean,p_volltext boolean default false)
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
) language plpgsql stable security invoker set search_path = '' as $$
begin
  if (p_max is not null and p_max not in (15,30,45,60,90)) or p_nur_bekannt is null then
    raise exception using errcode='22023',message='Ungültiger Pendelfilter.';
  end if;
  return query select r.* from public.ranking_stellen(p_listen, p_kategorien, p_volltext) r
    where public.pendel_passt(r.id,p_max,p_nur_bekannt);
end $$;
revoke all on function public.ranking_pendel_stellen(text[],text[],integer,boolean,boolean) from public, anon, authenticated;
grant execute on function public.ranking_pendel_stellen(text[],text[],integer,boolean,boolean) to authenticated, service_role;


commit;
