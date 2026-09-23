import types
from datetime import date
from typing import Literal, Union, get_args, get_origin

import duckdb
from pydantic import BaseModel

SCALARS = {str: "VARCHAR", int: "BIGINT", float: "DOUBLE", bool: "BOOLEAN", date: "DATE"}


def duckdb_type(annotation) -> str:
    origin, args = get_origin(annotation), get_args(annotation)
    if origin in (Union, types.UnionType):
        non_null = [a for a in args if a is not type(None)]
        if len(non_null) == 1:
            return duckdb_type(non_null[0])
        return "JSON"
    if origin is Literal:
        return SCALARS[type(args[0])]
    if origin is tuple:
        return f"{duckdb_type(args[0])}[]"
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        fields = ", ".join(f'"{name}" {duckdb_type(f.annotation)}' for name, f in annotation.model_fields.items())
        return f"STRUCT({fields})"
    return SCALARS[annotation]


def to_duckdb_value(value):
    if isinstance(value, (tuple, list)):
        return [to_duckdb_value(v) for v in value]
    if isinstance(value, dict):
        return {k: to_duckdb_value(v) for k, v in value.items()}
    return value


def create_table(con: duckdb.DuckDBPyConnection, table: str, model: type[BaseModel]) -> None:
    columns = ",\n    ".join(f'"{name}" {duckdb_type(f.annotation)}' for name, f in model.model_fields.items())
    con.execute(f"CREATE OR REPLACE TABLE {table} (\n    {columns}\n)")
    for name, field in model.model_fields.items():
        if field.description:
            comment = field.description.replace("'", "''")
            con.execute(f"COMMENT ON COLUMN {table}.\"{name}\" IS '{comment}'")


def insert_rows(con: duckdb.DuckDBPyConnection, table: str, rows: list[BaseModel]) -> None:
    names = list(type(rows[0]).model_fields)
    placeholders = ", ".join("?" for _ in names)
    values = [[to_duckdb_value(row.model_dump()[n]) for n in names] for row in rows]
    con.executemany(f"INSERT INTO {table} VALUES ({placeholders})", values)
