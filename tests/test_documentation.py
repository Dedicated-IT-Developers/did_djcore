from __future__ import annotations

import os
import re
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest

from did_djcore.config.defaults import copy_defaults


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "did_djcore" / "guided_docs"
REQUIRED_DOCS = {
    "FEATURE-INVENTORY.md",
    "PERFORMANCE.md",
    "LOGGING.md",
    "LIFECYCLE.md",
    "examples/lifecycle.py",
    "RATE-LIMITING.md",
    "AUTH-EXTENSIONS.md",
    "FOUNDATION.md",
    "START-HERE.md",
    "README.md",
    "README-API.md",
    "README-SESSION.md",
    "README-HYBRID.md",
    "CONFIGURATION.md",
    "HOSTING.md",
    "AI agent docs/AGENT-QUICK-REFERENCE.md",
    "AI agent docs/AUTH-HYBRID.md",
    "AGENTS.md",
    "AI agent docs/AI-AGENT-PROMPTS.txt",
}


def _local_markdown_targets(path: Path):
    text = path.read_text(encoding="utf-8")
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = target.split(maxsplit=1)[0].strip("<>")
        if target.startswith(("https://", "http://", "mailto:", "#")):
            continue
        yield (path.parent / target.split("#", 1)[0]).resolve()


def test_internal_documentation_links_and_required_files_exist():
    files = [ROOT / "README.md", *DOCS.rglob("*.md")]
    missing = [str(target) for path in files for target in _local_markdown_targets(path) if not target.is_file()]
    assert not missing
    assert all((DOCS / relative).is_file() for relative in REQUIRED_DOCS)


def test_pypi_readme_links_are_absolute_and_release_scoped():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", readme)
    expected_prefix = "https://github.com/Dedicated-IT-Developers/did_djcore/blob/v1.1.0/"
    assert links
    assert all(link.startswith(expected_prefix) for link in links)
    assert f"{expected_prefix}did_djcore/guided_docs/START-HERE.md" in links
    assert f"{expected_prefix}did_djcore/guided_docs/README-HYBRID.md" in links
    assert f"{expected_prefix}LICENSE" in links
    assert "anchored to the\npublished `v1.1.0` tag" in readme


def test_package_version_matches_human_and_agent_entry_points():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    start = (DOCS / "START-HERE.md").read_text(encoding="utf-8")
    agent_index = (DOCS / "AI agent docs" / "INDEX.md").read_text(encoding="utf-8")
    version = metadata["project"]["version"]
    assert version in {"1.1.0", "1.2.0rc0+phase7.local"}
    assert "DID-DJCore 1.1.0 baseline" in start
    assert "unreleased 1.2.0" in start
    assert "Published package baseline is 1.1.0" in agent_index


def test_legacy_agent_paths_are_not_current_references():
    prompt = (DOCS / "AI agent docs" / "AI-AGENT-PROMPTS.txt").read_text(encoding="utf-8")
    # The predecessor name may occur once in a migration-attribution note,
    # but no stale predecessor path may be presented as a current link.
    assert "docs/AI-AGENT.md" not in prompt
    assert "docs/DJANGO-CORE-SETTINGS.md" not in prompt
    assert "docs/WORKFLOW.md" not in prompt


def test_agent_quick_reference_uses_packaged_relative_paths():
    quick_reference = (
        DOCS / "AI agent docs" / "AGENT-QUICK-REFERENCE.md"
    ).read_text(encoding="utf-8")
    assert "`../HOSTING.md`" in quick_reference
    assert "Disposable PostgreSQL/MySQL migration tests" in quick_reference
    assert "migration section in\n`../START-HERE.md`" not in quick_reference
    for relative in (
        "../START-HERE.md",
        "../CONFIGURATION.md",
        "../README.md",
        "../README-API.md",
        "../README-SESSION.md",
        "../README-HYBRID.md",
        "../HOSTING.md",
        "API-ARCHITECTURE.md",
        "AUTH-API.md",
        "AUTH-HYBRID.md",
        "SESSION-ARCHITECTURE.md",
        "AUTH-SESSION.md",
        "SECURITY.md",
        "WORKFLOW.md",
    ):
        assert ((DOCS / "AI agent docs" / relative).resolve()).is_file(), relative


def test_hosting_documents_redis_and_channels_dependency_boundaries():
    hosting = (DOCS / "HOSTING.md").read_text(encoding="utf-8")
    assert "django-redis" in hosting
    assert "channels-redis" in hosting
    assert "cannot replace" in hosting
    assert "ASGI server" in hosting


