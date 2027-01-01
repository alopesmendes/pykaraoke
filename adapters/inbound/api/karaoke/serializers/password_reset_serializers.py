from rest_framework import serializers

from domain.karaoke.entities.participant_entity import PSEUDO_MAX_LENGTH
from domain.karaoke.rules.verification_rules import EMAIL_MAX_LENGTH

LANGUAGES = ["fr", "ja"]


class PasswordResetRequestSerializer(serializers.Serializer):
    # The domain checks the pseudo and the email. The caps only keep the payload small.
    pseudo = serializers.CharField(max_length=PSEUDO_MAX_LENGTH)
    email = serializers.CharField(max_length=EMAIL_MAX_LENGTH, write_only=True)
    language = serializers.ChoiceField(choices=LANGUAGES, default="fr")


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=128, write_only=True)
    # Passwords keep their spaces: trimming would silently change them.
    password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)


class PendingResetRequestSerializer(serializers.Serializer):
    participant_id = serializers.UUIDField()
    pseudo = serializers.CharField()
    fullname = serializers.CharField()
    email = serializers.CharField()
    created_at = serializers.DateTimeField()
