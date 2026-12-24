from rest_framework import serializers


class ErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()


class CodedErrorSerializer(ErrorSerializer):
    """An error whose `code` the frontend reads, for example `invalid_code`."""

    code = serializers.CharField()
