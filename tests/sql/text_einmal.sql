-- Nur künstliches lokales Wegwerf-Postgres nach 001-052 und 053-055 (zweimal); keine echte Datenbank.
-- Probe für Migration 055: Text nur einmal. Daten-Migration: die Probezeilen stehen vor der Markierung und werden vor 055 fest eingespielt.
\set ON_ERROR_STOP on
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'text_einmal' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into public.companies(name, aktiv) values ('Offline-T-A', true);
insert into public.jobs(id, unternehmen, titel, status, sichtbar, text, abschnitte) values
  ('Offline-T-A:mit',   'Offline-T-A', 'mit Abschnitten',  'offen', true, 'doppelt', '[{"titel":"A","punkte":["x"]}]'),
  ('Offline-T-A:ohne',  'Offline-T-A', 'ohne Abschnitte',  'offen', true, 'bleibt',  '[]'),
  ('Offline-T-A:null',  'Offline-T-A', 'Abschnitte null',  'offen', true, 'bleibt',  null),
  ('Offline-T-A:leer',  'Offline-T-A', 'leerer Text',      'offen', true, '',        '[]'),
  ('Offline-T-A:leerm', 'Offline-T-A', 'leer mit Abschn.', 'offen', true, '',        '[{"titel":"A","punkte":["x"]}]');

-- @nach-migration
begin;

do $$
declare t text; a jsonb;
begin
  select text into t from public.jobs where id = 'Offline-T-A:mit';
  if t is not null then raise exception 'mit Abschnitten: text müsste null sein, ist %', t; end if;
  select abschnitte into a from public.jobs where id = 'Offline-T-A:mit';
  if a is distinct from '[{"titel":"A","punkte":["x"]}]'::jsonb then raise exception 'Abschnitte dürfen sich nicht ändern'; end if;
  if not exists (select 1 from public.jobs where id = 'Offline-T-A:ohne' and text = 'bleibt') then
    raise exception 'ohne Abschnitte ([]): text muss bleiben'; end if;
  if not exists (select 1 from public.jobs where id = 'Offline-T-A:null' and text = 'bleibt') then
    raise exception 'Abschnitte null: text muss bleiben'; end if;
  if not exists (select 1 from public.jobs where id = 'Offline-T-A:leer' and text is null) then
    raise exception 'leerer Text muss null werden'; end if;
  if not exists (select 1 from public.jobs where id = 'Offline-T-A:leerm' and text is null) then
    raise exception 'leerer Text mit Abschnitten muss null werden'; end if;
end $$;

rollback;
