from dataclasses import dataclass, field


@dataclass
class Vacancy:
    source: str  # source name, e.g. "psc"
    id: str  # unique within the source
    title: str
    organization: str
    url: str
    details: dict[str, str] = field(default_factory=dict)  # shown as name/value pairs

    @property
    def key(self) -> str:
        return f"{self.source}:{self.id}"
