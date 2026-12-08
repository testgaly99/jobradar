begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
    or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
    or current_setting('jobradar.offline_test',true) is distinct from 'adressen' then
    raise exception 'Fresh artificial database marker missing';
  end if;
end $$;

-- Besitzer: Einfügen, Formprüfung, genau eine Schalterzeile.
insert into public.erlaubte_adressen(email) values ('freund@example.com');
do $$ begin
  begin
    insert into public.erlaubte_adressen(email) values ('Gross@Example.com');
    raise exception 'Grossschreibung akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    insert into public.registrierung default values;
    raise exception 'zweite Zeile in registrierung akzeptiert' using errcode='P0002';
  exception when unique_violation then null; end;
  if (select offen from public.registrierung) is distinct from false then raise exception 'registrierung startet nicht geschlossen'; end if;
end $$;

-- Hook als supabase_auth_admin bei geschlossener Registrierung.
set local role supabase_auth_admin;
do $$ declare nein jsonb := '{"error":{"http_code":403,"message":"Diese Adresse ist nicht freigeschaltet."}}'::jsonb; begin
  if public.hook_vor_neuem_konto('{"user":{"email":" Freund@Example.com","app_metadata":{"provider":"google"}}}'::jsonb) is distinct from '{}'::jsonb then
    raise exception 'google+gelistet abgelehnt'; end if;
  if public.hook_vor_neuem_konto('{"user":{"email":"fremd@example.com","app_metadata":{"provider":"google"}}}'::jsonb) is distinct from nein then
    raise exception 'google+ungelistet nicht abgelehnt'; end if;
  if public.hook_vor_neuem_konto('{"user":{"email":"freund@example.com","app_metadata":{"provider":"email"}}}'::jsonb) is distinct from nein then
    raise exception 'E-Mail-Anbieter+gelistet nicht abgelehnt'; end if;
  if public.hook_vor_neuem_konto('{"user":{"app_metadata":{"provider":"google"}}}'::jsonb) is distinct from nein then
    raise exception 'fehlende E-Mail nicht abgelehnt'; end if;
  if public.hook_vor_neuem_konto('{"user":{"email":"freund@example.com"}}'::jsonb) is distinct from nein then
    raise exception 'fehlender Anbieter nicht abgelehnt'; end if;
end $$;

-- Schalter offen: jeder darf.
reset role;
update public.registrierung set offen = true;
set local role supabase_auth_admin;
do $$ begin
  if public.hook_vor_neuem_konto('{"user":{"email":"fremd@example.com","app_metadata":{"provider":"email"}}}'::jsonb) is distinct from '{}'::jsonb then
    raise exception 'offene Registrierung lehnt ab'; end if;
end $$;
reset role;

-- Browser-Rollen: weder Tabellen lesen noch Hook aufrufen; Schalter abfragbar.
set local role anon;
do $$ begin
  begin perform 1 from public.erlaubte_adressen; raise exception 'anon liest erlaubte_adressen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin perform 1 from public.registrierung; raise exception 'anon liest registrierung' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin perform public.hook_vor_neuem_konto('{}'::jsonb); raise exception 'anon ruft Hook auf' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  if public.registrierung_offen() is distinct from true then raise exception 'anon: registrierung_offen nicht true'; end if;
end $$;
reset role;

set local role authenticated;
do $$ begin
  begin perform 1 from public.erlaubte_adressen; raise exception 'authenticated liest erlaubte_adressen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin perform 1 from public.registrierung; raise exception 'authenticated liest registrierung' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin perform public.hook_vor_neuem_konto('{}'::jsonb); raise exception 'authenticated ruft Hook auf' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  if public.registrierung_offen() is distinct from true then raise exception 'authenticated: registrierung_offen nicht true'; end if;
end $$;
reset role;
rollback;
