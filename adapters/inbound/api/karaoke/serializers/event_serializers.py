from rest_framework import serializers

from adapters.inbound.api.karaoke.serializers.participation_serializers import MAX_INVITES

MAX_EVENT_MINUTES = 360  # 6 hours. The admin sets the length of the karaoke night.


class EventCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    place = serializers.CharField(max_length=120)
    starts_at = serializers.DateTimeField()
    capacity = serializers.IntegerField(min_value=1, max_value=MAX_INVITES)
    duration_minutes = serializers.IntegerField(min_value=1, max_value=MAX_EVENT_MINUTES)
    signup_deadline = serializers.DateTimeField(required=False, allow_null=True, default=None)


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    capacity = serializers.IntegerField()
    signup_deadline = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField()


class AdminEventSerializer(EventSerializer):
    is_closed = serializers.BooleanField()
    seats_taken = serializers.IntegerField()
