"""Lokale Graphify-Codekarte aus explizit erlaubten, Git-erfassten Quellen."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "graphify-out"
CONFIG = {"web/package.json", "web/tsconfig.json"}


def erlaubt(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        return False
    if any(re.search(r"env|secret|token|password|credential|id_rsa", part, re.I)
           for part in path.parts):
        return False
    if name in CONFIG:
        return True
    if any(part in {"private", "privat", "fixtures", "tests", "data", "node_modules"}
           or part.startswith(".") for part in path.parts):
        return False
    return (path.suffix in {".py", ".ts", ".tsx", ".js", ".mjs"}
            and name.startswith(("scraper/", "web/app/", "web/lib/",
                                 "browser-erweiterung/chrome/", "werkzeuge/")))


def kein_netz(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "urllib.Request"}:
        raise PermissionError("Graphify-Codeanalyse darf kein Netzwerk verwenden")


def main():
    # Nur Pfadnamen aus dem Index; keine Historie, Diff-Inhalte oder Umgebungsdateien.
    names = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    ).decode("utf-8").split("\0")
    names = sorted(name for name in names if name and erlaubt(name))
    sources = []
    for name in names:
        source = ROOT / name
        if not source.is_file():
            continue
        # Auch Verzeichnis-Junctions und Symlinks innerhalb des Projekts ausschließen.
        if source.resolve() != source.absolute():
            raise RuntimeError(f"Verlinkte Eingabe nicht erlaubt: {name}")
        sources.append((name, source))
    if not sources:
        raise RuntimeError("Keine erlaubten Quelldateien gefunden")

    OUT.mkdir(exist_ok=True)
    work = ROOT / ".pruefung"
    work.mkdir(exist_ok=True)
    sys.addaudithook(kein_netz)

    from graphify.extract import extract
    from graphify.build import build_from_json
    from graphify.cluster import cluster, label_communities_by_hub
    from graphify.export import to_json
    from graphify.exporters.html_large import to_large_html

    # Die isolierte Kopie begrenzt auch indirekte Import-/Konfigurationsauflösung.
    with tempfile.TemporaryDirectory(prefix="graphify-input-", dir=work) as directory:
        corpus = Path(directory).resolve()
        if corpus.parent != work.resolve():
            raise RuntimeError("Arbeitskopie liegt außerhalb des Prüfverzeichnisses")
        hashes = {}
        files = []
        for name, source in sources:
            target = corpus / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            hashes[name] = hashlib.sha256(target.read_bytes()).hexdigest()
            if name not in CONFIG:
                files.append(target)
        print(f"Graphify: {len(files)} Code-Dateien, nur lokal", flush=True)
        result = extract(files, root=corpus, cache_root=OUT, parallel=False)
        if result.get("failed_sources"):
            raise RuntimeError("Extraktion unvollständig; vorherigen Graph erhalten")
        graph = build_from_json(result, root=corpus, directed=True)
        if not graph.number_of_nodes():
            raise RuntimeError("Extraktion leer; vorherigen Graph erhalten")
        communities = cluster(graph)
        labels = label_communities_by_hub(graph, communities)
        # shortcut: reine vollständig neu erstellbare Codekarte, keine manuell kuratierten Graphen hier ablegen.
        if not to_json(graph, communities, str(OUT / "graph.json"), force=True,
                       community_labels=labels):
            raise RuntimeError("Graph konnte nicht gespeichert werden")
        if not to_large_html(graph, communities, str(OUT / "graph.html"),
                             community_labels=labels, title="Jobradar – Codekarte"):
            raise RuntimeError("HTML-Codekarte konnte nicht erstellt werden")
        (OUT / "quellen.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
        (OUT / "GRAPH_REPORT.md").write_text(
            "# Jobradar-Codekarte\n\n"
            f"{len(files)} Code-Dateien, {graph.number_of_nodes()} Knoten, "
            f"{graph.number_of_edges()} Verbindungen.\n\n"
            "Reine lokale AST-Analyse, keine Dokumenten-KI. Gruppennamen stammen "
            "vom zentralen Codeelement. Graph unterstützt Navigation; "
            "Quellcode, HANDOFF und Tests bleiben maßgeblich.\n\n"
            "Eingabegrenze und Bedienung: docs/graphify.md.\n", encoding="utf-8")
        print(f"Fertig: {graph.number_of_nodes()} Knoten, {graph.number_of_edges()} Verbindungen")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Graphify fehlgeschlagen: {error}", file=sys.stderr)
        raise SystemExit(1)
