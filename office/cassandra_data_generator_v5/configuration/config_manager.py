import os
from pathlib import Path

from .table_config_loader import TableConfigLoader
from .yaml_loader import YamlLoader


class ConfigManager:
    """Load a fresh configuration. Paths are relative to the selected file."""

    def __init__(self, path=None):
        self.path = Path(path or os.getenv("CASSANDRA_CONFIG") or "config.yaml").resolve()
        self.data = YamlLoader.read(self.path)

    def load_jobs(self):
        return TableConfigLoader(self.data, self.path.parent).load_jobs()

    @property
    def summary_dir(self):
        folder = self.data["logging"].get("summary_dir")
        return self.path.parent / folder if folder else None
