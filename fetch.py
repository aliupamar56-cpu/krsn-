"""Download Quran text JSON into app assets for offline reading.
Audio remains streamed from AlQuran Cloud when the user chooses a reciter.
Run from the project root: python fetch.py
"""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "app" / "src" / "main" / "assets" / "quran"
API = "https://api.alquran.cloud/v1/surah"
OUT.mkdir(parents=True, exist_ok=True)


def download_surah(number: int) -> str:
    target = OUT / f"surah_{number:03}.json"
    if target.exists() and target.stat().st_size > 100:
        return f"{number}: cached"
    url = f"{API}/{number}/quran-uthmani"
    request = urllib.request.Request(url, headers={"User-Agent": "AlQuranApp/1.0"})
    last_error = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("code") != 200 or "data" not in payload:
                raise ValueError(f"Unexpected API response for surah {number}")
            temp = target.with_suffix(".tmp")
            temp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            temp.replace(target)
            return f"{number}: downloaded"
        except Exception as exc:
            last_error = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Surah {number} failed: {last_error}")


if __name__ == "__main__":
    print("Downloading Arabic Quran text (114 surahs)...")
    errors = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(download_surah, n): n for n in range(1, 115)}
        for future in as_completed(futures):
            n = futures[future]
            try:
                print(future.result())
            except Exception as exc:
                errors.append(str(exc))
                print("ERROR:", exc)
    if errors:
        raise SystemExit(f"Finished with {len(errors)} errors. Run fetch.py again to retry.")
    print(f"Done. Quran text saved in: {OUT}")
