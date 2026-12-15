# SPDX-License-Identifier: MIT
"""Admission for a complete BETTY line before writing any scene registers.

Slots are stable logical IDs (0..5), not cable positions. Every external
connection that can return audio must be declared, including host monitoring.
Only a dedicated, isolated delay tank may feed itself. It is outside the live
matrix. No assumption is made about undeclared analog or application wiring.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite

from fixed_point.fabric import UNITY, compile_graph

ROWS = ("Main L", "Main R", *(f"FLEX {i + 1}" for i in range(12)))


@dataclass(frozen=True)
class Wire:
    source: str
    destination: str
    gain: float = 1
    delay_samples: int = 0


def validate_paths(connections, *, roots=None, _blended=frozenset()):
    """Bound worst-case coherent peaks, and propagate endpoint ownership."""
    inbound = {}
    roots = {} if roots is None else roots
    feedback = {}
    for wire in connections:
        a, b, g = wire.source, wire.destination, wire.gain
        if not a or not b or not isfinite(g) or abs(g) > 4:
            raise ValueError("invalid path")
        if wire.delay_samples:
            if (
                type(wire.delay_samples) is not int
                or wire.delay_samples < 1
                or a != b
                or not b.startswith("delay/")
                or b in feedback
                or abs(g) >= 1
            ):
                raise ValueError("unbounded or undeclared feedback")
            feedback[b] = abs(Fraction(g))
        elif g:
            inbound.setdefault(b, []).append((a, abs(Fraction(g))))
    if feedback.keys() - inbound.keys():
        raise ValueError("unconnected delay")
    complete = {}
    visiting = set()

    def walk(node):
        if node in visiting:
            raise ValueError("feedback")
        if node in complete:
            return complete[node]
        visiting.add(node)
        level = Fraction(0)
        origins = set()
        if node not in inbound:
            level = Fraction(1)
        if node in roots:
            origins.add(roots[node])
        for source, weight in inbound.get(node, []):
            magnitude, owners = walk(source)
            # A physical output interpolates the two complete row results.
            # Earlier rows used inside a pass are private to that bank.
            if node in _blended:
                level = max(level, weight * magnitude)
            else:
                level += weight * magnitude
            origins.update(owners)
        level /= 1 - feedback.get(node, 0)
        if level >= 16:
            raise ValueError("internal headroom exceeded")
        if node.startswith("out/") and node not in _blended and len(origins) > 1:
            raise ValueError("choose one computer playback path per output")
        visiting.remove(node)
        complete[node] = (level, origins)
        return complete[node]

    for node in inbound:
        walk(node)
    return complete


# Flight sweep at 125 MHz with the grant sent at phase 472. Each record
# must still be reconstructed as contiguous bytes at the receiver.
WINDOWS = (("audio", 325, 134), ("grant", 20, 147))


def link_margins(rate, capacity, coding=1, framing=0, grant_framing=None, adapter_ns=0):
    """Return conservative residual ns by record, relative to the tested RTL.

    The capacity is per segment per direction. Charge ALL gaps/padding in
    framing, and worst additional per-direction latency and guard in adapter_ns.
    A nonnegative balance is necessary but cannot qualify a physical link.
    """
    if grant_framing is None:
        grant_framing = framing
    if (
        rate not in (48000, 96000, 192000)
        or any(type(x) is not int or x < 0 for x in (framing, grant_framing))
        or not isfinite(coding)
        or coding < 1
        or not isfinite(capacity)
        or capacity <= 0
        or not isfinite(adapter_ns)
        or adapter_ns < 0
    ):
        raise ValueError("invalid profile")
    bits = 8 * Fraction(str(coding)) / Fraction(str(capacity))
    pads = (framing, grant_framing)
    period_cost = sum(
        (size + extra) * bits for (_, size, _), extra in zip(WINDOWS, pads, strict=True)
    )
    if period_cost * rate > 1:
        raise ValueError("link bandwidth exceeded")
    remaining = {}
    for (name, size, clocks), extra in zip(WINDOWS, pads, strict=True):
        slot_ns = (size + extra) * bits * 1_000_000_000
        extra_ns = max(0, slot_ns - size * 8)
        remaining[name] = 8 * clocks - extra_ns - Fraction(str(adapter_ns))
    return remaining


def _check_external(wires, masks, inputs, outputs):
    """Match each declared cable to the actual direction and spelling of its pins."""
    # The PC sees fixed-width captures. Inactive lanes still have valid names.
    sources = {f"capture/{i}" for i in range(12)}
    sources.update(f"record/{i}" for i in range(72))
    sources.update(f"out/{u}/{row}" for u in masks for row in ROWS[:2])
    sources.update(f"out/{i // 12}/{ROWS[2 + i % 12]}" for i in outputs)
    sinks = {f"adc/{i}" for i in inputs}
    sinks.update(f"usb/{i}" for i in range(12))
    sinks.update(f"net/{i}" for i in range(72))

    def check(name, valid):
        if type(name) is str and name and name == name.strip() and name.isprintable():
            if name in valid:
                return
            # Simple names represent external equipment. Keep structured
            # addresses closed so typos cannot create imaginary mixer pins.
            prefix, slash, label = name.partition("/")
            if not slash and not name.startswith("@"):
                return
            if (
                prefix in ("delay", "fx")
                and label.strip() == label
                and label
                and "/" not in label
            ):
                return
        raise ValueError(f"invalid external endpoint {name!r}")

    for wire in wires:
        if type(wire) is not Wire:
            raise ValueError("expected an external Wire")
        check(wire.source, sources)
        check(wire.destination, sinks)


def compile_line(
    masks,
    gateway,
    scenes,
    *,
    returns=(),
    extra=(),
    rate=96000,
    capacity=1_000_000_000,
    coding=1,
    framing=0,
    grant_framing=None,
    adapter_ns=0,
    previous=None,
):
    """Compile the 14-row integrated profile, plus declared external edges.

    Link costs are per direction, per segment. framing is extra bytes per
    record (two records/tick). Override grant_framing for a padded grant.
    coding includes any physical encoding factor. adapter_ns includes the
    worst adapter, propagation, alignment, validation delay and guard.
    Supply the previous scene for a live fade, keeping physical topology,
    ownership, FLEX directions and all external connections fixed.
    """
    if (
        not 1 <= len(masks) <= 6
        or masks.keys() != scenes.keys()
        or any(type(u) is not int for u in scenes)
        or type(gateway) is not int
        or gateway not in masks
    ):
        raise ValueError("unknown gateway or incomplete membership")
    if any(
        type(k) is not int
        or k not in range(6)
        or type(m) is not int
        or m not in range(4096)
        for k, m in masks.items()
    ):
        raise ValueError("invalid logical block")
    if type(rate) is not int:
        raise ValueError("invalid profile")
    if len(masks) > 1:
        margins = link_margins(
            rate, capacity, coding, framing, grant_framing, adapter_ns
        )
        for record, remaining in margins.items():
            if remaining < 0:
                raise ValueError("link " + record + " deadline exceeded")
    elif rate not in (48000, 96000, 192000):
        raise ValueError("invalid profile")
    ins = {12 * u + i for u, m in masks.items() for i in range(12) if m >> i & 1}
    outs = {12 * u + i for u, m in masks.items() for i in range(12) if not (m >> i & 1)}
    returns = tuple(returns)
    if len(masks) == 1 and returns:
        raise ValueError("no standalone LINK return")
    if (
        any(type(i) is not int for i in returns)
        or len(set(returns)) != len(returns)
        or not set(returns) <= outs
    ):
        raise ValueError("conflicting return")
    edges = list(extra)
    _check_external(edges, masks, ins, outs)
    prior = None
    blended = set()
    if previous is not None:
        prior, _ = compile_line(
            masks,
            gateway,
            previous,
            returns=returns,
            extra=edges,
            rate=rate,
            capacity=capacity,
            coding=coding,
            framing=framing,
            grant_framing=grant_framing,
            adapter_ns=adapter_ns,
        )
    graphs = {}
    roots = {f"net/{i}": "network" for i in range(72)}
    roots.update({f"usb/{i}": "usb" for i in range(12)})
    for i in ins:
        # Socket identities persist when a box leaves a line. BP1 standalone
        # capture always puts the local twelve in wire block zero.
        position = i if len(masks) > 1 else i % 12
        edges.append(Wire(f"adc/{i}", f"record/{position}"))
        if i // 12 == gateway:
            edges.append(Wire(f"adc/{i}", f"capture/{i % 12}"))
    for i in returns:
        edges.append(Wire(f"net/{i}", f"record/{i}"))
    for u, scene in scenes.items():
        if set(scene) != set(ROWS):
            raise ValueError("need Main and twelve FLEX rows")
        local = {i % 12 for i in ins if i // 12 == u}
        sources = {i: f"adc/{12 * u + i}" for i in local}
        sources.update({12 + i: f"processed/{12 * u + i}" for i in local})
        for i in local:
            edges.append(Wire(sources[i], sources[12 + i]))
        if u == gateway:
            sources.update({24 + i: f"usb/{i}" for i in range(12)})
            sources.update({108 + i: f"net/{i}" for i in range(72)})
        if len(masks) > 1:
            sources.update({36 + i: f"record/{i}" for i in ins | set(returns)})
        ordered = {name: scene[name] for name in ROWS}
        graph = compile_graph(ordered, available=sources, budget=184)
        if graph.names != ROWS:
            raise ValueError("forward bus dependency")
        banks = [graph] if prior is None else [prior[u], graph]
        for b, plan in enumerate(banks):
            for j, row in enumerate(plan.rows):
                physical = f"out/{u}/{ROWS[j]}"
                if prior is None:
                    sink = physical
                else:
                    sink = f"@bank/{b}/{physical}"
                    edges.append(Wire(sink, physical))
                    blended.add(physical)
                sources[192 + j] = sink
                for src, k in row:
                    if k:
                        edges.append(Wire(sources[src], sink, k / UNITY))
        graphs[u] = graph
    levels = validate_paths(edges, roots=roots, _blended=blended)
    if prior is not None:
        # Playback handover is legal across a fade, never within one row.
        # Check both passes so a blend cannot conceal simultaneous
        # USB and NETWORK inside either preset.
        for node, (_, sources_seen) in levels.items():
            if node.startswith("@bank/") and len(sources_seen) > 1:
                raise ValueError("choose one computer playback path per output")
    # Waveforms can exceed full-scale at the final conversion. Keep this
    # visible to the caller without banning legitimate mixes of many inputs.
    return graphs, {
        p: float(level)
        for p, (level, _) in levels.items()
        if p.startswith("out/") and level > 1
    }
