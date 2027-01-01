from rest_framework import serializers

from adapters.inbound.api.karaoke.serializers.song_serializers import MAX_PAGE, MAX_PAGE_SIZE
from domain.karaoke.entities.participant_entity import FULLNAME_MAX_LENGTH, ParticipantRole
from domain.karaoke.rules.user_rules import UserStatusFilter


class UsersQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, max_value=MAX_PAGE, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=MAX_PAGE_SIZE, default=20)
    status = serializers.ChoiceField(choices=[s.value for s in UserStatusFilter], required=False)
    event_id = serializers.UUIDField(required=False)
    search = serializers.CharField(
        max_length=FULLNAME_MAX_LENGTH, required=False, allow_blank=True, default=""
    )
    role = serializers.ChoiceField(choices=[r.value for r in ParticipantRole], required=False)


class UserRowSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    pseudo = serializers.CharField()
    fullname = serializers.CharField()
    created_at = serializers.DateTimeField()
    karaoke_count = serializers.IntegerField()
    is_globally_banned = serializers.BooleanField()
    is_verified = serializers.BooleanField()
    role = serializers.ChoiceField(choices=[r.value for r in ParticipantRole])


class UsersPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    results = UserRowSerializer(many=True)


class UserEventSerializer(serializers.Serializer):
    event_id = serializers.UUIDField()
    title = serializers.CharField()
    place = serializers.CharField()
    starts_at = serializers.DateTimeField()
    intent = serializers.ChoiceField(choices=["going", "not_going"], allow_null=True)
    placement = serializers.ChoiceField(choices=["accepted", "waiting", "refused"], allow_null=True)
    invites = serializers.IntegerField()
    is_banned = serializers.BooleanField()


class UserDetailSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    pseudo = serializers.CharField()
    fullname = serializers.CharField()
    created_at = serializers.DateTimeField()
    is_staff = serializers.BooleanField()
    is_globally_banned = serializers.BooleanField()
    is_verified = serializers.BooleanField()
    events = UserEventSerializer(many=True)
