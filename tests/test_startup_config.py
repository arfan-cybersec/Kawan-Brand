import os
import subprocess
import sys

import pytest

from app.core.config import PROJECT_ROOT


@pytest.mark.parametrize("env,expected", [
    ({"LLM_MODE": "openai_compatible", "LLM_MODEL": ""}, "LLM_MODEL"),
    ({"IMAGE_MODE": "openai_compatible", "IMAGE_MODEL": ""}, "IMAGE_MODEL"),
    ({"LLM_TEMPERATURE": "panas"}, "LLM_TEMPERATURE"),
    ({"HOST": "0.0.0.0"}, "autentikasi"),
    ({"IMAGE_BASE_URL": "api.openai.com/v1"}, "IMAGE_BASE_URL"),
])
def test_salah_konfigurasi_menampilkan_pesan_jelas_tanpa_kunci(env, expected, tmp_path):
    secret = "kunci-rahasia-uji-123"
    result = subprocess.run(
        [sys.executable, "-m", "app"], cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=60,
        env={**os.environ, "DATA_DIR": str(tmp_path), "LLM_API_KEY": secret, "IMAGE_API_KEY": secret, **env},
    )
    output = result.stdout + result.stderr
    assert result.returncode == 2 and "Konfigurasi tidak valid" in output and expected in output
    assert "Traceback" not in output and secret not in output
