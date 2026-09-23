import json
import types
from datetime import date
from typing import Literal, Union, get_args, get_origin

import duckdb
from pydantic import BaseModel

SCALARS = {str: "VARCHAR", int: "BIGINT", float: "DOUBLE", bool: "BOOLEAN", date: "DATE"}


def non_null(annotation) -> list:
    return [a for a in get_args(annotation) if a is not type(None)]


def duckdb_type(annotation) -> str:
    origin, args = get_origin(annotation), get_args(annotation)
    if origin in (Union, types.UnionType):
        options = non_null(annotation)
        return duckdb_type(options[0]) if len(options) == 1 else "JSON"
    if origin is Literal:
        return SCALARS[type(args[0])]
    if origin is tuple:
        return f"{duckdb_type(args[0])}[]"
    if origin is dict:
        return f"MAP({duckdb_type(args[0])}, {duckdb_type(args[1])})"
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        fields = ", ".join(f'"{name}" {duckdb_type(f.annotation)}' for name, f in annotation.model_fields.items())
        return f"STRUCT({fields})"
    return SCALARS[annotation]


def to_duckdb_value(value, annotation):
    if value is None:
        return None
    if duckdb_type(annotation) == "JSON":
        return json.dumps(list(value) if isinstance(value, tuple) else value, ensure_ascii=False)
    if get_origin(annotation) in (Union, types.UnionType):
        return to_duckdb_value(value, non_null(annotation)[0])
    if get_origin(annotation) is tuple:
        return [to_duckdb_value(v, get_args(annotation)[0]) for v in value]
    if get_origin(annotation) is dict:
        return {k: to_duckdb_value(v, get_args(annotation)[1]) for k, v in value.items()}
    if isinstance(value, BaseModel):
        return {name: to_duckdb_value(getattr(value, name), f.annotation) for name, f in type(value).model_fields.items()}
    return value


def create_table(con: duckdb.DuckDBPyConnection, table: str, model: type[BaseModel]) -> None:
    columns = ",\n    ".join(f'"{name}" {duckdb_type(f.annotation)}' for name, f in model.model_fields.items())
    con.execute(f"CREATE OR REPLACE TABLE {table} (\n    {columns}\n)")
    for name, field in model.model_fields.items():
        if field.description:
            comment = field.description.replace("'", "''")
            con.execute(f"COMMENT ON COLUMN {table}.\"{name}\" IS '{comment}'")


def insert_rows(con: duckdb.DuckDBPyConnection, table: str, rows: list[BaseModel]) -> None:
    fields = type(rows[0]).model_fields
    placeholders = ", ".join("?" for _ in fields)
    values = [[to_duckdb_value(getattr(row, name), field.annotation) for name, field in fields.items()] for row in rows]
    con.executemany(f"INSERT INTO {table} VALUES ({placeholders})", values)
