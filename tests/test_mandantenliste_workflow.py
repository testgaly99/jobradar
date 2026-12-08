from pathlib import Path
import re
import shutil
import subprocess

import pytest
import yaml

TEXT = (Path(__file__).resolve().parents[1] / '.github/workflows/mandantenliste.yml').read_text(encoding='utf-8')
W = yaml.safe_load(TEXT)


def test_nur_handlauf_mit_modus_und_gestaffelten_rechten():
    assert set(W.get('on', W.get(True))) == {'workflow_dispatch'}  # F4: kein Zeitplan
    assert W['on' if 'on' in W else True]['workflow_dispatch']['inputs']['modus']['options'] == ['messen', 'oeffentlich', 'privat']
    assert W['permissions'] == {'contents': 'read'} and W['concurrency']['cancel-in-progress'] is False
    assert W['jobs']['lauf']['permissions'] == {'contents': 'read'}  # messen und privat schreiben nie ins Repo
    assert W['jobs']['oeffentlich']['permissions'] == {'contents': 'write', 'pull-requests': 'write'}
    assert 'gh pr' not in str(W['jobs']['lauf'])
    assert all(re.fullmatch(r'[^@]+@[0-9a-f]{40}', s['uses']) for j in W['jobs'].values() for s in j['steps'] if 'uses' in s)


def test_oeffentlich_pr_nur_korrekturdatei_mit_startsperre_und_uebernahme_wie_q411():
    assert "for zweig in karriere-suche mandantenliste" in TEXT and 'git ls-remote --exit-code --heads origin "$zweig"' in TEXT
    assert "' M data/firmen_korrekturen.csv'" in TEXT and 'git add -- data/firmen_korrekturen.csv' in TEXT and 'test ! -L' in TEXT
    assert 'git switch -c mandantenliste' in TEXT and '--force' not in TEXT
    steps = W['jobs']['oeffentlich']['steps']
    assert next(s for s in steps if s.get('uses', '').startswith('actions/checkout@'))['with']['ref'] == 'main'
    # Übernahme: Tests und Prüfung aus dem vertrauenswürdigen main-Stand, nur die Datendatei vom Vorschlag, Merge nur auf geprüften Kopf
    assert 'git worktree add --detach "$vertrauen" "$BASIS"' in TEXT
    assert 'python -B -m pruefe_offline' in TEXT and 'python -m scraper.uebernahme "$BASIS" "$GITHUB_WORKSPACE" "$kopf"' in TEXT
    assert '--merge --match-head-commit "$kopf"' in TEXT and 'Automatische Übernahme fehlgeschlagen' in TEXT
    assert 'python -m scraper.mandanten oeffentlich' in TEXT


def test_quelle_waehlbar_gleich_in_beiden_jobs():
    # F2/Q702: Liste entweder storesignal oder Common-Crawl-Index je ATS; beide Jobs laden gleich
    q = W['on' if 'on' in W else True]['workflow_dispatch']['inputs']['quelle']
    assert q['default'] == 'storesignal' and q['options'] == ['storesignal', 'cc-personio', 'cc-greenhouse', 'cc-ashby', 'cc-recruitee']
    laden = [next(s for s in j['steps'] if s.get('name') == 'Liste auf den Runner laden') for j in W['jobs'].values()]
    assert laden[0] == laden[1] and laden[0]['env']['QUELLE'] == '${{ inputs.quelle }}'
    assert 'python -m scraper.quellen.commoncrawl "${QUELLE#cc-}"' in laden[0]['run']


@pytest.mark.skipif(shutil.which('bash') is None, reason='keine Bash')
def test_run_bloecke_sind_gueltiges_bash(tmp_path):
    for name, job in W['jobs'].items():
        for i, s in enumerate(job['steps']):
            if 'run' in s:
                datei = tmp_path / f'{name}{i}.sh'
                datei.write_bytes(s['run'].encode('utf-8'))
                try:
                    r = subprocess.run(['bash', '-n', datei.as_posix()], capture_output=True, text=True)
                except PermissionError:
                    pytest.skip('Prozessstart im Offline-Lauf gesperrt (pruefe_offline)')
                assert r.returncode == 0, (name, i, r.stderr)
