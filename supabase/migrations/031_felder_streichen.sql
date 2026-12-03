-- Paket 11b: "Portal-Hinweis" und "Vergleich aktuelles Gehalt" entfallen.
-- Inhalte werden zuerst ans Ende von notizen kopiert, danach die Spalten gelöscht (unumkehrbar).
-- Wiederholbar: Fehlt die Spalte schon, läuft das Update nicht.
begin;

do $$
begin
  if exists (select 1 from information_schema.columns where table_schema = 'public' and table_name = 'applications' and column_name = 'portal_hinweis') then
    update public.applications
       set notizen = concat_ws(E'\n\n', nullif(notizen, ''), 'Portal-Hinweis: ' || portal_hinweis)
     where portal_hinweis is not null and portal_hinweis <> '';
  end if;
end $$;

do $$
begin
  if exists (select 1 from information_schema.columns where table_schema = 'public' and table_name = 'applications' and column_name = 'gehalt_aktuell_vergleich') then
    update public.applications
       set notizen = concat_ws(E'\n\n', nullif(notizen, ''), 'Vergleich aktuelles Gehalt: ' || gehalt_aktuell_vergleich)
     where gehalt_aktuell_vergleich is not null and gehalt_aktuell_vergleich <> '';
  end if;
end $$;

alter table public.applications drop column if exists portal_hinweis;
alter table public.applications drop column if exists gehalt_aktuell_vergleich;

commit;
