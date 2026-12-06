-- Nur künstlicher NEUER Wegwerf-Postgres nach 038 (zweimal), niemals eine echte Supabase-Datenbank.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
    or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
    or current_setting('jobradar.offline_test', true) is distinct from 'google' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into auth.users(id) values ('00000000-0000-4000-8000-000000003801'),
  ('00000000-0000-4000-8000-000000003802'),('00000000-0000-4000-8000-000000003803');
insert into public.admins(user_id) values ('00000000-0000-4000-8000-000000003801'),('00000000-0000-4000-8000-000000003802');
insert into public.applications(id,owner_id,firma) values
  ('00000000-0000-4000-8000-000000003811','00000000-0000-4000-8000-000000003801','Künstliche Firma A'),
  ('00000000-0000-4000-8000-000000003812','00000000-0000-4000-8000-000000003801','Künstliche Firma A2'),
  ('00000000-0000-4000-8000-000000003821','00000000-0000-4000-8000-000000003802','Künstliche Firma B');
insert into public.interviews(id,owner_id,application_id) values
  ('00000000-0000-4000-8000-000000003831','00000000-0000-4000-8000-000000003801','00000000-0000-4000-8000-000000003811'),
  ('00000000-0000-4000-8000-000000003832','00000000-0000-4000-8000-000000003802','00000000-0000-4000-8000-000000003821'),
  ('00000000-0000-4000-8000-000000003833','00000000-0000-4000-8000-000000003802','00000000-0000-4000-8000-000000003821');

set local role service_role;
insert into public.google_verbindung(owner_id,google_email,token_verschluesselt)
  select id,email,'v1.'||repeat('a',512)||'.'||repeat('b',16)||'.'||repeat('c',32) from
  (values('00000000-0000-4000-8000-000000003801'::uuid,'konto-a@example.com'),
         ('00000000-0000-4000-8000-000000003802'::uuid,'konto-b@example.com'),
         ('00000000-0000-4000-8000-000000003803'::uuid,'ohne-admin@example.com')) z(id,email);
-- Ein Byte Klartext + 16 Byte GCM-Tag ergibt 23 Base64url-Zeichen, ohne Padding.
update public.google_verbindung set token_verschluesselt='v1.'||repeat('a',512)||'.'||repeat('b',16)||'.'||repeat('c',23)
  where owner_id='00000000-0000-4000-8000-000000003801';
do $$ begin
  begin
    update public.google_verbindung set token_verschluesselt='v1.'||repeat('a',512)||'.'||repeat('b',16)||'.'||repeat('c',22);
    raise exception 'Leerer GCM-Klartext als Tokenformat erlaubt' using errcode='P0002';
  exception when check_violation then null; end;
end $$;
insert into public.bewerbung_mails(id,owner_id,application_id,gmail_id,kandidaten,text) values
  ('00000000-0000-4000-8000-000000003841','00000000-0000-4000-8000-000000003801','00000000-0000-4000-8000-000000003811',
   'mailA',array['00000000-0000-4000-8000-000000003811']::uuid[],'Künstliche Mail A'),
  ('00000000-0000-4000-8000-000000003842','00000000-0000-4000-8000-000000003802','00000000-0000-4000-8000-000000003821',
   'mailA',array['00000000-0000-4000-8000-000000003821']::uuid[],'Künstliche Mail B'),
  ('00000000-0000-4000-8000-000000003843','00000000-0000-4000-8000-000000003801',null,
   'unklarA',array['00000000-0000-4000-8000-000000003811','00000000-0000-4000-8000-000000003812']::uuid[],'Künstliche unklare Mail'),
  ('00000000-0000-4000-8000-000000003844','00000000-0000-4000-8000-000000003801',null,
   'einzigerKandidat',array['00000000-0000-4000-8000-000000003811']::uuid[],'Künstliche einzelne Mail');
insert into public.automatik_aenderungen(owner_id,application_id,quelle,mail_id,feld,nachher) values
  ('00000000-0000-4000-8000-000000003801','00000000-0000-4000-8000-000000003811','mail','00000000-0000-4000-8000-000000003841','status','"beworben"'),
  ('00000000-0000-4000-8000-000000003802','00000000-0000-4000-8000-000000003821','mail','00000000-0000-4000-8000-000000003842','status','"beworben"');
insert into public.briefings(interview_id,owner_id,fragen) values
  ('00000000-0000-4000-8000-000000003831','00000000-0000-4000-8000-000000003801','{"fragen":[],"eigene":[]}'),
  ('00000000-0000-4000-8000-000000003832','00000000-0000-4000-8000-000000003802','{"fragen":[],"eigene":[]}');
