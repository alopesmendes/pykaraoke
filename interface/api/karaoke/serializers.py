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