def test_activation_resend_scope_is_explicit_for_session_api_and_hybrid():
    configuration = (DOCS / "CONFIGURATION.md").read_text(encoding="utf-8")
    hybrid = (DOCS / "README-HYBRID.md").read_text(encoding="utf-8")
    agent_hybrid = (DOCS / "AI agent docs" / "AUTH-HYBRID.md").read_text(
        encoding="utf-8"
    )
    assert "only the package session activation-resend form" in configuration
    assert "no effect on an" in hybrid and "application-defined API route" in hybrid
    assert "normalized-email budget" in hybrid
    assert "There is no package API activation-resend endpoint" in agent_hybrid
    assert "network and normalized-email" in agent_hybrid


def test_configuration_reference_covers_effective_defaults():
    reference = (DOCS / "CONFIGURATION.md").read_text(encoding="utf-8")
    core = copy_defaults()["CORE"]
    for key in (
        "AUTH_LOGIN_RATE", "AUTH_REGISTER_RATE", "API_LOGIN_RATE",
        "API_REGISTER_RATE", "REDIS_URL", "REDIS_KEY_PREFIX",
        "AUTH_PUBLIC_REGISTRATION_ENABLED", "AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED",
        "SESSION_COOKIE_AGE", "CSRF_COOKIE_AGE", "MAX_UPLOAD_FIELDS",
        "MAX_UPLOAD_FILES", "PERMISSIONS_POLICY", "PRIVATE_RESPONSE_CACHE_CONTROL",
    ):
        assert key in reference
        if key in core and not isinstance(core[key], bool):
            assert str(core[key]) in reference
    assert "`AUTH_PUBLIC_REGISTRATION_ENABLED` | `true`" in reference
    assert "`AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` | `true`" in reference


