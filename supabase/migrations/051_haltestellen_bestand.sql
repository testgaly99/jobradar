-- Migration 051 – gleichnamige Haltestellen zusammenfassen (Plan „Datenbank verkleinern“, Task 4, Q987)
-- Zweck: je Gruppe (gleicher name, gleicher ort – null wie '' – und gleiche Zelle floor(lat*100)/floor(lon*100)) bleibt eine Haltestelle;
--   ganz Deutschland bleibt erhalten. Live erwartet: 434.410 → ca. 283.989 Zeilen.
-- Behalten wird eine in pendel_start eingetragene ID (auch mehrere, falls Konten verschiedene Duplikate gewählt haben), sonst die
--   kleinste ID in Byte-Reihenfolge (collate "C" = Python min; Task 10 nutzt dieselbe Regel). pendel_start hat keinen Fremdschlüssel
--   und kopiert Name/Koordinaten (036), das Löschen der übrigen Mitglieder bricht nichts.
-- Reihenfolge: nach 050. Mehrfach ausführbar (zweiter Lauf löscht 0 Zeilen).
-- ACHTUNG: löscht Zeilen – vorher Sicherung prüfen. Danach separat (nicht Teil der Migration, braucht Platz auf der Festplatte):
--   vacuum full public.pendel_haltestellen;
begin;

delete from public.pendel_haltestellen h
using (
  select id,
         (id in (select haltestelle_id from public.pendel_start)) as benutzt,
         row_number() over (partition by name, coalesce(ort, ''), floor(lat * 100), floor(lon * 100)
                            order by (id in (select haltestelle_id from public.pendel_start)) desc, id collate "C") as nr
  from public.pendel_haltestellen
) g
where h.id = g.id and g.nr > 1 and not g.benutzt;

commit;

-- Statuszeile: live erwartet ca. 283.989
select count(*) as haltestellen from public.pendel_haltestellen;
