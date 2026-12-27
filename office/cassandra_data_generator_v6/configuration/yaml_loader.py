"""Safe configuration loading and validation for one invocation."""

from pathlib import Path

import yaml

from .exceptions import ConfigurationError


class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        if isinstance(node, yaml.MappingNode):
            seen = set()
            for key_node, _ in node.value:
                key = self.construct_object(key_node)
                if not isinstance(key, str) or not key or key in seen:
                    line = key_node.start_mark.line + 1
                    raise ValueError(f"Invalid or duplicate YAML key {key!r} at line {line}")
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


class YamlLoader:
    @staticmethod
    def read(path):
        try:
            with Path(path).open(encoding="utf-8") as stream:
                config = yaml.load(stream, Loader=StrictLoader)
            if not isinstance(config, dict):
                raise ValueError("Expected a YAML mapping")
            return config
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            location = f" at line {mark.line + 1}, column {mark.column + 1}" if mark else ""
            raise ConfigurationError(f"{path}: invalid YAML{location}") from exc
        except (OSError, ValueError) as exc:
            raise ConfigurationError(f"{path}: {exc}") from exc
