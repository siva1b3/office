"""Generate editable serializer source from CQL, offline. No application imports."""

import argparse
import json
import keyword
import re
import sys
from pathlib import Path

# CQL type -> expression using the project's core.converters module.
CONVERTERS = {
    "ascii": "c.text", "text": "c.text", "varchar": "c.text",
    "tinyint": "c.integer(8)", "smallint": "c.integer(16)",
    "int": "c.integer()", "bigint": "c.integer(64)",
    "decimal": "c.decimal_value", "float": "c.floating", "double": "c.floating",
    "boolean": "c.boolean", "uuid": "c.uuid_value", "timeuuid": "c.time_uuid",
    "inet": "c.inet", "date": "c.date_value", "time": "c.time_value",
    "timestamp": "c.timestamp", "duration": "c.month_duration",
    "list<text>": "c.text_list", "set<text>": "c.text_set",
    "map<text,text>": "c.text_map",
}

IDENT = r'(?:"[A-Za-z_]\w*"|[A-Za-z_]\w*)'
HEADER = re.compile(
    rf'\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?'
    rf'(?:(?P<keyspace>{IDENT})\s*\.\s*)?(?P<table>{IDENT})\s*\(',
    re.IGNORECASE | re.ASCII,
)


def _name(token: str) -> str:
    if not re.fullmatch(IDENT, token, re.ASCII):
        raise ValueError(f"Unsupported identifier: {token!r}")
    return token[1:-1] if token.startswith('"') else token.lower()


def _columns(text: str):
    """Split the table body without splitting type arguments or composite keys."""
    start = 0
    closers = []
    for i, char in enumerate(text):
        if char == ")" and not closers:
            yield text[start:i].strip()
            return
        if char in "(<":
            closers.append(")" if char == "(" else ">")
        elif char in ")>":
            if not closers or closers.pop() != char:
                raise ValueError("Unbalanced parentheses or type brackets")
        elif char == "," and not closers:
            yield text[start:i].strip()
            start = i + 1
        elif char == ";":
            break
    raise ValueError("Missing closing parenthesis in CREATE TABLE")


def _parse(cql: str, table: str | None):
    # Mask comments and string literals, including table options such as WITH comment.
    clean = re.sub(r"'(?:''|[^'])*'|--[^\n]*|//[^\n]*|/\*.*?\*/", " ", cql, flags=re.S)
    matches = []
    for header in HEADER.finditer(clean):
        name = _name(header["table"])
        keyspace = header["keyspace"]
        qualified = f"{_name(keyspace)}.{name}" if keyspace else name
        if table is None or table in (name, qualified):
            matches.append((name, header.end()))
    if not matches:
        raise ValueError("No matching CREATE TABLE statement found")
    if len(matches) > 1:
        raise ValueError("Multiple tables matched. Select one with --table [keyspace.]name")

    name, offset = matches[0]
    columns = {}
    keys = []
    for item in _columns(clean[offset:]):
        primary = re.fullmatch(r"PRIMARY\s+KEY\s*\((.*)\)", item, re.I | re.S)
        if primary:
            if keys:
                raise ValueError("Multiple PRIMARY KEY declarations")
            # Flatten ((tenant, region), item) for the writer's key validation.
            parts = re.sub(r"^\s*\(([^()]+)\)", r"\1", primary[1])
            keys = [_name(part.strip()) for part in parts.split(",")]
            continue
        column = re.fullmatch(rf"({IDENT})\s+(.+)", item, re.ASCII | re.S)
        if not column:
            raise ValueError(f"Invalid column definition: {item!r}")
        field = _name(column[1])
        if field in columns:
            raise ValueError(f"Duplicate column: {field}")
        kind, inline = re.subn(r"\s+primary\s+key$", "", column[2].lower())
        if inline:
            if keys:
                raise ValueError("Multiple PRIMARY KEY declarations")
            keys = [field]
        kind = re.sub(r"\s+static$", "", kind)
        columns[field] = re.sub(r"\s+", "", kind)
    if not keys or len(keys) != len(set(keys)) or not set(keys) <= columns.keys():
        raise ValueError(f"Missing, repeated or unknown primary key columns: {keys}")
    return name, columns, keys


def _converter(kind: str) -> str:
    if kind.startswith("frozen<") and kind.endswith(">"):
        kind = kind[7:-1]
    if kind in CONVERTERS:
        return CONVERTERS[kind]
    vector = re.fullmatch(r"vector<(float|double|int),([1-9][0-9]*)>", kind)
    if vector:
        return f"c.sequence({vector[2]}, {CONVERTERS[vector[1]]})"
    if kind.startswith("tuple<") and kind.endswith(">"):
        types = kind[6:-1].split(",")
        if len(set(types)) == 1 and types[0] in CONVERTERS:
            return f"lambda v: tuple(c.sequence({len(types)}, {CONVERTERS[types[0]]})(v))"
    raise ValueError(f"Unsupported CQL type {kind!r}. Add an explicit converter.")


def _class_name(table: str) -> str:
    if table.endswith("ies"):
        stem = table[:-3] + "y"
    elif table.endswith(("ss", "us", "is")):
        stem = table
    else:
        stem = table.removesuffix("s")
    return "".join(word.capitalize() for word in stem.split("_")) + "Serializer"


def generate_serializer(
    cql: str,
    *,
    table: str | None = None,
    class_name: str | None = None,
) -> str:
    """Return Python source. No files are written and no CQL is executed."""
    name, columns, keys = _parse(cql, table)
    class_name = class_name or _class_name(name)
    if not class_name.isidentifier() or keyword.iskeyword(class_name):
        raise ValueError(f"Invalid class name: {class_name!r}")
    fields = []
    for column, kind in columns.items():
        try:
            converter = _converter(kind)
        except ValueError as error:
            raise ValueError(f"{name}.{column}: {error}") from error
        required = ", required=True" if column in keys else ""
        fields.append(f'        "{column}": Field({converter}{required}),')

    key_names = ", ".join(map(json.dumps, keys)) + ("," if len(keys) == 1 else "")
    source = "\n".join([
        "from typing import ClassVar", "",
        "from ..core import converters as c",
        "from ..core.fields import Field",
        "from ..core.serializer import Serializer", "", "",
        f"class {class_name}(Serializer):",
        f'    table = "{name}"',
        f"    primary_key = ({key_names})",
        "    fields: ClassVar[dict[str, Field]] = {",
        *fields, "    }", "",
    ])
    compile(source, "<generated serializer>", "exec")
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", help="CQL file (default: standard input)")
    parser.add_argument("--table", help="Choose a table in a multi-table file")
    parser.add_argument("--class-name", help="Override the generated Python class name")
    parser.add_argument("-o", "--output", type=Path, help="Create a new file instead of printing")
    args = parser.parse_args()
    try:
        cql = args.file.read_text(encoding="utf-8-sig") if args.file else sys.stdin.read()
        code = generate_serializer(cql, table=args.table, class_name=args.class_name)
        if args.output:
            with args.output.open("x", encoding="utf-8") as output:
                output.write(code)
        else:
            sys.stdout.write(code)
    except (OSError, ValueError, SyntaxError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
