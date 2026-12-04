"""Laufzeit-Beleg ohne Netz (kein pytest-Test, wird nicht gesammelt).

Aufruf: python -m tests.zeit_raptor_gross
Künstlicher Fahrplan: ~15.000 Haltestellen auf 160 x 160 km, 2.000 Linien,
160.000 Fahrten zwischen 4 und 24 Uhr (morgens so dicht wie vorher
mit 40.000 Fahrten von 5 bis 10 Uhr). Misst region_auszug (inkl. Fußwegbau) und pendel_minuten.
"""
import random
import tempfile
import time
import zipfile
from datetime import date
from pathlib import Path

from scraper.gtfs_region import region_auszug
from scraper.raptor import pendel_minuten

random.seed(1)
N_HALTE, N_LINIEN, FAHRTEN, LEN = 15000, 2000, 80, 10


def zeit(s):
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


halte = [(f"H{i}", 47.4 + random.random() * 1.44, 10.9 + random.random() * 2.16) for i in range(N_HALTE)]
halte.sort(key=lambda h: (int(h[1] / 0.05), h[2]))  # Nachbarn in der Liste liegen räumlich nah
zeilen = ["trip_id,arrival_time,departure_time,stop_id,stop_sequence"]
trips = ["route_id,service_id,trip_id"]
for li in range(N_LINIEN):
    a = random.randrange(N_HALTE)
    stufe = random.choice([3, 8, 25, 120, 300, 600])
    stops = [halte[(a + k * stufe) % N_HALTE][0] for k in range(LEN)]
    for f in range(FAHRTEN):
        t = 4 * 3600 + random.randrange(20 * 3600)
        tid = f"T{li}_{f}"
        trips.append(f"R{li},WT,{tid}")
        for pos, s in enumerate(stops):
            zeilen.append(f"{tid},{zeit(t + pos * 180)},{zeit(t + pos * 180)},{s},{pos + 1}")

with tempfile.TemporaryDirectory() as tmp:
    z = Path(tmp) / "g.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\n" + "\n".join(
            f"{i},{i},{la},{lo}" for i, la, lo in halte))
        zf.writestr("calendar.txt", "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,"
                    "start_date,end_date\nWT,1,1,1,1,1,0,0,20260101,20261231\n")
        zf.writestr("trips.txt", "\n".join(trips))
        zf.writestr("stop_times.txt", "\n".join(zeilen))
    t0 = time.perf_counter()
    fp = region_auszug(z, (48.1, 12.0), 80, date(2026, 12, 8))
    t1 = time.perf_counter()
    print(f"region_auszug: {t1 - t0:.1f}s, {len(fp.haltestellen)} Halte, {len(fp.fahrten)} Fahrten, "
          f"{sum(map(len, fp.umstiege.values()))} Fußwege")
    starts = [f[0][0] for f in random.sample(fp.fahrten, 5)]
    ziele = {f[-1][0]: 300 for f in random.sample(fp.fahrten, 5)}
    for s in starts:
        t2 = time.perf_counter()
        erg = pendel_minuten(fp, s, ziele)
        print(f"pendel_minuten {s}: {time.perf_counter() - t2:.2f}s -> {erg}")
