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


MAX_EVENT_MINUTES = 1440  # a day. The admin sets the length of the karaoke night.


class EventCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    place = serializers.CharField(max_length=120)
    starts_at = serializers.DateTimeField()
    capacity = serializers.IntegerField(min_value=1, max_value=MAX_INVITES)
    duration_minutes = serializers.IntegerField(min_value=1, max_value=MAX_EVENT_MINUTES)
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
    duration_minutes = serializers.IntegerField()


class AdminEventSerializer(EventSerializer):
    is_closed = serializers.BooleanField()
    seats_taken = serializers.IntegerField()


class ProfileSerializer(serializers.Serializer):
    pseudo = serializers.CharField()
    fullname = serializers.CharField()
    is_staff = serializers.BooleanField()


class MyParticipationSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"])
    intent = serializers.ChoiceField(choices=["going", "not_going"])


class DuetInboxItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    song_id = serializers.UUIDField()
    song_title = serializers.CharField()
    requester_pseudo = serializers.CharField()
    status = serializers.ChoiceField(choices=["pending"])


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


MAX_PAGE_SIZE = 50
MAX_SONG_SECONDS = 24 * 3600  # a manual length is checked in the domain (10 s to 20 min)


class SongCreateSerializer(serializers.Serializer):
    url = serializers.CharField(max_length=500)
    # Only used when the lookup fails. The domain checks its bounds.
    duration_seconds = serializers.IntegerField(
        required=False, min_value=1, max_value=MAX_SONG_SECONDS
    )
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)


class SongUpdateSerializer(serializers.Serializer):
    url = serializers.CharField(max_length=500, required=False)
    duration_seconds = serializers.IntegerField(
        required=False, min_value=1, max_value=MAX_SONG_SECONDS
    )
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)


class PlaylistQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=MAX_PAGE_SIZE, default=20)


class DuetAnswerSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["accepted", "declined"])


class SongSummarySerializer(serializers.Serializer):
    """A song as its owner just changed it. The caller is the owner, so no owner fields."""

    id = serializers.UUIDField()
    url = serializers.CharField()
    provider = serializers.ChoiceField(choices=["youtube", "spotify"])
    title = serializers.CharField()
    duration_seconds = serializers.IntegerField()
    added_at = serializers.DateTimeField()


class SongSerializer(SongSummarySerializer):
    """A song in the playlist list: its owner, whether it is the caller's, and co-singers."""

    owner_pseudo = serializers.CharField()
    is_mine = serializers.BooleanField()
    co_singers = serializers.ListField(child=serializers.CharField())


class PlaylistPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    results = SongSerializer(many=True)


class BudgetSerializer(serializers.Serializer):
    event_seconds = serializers.IntegerField()
    singers = serializers.IntegerField()
    share_seconds = serializers.IntegerField()
    approx_songs = serializers.IntegerField()
    used_seconds = serializers.IntegerField()
    remaining_share_seconds = serializers.IntegerField()
    event_remaining_seconds = serializers.IntegerField()


class DuetRequestSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    song_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=["pending", "accepted", "declined"])
