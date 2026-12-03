from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.exceptions import SuspiciousFileOperation
from django.core.exceptions import ImproperlyConfigured
from django.http import FileResponse, HttpResponseForbidden
from django.test import Client, override_settings
from django.urls import path

from did_djcore.private_media import PrivateMediaStorage


pytestmark = pytest.mark.django_db
User = get_user_model()


def test_private_storage_rejects_overlap_and_traversal(tmp_path):
    public = tmp_path / "public"
    static = tmp_path / "static"
    private = tmp_path / "private"
    for directory in (public, static, private):
        directory.mkdir()

    with override_settings(
        MEDIA_ROOT=public,
        STATIC_ROOT=static,
        CORE_PRIVATE_MEDIA_ROOT=private,
    ):
        storage = PrivateMediaStorage()
        name = storage.save("docs/report.txt", ContentFile(b"secret"))
        assert Path(storage.path(name)).read_bytes() == b"secret"
        with pytest.raises(ValueError):
            storage.url(name)
        with pytest.raises(SuspiciousFileOperation):
            storage.path("../outside.txt")

    with override_settings(
        MEDIA_ROOT=public,
        STATIC_ROOT=static,
        CORE_PRIVATE_MEDIA_ROOT=public / "nested-private",
    ):
        with pytest.raises(ImproperlyConfigured):
            PrivateMediaStorage()


def test_private_download_requires_object_owner(tmp_path, settings):
    public = tmp_path / "public"
    static = tmp_path / "static"
    private = tmp_path / "private"
    for directory in (public, static, private):
        directory.mkdir()
    owner = User.objects.create_user(email="owner@example.com", password="password", is_active=True)
    other = User.objects.create_user(email="other@example.com", password="password", is_active=True)

    storage = PrivateMediaStorage(location=private)
    name = storage.save("owners/report.txt", ContentFile(b"owner-only"))

    def download(request, owner_id, filename):
        if not request.user.is_authenticated or request.user.pk != owner_id:
            return HttpResponseForbidden()
        return FileResponse(storage.open(filename), as_attachment=True, filename="report.txt")

    settings.ROOT_URLCONF = "tests.test_private_media"
    globals()["urlpatterns"] = [path("private/<int:owner_id>/<path:filename>", download)]
    with override_settings(
        MEDIA_ROOT=public,
        STATIC_ROOT=static,
        CORE_PRIVATE_MEDIA_ROOT=private,
        ROOT_URLCONF="tests.test_private_media",
    ):
        client = Client()
        client.force_login(other)
        assert client.get(f"/private/{owner.pk}/{name}").status_code == 403
        client.force_login(owner)
        response = client.get(f"/private/{owner.pk}/{name}")
        assert response.status_code == 200
        assert b"".join(response.streaming_content) == b"owner-only"
