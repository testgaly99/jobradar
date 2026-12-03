-- Hand-Listen: Metadaten am vorhandenen Link. Bestehende Links bleiben unverändert.
begin;

alter table public.stoebern_links
  add column if not exists kategorie text,
  add column if not exists herausgeber text;

alter table public.stoebern_links
  drop constraint if exists stoebern_links_kategorie_check,
  drop constraint if exists stoebern_links_herausgeber_check;

alter table public.stoebern_links
  add constraint stoebern_links_kategorie_check check (kategorie in (
    'Top-Arbeitgeber','Beliebt bei Studierenden','Große Unternehmen','Börsennotiert',
    'Innovation','Wachstum & Startups','Top-Gehalt Tech')),
  add constraint stoebern_links_herausgeber_check
    check (length(btrim(herausgeber)) between 1 and 200);

commit;
