-- Nur zusätzliche Diagnosecodes; Rechte/RLS aus 035 bleiben unverändert.
begin;
alter table public.firmen_diagnose drop constraint if exists firmen_diagnose_diagnose_check;
alter table public.firmen_diagnose add constraint firmen_diagnose_diagnose_check check (
  diagnose in ('nur_javascript','kein_karriere_link','mehrere_portale',
    'andere_endung_ohne_stellen','nicht_erreichbar','keine_website','claude_nicht_eindeutig',
    'anbieter_phenom','anbieter_radancy','anbieter_workday','anbieter_avature','anbieter_eightfold',
    'anbieter_successfactors','anbieter_greenhouse','anbieter_personio','anbieter_ashby','anbieter_recruitee')
);
commit;
