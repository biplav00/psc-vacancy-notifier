from .psc import PSCSource

# Add a source: write a class with `name` and `fetch() -> list[Vacancy]`, register it here.
SOURCES = {"psc": PSCSource}
