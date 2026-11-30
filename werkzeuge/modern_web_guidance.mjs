// Nur lokaler CLI-Einstieg; niemals in den Website-Prozess importieren.
const [command, value, ...extra] = process.argv.slice(2);
if (!['search', 'retrieve', 'list'].includes(command) || extra.length ||
    (command === 'list' ? value !== undefined : !value || value.startsWith('-'))) {
  console.error('Nur search, retrieve und list mit einem Suchtext bzw. einer Guide-ID erlaubt.');
  process.exit(1);
}

process.env.DISABLE_TELEMETRY = '1';
process.env.ENABLE_FILE_LOGGING = 'false';
await import('../web/scripts/offline/netz-sperre.cjs');
try {
  await import('../.pruefung/modern-web-guidance/node_modules/modern-web-guidance/skills/modern-web-guidance/modern-web.mjs');
} catch (error) {
  console.error(`Modern Web Guidance: ${error.message}. Einrichtung: docs/modern-web-guidance.md`);
  process.exitCode = 1;
}
