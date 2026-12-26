from django.apps import AppConfig


class ClosetConfig(AppConfig):
    name = "closet"

    def ready(self):
        from . import signals  # noqa: F401
