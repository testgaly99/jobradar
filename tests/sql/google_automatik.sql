-- Ausschließlich frischer künstlicher PostgreSQL-Cluster wie google.sql.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
    or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
    or current_setting('jobradar.offline_test', true) is distinct from 'google' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;
insert into auth.users(id) values ('00000000-0000-4000-8000-000000003901'),('00000000-0000-4000-8000-000000003902'),('00000000-0000-4000-8000-000000003903');
insert into public.admins(user_id) values ('00000000-0000-4000-8000-000000003901'),('00000000-0000-4000-8000-000000003902');
insert into public.applications(id,owner_id,firma,status) values
('00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003901','Künstlich A','beworben'),
('00000000-0000-4000-8000-000000003912','00000000-0000-4000-8000-000000003901','Künstlich A2','beworben'),
('00000000-0000-4000-8000-000000003921','00000000-0000-4000-8000-000000003902','Künstlich B','beworben');
insert into public.bewerbung_mails(id,owner_id,gmail_id,datum,text,kandidaten) values
('00000000-0000-4000-8000-000000003941','00000000-0000-4000-8000-000000003901','synthetic39','2026-12-06T10:00:00Z','Wir laden Sie zum Vorstellungsgespräch ein.',array['00000000-0000-4000-8000-000000003911']::uuid[]),
('00000000-0000-4000-8000-000000003942','00000000-0000-4000-8000-000000003901','synthetic392','2026-12-06T10:00:00Z','Mehrdeutig.',array['00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003912']::uuid[]);
set local role service_role;
do $$ declare r jsonb; before_count bigint; begin
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003941',
 '[{"feld":"status","vorher":{"status":"beworben","ergebnis":null,"beworben_am":null,"abgeschickt_quelle":null},"nachher":{"status":"im_gespraech","ergebnis":null,"beworben_am":null,"abgeschickt_quelle":null}},
 {"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003931","datum":"2026-12-10T09:00:00Z","ende":"2026-12-10T10:30:00Z","format":"video","quelle":"mail"}}]', 'einladung');
 if not (r->>'neu')::boolean or jsonb_array_length(r->'aenderungen')<>2 then raise exception 'Änderungen fehlen'; end if;
 if (select status from public.applications where id='00000000-0000-4000-8000-000000003911')<>'im_gespraech' then raise exception 'Status fehlt'; end if;
 if (select application_id from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003941')<>'00000000-0000-4000-8000-000000003911' then raise exception 'Zuordnung fehlt'; end if;
 if not (select ausgewertet from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003941') then raise exception 'Auswertung fehlt'; end if;
 select count(*) into before_count from public.automatik_aenderungen;
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003941','[]','einladung');
 if (r->>'neu')::boolean or (select count(*) from public.automatik_aenderungen)<>before_count then raise exception 'Wiederholung doppelt'; end if;
 begin
   perform public.google_automatik_anwenden('00000000-0000-4000-8000-000000003902','00000000-0000-4000-8000-000000003921','00000000-0000-4000-8000-000000003942','[]','einladung');
   raise exception 'Fremde Mail angenommen' using errcode='P0002';
 exception when check_violation then null; end;
end $$;
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003902',true);
do $$ begin
 if public.google_mail_zuordnen('00000000-0000-4000-8000-000000003942','00000000-0000-4000-8000-000000003921') then raise exception 'Fremde Mail zugeordnet'; end if;
 begin
  perform public.google_automatik_anwenden('00000000-0000-4000-8000-000000003902','00000000-0000-4000-8000-000000003921',null,'[]');
  raise exception 'Browser darf Service-Automatik' using errcode='P0002';
 exception when insufficient_privilege then null; end;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
do $$ declare aid bigint; begin
 if not public.google_mail_zuordnen('00000000-0000-4000-8000-000000003942','00000000-0000-4000-8000-000000003912') then raise exception 'Eigene Zuordnung verweigert'; end if;
 select id into aid from public.automatik_aenderungen where application_id='00000000-0000-4000-8000-000000003911' and feld='status';
 if not public.google_rueckgaengig(aid) then raise exception 'Status nicht rückgängig'; end if;
 if public.google_rueckgaengig(aid) then raise exception 'Doppelt rückgängig'; end if;
 select id into aid from public.automatik_aenderungen where application_id='00000000-0000-4000-8000-000000003911' and feld='interview';
 update public.interviews set eindruck='Eigene Notiz behalten' where id='00000000-0000-4000-8000-000000003931';
 if public.google_rueckgaengig(aid) then raise exception 'Eigene Interviewnotiz gelöscht'; end if;
end $$;
reset role;
do $$ begin
 if (select status from public.applications where id='00000000-0000-4000-8000-000000003911')<>'beworben' then raise exception 'Alter Status nicht hergestellt'; end if;
 if (select count(*) from public.interviews where id='00000000-0000-4000-8000-000000003931')<>1 then raise exception 'Interview fehlt'; end if;
end $$;
-- Ein veralteter erwarteter Wert darf eine neue Handänderung nicht überschreiben.
set local role service_role;
do $$ declare r jsonb; begin
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003912','00000000-0000-4000-8000-000000003942',
 '[{"feld":"status","vorher":{"status":"angebot","ergebnis":null,"beworben_am":null,"abgeschickt_quelle":null},"nachher":{"status":"abgeschlossen","ergebnis":"absage","beworben_am":null,"abgeschickt_quelle":null}}]', 'absage');
 if jsonb_array_length(r->'aenderungen')<>0 then raise exception 'Veralteten Status überschrieben'; end if;
end $$;
reset role;
-- Rückgängige Kalenderimporte bleiben durch ihre Quellkennung unterdrückt.
set local role service_role;
do $$ declare r jsonb; begin
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,
 '[{"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003932","datum":"2026-12-11T09:00:00Z","quelle":"kalender","quelle_event_id":"source_calendar_test39"}}]');
 if jsonb_array_length(r->'aenderungen')<>1 then raise exception 'Kalenderimport fehlt'; end if;