insert into public.briefing_gesendet(interview_id,art) values
  ('00000000-0000-4000-8000-000000003831','vortag'),('00000000-0000-4000-8000-000000003832','vortag');

-- Service-Rolle umgeht RLS: Besitzer-FKs und Kandidatenprüfungen müssen trotzdem greifen.
do $$ begin
  begin
    insert into public.bewerbung_mails(owner_id,application_id,gmail_id,kandidaten)
      values('00000000-0000-4000-8000-000000003801','00000000-0000-4000-8000-000000003821','fremd',array['00000000-0000-4000-8000-000000003821']::uuid[]);
    raise exception 'Fremder Kandidat erlaubt' using errcode='P0002';
  exception when foreign_key_violation then null; end;
  begin
    update public.bewerbung_mails set kandidaten=array['00000000-0000-4000-8000-000000003811','00000000-0000-4000-8000-000000003811']::uuid[]
      where id='00000000-0000-4000-8000-000000003841';
    raise exception 'Doppelte Kandidaten erlaubt' using errcode='P0002';
  exception when foreign_key_violation then null; end;
  begin
    update public.bewerbung_mails set text=repeat('x',200001) where id='00000000-0000-4000-8000-000000003841';
    raise exception 'Uebergrosse Mail erlaubt' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.google_verbindung set token_verschluesselt='offener Testtoken';
    raise exception 'Token ohne Chiffratformat erlaubt' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    insert into public.automatik_aenderungen(owner_id,application_id,quelle,mail_id,feld,nachher)
      values('00000000-0000-4000-8000-000000003801','00000000-0000-4000-8000-000000003812','mail','00000000-0000-4000-8000-000000003841','status','"beworben"');
    raise exception 'Mail einer anderen eigenen Bewerbung als Beleg akzeptiert' using errcode='P0002';
  exception when foreign_key_violation then null; end;
  begin
    insert into public.briefings(interview_id,owner_id,fragen)
      values('00000000-0000-4000-8000-000000003833','00000000-0000-4000-8000-000000003801','{}');
    raise exception 'Fremdes Interviewbriefing erlaubt' using errcode='P0002';
  exception when foreign_key_violation then null; end;
end $$;
reset role;

-- Mehrzeilige Löschung: beide Kandidaten sind bereits weg, wenn der erste AFTER-ROW-Trigger läuft.
set local role service_role;
insert into public.applications(id,owner_id,firma) values
  ('00000000-0000-4000-8000-000000003851','00000000-0000-4000-8000-000000003801','Künstlich Mehrfach 1'),
  ('00000000-0000-4000-8000-000000003852','00000000-0000-4000-8000-000000003801','Künstlich Mehrfach 2');
