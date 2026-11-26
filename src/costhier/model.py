"""Hierarchy model: org > bu > product > account (leaf). Shared pools live under a BU."""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Optional

KIND_ORDER = {"org": 0, "bu": 1, "product": 2, "account": 3}


@dataclass
class Node:
    id: str
    name: str
    kind: str
    owner: str = ""
    cost_center: str = ""
    attrs: dict = field(default_factory=dict)
    children: list["Node"] = field(default_factory=list)
    parent: Optional["Node"] = field(default=None, repr=False)

    def walk(self) -> Iterator["Node"]:
        yield self
        for c in self.children:
            yield from c.walk()

    def ancestors(self) -> Iterator["Node"]:
        n = self.parent
        while n is not None:
            yield n
            n = n.parent

    def depth(self) -> int:
        return sum(1 for _ in self.ancestors())

    def bu(self) -> Optional["Node"]:
        for n in [self, *self.ancestors()]:
            if n.kind == "bu":
                return n
        return None

    @property
    def is_pool(self) -> bool:
        return "pool" in self.attrs


def from_dict(d: dict, parent: Optional[Node] = None) -> Node:
    node = Node(
        id=d["id"], name=d.get("name", d["id"]), kind=d["kind"],
        owner=d.get("owner", ""), cost_center=d.get("cost_center", ""),
        attrs=dict(d.get("attrs", {})), parent=parent,
    )
    node.children = [from_dict(c, node) for c in d.get("children", [])]
    return node


def load(path: str | Path) -> Node:
    return from_dict(json.loads(Path(path).read_text()))


def account_index(root: Node) -> dict[tuple[str, str], Node]:
    """(cloud, account_id) -> leaf node. First registration wins; duplicates are a validation error."""
    out: dict[tuple[str, str], Node] = {}
    for n in root.walk():
        if n.kind == "account":
            out.setdefault((n.attrs.get("cloud", ""), n.attrs.get("account_id", "")), n)
    return out
