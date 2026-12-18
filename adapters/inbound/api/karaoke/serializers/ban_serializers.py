from rest_framework import serializers


class BanScopeSerializer(serializers.Serializer):
    """Empty event_id means a global ban. Set it to limit the ban to one event."""

    event_id = serializers.UUIDField(required=False, allow_null=True, default=None)
