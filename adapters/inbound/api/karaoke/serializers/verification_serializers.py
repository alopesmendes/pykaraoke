from rest_framework import serializers

from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.rules.verification_rules import EMAIL_MAX_LENGTH

LANGUAGES = ["fr", "ja"]


class VerificationStatusSerializer(serializers.Serializer):
    channels = serializers.ListField(child=serializers.ChoiceField(choices=["email", "sms"]))
    expires_at = serializers.DateTimeField(allow_null=True)
    resend_at = serializers.DateTimeField(allow_null=True)
    resends_left = serializers.IntegerField()


class IssueCodeRequestSerializer(serializers.Serializer):
    channel = serializers.ChoiceField(choices=[c.value for c in VerificationChannel])
    # The domain checks the format. The length cap only keeps the payload small.
    contact = serializers.CharField(max_length=EMAIL_MAX_LENGTH, write_only=True)
    language = serializers.ChoiceField(choices=LANGUAGES, default="fr")


class CodeIssuedSerializer(serializers.Serializer):
    expires_at = serializers.DateTimeField()
    resend_at = serializers.DateTimeField()
    resends_left = serializers.IntegerField()


class ConfirmCodeRequestSerializer(serializers.Serializer):
    # Any text up to a small cap: the domain decides if it is a code, and refuses with one answer.
    code = serializers.CharField(max_length=32, allow_blank=True, write_only=True)
