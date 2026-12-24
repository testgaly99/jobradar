begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
    or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
    or current_setting('jobradar.offline_test',true) is distinct from 'security' then
    raise exception 'Fresh artificial database marker missing';
  end if;
end $$;


-- Lastfixture (früher vom Hilfseinstieg vor 037 angelegt; das Gerüst spielt 001-048 ohne Probedaten ein): als Admin, Rollback am Ende.
insert into auth.users(id) values ('00000000-0000-4000-8000-000000003701'),('00000000-0000-4000-8000-000000003702');
insert into public.companies(name,aktiv,fuer_alle) values ('Security Artificial Company',true,true);
insert into public.jobs(id,unternehmen,titel,status,sichtbar)
  select 'security-test:'||n,'Security Artificial Company','T','offen',true from generate_series(1,10000) n;
-- Alt-Ergebnis mit 501 Zeichen: nur ohne die (NOT VALID) Prüfung anlegbar, danach Prüfung wie in 037 wieder setzen.
alter table public.cv_ergebnisse drop constraint cv_ergebnisse_groesse_check;
insert into public.cv_ergebnisse(owner_id,job_id,weg,empfohlen,geprueft,anforderungen,anforderungs_hash,cv_hashes)
  values('00000000-0000-4000-8000-000000003701','security-test:1','browser','{}','{}',jsonb_build_array(jsonb_build_object('je_cv',jsonb_build_object('cv',jsonb_build_object('begruendung',repeat('x',501))))),'artificial','{}');
alter table public.cv_ergebnisse add constraint cv_ergebnisse_groesse_check check (
  octet_length(anforderungen::text) <= 1048576 and public.cv_begruendungen_begrenzt(anforderungen)
) not valid;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003701',true);
insert into public.bewerberkonten(host,quelle) select 'probe'||n||'.example.invalid','hand' from generate_series(1,500) n;
do $$ begin
  if (select count(*) from public.bewerberkonten)<>500 then raise exception '500 rows not inserted'; end if;
  begin
    insert into public.bewerberkonten(host,quelle) values('probe501.example.invalid','hand');
    raise exception '501st marker accepted' using errcode='P0002';
  exception when sqlstate 'P0001' then
    if sqlerrm<>'nutzerdaten_limit' then raise; end if;
  end;
end $$;
insert into public.bewerberkonten(host,email,quelle) values('probe1.example.invalid','artificial@example.invalid','hand')
  on conflict(owner_id,host) do update set email=excluded.email;
insert into public.bewerberkonten(host,quelle) values('probe1.example.invalid','hand') on conflict(owner_id,host) do nothing;
do $$ begin
  if (select email from public.bewerberkonten where host='probe1.example.invalid')<>'artificial@example.invalid' then raise exception 'Upsert at quota failed'; end if;
end $$;
insert into public.cv_ergebnisse(job_id,weg,empfohlen,geprueft,anforderungen,anforderungs_hash,cv_hashes)
  values('security-test:2','browser','{}','{}',jsonb_build_array(jsonb_build_object('je_cv',jsonb_build_object('cv',jsonb_build_object('begruendung',repeat('x',500))))),'artificial','{}');
do $$ begin
  if (select length(anforderungen->0->'je_cv'->'cv'->>'begruendung') from public.cv_ergebnisse where job_id='security-test:1')<>501 then
    raise exception 'Old oversized row lost';
  end if;
  begin
    insert into public.cv_ergebnisse(job_id,weg,empfohlen,geprueft,anforderungen,anforderungs_hash,cv_hashes)
      values('security-test:3','browser','{}','{}',jsonb_build_array(jsonb_build_object('je_cv',jsonb_build_object('cv',jsonb_build_object('begruendung',repeat('x',501))))),'artificial','{}');
    raise exception 'New 501 chars accepted' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.cv_ergebnisse set anforderungen=jsonb_build_array(jsonb_build_object('je_cv',jsonb_build_object('cv',jsonb_build_object('begruendung',repeat('x',501))))) where job_id='security-test:2';
    raise exception 'Updated 501 chars accepted' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    insert into public.cv_ergebnisse(job_id,weg,empfohlen,geprueft,anforderungen,anforderungs_hash,cv_hashes)
      values('security-test:3','browser','{}','{}',jsonb_build_array(jsonb_build_object('unknown',repeat('x',1048576))),'artificial','{}');
    raise exception 'Over 1MiB accepted' using errcode='P0002';
  exception when check_violation then null; end;
end $$;

select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003702',true);
do $$ begin
  if exists(select 1 from public.bewerberkonten) or exists(select 1 from public.cv_ergebnisse) then
    raise exception 'Foreign private rows visible';
  end if;
end $$;
reset role;

do $$ declare t record; r text; p text; begin
  foreach r in array array['anon','authenticated'] loop
    for t in select c.oid,c.relname from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and c.relkind='r' loop
      foreach p in array array['TRUNCATE','REFERENCES','TRIGGER'] loop
        if has_table_privilege(r,t.oid,p) then raise exception 'Extra privilege % on % for %',p,t.relname,r; end if;
      end loop;
    end loop;
  end loop;
end $$;

update public.jobs set status='geschlossen' where id='security-test:9998';
update public.jobs set sichtbar=false where id='security-test:9999';
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003701',true);
do $$ begin
  if (select count(*) from public.pendel_stellen(30,false))<>9998 then raise exception 'Valid filter omits public open jobs'; end if;
  begin
    perform public.pendel_stellen(31,false);
    raise exception 'Invalid minutes accepted' using errcode='P0002';
  exception when invalid_parameter_value then null; end;
  begin
    perform public.pendel_stellen(30,null);
    raise exception 'Null flag accepted' using errcode='P0002';
  exception when invalid_parameter_value then null; end;
  if exists(select 1 from public.pendel_stellen(30,false) where id in ('security-test:9998','security-test:9999')) then raise exception 'Closed/invisible jobs exposed'; end if;
end $$;
reset role;
rollback;
