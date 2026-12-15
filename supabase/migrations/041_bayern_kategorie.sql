-- Achte Ranglisten-Kategorie „Bayern“ (Q828) für die Wikidata-Liste „Top 100 Arbeitgeber Bayern“.
-- Nur Erweiterung: bestehende Daten bleiben gültig, Signatur und Rückgabe von ranking_stellen bleiben gleich.
-- Vor dem Merge des Bayern-PR einspielen (sonst lehnt die Datenbank die neue Kategorie ab). Zweimal anwendbar.
begin;

alter table public.ranking_listen drop constraint if exists ranking_kategorie_check;
alter table public.ranking_listen add constraint ranking_kategorie_check check (kategorie in
  ('Top-Arbeitgeber','Beliebt bei Studierenden','Große Unternehmen','Börsennotiert','Innovation','Wachstum & Startups','Top-Gehalt Tech','Bayern'));

-- Hand-Links werden in web/lib/listen-speichern.ts gegen dieselbe Liste geprüft.
alter table public.stoebern_links drop constraint if exists stoebern_links_kategorie_check;
alter table public.stoebern_links add constraint stoebern_links_kategorie_check check (kategorie in
  ('Top-Arbeitgeber','Beliebt bei Studierenden','Große Unternehmen','Börsennotiert','Innovation','Wachstum & Startups','Top-Gehalt Tech','Bayern'));

-- ranking_stellen wie 033, nur Obergrenze 8 und Bayern in der Liste (kein drop: gleiche Signatur, 036 ruft sie auf).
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
      j.erfahrungslevel,j.url,j.erstmals_gesehen,j.text,j.land,c.groesse_klasse,c.kategorie,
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
revoke all on function public.ranking_stellen(text[],text[]) from public, anon, authenticated;
grant execute on function public.ranking_stellen(text[],text[]) to authenticated, service_role;

commit;
