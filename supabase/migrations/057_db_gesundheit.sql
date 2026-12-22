-- Migration 057: Frühwarnung db_gesundheit() (Ladezeit der Stellenseite, Schutzschicht L4, 22.12.2026). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Erst nach 048 einspielen (liest public.facetten_vorrat). Nicht erneut ausführen, wenn die Funktion bewusst geändert wurde: sie wird neu gesetzt.
-- Nur lesend. Der tägliche Wächter (scraper/waechter.py) ruft sie mit dem Service-Schlüssel auf und meldet bei Auffälligkeit per Telegram.
-- Liefert: probe_ms (Dauer eines Vollscans über public.jobs, wie ihn die Stellenseite macht; liegen Puffer im Swap, dauert das 4-48 s statt ~0,05 s),
-- db_summe_bytes (Summe aller Datenbanken, so zählt Supabase gegen 500 MB; null, wenn ein Recht fehlt) und vorrat_alter_s (Sekunden seit der
-- letzten Auffrischung des Facetten-Vorrats; null bei leerem Vorrat).
-- Ein set statement_timeout in der Funktion begrenzt die laufende Anweisung nicht: die Zeitgrenze setzt der Wächter (HTTP-Timeout).
begin;

create or replace function public.db_gesundheit() returns jsonb
language plpgsql volatile security definer set search_path = '' as $$
declare t0 timestamptz; probe numeric; summe bigint; alter_s numeric;
begin
  t0 := clock_timestamp();
  perform count(*) filter (where j.sichtbar and j.dublette_von is null and j.unternehmen <> '') from public.jobs j;
  probe := round(extract(epoch from clock_timestamp() - t0) * 1000, 1);
  begin
    select sum(pg_catalog.pg_database_size(d.oid))::bigint into summe from pg_catalog.pg_database d;
  exception when others then summe := null;  -- z. B. fehlendes CONNECT-Recht auf eine Systemdatenbank
  end;
  select round(extract(epoch from now() - max(v.aufgefrischt_am)))::numeric into alter_s from public.facetten_vorrat v;
  return jsonb_build_object('probe_ms', probe, 'db_summe_bytes', summe, 'vorrat_alter_s', alter_s);
end $$;

revoke all on function public.db_gesundheit() from public, anon, authenticated;
grant execute on function public.db_gesundheit() to service_role;

commit;
