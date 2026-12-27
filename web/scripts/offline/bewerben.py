"""Bewerben-Helfer: echte Oberfläche, ausschließlich künstliche lokale Antworten."""
import json
import re
from playwright.sync_api import expect


def pruefe_bewerben(browser, width, context, session, base, log):
    start = len(log.read_text(encoding="utf-8").splitlines())
    aid = "00000000-0000-4000-8000-000000000031"

    def beginnen(fall, pfad):
        ctx = context(browser, width)
        session(ctx, f"bewerben-{fall}-{width}")
        p = ctx.new_page()
        p.goto(base + pfad)
        return ctx, p

    ctx, p = beginnen("profil", "/unterlagen")
    p.get_by_label("Gehaltswunsch (Euro brutto pro Jahr)", exact=True).fill("92.000")
    p.get_by_label("Dauer", exact=True).fill("2")
    p.get_by_label("Einheit", exact=True).select_option("monate")
    p.get_by_label("Endtermin", exact=True).select_option("quartalsende")
    expect(p.get_by_text("Frühester Start heute gerechnet:", exact=False)).to_be_visible()
    p.get_by_role("button", name="Briefkopf speichern", exact=True).click()
    expect(p.get_by_text("Gespeichert.", exact=True)).to_be_visible()
    p.reload()
    expect(p.get_by_label("Gehaltswunsch (Euro brutto pro Jahr)", exact=True)).to_have_value("92000")
    p.get_by_label("Hostname der Karriereseite", exact=True).fill("karriere.example.invalid")
    p.get_by_label("E-Mail für dieses Konto", exact=True).fill("bewerbung@example.invalid")
    p.get_by_role("button", name="Konto hinzufügen", exact=True).click()
    expect(p.get_by_text("bewerbung@example.invalid", exact=False)).to_be_visible()
    p.once("dialog", lambda d: d.accept())
    p.get_by_role("button", name="Konto-Merker für karriere.example.invalid löschen", exact=True).click()
    expect(p.get_by_text("Noch keine Konto-Merker.", exact=True)).to_be_visible()
    ctx.close()

    ctx, p = beginnen("kontofehler", "/unterlagen")
    p.get_by_label("Hostname der Karriereseite", exact=True).fill("karriere.example.invalid")
    p.get_by_label("E-Mail für dieses Konto", exact=True).fill("bewerbung@example.invalid")
    p.get_by_role("button", name="Konto hinzufügen", exact=True).click()
    expect(p.get_by_text("Das konnte nicht gespeichert oder geladen werden. Bitte erneut versuchen.", exact=True)).to_be_visible()
    expect(p.get_by_label("Hostname der Karriereseite", exact=True)).to_have_value("karriere.example.invalid")
    expect(p.get_by_label("E-Mail für dieses Konto", exact=True)).to_have_value("bewerbung@example.invalid")
    ctx.close()

    ctx, p = beginnen("vorbereiten", f"/bewerbung/{aid}?vorbereiten=1")
    d = p.get_by_role("dialog", name="Bewerbung vorbereiten", exact=True)
    expect(d).to_be_visible()
    expect(d.get_by_label("CV", exact=True)).to_have_value("00000000-0000-4000-8000-000000000032")
    expect(d.get_by_role("checkbox", name="Anlage Offline", exact=False)).to_be_checked()
    d.get_by_text("Eckdaten", exact=True).click()
    expect(d.get_by_label("Gehaltswunsch (Euro brutto pro Jahr)", exact=True)).to_have_value("85000")
    # Paket verlässt nur die eigene Origin. Die echte Erweiterung/echte Firmenseite wird nie verwendet.
    p.evaluate("""() => { window.probePaket = null; window.probeOeffnen = []; window.open = (...a) => { window.probeOeffnen.push(a); return null; };
      window.addEventListener('message', e => { if(e.source === window && e.origin === location.origin && e.data?.jobradar === 'bewerben') {
        window.probePaket = e.data.paket; window.postMessage({jobradar:'bewerben-ok',id:e.data.paket.bewerbung.id},location.origin);
      }}); }""")
    d.get_by_role("button", name="Bewerben", exact=True).click()
    expect(d.get_by_text("Karriereseite geöffnet. Bitte prüfen und selbst absenden.", exact=True)).to_be_visible()
    paket = p.evaluate("window.probePaket")
    assert [f["art"] for f in paket["dateien"]] == ["cv", "zeugnis"], paket
    assert p.evaluate("window.probeOeffnen.length") == 0
    d.get_by_role("button", name="Schließen", exact=True).click()
    expect(d).not_to_be_visible()
    expect(p.get_by_role("button", name="Bewerbung vorbereiten", exact=True)).to_be_focused()
    p.reload()
    # Nach dem Öffnen beginnt die Nachfragefrist neu; keine alte Nachfrage stehen lassen.
    expect(p.get_by_text("Hast du bei Prüffirma Kanban abgeschickt?", exact=True)).not_to_be_visible()
    ctx.close()

    ctx, p = beginnen("ohne-erweiterung", f"/bewerbung/{aid}?vorbereiten=1")
    d = p.get_by_role("dialog", name="Bewerbung vorbereiten", exact=True)
    p.evaluate("() => { window.probeOeffnen = []; window.open = (...a) => { window.probeOeffnen.push(a); return null; }; }")
    d.get_by_role("checkbox", name="Anlage Offline", exact=False).uncheck()
    d.get_by_role("button", name="Bewerben", exact=True).click()
    expect(d.get_by_text("Jobradar-Erweiterung nicht gefunden.", exact=False)).to_be_visible()
    assert p.evaluate("window.probeOeffnen.length") == 1
    expect(d.get_by_role("link", name="Karriereseite öffnen", exact=True)).to_be_visible()
    d.get_by_role("button", name="Schließen", exact=True).click()
    p.get_by_role("button", name="Bewerbung vorbereiten", exact=True).click()
    expect(d.get_by_role("checkbox", name="Anlage Offline", exact=False)).not_to_be_checked()
    ctx.close()

    ctx, p = beginnen("anschreiben", f"/bewerbung/{aid}?vorbereiten=1")
    d = p.get_by_role("dialog", name="Bewerbung vorbereiten", exact=True)
    d.get_by_role("radio", name="Mit Anschreiben", exact=True).check()
    expect(d.get_by_role("button", name="Bewerben", exact=True)).to_be_disabled()
    d.get_by_role("button", name="Vorlage übernehmen", exact=True).click()
    expect(d.get_by_text("Anschreiben gespeichert und ausgewählt.", exact=True)).to_be_visible()
    expect(d.get_by_role("button", name="Bewerben", exact=True)).to_be_enabled()
    d.get_by_role("radio", name="Ohne", exact=True).check()
    p.evaluate("() => { window.probeOeffnen = []; window.open = (...a) => { window.probeOeffnen.push(a); return null; }; }")
    d.get_by_role("button", name="Bewerben", exact=True).click()
    expect(d.get_by_text("Jobradar-Erweiterung nicht gefunden.", exact=False)).to_be_visible()
    d.get_by_role("button", name="Schließen", exact=True).click()
    p.goto(base + "/unterlagen")
    expect(p.get_by_role("heading", name="Gespeicherte Anschreiben", exact=True)).to_be_visible()
    ctx.close()

    ctx, p = beginnen("nachfrage", f"/bewerbung/{aid}")
    expect(p.get_by_text("Hast du bei Prüffirma Kanban abgeschickt?", exact=True)).to_be_visible()
    p.get_by_role("button", name="Ja", exact=True).click()
    expect(p.locator('select[name="status"]')).to_have_value("beworben")
    expect(p.locator('input[name="beworben_am"]')).to_have_value(re.compile(r"\d{4}-\d{2}-\d{2}"))
    expect(p.locator('input[name="bewerbungsweg"]')).to_have_value("Karriereseite")
    expect(p.locator('input[name="starttermin"]')).to_have_value(re.compile(r"\d{4}-\d{2}-\d{2}"))
    expect(p.get_by_role("button", name="Bewerbung vorbereiten", exact=True)).not_to_be_visible()
    ctx.close()

    ctx, p = beginnen("erweiterungs-event", f"/bewerbung/{aid}")
    assert p.evaluate("""async id=>{const r=await fetch('/api/bewerben/'+id+'/abgeschickt',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({quelle:'knopf'})});return r.ok;}""",aid)
    p.evaluate("window.dispatchEvent(new CustomEvent('jobradar:bewerben-geaendert'))")
    expect(p.locator('select[name="status"]')).to_have_value('beworben')
    ctx.close()

    ctx, p = beginnen("abgelehnt", f"/bewerbung/{aid}?vorbereiten=1")
    d = p.get_by_role('dialog',name='Bewerbung vorbereiten',exact=True)
    p.evaluate("""()=>{window.open=()=>null;window.addEventListener('message',e=>{if(e.source===window&&e.origin===location.origin&&e.data?.jobradar==='bewerben')window.postMessage({jobradar:'bewerben-abgelehnt',id:e.data.paket.bewerbung.id,fehler:'Ausfüllhilfe hier noch nicht freigegeben.'},location.origin)});} """)
    d.get_by_role('button',name='Bewerben',exact=True).click()
    expect(d.get_by_text('Ausfüllhilfe hier noch nicht freigegeben.',exact=True)).to_be_visible()
    expect(d.get_by_role('link',name='Karriereseite öffnen',exact=True)).to_be_visible()
    expect(d.get_by_text('Für diese Bewerbung selbst verwenden:',exact=True)).to_be_visible()  # Q420
    expect(d.locator('li').filter(has_text=re.compile(r'^CV: '))).to_have_count(1)
    expect(d.locator('li').filter(has_text=re.compile(r'^Zeugnis: '))).to_have_count(1)
    ctx.close()

    ctx, p = beginnen("portal", f"/bewerbung/{aid}?vorbereiten=1")
    d = p.get_by_role("dialog", name="Bewerbung vorbereiten", exact=True)
    expect(d.get_by_text("Auf Jobportalen füllt Jobradar nicht aus.", exact=True)).to_be_visible()
    expect(d.get_by_role("button", name="Bewerben", exact=True)).to_be_disabled()
    ctx.close()
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()[start:]]
    assert any(r.get("ereignis") == "helfer-profil" and r["daten"]["gehalt_wunsch"] == 92000 for r in rows)
    assert any(r.get("ereignis") == "helfer-schreiben" and r["patch"].get("abgeschickt_quelle") == "nachfrage" for r in rows)
    print(f"OK {width}px: Helfer-Profil, Konto-Merker, Vorbereitung, eigene Dateien, Übergabe, Nachfrage und Portalsperre")
