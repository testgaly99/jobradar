-- Nur künstliches lokales Wegwerf-Postgres nach 001-048 und jeder Migration ab 049 (zweimal); keine echte Datenbank.
-- Probe für Migration 050 (Mini-Notiz): geschlossene Stellen OHNE Bewerbung verlieren Inhalte, KI-Spalten und Schlüssel bleiben.
-- Stellen mit Bewerbung und offene bleiben erhalten; nur text darf null werden, wenn abschnitte Inhalt hat (055, Ruling R23).
-- Daten-Migration: Probedaten stehen vor der Markierung und werden vom Helfer VOR 050 fest eingespielt.
\set ON_ERROR_STOP on
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'mini_notiz' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into auth.users(id) values ('00000000-0000-4000-8000-000000005001');
insert into public.companies(name,aktiv,fuer_alle) values ('Offline-M-A',true,true);

-- Alle sechs Inhaltsspalten gefüllt, dazu KI-Spalten und Schlüssel; Muster je Zeile nur Status/Bewerbung verschieden.
insert into public.jobs(id,unternehmen,titel,ort,status,sichtbar,erstmals_gesehen,zuletzt_gesehen,text,text_hash,abschnitte,steckbrief,
                        anforderungsliste,anforderungs_hash,beschreibung_kurz,arbeitsorte,ki,ki_hash,ki_modell,ki_version,studium,taetigkeit)
select 'Offline-M-A:'||k, 'Offline-M-A', 'Titel '||k, 'München', s, true, '2026-10-01', '2026-12-01',
       'Anzeigentext '||k, 'th-'||k, '[{"titel":"A","punkte":["x"]}]'::jsonb, '{"a":1}'::jsonb,
       '["Anf"]'::jsonb, 'ah-'||k, 'kurz '||k, '[{"ort":"München"}]'::jsonb,
       '{"s":"ki"}'::jsonb, 'kh-'||k, 'modell-'||k, 3, 'ja', 'einfach'
from (values ('offen','offen'),('zu','geschlossen'),('bew','geschlossen'),('gemerkt','geschlossen')) v(k,s);

-- Haupteintrag für die Dublette; die geschlossene Stelle ohne Bewerbung zeigt darauf
update public.jobs set dublette_von = 'Offline-M-A:offen' where id = 'Offline-M-A:zu';

-- geschlossen, nur ein Rest (kurz) gefüllt
insert into public.jobs(id,unternehmen,titel,status,sichtbar,beschreibung_kurz) values ('Offline-M-A:rest','Offline-M-A','Rest','geschlossen',true,'nur kurz');
-- geschlossen und schon leer (Nullspalten, arbeitsorte '[]'); Lauf 1 und 2 dürfen sie nicht anfassen
insert into public.jobs(id,unternehmen,titel,status,sichtbar,ki_hash) values ('Offline-M-A:leer','Offline-M-A','Leer','geschlossen',true,'kh-leer');

-- Bewerbungen: beworben und gemerkt zählen beide als „mit Bewerbung“
insert into public.applications(owner_id,job_id,status) values
  ('00000000-0000-4000-8000-000000005001','Offline-M-A:bew','beworben'),
  ('00000000-0000-4000-8000-000000005001','Offline-M-A:gemerkt','gemerkt');

-- CV-Abgleich-Ergebnisse (018): für die Stelle ohne Bewerbung (zu) und die mit Bewerbung (bew)
insert into public.cv_ergebnisse(owner_id,job_id,weg,empfohlen,geprueft,anforderungen,anforderungs_hash,cv_hashes) values
  ('00000000-0000-4000-8000-000000005001','Offline-M-A:zu','claude','{}','{}','[]','ah-zu','{}'),
  ('00000000-0000-4000-8000-000000005001','Offline-M-A:bew','claude','{}','{}','[]','ah-bew','{}');

-- @nach-migration
begin;

