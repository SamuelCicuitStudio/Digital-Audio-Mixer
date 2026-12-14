# SPDX-License-Identifier: MIT
"""Clocked optional storage contract. One beat is one 32-bit word.
Transaction addresses are bytes, a request carries a complete burst.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    client: int
    generation: int
    tag: int
    address: int
    words: int
    deadline: int
    payload: tuple | None = None

    @property
    def key(self):
        return (self.client, self.generation, self.tag)


@dataclass(frozen=True)
class Response:
    key: tuple
    error: str
    data: tuple


class History:
    """One held reply, one active burst, up to two outstanding tags/client.

    The caller retains refused requests. Responses stay valid until consumed.
    EDF, then rotating client priority. Never waits on the local dry path.
    """

    def __init__(self, clients=4, region=1 << 20):
        self.clients = clients
        self.region = region
        self.now = 0
        self.generation = 0
        self.reset()

    def reset(self):
        self.generation += 1
        self.initialized = False
        self.pending = []
        self.outstanding = set()
        self.store = {}
        self.response = None
        self.active = None
        self.turn = 0
        self.refresh_cycles = self.busy_cycles = self.held = self.stalls = 0

    def offer(self, r):
        if not self.initialized:
            self.stalls += 1
            return False
        if r.generation != self.generation or r.key in self.outstanding:
            raise ValueError("stale or duplicate")
        if (
            not 0 <= r.client < self.clients
            or not 1 <= r.words <= 16
            or r.address % 4
            or r.address < r.client * self.region
            or r.address + 4 * r.words > (r.client + 1) * self.region
        ):
            raise ValueError("allocation")
        if r.payload is not None and (
            len(r.payload) != r.words
            or any(type(w) is not int or not 0 <= w < 2**32 for w in r.payload)
        ):
            raise ValueError("burst length or data")
        if sum(k[0] == r.client for k in self.outstanding) >= 2:
            self.stalls += 1
            return False
        self.pending.append(r)
        self.outstanding.add(r.key)
        return True

    def step(self, ready=True, *, busy=False, read_error=False):
        self.now += 1
        delivered = None
        if self.response:
            if not ready:
                self.held += 1
                return None
            delivered = self.response
            self.outstanding.remove(delivered.key)
            self.response = None
        if self.now % 975 < 30:
            self.refresh_cycles += 1
            return delivered
        if busy or not self.initialized:
            self.busy_cycles += 1
            return delivered
        if self.active is None and self.pending:
            r = min(
                self.pending,
                key=lambda v: (v.deadline, (v.client - self.turn) % self.clients),
            )
            self.pending.remove(r)
            self.turn = (r.client + 1) % self.clients
            self.active = r
            self.left = 6 + (r.tag * 13 + r.client * 7) % 21 + r.words
        if self.active is not None:
            self.left -= 1
            if not self.left:
                r = self.active
                self.active = None
                data = ()
                error = ""
                if self.now >= r.deadline:
                    error = "deadline"
                elif r.payload is None:
                    if read_error:
                        error = "read"
                    else:
                        data = tuple(
                            self.store.get(r.address + 4 * i, 0) for i in range(r.words)
                        )
                else:
                    for i, w in enumerate(r.payload):
                        self.store[r.address + 4 * i] = w
                self.response = Response(r.key, error, data)
        return delivered


def optional(dry, request, response, now):
    if (
        not response
        or response.key != request.key
        or response.error
        or now >= request.deadline
        or len(response.data) != request.words
    ):
        return dry
    return response.data
