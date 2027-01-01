from rest_framework import serializers


class ParticipationSignUpSerializer(serializers.Serializer):
    invites = serializers.IntegerField(min_value=0, default=0)


class ParticipationChangeSerializer(serializers.Serializer):
    intent = serializers.ChoiceField(choices=["going", "not_going"], required=False)
    invites = serializers.IntegerField(min_value=0, required=False)


class PlacementOverrideSerializer(serializers.Serializer):
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])


class MyParticipationSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    intent = serializers.ChoiceField(choices=["going", "not_going"])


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
    role = serializers.ChoiceField(choices=["admin", "participant", "guest"])
    intent = serializers.ChoiceField(choices=["going", "not_going"])
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    invites = serializers.IntegerField()
    signed_up_at = serializers.DateTimeField()


class RosterSerializer(serializers.Serializer):
    capacity = serializers.IntegerField()
    seats_taken = serializers.IntegerField()
    rows = RosterRowSerializer(many=True)
