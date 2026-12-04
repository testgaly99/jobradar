-- Verworfene Sitemap-Seiten: der Nachtlauf merkt sich geladene, aber verworfene Stellen-URLs,
-- damit sie nicht täglich neu geladen werden. Einträge verfallen nach 30 Tagen (Code-Seite).
-- Nur Nachtlauf (Service-Schlüssel); private Firmen erlaubt, weil für Nutzer gesperrt.
-- Kein Fremdschlüssel auf companies: Umbenennungen/gelöschte Firmen verfallen von selbst.
begin;

create table if not exists public.verworfene_stellen (
  firma text not null,
  ext_id text not null,
  verworfen_am date not null default current_date,
  primary key (firma, ext_id)
);

alter table public.verworfene_stellen enable row level security;
-- Keine Policy: RLS sperrt zusätzlich; service_role umgeht RLS.
revoke all on public.verworfene_stellen from anon, authenticated;

commit;
