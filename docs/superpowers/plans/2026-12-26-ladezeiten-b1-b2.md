# Ladezeiten B1 + B2: Teilplan (26.12.2026)

**Ziel:** Zählungen bleiben auch während des Täglichen Laufs deutlich unter der Zeitgrenze.
**Entwurf:** `docs/superpowers/specs/2026-12-26-ladezeiten-b1-b2-design.md` (Entscheidungen Q1040–Q1044 in Abschnitt 7).
**Nicht-Ziele:** B3 (Trigramm-Index), andere Sortierungen, Schätzmodus bei Volltext, Zeilenabfragen der Passung.

Task 1 und 2 sind unabhängig und einzeln zurücknehmbar.

🛑 **Halt 1: Plan-Freigabe durch den Nutzer.** Vorher nichts bauen.

## Task 1: Migration 062 + SQL-Test

Dateien: `supabase/migrations/062_vacuum_takt.sql` (neu), `tests/sql/vacuum_takt.sql` (neu), `tests/sql/README.md` (Abschnitt oben).

- [ ] Test zuerst, `tests/sql/vacuum_takt.sql` (Muster `zaehl_index.sql`):

```sql
-- Migration 062 (VACUUM-Takt): nur isolierte lokale Testdatenbank. Niemals mit der Live-Datenbank verbinden.
\set ON_ERROR_STOP on
do $$ begin
  if pg_catalog.current_database() <> 'jobradar_ranking_test'
     or pg_catalog.current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or pg_catalog.current_setting('jobradar.offline_test', true) is distinct from 'vacuum_takt' then
    raise exception 'Nur für ausdrücklich eingerichtete isolierte Testdatenbank';
  end if;
end $$;
-- @nach-migration
do $$ begin
  if current_setting('jobradar.vacuum_takt', true) is distinct from 'FEHLT: pg_cron nicht verfügbar' then
    raise exception 'Ersatzzweig ohne pg_cron nicht durchlaufen';
  end if;
end $$;
```

- [ ] Rot sehen (Hauptcheckout, im Hintergrund, einzeln): `python -B .pruefung/platz_pg_review.py tests/sql/vacuum_takt.sql --wt .pruefung/wt-ladezeiten-b` → ROT „Ersatzzweig … nicht durchlaufen“.
- [ ] `supabase/migrations/062_vacuum_takt.sql`:

```sql
-- Migration 062: VACUUM-Takt für die Sichtbarkeitskarte (26.12.2026, Q1040). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Erst nach 061. Einspielen vormittags vor dem Täglichen Lauf.
-- ACHTUNG: Wer 061 danach erneut einspielt, stellt den Job auf stündlich zurück; dann 062 noch einmal ausführen.
-- Befund 25.12.: Während des Laufs veraltet die Sichtbarkeitskarte von jobs, Zählungen dauern 6-8 s (23.891 Heap Fetches).
-- Deshalb alle 15 min statt stündlich. Minuten 5/20/35/50: nicht zusammen mit dem Vorrat um :07. 0 MB.
-- Zurück auf stündlich: cron.schedule mit gleichem Namen und '20 * * * *'.
do $$ begin
  if exists (select 1 from pg_catalog.pg_available_extensions where name = 'pg_cron') then
    begin
      create extension if not exists pg_cron;
      perform cron.unschedule(jobid) from cron.job where jobname = 'jobs-sichtbarkeit';
      perform cron.schedule('jobs-sichtbarkeit', '5,20,35,50 * * * *', 'vacuum public.jobs');
      perform set_config('jobradar.vacuum_takt', 'alle 15 min eingerichtet', false);
    exception when others then
      raise warning 'pg_cron konnte nicht eingerichtet werden (%): vacuum public.jobs nach jedem Täglichen Lauf anders anstoßen', sqlerrm;
      perform set_config('jobradar.vacuum_takt', 'FEHLT: ' || sqlerrm, false);
    end;
  else
    raise warning 'pg_cron nicht verfügbar: vacuum public.jobs nach jedem Täglichen Lauf von Hand';
    perform set_config('jobradar.vacuum_takt', 'FEHLT: pg_cron nicht verfügbar', false);
  end if;
end $$;
```

Die Ausnahme macht den Block ganz rückgängig: schlägt `schedule` fehl, bleibt der alte stündliche Job bestehen.

- [ ] Grün sehen (gleicher Befehl), danach `zaehl_index.sql` ebenso (061 darf nicht brechen).
- [ ] README-Abschnitt: Zweck, Befehl, Ergebnis, „061 erneut einspielen stellt auf stündlich zurück“.
- [ ] Commit: „Ladezeiten B1: VACUUM alle 15 min (Migration 062)“.

