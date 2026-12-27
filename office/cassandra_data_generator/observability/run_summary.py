from rich import box
from rich.table import Table
from rich.text import Text


class RunSummary:
    """Render the run in the same terminal as the batches. No files are opened."""

    COLORS = {"success": "green", "partial": "yellow", "failed": "red", "interrupted": "yellow"}

    def __init__(self, console):
        self.console = console

    def show(self, mode, status, metrics):
        rows = metrics.tables
        elapsed = metrics.clock() - metrics.started
        inserted = metrics.totals["inserted"]
        if rows:
            self._tables(rows, elapsed)
        label = "Preflight" if mode == "preflight" else "Run"
        heading = Text(f"{label} {status.upper()}", style=f"bold {self.COLORS[status]}")
        heading.append(f"  |  {elapsed:.2f}s", style="default")
        if mode == "write":
            count = len(rows)
            planned = metrics.plan.get("planned_tables", count)
            rate = inserted / elapsed if elapsed else 0
            heading.append(f"  |  Tables {count}/{planned}  |  {rate:,.0f} rows/s", style="default")
        else:
            heading.append("  |  No writes", style="default")
        self.console.print(heading)
        if status in ("failed", "interrupted") and rows:
            self.console.print(
                "Counts cover completed batches only. Check any in-flight writes before retrying."
            )

    def _tables(self, rows, elapsed):
        short = self.console.width < 78
        report = Table(
            title="Cassandra insertion report",
            title_justify="left",
            box=box.SIMPLE_HEAD,
            padding=(0, 0 if short else 1),
            show_footer=True,
            show_edge=False,
        )
        fields = ("requested", "inserted", "conflicts", "unconfirmed")
        labels = ("Requested", "Inserted", "Conflicts", "Unconfirmed")
        report.add_column("Table", footer="TOTAL", style="bold")
        for key, label in zip(fields, labels, strict=True):
            total = sum(getattr(t, key) for t in rows.values())
            report.add_column(label, footer=f"{total:,}", justify="right", no_wrap=True)
        report.add_column("Time", footer=f"{elapsed:.2f}s", justify="right", no_wrap=True)
        one_keyspace = len({name.rpartition(".")[0] for name in rows}) == 1
        for name, t in rows.items():
            label = name.rpartition(".")[2] if one_keyspace else name
            if t.status in ("failed", "interrupted"):
                label += " (stopped)"
            report.add_row(
                label,
                *(f"{getattr(t, key):,}" for key in fields),
                f"{t.elapsed_s:.2f}s",
                style=self.COLORS[t.status] if t.status != "success" else None,
            )
        self.console.print()
        self.console.print(report)
