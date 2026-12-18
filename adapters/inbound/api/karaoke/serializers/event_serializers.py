from rest_framework import serializers

from adapters.inbound.api.karaoke.serializers.participation_serializers import MAX_INVITES
from domain.karaoke.rules.event_rules import MAX_EVENT_MINUTES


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