do $$ declare j public.jobs; begin
  -- (a) geschlossen ohne Bewerbung: Inhalte weg, Schlüssel/KI/Stammdaten unverändert
  select * into j from public.jobs where id = 'Offline-M-A:zu';
  if j.id is null then raise exception 'Zeile zu fehlt'; end if;
  if j.text is not null or j.abschnitte is not null or j.steckbrief is not null or j.anforderungsliste is not null
     or j.anforderungs_hash is not null or j.beschreibung_kurz is not null then
    raise exception 'zu: Inhalt nicht geleert: %', to_jsonb(j);
  end if;
  if j.arbeitsorte is distinct from '[]'::jsonb then raise exception 'zu: arbeitsorte nicht []: %', j.arbeitsorte; end if;
  if j.unternehmen is distinct from 'Offline-M-A' or j.titel is distinct from 'Titel zu' or j.ort is distinct from 'München'
     or j.erstmals_gesehen is distinct from '2026-10-01'::date or j.zuletzt_gesehen is distinct from '2026-12-01'::date
     or j.status is distinct from 'geschlossen' or j.sichtbar is distinct from true then
    raise exception 'zu: Stammdaten verändert: %', to_jsonb(j);
  end if;
  if j.text_hash is distinct from 'th-zu' or j.dublette_von is distinct from 'Offline-M-A:offen' then
    raise exception 'zu: Schlüssel verändert: %', to_jsonb(j);
  end if;
  if j.ki is distinct from '{"s":"ki"}'::jsonb or j.ki_hash is distinct from 'kh-zu' or j.ki_modell is distinct from 'modell-zu'
     or j.ki_version is distinct from 3::smallint or j.studium is distinct from 'ja' or j.taetigkeit is distinct from 'einfach' then
    raise exception 'zu: KI-Spalten verändert: %', to_jsonb(j);
  end if;

  -- (b) Rest-Fall: nur beschreibung_kurz war gefüllt
  if (select beschreibung_kurz from public.jobs where id = 'Offline-M-A:rest') is not null
     or not exists (select 1 from public.jobs where id = 'Offline-M-A:rest') then
    raise exception 'rest: beschreibung_kurz nicht geleert';
  end if;
  -- (c) schon leer: bleibt, KI-Hash erhalten
  if (select ki_hash from public.jobs where id = 'Offline-M-A:leer') is distinct from 'kh-leer' then raise exception 'leer: ki_hash verändert'; end if;
end $$;

-- (d) mit Bewerbung (beworben und gemerkt) und offen: vollständig erhalten. Nur text darf null sein, weil die Abschnitte
--     (unten auf ihren Inhalt geprüft) ihn enthalten: 055 „Text nur einmal“ (Ruling R23).
do $$ declare j public.jobs; k text; begin
  foreach k in array array['bew','gemerkt','offen'] loop
    select * into j from public.jobs where id = 'Offline-M-A:'||k;
    if j.id is null then raise exception '% fehlt', k; end if;
    if (j.text is not null and j.text is distinct from 'Anzeigentext '||k) or j.abschnitte is distinct from '[{"titel":"A","punkte":["x"]}]'::jsonb
       or j.steckbrief is distinct from '{"a":1}'::jsonb or j.anforderungsliste is distinct from '["Anf"]'::jsonb
       or j.anforderungs_hash is distinct from 'ah-'||k or j.beschreibung_kurz is distinct from 'kurz '||k
       or j.arbeitsorte is distinct from '[{"ort":"München"}]'::jsonb or j.ki is distinct from '{"s":"ki"}'::jsonb
       or j.text_hash is distinct from 'th-'||k then
      raise exception '%: Inhalt verändert: %', k, to_jsonb(j);
    end if;
  end loop;
end $$;

-- (e) Gesamtzahl: genau die zwei geschlossenen ohne Bewerbung mit Inhalt (zu, rest) sind leer, nichts mehr „noch mit Inhalt“
do $$ declare n int; begin
  select count(*) into n from public.jobs j where j.status = 'geschlossen' and j.id like 'Offline-M-A:%'
    and not exists (select 1 from public.applications a where a.job_id = j.id)
    and (j.text is not null or j.abschnitte is not null or j.steckbrief is not null or j.anforderungsliste is not null
         or j.beschreibung_kurz is not null or j.arbeitsorte <> '[]'::jsonb);
  if n is distinct from 0 then raise exception 'noch mit Inhalt: %', n; end if;
  if (select count(*) from public.jobs where id like 'Offline-M-A:%') <> 6 then raise exception 'Zeilenzahl verändert'; end if;
  -- Nebeneffekt: Trigger jobs_anforderungen_geaendert (018) löscht das CV-Ergebnis der geleerten Stelle, nicht das der Stelle mit Bewerbung
  if exists (select 1 from public.cv_ergebnisse where job_id = 'Offline-M-A:zu') then raise exception 'cv_ergebnisse der geleerten Stelle noch da'; end if;
  if not exists (select 1 from public.cv_ergebnisse where job_id = 'Offline-M-A:bew') then raise exception 'cv_ergebnisse der Stelle mit Bewerbung fehlt'; end if;
end $$;

rollback;
