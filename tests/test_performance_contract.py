import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from tests.benchmark_applications import summarize


def test_percentiles_use_nearest_rank():
    result = summarize(list(range(1,101)))
    assert result == {"n":100,"median_ms":50.5,"p95_ms":95,"p99_ms":99}


@pytest.mark.django_db
def test_session_probe_query_budget_and_no_environment_reload(settings, monkeypatch, django_assert_num_queries):
    settings.ROOT_URLCONF = "tests.performance_urls"
    from did_djcore.config import env
    def fail():
        raise AssertionError("Environment must not reload during requests")
    monkeypatch.setattr(env,"load_environment",fail)
    client=Client()
    with django_assert_num_queries(0):
        assert client.get("/probe/").json() == {"authenticated":False}
    user=get_user_model().objects.create_user(email="budget@example.com",password="Test-only-password-123!",is_active=True)
    client.force_login(user)
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    with CaptureQueriesContext(connection) as queries:
        assert client.get("/probe/").json() == {"authenticated":True}
    assert len(queries) <= 2
    user.is_active=False
    user.save(update_fields=["is_active"])
    assert client.get("/probe/").json() == {"authenticated":False}
