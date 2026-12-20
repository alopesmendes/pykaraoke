from rest_framework import serializers

MAX_PAGE_SIZE = 50

# Far more pages than there will ever be rows. A page number past the database integer range
# overflows the offset and answers 500.
MAX_PAGE = 100_000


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
    page = serializers.IntegerField(min_value=1, max_value=MAX_PAGE, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=MAX_PAGE_SIZE, default=20)


class SongSummarySerializer(serializers.Serializer):
    """A song as its owner just changed it. The caller is the owner, so no owner fields."""

    id = serializers.UUIDField()
    url = serializers.CharField()
    provider = serializers.ChoiceField(choices=["youtube"])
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
