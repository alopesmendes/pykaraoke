from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from domain.karaoke.entities.participant_entity import PSEUDO_MAX_LENGTH

# A sheet export of one evening is a few kilobytes. A megabyte is generous and still small.
MAX_IMPORT_BYTES = 1024 * 1024


class GuestSignInRequestSerializer(serializers.Serializer):
    pseudo = serializers.CharField(required=True, max_length=PSEUDO_MAX_LENGTH)


class GuestImportRequestSerializer(serializers.Serializer):
    event_date = serializers.DateField(required=True)
    file = serializers.FileField(required=True, max_length=None)

    def validate_file(self, uploaded) -> UploadedFile:
        if uploaded.size > MAX_IMPORT_BYTES:
            raise serializers.ValidationError(_("The file is larger than 1 MB."))
        if not uploaded.name.lower().endswith(".csv"):
            raise serializers.ValidationError(_("The file must be a .csv file."))
        return uploaded


class GuestImportRowSerializer(serializers.Serializer):
    """One row of a JSON import. Each text is checked by the use case, so blank is allowed here."""

    pseudo = serializers.CharField(required=False, allow_blank=True, default="")
    fullname = serializers.CharField(required=False, allow_blank=True, default="")
    status = serializers.CharField(required=False, allow_blank=True, default="")
    invites = serializers.CharField(required=False, allow_blank=True, default="")
    response_id = serializers.CharField(required=False, allow_blank=True, default="")


class GuestImportRowsRequestSerializer(serializers.Serializer):
    event_date = serializers.DateField(required=True)
    rows = GuestImportRowSerializer(many=True, allow_empty=True)
    # True when the sheet was reset: guests of the evening that are not in `rows` are removed (#89).
    replace = serializers.BooleanField(required=False, default=False)


class GuestImportRowErrorSerializer(serializers.Serializer):
    line = serializers.IntegerField()
    code = serializers.CharField()


class GuestImportReportSerializer(serializers.Serializer):
    created = serializers.IntegerField()
    updated = serializers.IntegerField()
    skipped = serializers.IntegerField()
    errors = GuestImportRowErrorSerializer(many=True)
