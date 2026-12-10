"""Freigabe-Anfrage (E4): schickt einen offenen PR mit Knopf „PR ansehen und mergen“ per Telegram.
Gemergt wird nur vom Nutzer in der GitHub-App; dieser Lauf hat dafür keine Rechte.
Jeder Fehler endet rot ohne Telegram: Claude hat den Lauf gestartet und sieht das Ergebnis (E1)."""
import argparse
import os
import re

import requests

from . import telegram
from .fehler import kurzfehler

KNOPF = "PR ansehen und mergen"


class _Lesefehler(Exception):
    """Eigener, geheimnisfreier Text (fremde Ausnahmen nur über kurzfehler)."""


def erster_satz(text, laenge=200):
    """Erste Inhaltszeile der PR-Beschreibung (ohne Überschriften), bis zum ersten Satzende."""
    for zeile in (text or "").splitlines():
        zeile = zeile.strip()
        if zeile and not zeile.startswith(("#", "<!--")):
            satz = re.split(r"(?<=[.!?])\s", zeile, maxsplit=1)[0]
            return satz if len(satz) <= laenge else satz[:laenge - 1] + "…"
    return "(ohne Beschreibung)"


def _pr(repo, nummer, get):
    pfad = f"/repos/{repo}/pulls/{nummer}"
    r = get("https://api.github.com" + pfad, timeout=20, allow_redirects=False,
            headers={"Authorization": "Bearer " + os.environ.get("GITHUB_TOKEN", ""), "Accept": "application/vnd.github+json"})
    if r.status_code != 200:
        raise _Lesefehler(f"{pfad}: HTTP {r.status_code}")
    pr = r.json()
    sha = (pr.get("head") or {}).get("sha") if isinstance(pr, dict) else None
    if (not isinstance(sha, str) or not isinstance(pr.get("title"), str)
            or not str(pr.get("html_url", "")).startswith(f"https://github.com/{repo}/pull/")):
        raise _Lesefehler(f"{pfad}: unerwartete Antwort")
    return pr


def main(argv=None, get=requests.get, senden=telegram.sende):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--pr", type=int, required=True)
    a = ap.parse_args(argv)
    try:
        pr = _pr(a.repo, a.pr, get)
    except Exception as e:
        print(f"Freigabe-Anfrage: PR nicht lesbar ({e if isinstance(e, _Lesefehler) else kurzfehler(e)})")
        return 1
    if pr.get("state") != "open" or pr.get("draft"):
        print(f"Freigabe-Anfrage: PR #{a.pr} ist nicht offen oder noch Entwurf")
        return 1
    text = (f"Freigabe erbeten: {a.repo} PR #{a.pr}\n{pr['title']}\n{erster_satz(pr.get('body'))}\n"
            f"Stand {pr['head']['sha'][:7]}")
    if not senden(text, knopf=(KNOPF, pr["html_url"])):
        print("Freigabe-Anfrage: Telegram-Versand fehlgeschlagen")
        return 1
    print(f"Freigabe-Anfrage PR #{a.pr} gesendet")  # nur Nummer: das Protokoll des öffentlichen Repos ist öffentlich
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
