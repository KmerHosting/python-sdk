"""The operation table of the KmerHosting API, generated from its OpenAPI document."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Operation:
    """One operation of the API. ``scope`` is ``None`` for public operations."""

    name: str
    id: str
    method: str
    path: str
    tag: str
    summary: str
    scope: Optional[str]
    write: bool
    public: bool
    params: Tuple[str, ...]
    query: Tuple[Dict[str, Any], ...]
    fields: Tuple[Dict[str, Any], ...]

    @property
    def spends_credit(self) -> bool:
        """Paid from the account credit: needs the ``orders:write`` scope."""
        return self.scope == "orders:write"


@lru_cache(maxsize=1)
def operations() -> Tuple[Operation, ...]:
    """Every operation, in the order of the OpenAPI document."""
    raw = resources.files(__package__).joinpath("operations.json").read_text(encoding="utf-8")
    return tuple(
        Operation(
            name=op["name"],
            id=op["id"],
            method=op["method"],
            path=op["path"],
            tag=op["tag"],
            summary=op["summary"],
            scope=op["scope"],
            write=op["write"],
            public=op["public"],
            params=tuple(op["params"]),
            query=tuple(op["query"]),
            fields=tuple(op["fields"]),
        )
        for op in json.loads(raw)
    )


def find_operation(name: str) -> Optional[Operation]:
    """The operation with this name or ``operationId``."""
    return next((op for op in operations() if op.name == name or op.id == name), None)


def operations_by_tag(tag: str) -> List[Operation]:
    """The operations of one tag (``Billing``, ``LXC``...), compared without case."""
    wanted = tag.lower()
    return [op for op in operations() if op.tag.lower() == wanted]
