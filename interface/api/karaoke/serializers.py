from rest_framework import serializers


class SignUpRequestSerializer(serializers.Serializer):
    fullname = serializers.CharField(required=True)
    pseudo = serializers.CharField(required=True)
    # Passwords keep their spaces: trimming would silently change them.
    password = serializers.CharField(required=True, trim_whitespace=False, write_only=True)


class SignInRequestSerializer(serializers.Serializer):
    pseudo = serializers.CharField(required=True)
    password = serializers.CharField(required=True, trim_whitespace=False, write_only=True)


class TokenPairSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()


class SignUpResponseSerializer(serializers.Serializer):
    participant_id = serializers.UUIDField(required=True)
    pseudo = serializers.CharField(required=True)


class ErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()


MAX_INVITES = 32767  # the database column is a PositiveSmallIntegerField


class EventCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    place = serializers.CharField(max_length=120)
    starts_at = serializers.DateTimeField()
    capacity = serializers.IntegerField(min_value=1, max_value=MAX_INVITES)
    signup_deadline = serializers.DateTimeField(required=False, allow_null=True, default=None)


class ParticipationSignUpSerializer(serializers.Serializer):
    invites = serializers.IntegerField(min_value=0, max_value=MAX_INVITES, default=0)


class ParticipationChangeSerializer(serializers.Serializer):
    intent = serializers.ChoiceField(choices=["going", "not_going"], required=False)
    invites = serializers.IntegerField(min_value=0, max_value=MAX_INVITES, required=False)


class BanScopeSerializer(serializers.Serializer):
    """Empty event_id means a global ban. Set it to limit the ban to one event."""

    event_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class PlacementOverrideSerializer(serializers.Serializer):
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    capacity = serializers.IntegerField()
    signup_deadline = serializers.DateTimeField()


class AdminEventSerializer(EventSerializer):
    is_closed = serializers.BooleanField()


class ParticipationSerializer(serializers.Serializer):
    event_id = serializers.UUIDField()
    intent = serializers.ChoiceField(choices=["going", "not_going"])
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    invites = serializers.IntegerField()
    signed_up_at = serializers.DateTimeField()
    # Set on the participant's own GET only, so the placement comes with its place and time.
    place = serializers.CharField(required=False)
    starts_at = serializers.DateTimeField(required=False)


class RosterRowSerializer(serializers.Serializer):
    participant_id = serializers.UUIDField()
    pseudo = serializers.CharField()
    fullname = serializers.CharField()
    intent = serializers.ChoiceField(choices=["going", "not_going"])
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    invites = serializers.IntegerField()
    signed_up_at = serializers.DateTimeField()


class RosterSerializer(serializers.Serializer):
    capacity = serializers.IntegerField()
    seats_taken = serializers.IntegerField()
    rows = RosterRowSerializer(many=True)


class HistoryEntrySerializer(serializers.Serializer):
    event_id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    intent = serializers.ChoiceField(choices=["going", "not_going"])
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    invites = serializers.IntegerField()
