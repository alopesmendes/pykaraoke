"""Shared base of the response bodies."""

from dataclasses import asdict


class ResponseBody:
    def to_json(self) -> dict:
        return asdict(self)
