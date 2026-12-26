from pathlib import Path


def test_workflows_nur_vorschlagszweige_einrichtung_naechtlich():
    root = Path(__file__).parents[1] / '.github/workflows'
    for name, modul in [('ranglisten', 'ranglisten_holen'), ('einrichtung', 'einrichtung')]:
        text = (root / (name + '.yml')).read_text(encoding='utf-8')
        assert 'workflow_dispatch:' in text and 'pull-requests: write' in text
        assert 'python -m scraper.' + modul in text
        assert 'gh pr create' in text and 'git push' in text
        assert 'git add data/' in text and 'git add -A' not in text
        assert 'GROQ' not in text
        if name == 'ranglisten':
            assert 'SUPABASE' not in text
        else:
            assert 'secrets.SUPABASE_SERVICE_KEY' in text
            assert 'einrichtung_privat.md' not in text
            assert 'upload-artifact' not in text  # Artefakte öffentlicher Repos sind nicht privat.
        assert 'git push origin main' not in text
    assert '19 3 1 * *' in (root / 'ranglisten.yml').read_text()
    einrichtung = (root / 'einrichtung.yml').read_text(encoding='utf-8')
    # Q299: jede Nacht automatisch, nur über den Vorschlagszweig; nie direkt nach main, nie Verlauf überschreiben.
    # Q411: Übernahme nur nach grünen Offline-Tests und der Übernahmeprüfung, jeweils mit Ausstieg ohne Merge.
    assert '13 21 * * 1-6' in einrichtung and '13 21 * * 0' in einrichtung
    assert 'einrichtung-laufend' in einrichtung and '--force' not in einrichtung
    assert einrichtung.count('gh pr merge') == 1
    assert einrichtung.index('python -B -m pruefe_offline') < einrichtung.index('python -m scraper.uebernahme') \
        < einrichtung.index('gh pr merge')
    automatisch = einrichtung[einrichtung.index('Geprüfte Daten automatisch übernehmen'):]
    assert 'if: success()' in automatisch and automatisch.count('exit 0') == 1 and 'ranglisten' not in automatisch  # nur "Kein offener Vorschlag."; Rest rot (Q826 A)


