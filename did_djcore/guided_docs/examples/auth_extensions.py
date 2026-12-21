"""Copy into a consumer module; enable settings explicitly, never auto-import.

UsernameFields requires a username-capable model. clear_first_login requires the
consumer's must_change_password field. Profile/identity validation stays consumer-owned.
"""
from django import forms
from django.contrib.auth import get_user_model
from did_djcore.auth.extensions import RegistrationFields


class UsernameFields(RegistrationFields):
    username = forms.CharField(max_length=150)
    user_fields = ('username',)

    def clean_username(self):
        value = self.cleaned_data['username'].strip()
        if '@' in value:
            raise forms.ValidationError('Choose a username without @.')
        return value


def clear_first_login(event):
    get_user_model().objects.using(event.database).filter(pk=event.user_id).update(
        must_change_password=False
    )


def notify_password_event(event):
    # Replace with your queue/outbox integration; IDs only, no credentials.
    # Deduplicate event.event_id. This callback has no delivery guarantee.
    pass
