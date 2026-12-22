"""Prüft den öffentlichen Wächter-Workflow: knappe Rechte, kurze Laufzeit, nur Telegram- und (Frühwarnung) Supabase-Secrets."""
import re
from pathlib import Path

import yaml

WF = Path(__file__).resolve().parent.parent / ".github/workflows/waechter.yml"


def test_waechter_workflow_rechte_und_zeit():
    text = WF.read_text(encoding="utf-8")
    wf = yaml.safe_load(text)
    assert wf["permissions"] == {"contents": "read", "actions": "write"}
    job = next(iter(wf["jobs"].values()))
    assert job["timeout-minutes"] <= 10
    cron = wf[True]["schedule"][0]["cron"]  # "on" liest YAML 1.1 als True
    assert len(cron.split()) == 5 and cron.split()[0] != "0"
    assert "--art oeffentlich" in text
    assert "--db-gesundheit" in text
    assert set(re.findall(r"secrets\.(\w+)", text)) == {"TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "SUPABASE_URL", "SUPABASE_SERVICE_KEY"}
