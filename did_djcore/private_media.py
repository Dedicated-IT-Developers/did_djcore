"""Private file storage; application views must authorize every download."""
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import FileSystemStorage


class PrivateMediaStorage(FileSystemStorage):
    def __init__(self, location=None, file_permissions_mode=0o600, directory_permissions_mode=0o700):
        root = Path(location or settings.CORE_PRIVATE_MEDIA_ROOT).expanduser().resolve()
        public = Path(settings.MEDIA_ROOT).expanduser().resolve()
        static = Path(settings.STATIC_ROOT).expanduser().resolve()
        if root == public or public in root.parents or root in public.parents or root == static or static in root.parents or root in static.parents:
            raise ImproperlyConfigured('Private media must be outside MEDIA_ROOT and STATIC_ROOT.')
        super().__init__(location=str(root), base_url=None, file_permissions_mode=file_permissions_mode,
                         directory_permissions_mode=directory_permissions_mode)

    @property
    def base_url(self):
        return None

    def url(self, name):
        raise ValueError('Private files do not have public URLs; serve them through an authorized view.')
