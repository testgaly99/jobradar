from pathlib import Path
import re

import yaml


def test_karriere_workflow_nur_handlauf_ohne_merge_und_mit_pruefgrenze():
    text = (Path(__file__).resolve().parents[1] / '.github/workflows/karriere-suche.yml').read_text(encoding='utf-8')
    w = yaml.safe_load(text)
    assert set(w.get('on', w.get(True))) == {'workflow_dispatch'}
    assert w['concurrency']['cancel-in-progress'] is False
    steps = w['jobs']['suchen']['steps']
    checkout = next(s for s in steps if s.get('uses', '').startswith('actions/checkout@'))
    assert checkout['with']['ref'] == 'main' and checkout['with']['persist-credentials'] is False
    assert all(re.fullmatch(r'[^@]+@[0-9a-f]{40}', s['uses']) for s in steps if 'uses' in s)
    assert 'gh pr create' in text and 'gh pr merge' not in text and '--force' not in text
    assert 'python -m scraper.karriere_suche oeffentlich' in text
    assert '@anthropic-ai/claude-code@2.1.100' in text
    assert 'git status --porcelain --untracked-files=all' in text
    assert ' M data/firmen_korrekturen.csv' in text and 'test ! -L' in text
    assert 'git add -- data/firmen_korrekturen.csv' in text
