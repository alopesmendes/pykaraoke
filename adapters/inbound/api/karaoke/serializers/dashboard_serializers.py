from rest_framework import serializers


class SignupCountsSerializer(serializers.Serializer):
    going = serializers.IntegerField()
    waiting = serializers.IntegerField()
    not_going = serializers.IntegerField()
    refused = serializers.IntegerField()


class DashboardSerializer(serializers.Serializer):
    users = serializers.IntegerField()
    globally_banned_users = serializers.IntegerField()
    open_events = serializers.IntegerField()
    closed_events = serializers.IntegerField()
    signups = SignupCountsSerializer()
    event_bans = serializers.IntegerField()
