"""Turning report figures into page data, checking it, and writing it.

    rich(text)                 the reports' paragraph mark-up (<b>, <br/>) → RichText: **bold** and line breaks
    clean(x)                   dates → ISO text, floats to 9 significant digits, NaN → None, tuples → lists
    check(value, schema_type)  raises SchemaError naming the first field that does not fit the schema
    write(page, relpath, schema_type, private=False)   checks the page and writes it under web/data/ (or data-private/)
    pages(label, writer, ...)  runs a page writer in a report run; a failure stops the run, naming the pages
"""
from __future__ import annotations

import datetime as dt
import html
import json
import math
import re
import typing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "web" / "data"
PRIVATE = ROOT / "web" / "data-private"
SCHEMA_VERSION = 1


# ------------------------------------------------------------------------------------------------- text
_BOLD = re.compile(r"<b>(.*?)</b>", re.S)
_BREAK = re.compile(r"<br\s*/?>", re.I)
_TAG = re.compile(r"<[^>]+>")


def rich(text: str | None) -> str:
    """'At <b>$12.50</b> &amp; more<br/>next' → 'At **$12.50** & more\\nnext'. Any other tag is dropped, its text
    kept. The app shows **…** in bold and keeps the line breaks; it never renders HTML from the data."""
    if not text:
        return ""
    text = _BREAK.sub("\n", str(text))
    text = _BOLD.sub(lambda m: f"**{m.group(1)}**", text)
    return html.unescape(_TAG.sub("", text)).strip()


# ------------------------------------------------------------------------------------------------- numbers
def clean(x):
    """JSON-ready: dates as ISO text, floats compacted (far finer than anything shown), NaN and infinity as None."""
    if isinstance(x, bool) or x is None or isinstance(x, (int, str)):
        return x
    if isinstance(x, float):
        return None if math.isnan(x) or math.isinf(x) else float(f"{x:.9g}")
    if isinstance(x, (dt.date, dt.datetime)):
        return x.isoformat()
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if hasattr(x, "item"):   # numpy scalars
        return clean(x.item())
    raise TypeError(f"cannot write {type(x).__name__} to page data")


# ------------------------------------------------------------------------------------------------- schema check
class SchemaError(ValueError):
    pass


def _is_typeddict(t) -> bool:
    return isinstance(t, type) and issubclass(t, dict) and hasattr(t, "__annotations__")


def check(value, t, where: str = "page") -> None:
    """Does `value` fit type `t` (a TypedDict, List[...], Dict[str, ...], Optional, Union, Literal, Any or a plain
    type)? A TypedDict must have exactly its keys – no missing and no extra ones – so the schema stays the whole truth."""
    t = getattr(t, "__supertype__", t)   # NewType (RichText) → its base type
    origin, args = typing.get_origin(t), typing.get_args(t)
    if t is typing.Any:
        return
    if origin is typing.Union:
        errors = []
        for option in args:
            try:
                return check(value, option, where)
            except SchemaError as e:
                errors.append(str(e))
        raise SchemaError(f"{where}: {value!r:.60} fits none of {t}")
    if origin is typing.Literal:
        if value not in args:
            raise SchemaError(f"{where}: {value!r} is not one of {args}")
        return
    if t is type(None):
        if value is not None:
            raise SchemaError(f"{where}: expected null, got {value!r:.60}")
        return
    if origin is list:
        if not isinstance(value, list):
            raise SchemaError(f"{where}: expected a list, got {type(value).__name__}")
        for i, v in enumerate(value):
            check(v, args[0], f"{where}[{i}]")
        return
    if origin is dict:
        if not isinstance(value, dict):
            raise SchemaError(f"{where}: expected an object, got {type(value).__name__}")
        for k, v in value.items():
            check(v, args[1], f"{where}.{k}")
        return
    if _is_typeddict(t):
        if not isinstance(value, dict):
            raise SchemaError(f"{where}: expected {t.__name__}, got {type(value).__name__}")
        fields = typing.get_type_hints(t)
        missing, extra = set(fields) - set(value), set(value) - set(fields)
        if missing or extra:
            raise SchemaError(f"{where} ({t.__name__}): missing {sorted(missing)}, extra {sorted(extra)}")
        for k, ft in fields.items():
            check(value[k], ft, f"{where}.{k}")
        return
    if t is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SchemaError(f"{where}: expected a number, got {value!r:.60}")
        return
    if t is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise SchemaError(f"{where}: expected a whole number, got {value!r:.60}")
        return
    if not isinstance(value, t):
        raise SchemaError(f"{where}: expected {t.__name__}, got {type(value).__name__}")


# ------------------------------------------------------------------------------------------------- writing
def write(page: dict, relpath: str, schema_type, private: bool = False, root: Path | None = None) -> Path:
    """Cleans and checks `page`, then writes it to web/data/<relpath> (web/data-private/ if private). Indented one
    space and in schema order, so a run's changes read as a short diff."""
    data = clean(page)
    check(data, schema_type, relpath)
    path = (root or (PRIVATE if private else PUBLIC)) / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def replace_folder(relpath: str, private: bool = False, root: Path | None = None) -> Path:
    """Empties web/data/<relpath>/ before a list's company files are written, so companies that left go too."""
    folder = (root or (PRIVATE if private else PUBLIC)) / relpath
    if folder.exists():
        for f in folder.glob("*.json"):
            f.unlink()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def pages(label: str, fn, *args, **kwargs) -> list:
    """Runs a page writer during a report run and returns the files it wrote. The page data is what the site shows,
    so a failure stops the run, with `label` saying which pages."""
    try:
        result = fn(*args, **kwargs)
    except Exception as e:
        raise RuntimeError(f"site data – {label}: not written ({type(e).__name__}: {e})") from e
    return result if isinstance(result, list) else [result]
