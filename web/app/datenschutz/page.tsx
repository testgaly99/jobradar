import { impressum } from "@/lib/impressum";

export const metadata = { title: "Datenschutz – Jobradar" };
export const dynamic = "force-dynamic"; // Verantwortlicher aus den Vercel-Einstellungen

export default function Seite() {
  const i = impressum();
  return (
    <div className="karte prosa">
      <h1>Datenschutz</h1>
      <h2>Verantwortlich</h2>
      <p>{i ? <>{i.name}, <a href={`mailto:${i.email}`}>{i.email}</a>.</> : "Noch nicht eingerichtet."} Jobradar ist ein privates, nicht-kommerzielles Projekt für Freunde.</p>
      <h2>Ohne Anmeldung</h2>
      <p>Die Stellenliste ist ohne Konto lesbar. Dabei setzt Jobradar keine Cookies und zählt keine Besucher. Vercel speichert technische Server-Protokolle (IP-Adresse, Zeitpunkt, aufgerufene Adresse) kurzzeitig, um die Seite zu betreiben.</p>
      <h2>Was gespeichert wird</h2>
      <ul>
        <li>Dein Google-Name und deine E-Mail für die Anmeldung</li>
        <li>Deine Bewerbungen, Kontakte, Interviews, Notizen und hochgeladenen Dokumente</li>
      </ul>
      <h2>Wo</h2>
      <ul>
        <li>Supabase (Server in Frankfurt, EU) für Datenbank und Dateien</li>
        <li>Briefkopf und Anschreiben-Vorlagen liegen wie deine Bewerbungen in Supabase (Frankfurt). Der Knopf „Mit Claude bearbeiten“ öffnet dein eigenes Claude-Konto; der Text geht dann an Claude.</li>
        <li>Vercel für die Website</li>
        <li>Ein tägliches Backup der Datenbank in einem privaten GitHub-Repo. Es enthält auch die Liste der Konten mit Name und E-Mail. Dateien sind darin nicht enthalten.</li>
      </ul>
      <h2>Lebenslauf</h2>
      <p>Lebensläufe speichert Jobradar nur mit deiner Einwilligung, die du vor dem ersten Hochladen erteilst. Dabei liest eine KI deinen Lebenslauf aus und gleicht ihn mit Stellenanzeigen ab. Gespeichert wird, wann du welcher Fassung des Einwilligungstexts zugestimmt hast. Ein Lebenslauf kann besondere Kategorien personenbezogener Daten enthalten (z. B. Gesundheit oder Religion, Art. 9 DSGVO).</p>
      <ul>
        <li>Speicherort: Supabase in Frankfurt (EU), Datei und daraus ausgelesener Text.</li>
        <li>Zweck: Abgleich deines Lebenslaufs mit den Anforderungen einer Stelle und Empfehlung der passenden CV-Version.</li>
        <li>Beim Betreiber (Admin) liest einmal täglich (morgens) die KI Claude von Anthropic (USA) den Lebenslauf, über sein eigenes Abo. Daneben rechnet der tägliche Lauf auch eine kostenlose Vorab-Schätzung ohne KI-Dienst. Bei allen anderen Konten läuft die KI nur in deinem Browser auf deinem Gerät (das Sprachmodell unten und, falls dein Chrome sie schon hat oder du sie nach Rückfrage lädst, Chromes eingebaute KI, die lokal in Chrome läuft); dein Lebenslauf geht an keinen KI-Dienst, und Jobradar schickt dafür nichts an Google.</li>
        <li>Für den Vergleich nach Bedeutung nutzt Jobradar das offene Sprachmodell „multilingual-e5-small“ (MIT-Lizenz). Jobradar liefert es selbst aus; dafür wird nichts an Dritte geschickt.</li>
        <li>Löschen: Löschst du einen Lebenslauf unter „Unterlagen“, sind Datei, Text und alle Abgleich-Ergebnisse dazu sofort entfernt. Das ist zugleich der Widerruf deiner Einwilligung. Lebenslauf-Daten sind nicht im täglichen Backup.</li>
        <li>Export: unter „Konto“ mit „CV-Daten exportieren“.</li>
      </ul>
      <h2 id="google">Gmail und Google Kalender (nur Admin)</h2>
      <p>Diese freiwillige Verbindung ist von der Google-Anmeldung getrennt. Nach deinem bewussten Verbinden sucht Jobradar in Gmail nach Mails zu laufenden Bewerbungen. Nur Suchtreffer werden geöffnet und ohne Anhänge gespeichert. Die Berechtigung gilt technisch für das gesamte Postfach; ein eigenes Bewerbungspostfach begrenzt das Risiko. Im Hauptkalender werden die kommenden zwei Tage nach Bewerbungsterminen geprüft. Nur zugeordnete Termine werden gespeichert. Jobradar ändert ausschließlich den selbst angelegten Kalender „Jobradar“.</p>
      <p>Mailtexte, Zuordnungen, Verbindungsdaten und Vorbereitungsfragen liegen in deinem Konto bei Supabase in Frankfurt. Das Refresh-Token, das den dauerhaften Zugriff erlaubt, liegt verschlüsselt vor; nur der private Hintergrundlauf kann es öffnen. Mailtexte, Verbindungsdaten und Briefings werden vom täglichen Backup ausgenommen. Automatische Änderungen und Bewerbungsfelder gehören zum normalen Bewerbungsverlauf und können dort weiterhin gesichert sein.</p>
      <p>Für die sichtbare Mailauswertung und Interviewvorbereitung werden erforderliche Texte an Anthropic (USA) über das eigene Claude-Abo des jeweiligen Admins übermittelt. Vor Aktivierung muss die Modellverbesserung im Claude-Konto ausgeschaltet und die Zulässigkeit dieses Verarbeitungswegs geprüft sein. Die Aufbewahrung richtet sich nach den aktuellen Consumer-Bedingungen; insbesondere für Sicherheitsprüfungen, Feedback und gesetzliche Pflichten können längere Fristen gelten. <a href="https://privacy.claude.com/en/articles/10023548-how-long-do-you-store-my-data">Anthropics Aufbewahrungsregeln</a></p>
      <p>Telegram erhält nur Firma, Stelle, Zeitpunkt, Ereignisart und einen geschützten Link, keine Mailtexte, Namen von Gesprächspartnern oder Lebensläufe. Ein unterbrochener Google-Zugriff wird angezeigt. „Trennen“ widerruft den Zugriff beim nächsten Hintergrundabgleich; gespeicherte Mails und der Kalender bleiben erhalten. „Gespeicherte Mails löschen“ entfernt die Mailtexte aus Jobradar. Kleine Postfach- und Nachrichtenkennungen verhindern danach das erneute Einlesen. Mails verschwinden außerdem beim Löschen der zugeordneten Bewerbung oder des Kontos. Unter „Konto“ kannst du Mails einschließlich noch unzugeordneter Nachrichten, Änderungen und Briefings vollständig als JSON-Datei exportieren.</p>
      <p>The use of information received from Google Workspace scopes will adhere to the Google User Data Policy, including the Limited Use requirements. <a href="https://developers.google.com/workspace/workspace-api-user-data-developer-policy">Google Workspace-Datenrichtlinie</a>. Die Daten werden nur für diese Funktionen verwendet, nicht für Werbung oder das Training allgemeiner KI-Modelle.</p>
      <h2>Pendelzeiten</h2>
      <p>Deine Start-Haltestelle wird nur für die Pendelzeit genutzt und nicht weitergegeben. Gespeichert werden die Haltestelle, der Fußweg dorthin und die berechneten Zeiten in deinem Konto. Eine Wohnadresse wird dafür nicht abgefragt. Die Rechnung läuft mit Fahrplandaten in einem privaten GitHub-Ablauf; deine Haltestelle wird an keinen Karten- oder Routendienst gesendet. Supabase und der private Ablauf verarbeiten die Angaben für Jobradar.</p>
      <p>Zur Bürosuche gehen ausschließlich öffentliche Firmennamen und Geschäftsadressen an OpenStreetMap/Nominatim beziehungsweise Wikidata; zusätzlich wird die Impressum-Seite auf der Firmenwebsite (Host der Karriereseite) abgerufen. Die Suchantworten werden privat zwischengespeichert. Änderst oder deaktivierst du deinen Start, werden die bisherigen Fahrzeiten sofort entfernt. Beim Löschen deines Kontos werden auch Start und Fahrzeiten gelöscht; für das tägliche Backup gilt die unten beschriebene Aufbewahrung.</p>
      <h2>Bewerben-Helfer</h2>
      <p>Gehaltswunsch, Kündigungsfrist und Konto-Merker mit Hostname und E-Mail liegen in deinem Konto. Passwörter werden nicht gespeichert. Die Werte und Konto-Merker kannst du unter „Konto“ exportieren; Merker lassen sich unter „Unterlagen“ löschen und werden beim Löschen des Kontos mit entfernt.</p>
      <p>Die Browser-Erweiterung benötigt Zugriff auf HTTPS-Websites. Sie füllt nur in von Jobradar geöffneten und höchstens zwei Stunden freigegebenen Bewerbungstabs aus, einschließlich zugelassener eingebetteter Formulare. Jobportale und nicht freigegebene Systeme bleiben ausgeschlossen. Profilwerte und Unterlagen-Links bleiben im geschützten Sitzungsspeicher der Erweiterung, Dateien nur vorübergehend im Arbeitsspeicher.</p>
      <p>Mit „Bewerben“ startest du die Weitergabe der ausgewählten Daten und Unterlagen an die gewählte Karriereseite. Datei-Links sind zehn Minuten gültig. Ein Portal kann Dateien bereits beim Befüllen des Upload-Felds übertragen. Du prüfst die Bewerbung und sendest selbst ab; Passwörter, Einwilligungen und Weiter-Knöpfe bedient die Erweiterung nicht. Sie erkennt Bestätigungen lokal nur nach deinem Absenden und meldet an Jobradar ausschließlich den Bewerbungsstatus oder einen von dir bestätigten Konto-Merker. Seitentexte werden dafür nicht an einen KI-Dienst geschickt.</p>
      <h2>Wer es sieht</h2>
      <p>Nur du. Auch der Betreiber sieht deine Bewerbungen nicht über die Website. Technisch hat er als Datenbank-Inhaber Zugriff.</p>
      <p>Der Betreiber sieht pro Konto nur Zahlen: letzte Anmeldung und Anzahl der Bewerbungen, keine Inhalte.</p>
      <p>Der Admin sieht den Firmennamen und kann die Firma für alle freigeben.</p>
      <h2>Löschen</h2>
      <p>Jederzeit unter „Konto“. Alles wird sofort entfernt. Ausgenommen ist nur das Konto des Betreibers. Aus dem Backup verschwindet es mit dem nächsten täglichen Lauf, die Git-Historie des privaten Backups behält ältere Stände.</p>
      <p>Damit sich jemand neu anmelden kann, trägt der Betreiber vorher die E-Mail-Adresse in eine Liste erlaubter Adressen ein. Sie wird gelöscht, wenn er sie aus der Liste entfernt oder du dein Konto löschst, und ist nicht im Backup.</p>
      <h2>Sonstiges</h2>
      <p>Keine Werbung, kein Tracking. Bewerbungsdaten werden nur mit deinem bewussten Start an die ausgewählte Karriereseite weitergegeben.</p>
      <p>Stand: 2026-12-06</p>
    </div>
  );
}
