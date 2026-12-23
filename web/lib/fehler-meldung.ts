// Fehlermeldungen, die über die Adresse (?fehler=<code>) angezeigt werden dürfen. In der Adresse steht nur der Code;
// jeder andere Wert ergibt keine Meldung (sonst könnte ein Link beliebigen Text als rote Meldung auf die Seite setzen).
// Neue Meldung: hier mit Code eintragen. Ein nicht eingetragener Text wird beim Schreiben der Adresse zu „allgemein“.
export const MELDUNGEN: Record<string, string> = {
  allgemein: "Das hat leider nicht geklappt. Bitte versuche es erneut.",
  speichern: "Speichern fehlgeschlagen. Bitte später erneut versuchen.",
  speichern_kurz: "Speichern fehlgeschlagen.",
  entfernen: "Entfernen fehlgeschlagen. Bitte später erneut versuchen.",
  loeschen: "Löschen fehlgeschlagen. Bitte später erneut versuchen.",
  ohne_033: "Das geht erst nach Migration 033.",
  offline_gesperrt: "Die Anzeige ist offline. Schon beworben? Dann „Trotzdem eintragen“.",
  status_nicht_gespeichert: "Der Status konnte nicht gespeichert werden. Bitte erneut versuchen.",
  merken_nicht_zurueck: "Das Merken konnte nicht zurückgenommen werden. Bitte erneut versuchen.",
  ungueltige_firma: "Ungültige Firma.",
  firma_nicht_verfuegbar: "Diese Firma ist nicht verfügbar.",
  firma_nicht_entfernt: "Die Firma konnte nicht entfernt werden.",
  ungueltige_wunschfirma: "Ungültige Wunschfirma.",
  wunsch_nicht_eingerichtet: "Wunscharbeitgeber sind noch nicht eingerichtet oder konnten nicht gespeichert werden.",
  max_firmen_sperren: "Du kannst höchstens 200 Firmen sperren.",
  ungueltige_suche: "Ungültige Suche.",
  suche_nicht_speicherbar: "Diese Suche kann nicht gespeichert werden.",
  name_1_60: "Der Name muss 1 bis 60 Zeichen lang sein.",
  max_suchen: "Du kannst höchstens 30 Suchen speichern.",
  ungueltige_begriffe: "Ungültige Begriffe.",
  begriff_je_2_60: "Jeder Begriff muss 2 bis 60 Zeichen lang sein.",
  gruppe_2_10: "Eine Gruppe braucht 2 bis 10 verschiedene Begriffe.",
  max_synonymgruppen: "Du kannst höchstens 50 Synonymgruppen speichern.",
  ungueltiger_abschluss: "Ungültiger Abschluss.",
  begriff_2_60: "Der Begriff muss 2 bis 60 Zeichen lang sein.",
  begriff_doppelt: "Diesen Begriff hast du schon.",
  max_stichwoerter: "Du kannst höchstens 50 Stichwörter speichern.",
  stichwoerter_017: "Stichwörter sind nach Migration 017 verfügbar oder konnten nicht gespeichert werden.",
  ungueltige_stichwort_id: "Ungültige Stichwort-ID.",
  stichwort_nicht_entfernt: "Stichwort konnte nicht entfernt werden.",
  max_begriffe: "Du kannst höchstens 50 Begriffe speichern.",
  wichtige_punkte_005: "Wichtige Punkte sind erst nach Migration 005 verfügbar.",
  ungueltige_id: "Ungültige ID.",
  kurzbeschreibung_005: "Die Kurzbeschreibung ist erst nach Migration 005 einstellbar.",
  ungueltiges_deutschniveau: "Ungültiges Deutschniveau.",
  sprache_013: "Die Spracheinstellung geht erst nach Migration 013.",
  erinnerungen_032: "Die Erinnerungen gehen erst nach Migration 032.",
  erinnerung_tage: "Bitte 7 bis 90 Tage.",
  ungueltige_eingabe: "Ungültige Eingabe.",
  migration_011: "Migration 011 fehlt: bitte im Supabase SQL Editor einspielen.",
  loeschen_tippen: "Bitte tippe LÖSCHEN ein, um das Konto zu löschen.",
  konto_loeschen_nicht_moeglich: "Konto löschen ist gerade nicht möglich. Bitte den Betreiber kontaktieren.",
  admin_nicht_loeschbar: "Das Admin-Konto kann nicht gelöscht werden.",
  nutzer_nicht_geprueft: "Nutzer konnte nicht geprüft werden. Es wurde nichts gelöscht.",
  ungueltige_nutzer_id: "Ungültige Nutzer-ID.",
  adresse_ungueltig: "Bitte eine gültige E-Mail-Adresse eingeben.",
  adresse_schon_erlaubt: "Diese Adresse ist schon erlaubt.",
  haltestelle_waehlen: "Bitte eine Haltestelle auswählen.",
  fussweg: "Der Fußweg muss zwischen 0 und 60 Minuten liegen.",
  ohne_pendel: "Pendeln geht erst nach Migration 036.",
  pendel_nicht_gespeichert: "Pendeln konnte nicht gespeichert werden. Bitte Haltestelle erneut auswählen.",
  stadt_adresse_pruefen: "Bitte Stadt und Büroadresse prüfen.",
  buero_nicht_gespeichert: "Die Büroadresse konnte nicht gespeichert werden.",
  firma_warten: "Bitte warte eine Minute, bevor du weitere Firmen prüfst.",
  firma_keine_stellen: "Bei dieser Firma hat jobradar gerade keine Stellen gefunden.",
  firmenname_2_80: "Der Firmenname muss 2 bis 80 Zeichen lang sein.",
  firma_gibt_es: "Diese Firma gibt es schon in jobradar.",
  max_eigene_firmen: "Du kannst höchstens 50 eigene Firmen anlegen.",
  eigene_firmen_nicht_eingerichtet: "Eigene Firmen sind noch nicht eingerichtet oder konnten nicht gespeichert werden.",
  seite_nicht_lesbar: "Diese Seite kann jobradar nicht lesen.",
};

const CODE = new Map(Object.entries(MELDUNGEN).map(([c, t]) => [t, c]));

export const fehlerCode = (text: string): string => CODE.get(text) ?? "allgemein";

// Adresse mit Fehlercode; basis darf schon ein „?“ enthalten.
export const fehlerAdresse = (basis: string, text: string): string => `${basis}${basis.includes("?") ? "&" : "?"}fehler=${fehlerCode(text)}`;

// Wert aus der Adresse → fester Text oder null (unbekannt/fremd).
export const meldungAusAdresse = (wert: unknown): string | null =>
  typeof wert === "string" && Object.hasOwn(MELDUNGEN, wert) ? MELDUNGEN[wert] : null;
