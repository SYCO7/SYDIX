from dataclasses import dataclass
from typing import List


@dataclass
class MemoryEntry:
    topic: str
    bad_claim: str


class SessionMemory:
    def __init__(self):
        self.entries: List[MemoryEntry] = []

    def add(self, topic: str, bad_claim: str) -> None:
        self.entries.append(MemoryEntry(topic, bad_claim))

    def all(self) -> List[MemoryEntry]:
        return list(self.entries)
