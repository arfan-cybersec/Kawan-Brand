import copy
import shutil

import pytest

from app.agents.base import Context
from app.agents.orchestrator import Orchestrator
from app.core.config import Settings
from app.core.database import AssetStore, Database, new_id
from app.core.llm import ImageClient, LLM
from tests.helpers import interview, prepare


PROFILE = {
    "nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu dan roti bakar",
    "target_pasar": "mahasiswa dan pekerja muda", "gaya": ["minimalis", "hangat"], "warna_dihindari": ["merah"],
}


@pytest.fixture(autouse=True)
def abaikan_dotenv(monkeypatch):
    """Uji tidak boleh bergantung pada .env pengembang (mis. LLM_MODE=copilot) yang dimuat oleh Settings.from_env()."""
    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path / "runtime", retry_base_seconds=0)


@pytest.fixture
def database(settings):
    return Database(settings.database_path)


@pytest.fixture
def assets(settings):
    return AssetStore(settings.projects_dir)


@pytest.fixture
def clients(settings):
    return LLM(settings), ImageClient(settings)


@pytest.fixture
def ctx(settings, database, assets, clients):
    return Context(settings, database, assets, *clients)


@pytest.fixture
def state():
    return {"id": new_id(), "dibuat": "2026-01-01T00:00:00+00:00", "profil": copy.deepcopy(PROFILE)}


@pytest.fixture
def ready(ctx, state):
    """State yang sudah memiliki strategi, empat konsep, serta varian, warna, dan pemeriksaan konsep k1."""
    return prepare(state, ctx)


@pytest.fixture(scope="session")
def cetakan_selesai(tmp_path_factory):
    """Proyek mock yang sudah selesai, dibuat sekali. Uji yang mengubahnya memakai salinan agar alur penuh tidak diulang."""
    data_dir = tmp_path_factory.mktemp("cetakan") / "runtime"
    orch = Orchestrator(Settings(data_dir=data_dir, retry_base_seconds=0))
    state = orch.select_concept(interview(orch)["id"], "k1")
    assert state["status"] == "selesai"
    return data_dir, state["id"]


@pytest.fixture
def salinan_selesai(cetakan_selesai, tmp_path):
    """(settings, project_id): salinan terpisah dari proyek selesai, belum dibuka oleh Orchestrator mana pun."""
    source, project_id = cetakan_selesai
    target = tmp_path / "runtime"
    shutil.copytree(source, target)
    return Settings(data_dir=target, retry_base_seconds=0), project_id
