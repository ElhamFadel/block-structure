#!/usr/bin/env python3
"""
Array-based (list) toy blockchain with simple Proof-of-Work.

Implements:
- setBlock(data)       -> mines + appends a new block
- getBlock(key)        -> fetch by index (int) or hash (str)
- blocksExplorer()     -> iterable summaries of all blocks
- mineBlock(block)     -> mutate block.nonce/hash until meets difficulty
"""

from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any, List, Optional, Union, Iterable, Dict
import time, json, hashlib


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


@dataclass
class Block:
    index: int
    timestamp: float
    data: Any
    prev_hash: str
    nonce: int = 0
    hash: str = ""

    def header_bytes(self) -> bytes:
        """Serialize block header deterministically (no 'hash' itself)."""
        header = {
            "index": self.index,
            "timestamp": round(self.timestamp, 6),
            "data": self.data,
            "prev_hash": self.prev_hash,
            "nonce": self.nonce,
        }
        return canonical_json(header).encode()

    def compute_hash(self) -> str:
        return sha256(self.header_bytes())


class Blockchain:
    def __init__(self, difficulty: int = 4):
        """
        difficulty: number of leading zero hex chars required (toy PoW).
        """
        if difficulty < 1:
            raise ValueError("difficulty must be >= 1")
        self.difficulty = difficulty
        self.blocks: List[Block] = []  
        self._create_genesis()


    def setBlock(self, data: Any) -> Block:
        """
        Create, mine, and append a new block that contains 'data'.
        """
        prev_hash = self.blocks[-1].hash if self.blocks else "0" * 64
        b = Block(
            index=len(self.blocks),
            timestamp=time.time(),
            data=data,
            prev_hash=prev_hash,
            nonce=0,
            hash=""
        )
        self.mineBlock(b)
        self.blocks.append(b)
        return b

    def getBlock(self, key: Union[int, str]) -> Optional[Block]:
        """
        Get block by index (int) or by hash (str). Returns None if not found.
        """
        if isinstance(key, int):
            if 0 <= key < len(self.blocks):
                return self.blocks[key]
            return None
        if isinstance(key, str):
            for b in self.blocks:
                if b.hash == key:
                    return b
        return None

    def blocksExplorer(self) -> Iterable[Dict[str, Any]]:
        """
        Yield a lightweight summary per block (good for printing/JSON APIs).
        """
        for b in self.blocks:
            yield {
                "index": b.index,
                "timestamp": b.timestamp,
                "data": b.data,
                "prev_hash": b.prev_hash,
                "hash": b.hash,
                "nonce": b.nonce,
            }

    def mineBlock(self, block: Block) -> None:
        """
        Proof-of-Work: mutate block.nonce until hash starts with N zeros.
        """
        target_prefix = "0" * self.difficulty
        while True:
            h = block.compute_hash()
            if h.startswith(target_prefix):
                block.hash = h
                return
            block.nonce += 1

    def verify_chain(self) -> bool:
        """Basic integrity check over the whole array."""
        if not self.blocks:
            return False
        target_prefix = "0" * self.difficulty
        for i, b in enumerate(self.blocks):
            # hash correctness & difficulty
            if b.compute_hash() != b.hash or not b.hash.startswith(target_prefix):
                return False
            # linkage
            if i == 0:
                if b.prev_hash != "0" * 64 or b.index != 0:
                    return False
            else:
                prev = self.blocks[i - 1]
                if b.prev_hash != prev.hash or b.index != i:
                    return False
        return True

    def _create_genesis(self) -> None:
        """Index 0 'genesis' block with fixed data."""
        g = Block(
            index=0,
            timestamp=time.time(),
            data={"genesis": True, "note": "hello, world"},
            prev_hash="0" * 64,
        )
        self.mineBlock(g)
        self.blocks.append(g)


if __name__ == "__main__":
    chain = Blockchain(difficulty=4)

    # Add a few blocks
    chain.setBlock({"from": "alice", "to": "bob", "amount": 10})
    chain.setBlock({"from": "carol", "to": "alice", "amount": 3})
    chain.setBlock({"msg": "any JSON-serializable data works"})

    print("Chain ok?", chain.verify_chain())

    print("\nBlocks Explorer:")
    for info in chain.blocksExplorer():
        print(f"#{info['index']} {info['hash'][:16]}… prev={info['prev_hash'][:16]}… nonce={info['nonce']} data={info['data']}")

    # getBlock examples
    b1 = chain.getBlock(1)
    if b1:
        print("\ngetBlock(1):", b1.hash)

    by_hash = chain.getBlock(chain.blocks[-1].hash)
    if by_hash:
        print("getBlock(<last hash>): index", by_hash.index)