def test_dotenv_is_found_from_outside_project_root(tmp_path):
    (tmp_path / ".env").write_text("CORE_PUBLIC_ORIGIN=https://from-dotenv.example\n", encoding="utf-8")
    env = os.environ.copy()
    env.update({"DJANGO_BASE_DIR": str(tmp_path), "PYTHONPATH": str(ROOT)})
    env.pop("CORE_PUBLIC_ORIGIN", None)
    result = subprocess.run(
        [sys.executable, "-c", "import did_djcore; print(did_djcore.CORE_CONFIG['CORE']['PUBLIC_ORIGIN'])"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "https://from-dotenv.example"


def test_built_distribution_contains_required_documentation():
    distribution_dir = os.getenv("DID_DJCORE_DIST_DIR")
    if not distribution_dir:
        pytest.skip("set DID_DJCORE_DIST_DIR after building wheel and sdist")
    dist = Path(distribution_dir)
    wheels = list(dist.glob("did_djcore-*.whl"))
    sdists = list(dist.glob("did_djcore-*.tar.gz"))
    assert wheels and sdists
    wheel_names = set(zipfile.ZipFile(wheels[-1]).namelist())
    sdist_names = set(tarfile.open(sdists[-1], "r:gz").getnames())
    for helper in (
        "tests/settings.py",
        "tests/lifecycle_urls.py",
        "tests/username_consumer.py",
        "tests/disposable_services.py",
        "tests/test_disposable_service_guards.py",
        "tests/test_observability.py",
    ):
        assert any(name.endswith("/" + helper) for name in sdist_names)
    for name in wheel_names | sdist_names:
        parts = Path(name).parts
        assert not any(part in {".git", ".venv-phase1", "__pycache__", ".pytest_cache"} for part in parts)
        assert not name.endswith((".pyc", ".sqlite3", "/.env", ".log"))
    for relative in REQUIRED_DOCS:
        package_path = f"did_djcore/guided_docs/{relative}"
        assert package_path in wheel_names
        assert any(name.endswith(package_path) for name in sdist_names)


def test_shipped_examples_and_metadata_are_consumer_neutral():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "Confi" + "Red" not in metadata["project"]["description"]
    sample = DOCS / "examples" / "example_app-integration"
    assert sample.is_dir()
    assert "example.com" in (sample / ".env.production.example").read_text(encoding="utf-8")
    assert "example_app" in (sample / ".env.example").read_text(encoding="utf-8")
    assert not any("CL" + "MS" in path.name or "Check" + "Mate" in path.name for path in DOCS.rglob("*"))


def test_built_archives_have_no_consumer_sample_names_and_exclude_local_handoff():
    distribution_dir = os.getenv("DID_DJCORE_DIST_DIR")
    if not distribution_dir:
        pytest.skip("set DID_DJCORE_DIST_DIR after building wheel and sdist")
    dist = Path(distribution_dir)
    tokens = ["DiD " + "Official", "did-" + "official", "did_" + "official", "LR" + "MS", "CL" + "MS", "Check" + "Mate", "Confi" + "red", "Confi" + "Red", "check" + "mate.conf" + "ired", "cl" + "ms"]
    needles = re.compile("|".join(re.escape(token) for token in tokens), re.I)
    for archive in [*dist.glob("did_djcore-*.whl"), *dist.glob("did_djcore-*.tar.gz")]:
        if archive.suffix == ".whl":
            with zipfile.ZipFile(archive) as handle:
                files = [(name, handle.read(name)) for name in handle.namelist()]
        else:
            with tarfile.open(archive, "r:gz") as handle:
                files = [(member.name, handle.extractfile(member).read()) for member in handle.getmembers() if member.isfile()]
        assert not any(needles.search(name) for name, _ in files)
        assert not any(needles.search(data.decode("utf-8")) for _, data in files if _is_utf8(data))
        if archive.suffix != ".whl":
            names = {name for name, _ in files}
            assert any(name.endswith("/docs/MAINTAINERS.md") for name in names)
            assert not any(name.endswith("/DEVELOPMENT_HANDOFF.md") or name.endswith("/DEVELOPMENT_CHECKLIST.md") for name in names)


def _is_utf8(data: bytes) -> bool:
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def test_clean_wheel_discovers_docs_without_importing_package(tmp_path):
    wheel_path = os.getenv("DID_DJCORE_WHEEL_PATH")
    if not wheel_path:
        pytest.skip("set DID_DJCORE_WHEEL_PATH to test a clean wheel install")
    target = tmp_path / "site"
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-deps", "--target", str(target), wheel_path],
        check=True,
        capture_output=True,
        text=True,
    )
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(target)})
    for name in ("DJANGO_ENV", "SECRET_KEY", "DATABASE_URL", "DB_ENGINE", "CORE_PUBLIC_ORIGIN"):
        env.pop(name, None)
    code = (
        "import sys; from importlib.util import find_spec; from pathlib import Path; "
        "assert 'did_djcore' not in sys.modules; spec=find_spec('did_djcore'); "
        "path=Path(next(iter(spec.submodule_search_locations))) / 'guided_docs' / 'START-HERE.md'; "
        "assert path.is_file(); assert 'did_djcore' not in sys.modules; print(path)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip().replace(chr(92), "/").endswith("guided_docs/START-HERE.md")


def test_clean_wheel_rate_extension_runtime(tmp_path):
    wheel_path = os.getenv("DID_DJCORE_WHEEL_PATH")
    if not wheel_path:
        pytest.skip("set DID_DJCORE_WHEEL_PATH to test installed rate extensions")
    target = tmp_path / "installed"
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
                    "--target", str(target), wheel_path], check=True, capture_output=True, text=True)
    environment = {**os.environ, "PYTHONPATH": str(target), "DJANGO_ENV": "test",
                   "DJANGO_BASE_DIR": str(tmp_path), "CORE_ENABLE_REDIS": "false",
                   "CORE_REDIS_REQUIRED": "false", "CORE_RATE_LIMIT_WINDOW_MODE": "fixed",
                   "API_RATE_LIMIT_WINDOW_MODE": "sliding", "CORE_ENABLE_API": "false",
                   "CORE_REQUEST_ID_ENABLED": "true", "CORE_LOG_FORMAT": "json"}
    code = """
import sys
from pathlib import Path
import did_djcore
from django.conf import settings
settings.configure(CORE_CONFIG={'CORE': {}}, SECRET_KEY='installed-test-secret',
                   CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}})
from did_djcore.auth.rate_limit import consume, parse_rate, parse_api_rate
assert Path(did_djcore.__file__).is_relative_to(Path(sys.argv[1]))
assert parse_rate('5/10m') == (5, 600)
assert parse_api_rate('5/min') == (5, 60)
assert consume('installed-smoke', '1/10m')[0]
assert not consume('installed-smoke', '1/10m')[0]
assert 'django_redis' not in sys.modules
from django.http import HttpResponse
from django.test import RequestFactory
from did_djcore.observability import RequestIDMiddleware, request_id_context, valid_request_id
response = RequestIDMiddleware(lambda request: HttpResponse())(RequestFactory().get('/'))
assert valid_request_id(response['X-Request-ID'])
assert request_id_context.get() is None
assert did_djcore.LOGGING['handlers']['console']['formatter'] == 'security'
assert (Path(did_djcore.__file__).parent / 'guided_docs' / 'RATE-LIMITING.md').is_file()
"""
    subprocess.run([sys.executable, "-c", code, str(target)], cwd=tmp_path,
                   env=environment, check=True, capture_output=True, text=True)
