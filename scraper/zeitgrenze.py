"""Obergrenze für die Gesamtdauer einer Netzanfrage (P181)."""
import contextvars
import threading
from concurrent.futures import Future, TimeoutError as Abgelaufen

import requests


class Gesamtgrenze(requests.ReadTimeout):
    """Die Anfrage dauerte insgesamt zu lange (z. B. tröpfelnde Antwort)."""


def hoechstens(sekunden, fn, *args, **kw):
    """fn(*args, **kw), aber höchstens `sekunden` lang. `timeout` von requests begrenzt nur die Stille zwischen zwei
    Datenstücken; ein tröpfelnder Server hielt den Lauf sonst unbegrenzt fest. Thread statt Signal: Firmen laufen parallel.
    shortcut: der verlassene Thread lebt weiter, bis die Verbindung endet; abbrechbare Verbindungen, falls sich das häuft."""
    ergebnis, kontext = Future(), contextvars.copy_context()

    def arbeite():
        try:
            ergebnis.set_result(kontext.run(fn, *args, **kw))
        except BaseException as e:
            ergebnis.set_exception(e)

    threading.Thread(target=arbeite, daemon=True).start()
    try:
        return ergebnis.result(sekunden)
    except Abgelaufen:
        if ergebnis.done():  # eigener TimeoutError von fn oder gerade noch fertig geworden
            return ergebnis.result()
        raise Gesamtgrenze(f"Anfrage nach {sekunden} s abgebrochen") from None