end $$;
reset role;
select set_config('jobradar.test_automatik_id',(select id::text from public.automatik_aenderungen where nachher->>'id'='00000000-0000-4000-8000-000000003932'),true);
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003902',true);
do $$ begin
 if public.google_rueckgaengig(current_setting('jobradar.test_automatik_id')::bigint) then raise exception 'Fremder Undo erlaubt'; end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
do $$ begin
 if not public.google_rueckgaengig(current_setting('jobradar.test_automatik_id')::bigint) then raise exception 'Kalender-Undo fehlt'; end if;
end $$;
reset role;
set local role service_role;
do $$ declare r jsonb; begin
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,
 '[{"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003933","datum":"2026-12-11T09:00:00Z","quelle":"kalender","quelle_event_id":"source_calendar_test39"}}]');
 if jsonb_array_length(r->'aenderungen')<>0 then raise exception 'Rückgängiger Kalenderimport wieder angelegt'; end if;
end $$;
-- Dieselbe Gmail-Kennung in einem anderen Konto bleibt nach Löschen von A erhalten.
insert into public.bewerbung_mails(owner_id,application_id,gmail_id,text,kandidaten)
 values('00000000-0000-4000-8000-000000003902','00000000-0000-4000-8000-000000003921','synthetic39','Künstlich B',array['00000000-0000-4000-8000-000000003921']::uuid[]);
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003903',true);
do $$ begin
 if public.google_mails_loeschen()<>0 then raise exception 'Nicht-Admin darf löschen'; end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
do $$ begin
 if public.google_mails_loeschen()<>2 then raise exception 'Eigene Mails nicht vollständig gelöscht'; end if;
 if public.google_mails_loeschen()<>0 then raise exception 'Wiederholung löscht erneut'; end if;
end $$;
reset role;
set local role service_role;
insert into public.bewerbung_mails(owner_id,application_id,gmail_id,text,kandidaten)
 values('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911','synthetic39','Soll nicht zurückkommen',array['00000000-0000-4000-8000-000000003911']::uuid[]);
do $$ begin
 if (select count(*) from public.bewerbung_mails where owner_id='00000000-0000-4000-8000-000000003901')<>0 then raise exception 'Gelöschte Mail erneut gespeichert'; end if;
 if (select count(*) from public.google_mail_geloescht where owner_id='00000000-0000-4000-8000-000000003901')<>2 then raise exception 'Löschmarken fehlen'; end if;
 if (select count(*) from public.bewerbung_mails where owner_id='00000000-0000-4000-8000-000000003902')<>1 then raise exception 'Andere Mail gelöscht'; end if;
 if exists(select 1 from public.automatik_aenderungen where owner_id='00000000-0000-4000-8000-000000003901' and mail_id is not null) then raise exception 'Mailverweis nicht bereinigt'; end if;
