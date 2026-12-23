-- Migration 056 (Plan „Datenbank verkleinern“, Task 12 = Teil A, Task 13 = Teil B: Platzwart): Entfernung je Stelle.
-- jobs.entfernung_km: Luftlinie zu München in km (füllt der tägliche Lauf; NULL = noch unbekannt), jobs.gekuerzt_am: Tag, an dem
-- die Stelle gekürzt wurde (Teil B). Ansicht ortsverzeichnis: je Ortsname der Mittelpunkt seiner Haltestellen; Orte, deren
-- Haltestellen weiter als 0,6° Breite / 0,9° Länge auseinanderliegen (z. B. „Neustadt“), sind nicht eindeutig und fehlen.
-- Reihenfolge: Zuletzt: nach 055 und `vacuum full public.jobs`; vorher per `platz_messen()` prüfen, dass `belegt` < 420 MB (Final-Review C1).
-- Mehrfach ausführbar; Anlegen ändert keine Daten, erst ein Aufruf von platzwart() leert Texte.
begin;

alter table public.jobs add column if not exists entfernung_km smallint;
alter table public.jobs add column if not exists gekuerzt_am date;

create or replace view public.ortsverzeichnis as
  select lower(ort) as ort, avg(lat)::double precision as lat, avg(lon)::double precision as lon
  from public.pendel_haltestellen
  where btrim(coalesce(ort, '')) <> ''
  group by lower(ort)
  having max(lat) - min(lat) <= 0.6 and max(lon) - min(lon) <= 0.9;

-- Nur der tägliche Lauf (service_role) liest die Ansicht; Supabase gibt neuen Objekten sonst Rechte an anon/authenticated.
revoke all on public.ortsverzeichnis from public, anon, authenticated;
grant select on public.ortsverzeichnis to service_role;

-- Teil B (Task 13): der Platzwart. Bei Platznot (belegt > p_ausloeser) leert er den Anzeigentext (text, abschnitte) der am
-- weitesten von München entfernten offenen Stellen, bis der geschätzte Bedarf (belegt − p_ziel) gedeckt ist. Stellen mit Bewerbung
-- und schon gekürzte Stellen bleiben unberührt; Titel, Steckbrief, Anforderungsliste und KI-Felder bleiben. Remote und unbekannte
-- Entfernung zählen als „nah“ (werden zuletzt gekürzt). Kürzen senkt „belegt“ sofort, die Dateigröße erst nach vacuum full.
-- p_weiter = true: auch unterhalb des Auslösers weiterkürzen, solange belegt > p_ziel (Folgeaufrufe desselben Laufs).
-- Rückgabe: physisch, belegt, gekuerzt, gekuerzt_bytes, grenze_km, weiter, nichts_mehr (Plan A; ohne Messung „fehler“).
create or replace function public.platzwart(p_weiter boolean default false, p_max_zeilen integer default 2000,
                                            p_ausloeser bigint default 450000000, p_ziel bigint default 420000000)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  m jsonb := public.platz_messen();
  b bigint; bedarf bigint; n integer := 0; bytes bigint := 0; rest boolean; nichts boolean := false; grenze integer; ausgeloest boolean;
begin
  if m->>'frei' is null then
    return m || jsonb_build_object('gekuerzt', 0, 'weiter', false, 'fehler', 'keine Messung');
  end if;
  b := (m->>'belegt')::bigint;
  bedarf := b - p_ziel;
  ausgeloest := b > p_ausloeser or (p_weiter and b > p_ziel);  -- ohne Auslösung auch kein „weiter“ (Hysterese 450/420)
  if ausgeloest then
    with k as (
      select j.id, coalesce(pg_column_size(j.text), 0) + coalesce(pg_column_size(j.abschnitte), 0) as g,
             sum(coalesce(pg_column_size(j.text), 0) + coalesce(pg_column_size(j.abschnitte), 0))
               over (order by case when j.remote then 0 else coalesce(j.entfernung_km, 0) end desc, j.erstmals_gesehen, j.id
                     rows unbounded preceding) as kum
      from public.jobs j
      where j.status = 'offen' and j.gekuerzt_am is null
        -- Inhalt ohne Entpacken (Final-Review I3). Lokal gemessen (PG 16.2, pg_column_size gespeichert/Literal): '[]' 5/8 Byte,
        -- 'null' 9/12, NULL bleibt NULL (zählt nie); ein Abschnitt mit einem Titel und einem Punkt 50/53 Byte → Schwelle 16.
        and (j.text <> '' or pg_column_size(j.abschnitte) > 16)
        and not exists (select 1 from public.applications a where a.job_id = j.id)
      order by case when j.remote then 0 else coalesce(j.entfernung_km, 0) end desc, j.erstmals_gesehen, j.id
      limit p_max_zeilen
    ), u as (
      update public.jobs j set text = null, abschnitte = null, gekuerzt_am = current_date
      from k where j.id = k.id and k.kum - k.g < bedarf
      returning k.g
    )
    select count(*), coalesce(sum(g), 0) into n, bytes from u;
  end if;
  rest := exists (select 1 from public.jobs j
                  where j.status = 'offen' and j.gekuerzt_am is null and (j.text <> '' or pg_column_size(j.abschnitte) > 16)
                    and not exists (select 1 from public.applications a where a.job_id = j.id));
  if bedarf - bytes > 0 and not rest then nichts := true; end if;  -- Bedarf nach diesem Aufruf noch offen, nichts mehr da
  select min(entfernung_km) into grenze from public.jobs where status = 'offen' and gekuerzt_am is not null;
  return jsonb_build_object('physisch', m->'physisch', 'belegt', m->'belegt', 'gekuerzt', n, 'gekuerzt_bytes', bytes,
    'grenze_km', grenze, 'weiter', ausgeloest and bedarf > 0 and bytes < bedarf and rest, 'nichts_mehr', nichts);
end $$;

revoke all on function public.platzwart(boolean, integer, bigint, bigint) from public, anon, authenticated;
grant execute on function public.platzwart(boolean, integer, bigint, bigint) to service_role;

commit;
