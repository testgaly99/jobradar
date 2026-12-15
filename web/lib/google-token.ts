// Phase 3: Die Website darf Refresh-Tokens nur verschließen; der private Schlüssel bleibt im privaten Lauf.
const base64url = (daten: ArrayBuffer | Uint8Array) =>
  btoa(Array.from(new Uint8Array(daten), b => String.fromCharCode(b)).join(""))
    .replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/, "");

export async function verschliesse(token: string, publicKeyPem: string): Promise<string> {
  if(typeof publicKeyPem==='string')publicKeyPem=publicKeyPem.replaceAll('\\n','\n');
  if (typeof token !== "string" || !token.length || token.length > 16384) throw new Error("Ungültige Tokenlänge.");
  const text = new TextEncoder().encode(token);
  if (!text.length || text.length > 16384) throw new Error("Ungültige Tokenlänge.");
  const pem = typeof publicKeyPem === "string" && publicKeyPem.length <= 16384
    ? /^-----BEGIN PUBLIC KEY-----\s+([A-Za-z0-9+/=\r\n]+)\s+-----END PUBLIC KEY-----$/.exec(publicKeyPem.trim()) : null;
  if (!pem) throw new Error("Ungültiger öffentlicher Schlüssel.");
  const spki = Uint8Array.from(atob(pem[1].replace(/\s/g, "")), c => c.charCodeAt(0));
  const rsa = await crypto.subtle.importKey("spki", spki, { name: "RSA-OAEP", hash: "SHA-256" }, false, ["wrapKey"]);
  if ((rsa.algorithm as RsaHashedKeyAlgorithm).modulusLength !== 3072) throw new Error("Das Tokenformat benötigt RSA mit 3072 Bit.");
  const aes = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const inhalt = await crypto.subtle.encrypt({ name: "AES-GCM", iv, tagLength: 128 }, aes, text);
  const key = await crypto.subtle.wrapKey("raw", aes, rsa, "RSA-OAEP");
  return `v1.${base64url(key)}.${base64url(iv)}.${base64url(inhalt)}`;
}
