"""Logo proyek lama (tanpa rancangan khusus) harus tetap tergambar persis sama setelah renderer diperluas."""
import json

from tests.golden_logo import GOLDEN, compute


def test_logo_jalur_lama_identik_dengan_sidik_jari_tersimpan():
    stored, current = json.loads(GOLDEN.read_text(encoding="utf-8")), compute()
    assert set(current) == set(stored)
    changed = sorted(key for key in stored if stored[key] != current[key])
    assert changed == [], f"{len(changed)} logo lama berubah, contoh: {changed[:5]}"