## Task 2: B2 Zählung gekappt

Dateien: `web/lib/stellen-laden.ts`, `web/app/stellen/page.tsx`, `web/tests/stellen-laden.test.ts`. `web/lib/stellen.ts` bleibt unverändert.

**Wichtig:** PostgREST kappt bei 1.000 Zeilen (`db-max-rows`). `limit(1001)` lieferte nie 1.001. Darum `limit(1000)`, und nur wenn voll, die Probe `range(1000, 1000)`.

- [ ] Tests zuerst, in `web/tests/stellen-laden.test.ts`:

```ts
const gesamtAbfrage = (q: Abfrage) => q.quelle === "from:jobs";
const probe = (q: Abfrage) => ist(q, "range", 1000, 1000);
const treffer = (n: number) => attrappe((q) => gesamtAbfrage(q)
  ? { data: zeilen(probe(q) ? (n > 1000 ? 1 : 0) : Math.min(n, 1000)), count: null, error: null }
  : { data: zeilen(50), count: null, error: null });

test("Passung: Gesamtzahl bis 1.000 exakt aus jobs, darüber gekappt", async () => {
  for (const [n, count, gekappt, abrufe] of [[0, 0, false, 1], [50, 50, false, 1], [1000, 1000, false, 2], [1001, 1000, true, 2]] as const) {
    const { sb, abfragen } = treffer(n);
    const r = await ladeStellen(sb, passung(), opt, undefined);
    assert.equal(r.count, count, String(n));
    assert.equal(!!r.gekappt, gekappt, String(n));
    const g = abfragen.filter(gesamtAbfrage);
    assert.equal(g.length, abrufe, String(n));
    assert.equal(auswahl(g[0]), "id,companies!inner(aktiv)");
    assert.ok(ist(g[0], "limit", 1000));
    assert.ok(g.every((q) => q.selectOpt?.count === undefined));
    // gleiche Filter wie die Zeilenabfrage auf der Sicht
    const filter = (q: Abfrage) => q.calls.filter(([m]) => !["select", "not", "order", "range", "limit"].includes(m));
    assert.deepEqual(filter(g[0]), filter(abfragen.find(bewertetFilter)!));
  }
});
```

(`auswahl` steht weiter unten in der Datei als `const`; zur Laufzeit des Tests ist sie definiert.) Dazu ein Fall: Fehler nur in der Gesamtzählung (57014) → `r.error` wird durchgereicht, `r.data === null`.

- [ ] Vorhandene Tests anpassen: „volle bewertete Seite“, „30 Bewerteten“, „Seite 3 ohne Bewertete“ und „Richtung auf“ liefern die Gesamtzahl heute über eine Kopf-Attrappe. Neu: `gesamtAbfrage` zuerst abfragen und Zeilen liefern (`zeilen(500)`, bei „Richtung auf“ `zeilen(5)`); bei „volle bewertete Seite“ zählt `!kopf(q) && !gesamtAbfrage(q)` als Datenabfrage. Im Test „Seite 3“ bleibt die Kopf-Zählung `bewertetFilter` → 70 (belegt: zweite Zählung bleibt auf der Sicht; zusätzlich `quelle === "from:stellen_passung"` prüfen). Andere Sortierungen: die vorhandenen Zwei-Schritt-Tests bleiben unverändert grün.
- [ ] `web/lib/stellen-laden.ts`:

```ts
type Antwort = { …; geschaetzt?: boolean; gekappt?: boolean };

// Passung: die Zahl braucht den CV-Join der Sicht nicht (Q1041/Q1043): ids aus jobs mit denselben Filtern, ab 1.001 nur „mehr als“.
const GRENZE = 1000; // = db-max-rows: mehr Zeilen liefert PostgREST nie, darum die Probe auf die nächste Zeile
async function zaehleBisGrenze(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined) {
  const ids = () => stellenFilter(sb, { ...f, sort: "neu" }, { tabelle: "id,companies!inner(aktiv)", rpc: "id", ohneZaehlung: true }, opt);
  const erste = await ids().limit(GRENZE);
  const n = erste.data?.length ?? 0;
  if (erste.error || n < GRENZE) return { count: n, error: erste.error };
  const mehr = await ids().range(GRENZE, GRENZE);
  return { count: n, error: mehr.error, gekappt: !!mehr.data?.length };
}
```

