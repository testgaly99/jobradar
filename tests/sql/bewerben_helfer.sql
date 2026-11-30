-- Nur künstliches lokales Wegwerf-Postgres nach 030 (zweimal); keine echte Datenbank.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'rankings' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;
insert into auth.users(id) values ('00000000-0000-4000-8000-000000003001'),('00000000-0000-4000-8000-000000003002');
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003001',true);
insert into public.briefkopf(owner_id,name,gehalt_wunsch,kuendigung_menge,kuendigung_einheit,kuendigung_termin)
  values (auth.uid(),'Beispiel',85000,3,'monate','monatsende');
insert into public.bewerberkonten(host,email,quelle) values ('firma.example.invalid','test@example.invalid','hand');
do $$ begin
  begin
    update public.briefkopf set gehalt_wunsch=-1 where owner_id=auth.uid();
    raise exception 'Negativer Wert angenommen' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.briefkopf set kuendigung_menge=25 where owner_id=auth.uid();
    raise exception 'Frist über Maximum angenommen' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    insert into public.bewerberkonten(owner_id,host,quelle)
      values ('00000000-0000-4000-8000-000000003002','fremd.example.invalid','hand');
    raise exception 'Fremder Besitzer angenommen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003002',true);
do $$ declare n integer; begin
  if exists(select 1 from public.bewerberkonten) then raise exception 'Fremdes Konto lesbar'; end if;
  update public.bewerberkonten set email='anders@example.invalid';
  get diagnostics n=row_count;
  if n<>0 then raise exception 'Fremdes Konto verändert'; end if;
  delete from public.bewerberkonten;
  get diagnostics n=row_count;
  if n<>0 then raise exception 'Fremdes Konto gelöscht'; end if;
end $$;
reset role;
set local role anon;
do $$ begin
  begin
    perform * from public.bewerberkonten;
    raise exception 'Gastzugriff möglich' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
rollback;
