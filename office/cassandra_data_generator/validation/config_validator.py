from math import isfinite

from .exceptions import ValidationError


class ConfigValidator:
    @staticmethod
    def validate(data):
        if not isinstance(data, dict):
            raise ValidationError("Expected settings mapping")
        required = {
            "cassandra": (
                "port",
                "connect_timeout",
                "initial_attempts",
                "retry_delay",
                "reconnect_base_delay",
                "reconnect_max_delay",
            ),
            "health": ("interval", "timeout"),
            "schema": ("timeout",),
            "logging": (),
            "data_insertion": (),
        }
        for name, fields in required.items():
            section = data.get(name)
            if not isinstance(section, dict):
                raise ValidationError(f"Missing {name} mapping")
            for field in fields:
                value = section.get(field)
                if (
                    type(value) not in (int, float)
                    or not isfinite(value)
                    or value < 0
                    or (value == 0 and field != "retry_delay")
                ):
                    raise ValidationError(f"Invalid {name}.{field}")
        db = data["cassandra"]
        points = db.get("contact_points")
        if (
            not isinstance(points, list)
            or not points
            or not all(isinstance(p, str) and p.strip() for p in points)
        ):
            raise ValidationError("Expected a list of Cassandra contact points")
        if (
            type(db["port"]) is not int
            or db["port"] > 65535
            or type(db["initial_attempts"]) is not int
        ):
            raise ValidationError("Invalid port or initial_attempts")
        if db["reconnect_base_delay"] > db["reconnect_max_delay"]:
            raise ValidationError("reconnect_base_delay exceeds reconnect_max_delay")
        log = data["logging"]
        # Accept old YAML without enabling sampling or file output.
        extra = log.keys() - {
            "level",
            "format",
            "progress_every",
            "summary_dir",
            "slow_batch_ms",
            "timezone",
        }
        if extra:
            raise ValidationError(f"Unsupported logging settings: {sorted(extra)}")
        if type(log.get("slow_batch_ms", 2000)) is not int or log.get("slow_batch_ms", 2000) < 1:
            raise ValidationError("logging.slow_batch_ms must be a positive integer")
        if log.get("timezone") is not None and not isinstance(log["timezone"], str):
            raise ValidationError("Invalid logging.timezone")

        plan = data["data_insertion"]
        for field in ("batch_size", "concurrency", "write_timeout"):
            value = plan.get(field, 15 if field == "write_timeout" else None)
            if type(value) is not int or value < 1:
                raise ValidationError(f"Invalid data_insertion.{field}")
        if not isinstance(plan.get("tables"), list) or not plan["tables"]:
            raise ValidationError("Expected at least one table")
