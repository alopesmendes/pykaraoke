from rest_framework import serializers


class ProfileSerializer(serializers.Serializer):
    pseudo = serializers.CharField()
    fullname = serializers.CharField()
    is_staff = serializers.BooleanField()
    role = serializers.ChoiceField(choices=["admin", "participant", "guest"])
    is_verified = serializers.BooleanField()


class HistoryEntrySerializer(serializers.Serializer):
    event_id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    intent = serializers.ChoiceField(choices=["going", "not_going"])
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    invites = serializers.IntegerField()
