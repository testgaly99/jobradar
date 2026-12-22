-- Migration 056 (Plan „Datenbank verkleinern“, Task 12 = Teil A; Teil B und der Platzwart folgen in Task 13): Entfernung je Stelle.
-- jobs.entfernung_km: Luftlinie zu München in km (füllt der tägliche Lauf; NULL = noch unbekannt), jobs.gekuerzt_am: Tag, an dem
-- die Stelle gekürzt wurde (Teil B). Ansicht ortsverzeichnis: je Ortsname der Mittelpunkt seiner Haltestellen; Orte, deren
-- Haltestellen weiter als 0,6° Breite / 0,9° Länge auseinanderliegen (z. B. „Neustadt“), sind nicht eindeutig und fehlen.
-- Reihenfolge: nach 055. Mehrfach ausführbar, keine Datenänderung.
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

commit;
