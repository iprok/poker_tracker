"""Public paths shared by the API, SPA and login cookies."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class WebPaths:
    prefix: str = ""

    @classmethod
    def from_config(cls, value: str) -> "WebPaths":
        if not isinstance(value, str) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/?", value):
            raise RuntimeError('config.json: "url_prefix" must be a URL path such as "/poker"')
        return cls(value.rstrip("/"))

    @property
    def app(self) -> str:
        return (self.prefix or "/app") + "/"

    @property
    def api(self) -> str:
        return self.prefix + "/api"

    def is_api(self, path: str) -> bool:
        return path == self.api or path.startswith(self.api + "/")

    @property
    def callback(self) -> str:
        return self.api + "/auth/telegram/callback"