def test_vorschlag_laedt_mit_drei_versuchen_hoch():
    # ausfall("github", "push"): kurzer GitHub-Ausfall darf den Fortschritt der Nacht nicht verlieren
    text = (Path(__file__).parents[1] / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8')
    kopf = text[text.index('- name: Vorschlag aktualisieren'):text.index('- name: Geprüfte Daten automatisch übernehmen')]
    assert "if: always() && steps.zweig.outcome == 'success'" in kopf
    schleife = kopf[kopf.index('for versuch in 1 2 3'):]
    assert 'if hochladen' in schleife and 'sleep 10' in schleife
    assert schleife.index('hochladen') < schleife.index('done') < schleife.index('exit 1')
    # beide Aufrufstellen (ohne und mit neue Ergebnisse) laufen über die Schleife
    assert kopf.count('hochladen_mit_versuchen\n') == 2 and 'pull --rebase' not in kopf


def test_nicht_uebernommen_ist_rot():
    # Q826 Antwort A: rot = Handlungsbedarf; der Kommentar steht vorher, "Kein offener Vorschlag." bleibt grün
    text = (Path(__file__).parents[1] / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8')
    automatisch = text[text.index('- name: Geprüfte Daten automatisch übernehmen'):]
    assert 'echo "Kein offener Vorschlag."; exit 0' in automatisch
    for satz in ('Nicht automatisch übernommen: Offline-Tests', 'Nicht automatisch übernommen: Website-Tests', '$grund Bitte mit Claude prüfen.',
                 'Nicht automatisch übernommen: Codeprüfung', 'Automatische Übernahme fehlgeschlagen'):
        rest = automatisch[automatisch.index(satz):]
        assert 'exit 1' in rest
        assert rest.index('exit 1') < 150 and 'exit 0' not in rest[:rest.index('exit 1')]
    assert automatisch.count('exit 1') == 5


def test_einrichtung_sichert_fortschritt_vor_dem_jobabbruch():
    text = (Path(__file__).parents[1] / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8')
    schritt = text[text.index('python -m scraper.einrichtung') - 200:text.index('python -m scraper.einrichtung')]
    assert 'timeout-minutes: 330' in schritt          # Python-Schritt endet vor dem 350-min-Jobabbruch (20 min zum Sichern)
    assert "always() && steps.zweig.outcome == 'success'" in text[text.index('python -m scraper.einrichtung'):]  # Vorschlag auch nach Abbruch, nie nach ungeprüftem Zweig


def test_einrichtung_nutzt_nur_reine_datenzweige_und_mergt_nur_den_geprueften_stand():
    # Q543 (Sicherheitsprüfung 05.12.): Code auf dem Vorschlagszweig liefe sonst nachts mit dem Service-Schlüssel und
    # prüfte sich bei der Übernahme selbst. Die Pfadprüfung steht im Workflow (kommt nachts immer aus main).
    from scraper.uebernahme import ERLAUBT
    text = (Path(__file__).parents[1] / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8').split('\n  einrichtung:\n', 1)[1]
    start = text[text.index('Laufenden Vorschlag fortsetzen'):text.index('python -m scraper.einrichtung')]
    pruefung = start[start.index('git diff --name-only --no-renames -z'):]
    assert all(pfad in pruefung for pfad in ERLAUBT)
    assert '100644 blob ' in pruefung and 'git ls-tree' in pruefung
    assert 'read -r -d' in pruefung  # keine umgehbare Zeilen-/Dateinamenprüfung
    assert pruefung.index('git switch main') < pruefung.index('einrichtung-laufend-${GITHUB_RUN_ID}')
    assert text.count('python') and text.index('git diff --name-only --no-renames') < text.index('python')
    assert 'gh pr merge "$ZWEIG" --merge --match-head-commit "$kopf"' in text
    automatisch = text[text.index('Geprüfte Daten automatisch übernehmen'):]
    assert 'git worktree add --detach "$vertrauen" "$BASIS"' in automatisch
    assert '(cd "$vertrauen" && python -B -m pruefe_offline)' in automatisch
    assert '(cd "$vertrauen" && python -m scraper.uebernahme "$BASIS" "$GITHUB_WORKSPACE" "$kopf")' in automatisch
    assert 'git show "$kopf:$pfad" > "$vertrauen/$pfad"' in automatisch
    assert 'kopf=$(git rev-parse "refs/remotes/origin/$ZWEIG")' in automatisch  # nicht der lokale Merge-Commit (HEAD)
    assert 'kopf=$(git rev-parse HEAD)' not in text
    # P71: ohne neue Daten wird der Merge mit main trotzdem hochgeladen, sonst wäre der GitHub-Kopf ein anderer als der geprüfte
    ohne_neues = text[text.index('Keine neuen Ergebnisse'):text.index("git commit -m 'Firmeneinrichtung")]
    assert '[ "$(git rev-parse HEAD)" != "$(git rev-parse "refs/remotes/origin/$ZWEIG")" ]' in ohne_neues
    assert ohne_neues.index('hochladen') < ohne_neues.index('exit 0')
    assert 'persist-credentials: false' in text


# ausfall("npm", "5xx")
def test_einrichtung_prueft_website_vor_der_uebernahme():
    # P68: GITHUB_TOKEN-PRs starten keine Codeprüfung; ohne diesen Schritt würde die Website mit neuen Daten ungetestet übernommen.
    text = (Path(__file__).parents[1] / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8')
    automatisch = text[text.index('Geprüfte Daten automatisch übernehmen'):]
    web = '(cd "$vertrauen/web" && npm ci --ignore-scripts && npm test)'
    assert 'actions/setup-node@' in text[:text.index('Geprüfte Daten automatisch übernehmen')]
    assert automatisch.index('python -B -m pruefe_offline') < automatisch.index(web) < automatisch.index('python -m scraper.uebernahme') \
        < automatisch.index('gh pr merge')
    assert 'exit 1' in automatisch[automatisch.index(web):automatisch.index('python -m scraper.uebernahme')]  # Fehler: rot, kein Merge


def test_proben_nur_manuell_aus_main_ohne_gespeichertes_git_token():
    root = Path(__file__).parents[1] / '.github/workflows'
    for name in ('groq-probe', 'ort-probe', 'titel-probe'):
        text = (root / f'{name}.yml').read_text(encoding='utf-8')
        assert 'workflow_dispatch:' in text and 'schedule:' not in text and '\n  push:' not in text
        assert 'ref: main' in text and 'persist-credentials: false' in text


def test_web_lieferkette_ohne_installationsskripte_und_mit_update_vorschlaegen():
    root = Path(__file__).parents[1]
    assert 'run: npm ci --ignore-scripts' in (root / '.github/workflows/codepruefung.yml').read_text(encoding='utf-8')
    text = (root / '.github/dependabot.yml').read_text(encoding='utf-8')
    assert 'package-ecosystem: npm' in text and 'directory: /web' in text
    for name in ('graphify', 'modern-web-guidance'):
        text = (root / '.agents/skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        assert 'npx -y' not in text and 'uv tool install' not in text and '@latest' not in text


# ausfall("github", "codepruefung")
def test_einrichtung_wartet_codepruefung_vor_der_uebernahme_ab():
    # P173/Q1051: Bot-PRs starten keine Codeprüfung (tsc, Build blieben ungeprüft); erst grün, dann Merge; nicht gefunden oder rot = kein Merge.
    text = (Path(__file__).parents[1] / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8')
    assert '\n  actions: write' in text[:text.index('jobs:')]
    automatisch = text[text.index('Geprüfte Daten automatisch übernehmen'):]
    start = automatisch.index('gh workflow run codepruefung.yml --ref "$ZWEIG"')
    assert automatisch.index('python -m scraper.uebernahme') < start < automatisch.index('gh run watch "$lauf" --exit-status') < automatisch.index('gh pr merge')
    warten = automatisch[start:automatisch.index('gh pr merge')]
    assert 'select(.headSha == \\"$kopf\\")' in warten  # nur der Lauf zum geprüften Kopf zählt
    assert '[ -z "$lauf" ] ||' in warten and 'exit 1' in warten[warten.index('Nicht automatisch übernommen: Codeprüfung'):]
