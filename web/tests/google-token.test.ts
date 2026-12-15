import test from "node:test";
import assert from "node:assert/strict";
import { verschliesse } from "../lib/google-token.ts";

// Nur flüchtige künstliche Testschlüssel, keine produktiven Schlüssel/Token oder Dateien.
const paar = await crypto.subtle.generateKey({ name: "RSA-OAEP", modulusLength: 3072,
  publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["wrapKey", "unwrapKey"]);
const pem = "-----BEGIN PUBLIC KEY-----\n" + Buffer.from(await crypto.subtle.exportKey("spki", paar.publicKey)).toString("base64") + "\n-----END PUBLIC KEY-----";

async function oeffne(text: string) {
  const [version, roh, iv, inhalt] = text.split(".");
  assert.equal(version, "v1");
  const key = await crypto.subtle.unwrapKey("raw", Buffer.from(roh, "base64url"), paar.privateKey,
    { name: "RSA-OAEP" }, { name: "AES-GCM" }, false, ["decrypt"]);
  return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: Buffer.from(iv, "base64url"), tagLength: 128 }, key, Buffer.from(inhalt, "base64url")));
}

test("Google-Tokenformat v1 ist mit privatem Gegenstück entschlüsselbar und jedes Mal verschieden", async () => {
  const token = "Nur synthetischer Testtext mit Umlaut ä";
  const a = await verschliesse(token, pem), b = await verschliesse(token, pem);
  assert.match(a, /^v1\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{16}\.[A-Za-z0-9_-]+$/);
  assert.notEqual(a, b);
  assert.equal(await oeffne(a), token);
  assert.equal(await oeffne(b), token);
  assert.ok(!a.includes(token));
  const kurz = await verschliesse("x", pem);
  assert.equal(kurz.split(".")[3].length, 23);
  assert.equal(await oeffne(kurz), "x");
  assert.equal(await oeffne(await verschliesse('x',pem.replaceAll('\n','\\n'))),'x');
});

test("Manipulierte Chiffrate und IVs bestehen die Authentifizierung nicht", async () => {
  const text = await verschliesse("Künstlicher Token", pem);
  for (const index of [2, 3]) {
    const teile = text.split("."), roh = Buffer.from(teile[index], "base64url");
    roh[0] ^= 1; teile[index] = roh.toString("base64url");
    await assert.rejects(oeffne(teile.join(".")));
  }
});

test("Leere/übergroße Token, falsches PEM und RSA-Schlüssel außerhalb des vereinbarten Formats werden abgewiesen", async () => {
  await assert.rejects(verschliesse("", pem));
  await assert.rejects(verschliesse("x".repeat(16385), pem));
  await assert.rejects(verschliesse("ä".repeat(9000), pem));
  await assert.rejects(verschliesse("x", "kein öffentlicher Schlüssel"));
  const kurz = await crypto.subtle.generateKey({ name: "RSA-OAEP", modulusLength: 2048,
    publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["wrapKey", "unwrapKey"]);
  const zuKurz = "-----BEGIN PUBLIC KEY-----\n" + Buffer.from(await crypto.subtle.exportKey("spki", kurz.publicKey)).toString("base64") + "\n-----END PUBLIC KEY-----";
  await assert.rejects(verschliesse("x", zuKurz));
  const abweichend = await crypto.subtle.generateKey({ name: "RSA-OAEP", modulusLength: 4096,
    publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["wrapKey", "unwrapKey"]);
  const zuGross = "-----BEGIN PUBLIC KEY-----\n" + Buffer.from(await crypto.subtle.exportKey("spki", abweichend.publicKey)).toString("base64") + "\n-----END PUBLIC KEY-----";
  await assert.rejects(verschliesse("x", zuGross));
});