end $$;
reset role;
-- Gleiche Gmail-ID in einem anderen Postfach ist eine andere Nachricht.
insert into public.google_verbindung(owner_id,google_email,google_sub,token_verschluesselt)
 values('00000000-0000-4000-8000-000000003901','synthetisch@example.com','postfach-neu','v1.'||repeat('A',512)||'.'||repeat('B',16)||'.'||repeat('C',23));
set local role service_role;
do $$ declare token text; r boolean; begin
 select token_verschluesselt into token from public.google_verbindung where owner_id='00000000-0000-4000-8000-000000003901';
 r:=public.google_lauf_speichern('00000000-0000-4000-8000-000000003901',token,'mail',null,
   '{"google_sub":"postfach-neu","gmail_id":"synthetic39","text":"Neue Nachricht","kandidaten":["00000000-0000-4000-8000-000000003911"]}');
 if not r or (select count(*) from public.bewerbung_mails where google_sub='postfach-neu')<>1 then raise exception 'Neues Postfach durch alte Löschmarke gesperrt'; end if;
 if public.google_lauf_speichern('00000000-0000-4000-8000-000000003901','veraltet','domains','00000000-0000-4000-8000-000000003911','{"firma_domains":["falsch.example"]}') then raise exception 'Veralteter Lauf schreibt'; end if;
 if public.google_lauf_speichern('00000000-0000-4000-8000-000000003902',token,'domains','00000000-0000-4000-8000-000000003921','{"firma_domains":["falsch.example"]}') then raise exception 'Fremder Besitzer schreibt'; end if;
 update public.google_verbindung set status='trennen' where owner_id='00000000-0000-4000-8000-000000003901';
 if public.google_lauf_speichern('00000000-0000-4000-8000-000000003901',token,'domains','00000000-0000-4000-8000-000000003911','{"firma_domains":["falsch.example"]}') then raise exception 'Getrennter Lauf schreibt'; end if;
 begin
   perform public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,'[]',null,token);
   raise exception 'Getrennter Lauf setzt Automatik' using errcode='P0002';
 exception when check_violation then null; end;
end $$;
reset role;
set local role authenticated;
do $$ begin
 begin
   perform public.google_lauf_speichern('00000000-0000-4000-8000-000000003901','x','mail',null,'{}');
   raise exception 'Browser darf Lauf schreiben' using errcode='P0002';
 exception when insufficient_privilege then null; end;
end $$;
reset role;
set local role service_role;
select public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,
 '[{"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003981","datum":"2026-12-20T10:00:00Z","quelle":"kalender","quelle_event_id":"source_event_39"}}]');
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
do $$ declare aid bigint; begin
 select id into aid from public.automatik_aenderungen where nachher->>'quelle_event_id'='source_event_39';
 if not public.google_rueckgaengig(aid) then raise exception 'Kalenderimport nicht rückgängig'; end if;
end $$;
reset role;
set local role service_role;
do $$ declare r jsonb; begin
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,
 '[{"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003982","datum":"2026-12-20T10:00:00Z","quelle":"kalender","quelle_event_id":"source_event_39"}}]');
 if jsonb_array_length(r->'aenderungen')<>0 then raise exception 'Rückgängiger Kalenderimport erneut angelegt'; end if;
end $$;
reset role;
-- Von Hand gelöschter Kalenderimport (statt „Rückgängig“) bleibt ebenfalls unterdrückt.
set local role service_role;
select public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,
 '[{"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003983","datum":"2026-12-21T10:00:00Z","quelle":"kalender","quelle_event_id":"source_event_hand"}}]');
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
delete from public.interviews where id='00000000-0000-4000-8000-000000003983';
reset role;
set local role service_role;
do $$ declare r jsonb; begin
 if exists(select 1 from public.interviews where id='00000000-0000-4000-8000-000000003983') then raise exception 'Handlöschung wirkungslos'; end if;
 r:=public.google_automatik_anwenden('00000000-0000-4000-8000-000000003901','00000000-0000-4000-8000-000000003911',null,
 '[{"feld":"interview","vorher":null,"nachher":{"id":"00000000-0000-4000-8000-000000003984","datum":"2026-12-21T10:00:00Z","quelle":"kalender","quelle_event_id":"source_event_hand"}}]');
 if jsonb_array_length(r->'aenderungen')<>0 then raise exception 'Von Hand gelöschter Kalenderimport erneut angelegt'; end if;
