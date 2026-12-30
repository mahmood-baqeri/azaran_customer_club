from django.apps import AppConfig


class GuardConfig(AppConfig):
    name = "session_guard"
    def ready(self):
        from django.contrib.auth.signals import user_logged_in
        from .accounts import on_login
        user_logged_in.connect(on_login,dispatch_uid="session_guard.login")