In `passungSeite`:
  - zweite Promise: `vorab === null ? (geschaetzt ? schaetzung(sb, f, opt) : zaehleBisGrenze(sb, f, opt)) : null`
  - nach der Fehlerprüfung: `const gekappt = !!gesamt && "gekappt" in gesamt && gesamt.gekappt === true;`
  - `gekappt` in beide Erfolgs-Rückgaben aufnehmen (volle Seite und aufgefüllte Seite).
  - `basis` und die Zählung der bewerteten Stellen bleiben.

- [ ] `web/app/stellen/page.tsx`:
  - nach Zeile 110: `const gekappt = !zeitRueckfall && "gekappt" in ergebnis && ergebnis.gekappt === true;`
  - Zeile 126: `{geschaetzt && "ca. "}{gekappt && "mehr als "}<span className="num">{gekappt ? "1.000" : gesamt}</span> Treffer`
  - Zeile 351: `{!geschaetzt && !gekappt && ` von ${seiten}`}`
  - Zeile 352: `(geschaetzt || gekappt ? jobs.length === PRO_SEITE : …)`, Rest gleich.
  - Zeilen 111/114 bleiben (`gesamt` = 1000, `seiten` wird dann nicht gezeigt).
- [ ] Für `page.tsx` gibt es keinen Anzeige-Test (nur Quelltext-Prüfungen zu anderem); tsc plus Browserprobe des Nutzers.
- [ ] Prüfen: `node <WT>/web/node_modules/typescript/bin/tsc --noEmit -p <WT>/web` und `npm --prefix <WT>/web test` (= `node --test tests/*.test.ts`).
- [ ] Sperrprüfung vor dem PR, dann Commit: „Ladezeiten B2: Passungs-Zählung aus jobs, ab 1.001 ‚mehr als 1.000‘“.

🛑 **Halt 2: PR-Merge** nur nach Klick-Freigabe.

🛑 **Halt 3: Migration 062 spielt der Nutzer ein**, vormittags vor dem Lauf, nicht zur Minute :20 (laufendes VACUUM). Danach prüfen: `select jobname, schedule from cron.job where jobname = 'jobs-sichtbarkeit';` → `5,20,35,50 * * * *`. Vorher die „vorher“-Werte aus Task 3 sichern.

## Task 3: Messung nach Deploy (nur lesend)

Erst nach Deploy, Einspielen und einem vollen Lauftag; je **im** und **außerhalb** des Laufs.

- [ ] `pg_stat_statements` (`authenticated`, `anon`): Aufrufe, Mittel, Maximum der Zählungen auf `jobs` und Sicht (Reset nur nach Klick-Freigabe).
- [ ] Postgres-Log: Anzahl 57014 je Rolle seit dem Deploy.
- [ ] `EXPLAIN (ANALYZE, BUFFERS)`, je kalt und warm: Berlin-Zählung; Titelsuche `manager` als neue id-Abfrage auf `jobs` mit `limit 1000` (Vergleich 8,3 s). Dauer, Heap Fetches, Seiten, `cv_ergebnisse` im Plan?
- [ ] `relallvisible / relpages` von `jobs` kurz vor einem VACUUM-Termin im Lauf.
- [ ] VACUUM-Dauer und Fehlschläge aus `cron.job_run_details`.
- [ ] Nutzer-Browserprobe: Sortierung Passung mit Titelsuche; bis 1.000 gleiche Zahl wie vorher, darüber „mehr als 1.000 Treffer“, „Weiter“ geht.

**Erfolg:** Berlin-Zählung im Lauf-Fenster < 1 s; Titelsuche bei Passung < 2 s; kein 57014 im Fenster. Verfehlt durch Heap Fetches → `*/5` als Klickfrage; Last oder mehr 57014 → zurück auf stündlich.

## Selbstprüfung

- **Abdeckung:** Entwurf §3 → Task 1; §4 → Task 2; §5 → Task 3; §6 (061-Falle, Einspielzeit, Rücknahme) → Kopf 062, Halt 3, Erfolgskriterien.
- **Abweichung vom Auftrag:** `limit(1000)` + Probe statt `limit 1001`; Ergebnis und Schwelle unverändert.
- **Offen:** PR-Merge-Freigabe.
- **Lokal nicht prüfbar:** der pg_cron-Zweig selbst (Takt-Text), VACUUM-Dauer und Last, Heap Fetches beim neuen Takt, echte PostgREST-Kappung und Zeiten mit echter Nutzer-ID. Bei Ranglisten-/Pendelfilter läuft die Funktion ab 1.000 Treffern zweimal (nicht gemessen).
