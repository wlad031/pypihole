from dataclasses import dataclass


@dataclass(frozen=True)
class PiHoleConfig:
    schema: str
    host: str
    api_password: str
    session_file: str
    timeout_seconds: int = 10

    @property
    def base_url(self) -> str:
        return f"{self.schema}://{self.host}"