insert into public.bewerbung_mails(id,owner_id,gmail_id,kandidaten) values
  ('00000000-0000-4000-8000-000000003853','00000000-0000-4000-8000-000000003801','mehrfach',
   array['00000000-0000-4000-8000-000000003851','00000000-0000-4000-8000-000000003852']::uuid[]);
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003801',true);
delete from public.applications where id in ('00000000-0000-4000-8000-000000003851','00000000-0000-4000-8000-000000003852');
do $$ begin
  if exists(select 1 from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003853')
    then raise exception 'Mail nach letzter Kandidatenloeschung erhalten'; end if;
end $$;
reset role;

-- Kontolöschung muss denselben mehrzeiligen Kandidatenfall kaskadierend aufräumen können.
insert into auth.users(id) values ('00000000-0000-4000-8000-000000003861');
insert into public.applications(id,owner_id,firma) values
  ('00000000-0000-4000-8000-000000003862','00000000-0000-4000-8000-000000003861','Künstlich Konto 1'),
  ('00000000-0000-4000-8000-000000003863','00000000-0000-4000-8000-000000003861','Künstlich Konto 2');
insert into public.bewerbung_mails(id,owner_id,gmail_id,kandidaten) values
  ('00000000-0000-4000-8000-000000003864','00000000-0000-4000-8000-000000003861','kontoKaskade',
   array['00000000-0000-4000-8000-000000003862','00000000-0000-4000-8000-000000003863']::uuid[]);
delete from auth.users where id='00000000-0000-4000-8000-000000003861';
do $$ begin
  if exists(select 1 from public.applications where owner_id='00000000-0000-4000-8000-000000003861')
    or exists(select 1 from public.bewerbung_mails where owner_id='00000000-0000-4000-8000-000000003861')
    then raise exception 'Konto-Kaskade unvollstaendig'; end if;
end $$;

-- Unzugeordnete Mails verweisen nur über ihr UUID-Array: auch Änderungen der Bewerbungsidentität sperren.
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003801',true);
update public.applications set id=id, owner_id=owner_id where id='00000000-0000-4000-8000-000000003812';
do $$ begin
  begin
    update public.applications set id='00000000-0000-4000-8000-000000003813'
      where id='00000000-0000-4000-8000-000000003812';
    raise exception 'Browser darf Kandidaten-ID verwaisen lassen' using errcode='P0002';
  exception when foreign_key_violation then null; end;
end $$;
reset role;
set local role service_role;
do $$ begin
  begin
    update public.applications set owner_id='00000000-0000-4000-8000-000000003802'
      where id='00000000-0000-4000-8000-000000003812';
    raise exception 'Service darf Kandidatenbesitzer wechseln' using errcode='P0002';
  exception when foreign_key_violation then null; end;
end $$;
reset role;

set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003801',true);
do $$ begin
  if (select count(*) from public.google_status()) <> 1
    or (select google_email from public.google_status()) <> 'konto-a@example.com' then
    raise exception 'Eigener Adminstatus fehlt oder fremder Status sichtbar';
  end if;
  if (select count(*) from public.bewerbung_mails) <> 3
    or (select count(*) from public.automatik_aenderungen) <> 1
    or (select count(*) from public.briefings) <> 1
    or (select count(*) from public.briefing_gesendet) <> 1 then
    raise exception 'Private Daten nicht nach Besitzer getrennt';
  end if;
  begin
    perform 1 from public.google_verbindung;
    raise exception 'Browser darf eigenes Token lesen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    update public.automatik_aenderungen set nachher='"angebot"';
    raise exception 'Browser darf Automatik faelschen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    update public.applications set firma_domains=array['gmail.com'] where id='00000000-0000-4000-8000-000000003811';
    raise exception 'Freemail-Domain akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.applications set firma_domains=array['firma.example OR from:anderer.example'] where id='00000000-0000-4000-8000-000000003811';
    raise exception 'Suchoperator als Domain akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
end $$;
update public.applications set firma_domains=array['firma-a.example'] where id='00000000-0000-4000-8000-000000003811';
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003802',true);
do $$ begin
  if (select google_email from public.google_status()) <> 'konto-b@example.com'
    or (select count(*) from public.bewerbung_mails) <> 1 then raise exception 'Zweites Admin-Konto vermischt'; end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003803',true);
do $$ begin
  if exists(select 1 from public.google_status()) or exists(select 1 from public.bewerbung_mails)
    then raise exception 'Normales Konto sieht Admin-Daten'; end if;
end $$;
reset role;

-- Nur Mailtext löschen darf den eigenen Automatikverlauf nicht samt Besitzer löschen.
set local role service_role;
delete from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003842';
do $$ begin
  if not exists(select 1 from public.automatik_aenderungen where owner_id='00000000-0000-4000-8000-000000003802' and mail_id is null)
    then raise exception 'Mail-Loeschung zerstoert Auditbesitzer'; end if;
end $$;
reset role;

set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003801',true);
delete from public.applications where id='00000000-0000-4000-8000-000000003811';
do $$ begin
  if (select count(*) from public.bewerbung_mails) <> 1
    or (select kandidaten from public.bewerbung_mails) <> array['00000000-0000-4000-8000-000000003812']::uuid[]
    or exists(select 1 from public.briefings) or exists(select 1 from public.briefing_gesendet)
    then raise exception 'Bewerbungsloeschung raeumt private Ableitungen nicht passend auf'; end if;
end $$;
reset role;

do $$ declare t text; p text; begin
  foreach t in array array['google_verbindung','bewerbung_mails','automatik_aenderungen','briefings','briefing_gesendet','hand_quelle_gemeldet'] loop
    if not (select relrowsecurity from pg_class where oid=('public.'||t)::regclass) then raise exception 'RLS fehlt: %',t; end if;
    foreach p in array array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] loop
      if has_table_privilege('anon','public.'||t,p) then raise exception 'Gastrecht: % %',t,p; end if;
      if p <> 'SELECT' and has_table_privilege('authenticated','public.'||t,p) then raise exception 'Browser schreibt: % %',t,p; end if;
    end loop;
  end loop;
  if has_table_privilege('authenticated','public.google_verbindung','SELECT')
    or has_table_privilege('authenticated','public.hand_quelle_gemeldet','SELECT')
    or has_function_privilege('anon','public.google_status()','EXECUTE')
    or has_function_privilege('authenticated','public.google_mail_kandidaten_aufraeumen()','EXECUTE')
    then raise exception 'Interne Rechte offen'; end if;
end $$;
rollback;
