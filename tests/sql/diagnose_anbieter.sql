-- Nur im künstlichen Wegwerf-PostgreSQL nach 035 und 040 ausführen.
begin;
insert into public.companies(name) values ('Diagnose Testfirma') on conflict do nothing;
set local role service_role;
do $$
declare code text;
begin
  foreach code in array array['nur_javascript','kein_karriere_link','mehrere_portale',
    'andere_endung_ohne_stellen','nicht_erreichbar','keine_website','claude_nicht_eindeutig',
    'anbieter_phenom','anbieter_radancy','anbieter_workday','anbieter_avature','anbieter_eightfold',
    'anbieter_successfactors','anbieter_greenhouse','anbieter_personio','anbieter_ashby','anbieter_recruitee','websuche_treffer']
  loop
    insert into public.firmen_diagnose(name,diagnose) values ('Diagnose Testfirma',code)
      on conflict (name) do update set diagnose=excluded.diagnose;
  end loop;
  update public.firmen_diagnose set diagnose=null, suche='{"hash":"synthetisch","gesperrte_hosts":["jobs.beispiel.de"]}'::jsonb
    where name='Diagnose Testfirma';
  if not exists(select 1 from public.firmen_diagnose where name='Diagnose Testfirma' and diagnose is null and suche->'gesperrte_hosts'='["jobs.beispiel.de"]'::jsonb) then
    raise exception 'Suchstand beim Löschen der Diagnose verloren';
  end if;
  begin
    update public.firmen_diagnose set suche='[]'::jsonb where name='Diagnose Testfirma';
    raise exception 'Suchstand akzeptiert Nicht-Objekt';
  exception when check_violation then null;
  end;
  begin
    update public.firmen_diagnose set diagnose='unbekannter_code' where name='Diagnose Testfirma';
    raise exception 'Unbekannter Diagnosecode wurde angenommen';
  exception when check_violation then null;
  end;
end $$;
reset role;
set local role authenticated;
do $$ begin
  begin
    perform 1 from public.firmen_diagnose;
    raise exception 'authenticated kann Diagnose lesen';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
set local role anon;
do $$ begin
  begin
    perform 1 from public.firmen_diagnose;
    raise exception 'anon kann Diagnose lesen';
  exception when insufficient_privilege then null;
  end;
end $$;
rollback;
