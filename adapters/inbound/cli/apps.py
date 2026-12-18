from django.apps import AppConfig


class CliConfig(AppConfig):
    """Holds the management commands. Django only finds them inside an installed app."""

    name = "adapters.inbound.cli"
    label = "cli"
