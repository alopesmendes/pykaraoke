from rest_framework import serializers

from domain.karaoke.rules.event_rules import MAX_CAPACITY, MAX_EVENT_MINUTES


class EventCreateSerializer(serializers.Serializer):
    # Left out, a field takes its default in the use case, not here.
    title = serializers.CharField(max_length=120, required=False)
    place = serializers.CharField(max_length=120, required=False)
    starts_at = serializers.DateTimeField(required=False)
    capacity = serializers.IntegerField(min_value=1, max_value=MAX_CAPACITY, required=False)
    duration_minutes = serializers.IntegerField(
        min_value=1, max_value=MAX_EVENT_MINUTES, required=False
    )
    signup_deadline = serializers.DateTimeField(required=False, allow_null=True, default=None)


class EventCapacitySerializer(serializers.Serializer):
    capacity = serializers.IntegerField(min_value=1, max_value=MAX_CAPACITY)


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    capacity = serializers.IntegerField()
    signup_deadline = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField()


class OpenEventSerializer(EventSerializer):
    seats_taken = serializers.IntegerField()


class AdminEventSerializer(EventSerializer):
    is_closed = serializers.BooleanField()
    seats_taken = serializers.IntegerField()
