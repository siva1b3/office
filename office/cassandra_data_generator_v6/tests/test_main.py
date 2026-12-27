import io
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import yaml

from main import main


class SmokeTest(TestCase):
    def test_offline_run(self):
        root = Path(__file__).resolve().parents[1]
        config = yaml.safe_load((root / "config.yaml").read_text())
        config["data_insertion"]["batch_size"] = 1
        config["data_insertion"]["tables"] = [
            dict(
                table_name="test_01.table_d",
                record_count=2,
                config_file=str(root / "table_configs/table_d.yaml"),
            )
        ]
        columns = [
            SimpleNamespace(
                column_name=name, type=kind, kind=role, position=0, clustering_order="none"
            )
            for name, kind, role in [
                ("id", "uuid", "partition_key"),
                ("latitude", "text", "regular"),
                ("longitude", "text", "regular"),
            ]
        ]
        with (
            TemporaryDirectory() as folder,
            patch("main.CassandraClient") as client,
            redirect_stderr(io.StringIO()) as output,
        ):
            path = Path(folder) / "config.yaml"
            path.write_text(yaml.safe_dump(config))
            session = client.return_value.__enter__.return_value
            session.execute.side_effect = [
                SimpleNamespace(one=lambda: True),
                columns,
                SimpleNamespace(was_applied=True),
                SimpleNamespace(was_applied=True),
            ]
            self.assertEqual(main(["--config", str(path)]), 0)
            self.assertEqual(session.execute.call_count, 4)
            self.assertEqual(output.getvalue().count("Batch "), 2)
            self.assertIn("TOTAL", output.getvalue())
            self.assertIn("SUCCESS", output.getvalue())
            self.assertEqual(list(Path(folder).iterdir()), [path])
