// Nur ein Bestätigungsmerkmal. Ein Aufrufer muss zusätzlich Nutzer-Klick und Zeitfenster prüfen.
function istDankeSeite(adresse, text) {
  let url;
  try {url=new URL(adresse);} catch {return false;}
  if(!['https:','http:'].includes(url.protocol)||url.username||url.password||typeof text!=='string') return false;
  const klar=text.replace(/\s+/g,' ').trim();
  if(/bitte.{0,80}pflichtfelder|please.{0,80}required fields|bewerbung.{0,40}nicht.{0,30}(?:gesendet|übermittelt)|application.{0,40}(?:not submitted|failed)/i.test(klar)) return false;
  return /\/(?:thank[-_]?you|thanks|danke|confirmation|success)(?:[/.?#_-]|$)/i.test(url.pathname) ||
    /vielen dank für (?:ihre|deine) bewerbung|ihre bewerbung ist eingegangen|thank you for applying|application has been submitted/i.test(klar);
}

if(typeof module!=='undefined')module.exports={istDankeSeite};
