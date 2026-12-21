-- Migration 052 – Volltext über Abschnitte (Plan „Datenbank verkleinern“, Task 7)
-- Zweck: Seit Task 6 steht bei Stellen mit Abschnitten text = NULL. public.volltext(zeile) liefert den durchsuchbaren Anzeigentext:
--   coalesce(nullif(text,''), Abschnitte, ''). PostgREST bietet jede Funktion „zeile → Wert“ im Schema public als berechnetes Feld an
--   (?volltext=ilike.*sap*), die Website sucht und schließt Wörter damit über Text und Abschnitte aus (web/lib/filter.ts).
-- Format der Abschnitte (R1, wie Python scraper/abschnitte.py als_text): je Abschnitt [Titel, falls nicht leer] + jeder Punkt als eigene Zeile,
--   Abschnitte durch eine Leerzeile getrennt, Abschnitte ohne Titel und Punkte entfallen; kein Array → ''.
-- Reihenfolge: nach 051 (und Task 6 im Code). Mehrfach ausführbar. Keine Daten werden geändert.
-- Rechte: wie die Spalte text (Migration 007) nur für angemeldete Konten und service_role; Gäste bekommen 42501.
-- shortcut: keine Inline-Auflösung (set search_path verhindert sie) und kein Index, jede Suche liest alle Zeilen; wenn sie über das Zeitlimit
--   des Web-Zugriffs läuft (8 s), Spalte oder Trigram-Index auf dem Volltext ergänzen.
begin;

create or replace function public.abschnitte_text(a jsonb) returns text
language sql immutable set search_path = '' as $$
  select string_agg(s.t, E'\n\n' order by s.n)
  from (
    select x.n, string_agg(z.zeile, E'\n' order by z.k, z.m) as t
    from jsonb_array_elements(case when jsonb_typeof(a) = 'array' then a else '[]'::jsonb end) with ordinality as x(e, n)
    cross join lateral (
      select 0 as k, 0::bigint as m, nullif(x.e ->> 'titel', '') as zeile where jsonb_typeof(x.e) = 'object'
      union all
      select 1, p.m, p.v from jsonb_array_elements_text(
        case when jsonb_typeof(x.e) = 'object' and jsonb_typeof(x.e -> 'punkte') = 'array' then x.e -> 'punkte' else '[]'::jsonb end
      ) with ordinality as p(v, m)
    ) z
    group by x.n
  ) s
  where s.t <> ''
$$;

create or replace function public.volltext(j public.jobs) returns text
language sql stable set search_path = '' as $$
  select coalesce(nullif(j.text, ''), public.abschnitte_text(j.abschnitte), '')
$$;

create or replace function public.volltext(j public.stellen_passung) returns text
language sql stable set search_path = '' as $$
  select coalesce(nullif(j.text, ''), public.abschnitte_text(j.abschnitte), '')
$$;

revoke all on function public.abschnitte_text(jsonb), public.volltext(public.jobs), public.volltext(public.stellen_passung) from public, anon;
grant execute on function public.abschnitte_text(jsonb), public.volltext(public.jobs), public.volltext(public.stellen_passung) to authenticated, service_role;

commit;
