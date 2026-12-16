from rest_framework import serializers


class DuetAnswerSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["accepted", "declined"])


class DuetInboxItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    song_id = serializers.UUIDField()
    song_title = serializers.CharField()
    requester_pseudo = serializers.CharField()
    status = serializers.ChoiceField(choices=["pending"])


class DuetRequestSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    song_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=["pending", "accepted", "declined"])