end $$;
reset role;
-- Von Hand zugeordnete Mail: ergebnislose Auswertung schließt sie ab; eine veraltete „unzugeordnet“-Auswertung nicht.
update public.google_verbindung set status='ok' where owner_id='00000000-0000-4000-8000-000000003901';
insert into public.bewerbung_mails(id,owner_id,google_sub,gmail_id,text,art,ausgewertet,kandidaten) values
('00000000-0000-4000-8000-000000003943','00000000-0000-4000-8000-000000003901','postfach-neu','synthetic393','Ohne Beleg.','einladung',true,array['00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003912']::uuid[]),
('00000000-0000-4000-8000-000000003944','00000000-0000-4000-8000-000000003901','postfach-neu','synthetic394','Ohne Beleg.',null,false,array['00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003912']::uuid[]);
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
do $$ begin
 if not public.google_mail_zuordnen('00000000-0000-4000-8000-000000003943','00000000-0000-4000-8000-000000003911') then raise exception 'Handzuordnung verweigert'; end if;
 if not public.google_mail_zuordnen('00000000-0000-4000-8000-000000003944','00000000-0000-4000-8000-000000003912') then raise exception 'Handzuordnung verweigert'; end if;
end $$;
reset role;
set local role service_role;
do $$ declare token text; begin
 select token_verschluesselt into token from public.google_verbindung where owner_id='00000000-0000-4000-8000-000000003901';
 if not public.google_lauf_speichern('00000000-0000-4000-8000-000000003901',token,'unassigned','00000000-0000-4000-8000-000000003943',
   '{"art":null,"application_id":"00000000-0000-4000-8000-000000003911"}') then raise exception 'Lauf abgewiesen'; end if;
 if not (select ausgewertet from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003943') then raise exception 'Hand zugeordnete Mail bleibt offen'; end if;
 if (select art from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003943') is not null then raise exception 'Unbestätigte Art löst Meldung aus'; end if;
 -- Der Lauf las 3944 noch unzugeordnet; die Handzuordnung dazwischen braucht eine neue Auswertung.
 perform public.google_lauf_speichern('00000000-0000-4000-8000-000000003901',token,'unassigned','00000000-0000-4000-8000-000000003944','{"art":"einladung"}');
 if (select ausgewertet from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003944') then raise exception 'Veraltete Auswertung überschreibt Handzuordnung'; end if;
end $$;
reset role;
-- Versuchslimit: nur offene Mails zählen; Handzuordnung setzt den Zähler zurück.
insert into public.bewerbung_mails(id,owner_id,google_sub,gmail_id,text,ausgewertet,kandidaten) values
('00000000-0000-4000-8000-000000003945','00000000-0000-4000-8000-000000003901','postfach-neu','synthetic395','Ohne Beleg.',false,array['00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003912']::uuid[]),
('00000000-0000-4000-8000-000000003946','00000000-0000-4000-8000-000000003901','postfach-neu','synthetic396','Ohne Beleg.',true,array['00000000-0000-4000-8000-000000003911','00000000-0000-4000-8000-000000003912']::uuid[]);
set local role service_role;
do $$ declare token text; begin
 select token_verschluesselt into token from public.google_verbindung where owner_id='00000000-0000-4000-8000-000000003901';
 for n in 1..3 loop
  perform public.google_lauf_speichern('00000000-0000-4000-8000-000000003901',token,'versuch','00000000-0000-4000-8000-000000003945','{}');
 end loop;
 perform public.google_lauf_speichern('00000000-0000-4000-8000-000000003901',token,'versuch','00000000-0000-4000-8000-000000003946','{}');
 if (select versuche from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003945')<>3 then raise exception 'Versuche nicht gezählt'; end if;
 if (select versuche from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003946')<>0 then raise exception 'Erledigte Mail zählt Versuche'; end if;
end $$;
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003901',true);
do $$ begin
 if not public.google_mail_zuordnen('00000000-0000-4000-8000-000000003945','00000000-0000-4000-8000-000000003911') then raise exception 'Handzuordnung nach Limit verweigert'; end if;
end $$;
reset role;
do $$ begin
 if (select versuche from public.bewerbung_mails where id='00000000-0000-4000-8000-000000003945')<>0 then raise exception 'Handzuordnung setzt Versuche nicht zurück'; end if;
end $$;
rollback;
