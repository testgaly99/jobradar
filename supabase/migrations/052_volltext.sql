-- Migration 052 – Volltext über Abschnitte (Plan „Datenbank verkleinern“, Task 7)
-- Zweck: Seit Task 6 steht bei Stellen mit Abschnitten text = NULL. public.volltext(zeile) liefert den durchsuchbaren Anzeigentext:
--   coalesce(nullif(text,''), Abschnitte, ''). PostgREST bietet jede Funktion „zeile → Wert“ im Schema public als berechnetes Feld an
--   (?volltext=ilike.*sap*), die Website sucht und schließt Wörter damit über Text und Abschnitte aus (web/lib/filter.ts).
-- Reihenfolge: nach 051 (und Task 6 im Code); die Suche im Web-Code braucht zusätzlich 060. Mehrfach ausführbar. Keine Daten werden geändert.
-- Die Ranking-Funktionen mit p_volltext (früher hier) stehen jetzt in 060_volltext_ranking.sql (nach 059). 036/041/059 nach 060 nie erneut ausführen
-- (zweite Überladung `ranking_stellen` → PGRST203). 052 allein ändert ranking_stellen/ranking_pendel_stellen nicht mehr.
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

commit;
