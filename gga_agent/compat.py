"""Use the harness's Action when it is importable, else a stand-in with the same shape (for tests)."""
try:  # pragma: no cover - only on Kaggle or with the dataset on the path
    from gga.protocol import Action  # type: ignore
except ImportError:  # pragma: no cover - exercised in tests
    from dataclasses import dataclass, field

    @dataclass
    class Action:  # type: ignore[no-redef]
        tool: str
        params: dict = field(default_factory=dict)
