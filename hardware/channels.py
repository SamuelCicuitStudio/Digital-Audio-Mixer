# SPDX-License-Identifier: MIT
"""Review hierarchy for the lowered Studio circuit. Each instance owns its pad names."""
from collections import Counter


def organize(tree):
    # Keep the physical references, flags, pin roles and signed net graph intact.
    # Studio's frame planner places the same signal chain for each channel.
    before = {p["id"]: p["blocks"] for p in tree["sheets"]}
    pages = []
    taken = set()

    def join(key, title, *sources, banks=(), order=None):
        ids = [b for s in sources for b in before[s]]
        assert not taken.intersection(sources)
        taken.update(sources)
        page = dict(id=key, title=title, blocks=order or ids, ordered=True)
        assert Counter(page["blocks"]) == Counter(ids)
        if banks:
            page["channelBanks"] = [dict(title=t, blocks=refs) for t, refs in banks]
        pages.append(page)

    for row, start, lead, bank in (("L", 1, "W01", "0"), ("R", 7, "W02", "1")):
        harness = "Front_" + row + "_Cable"
        join(harness, f"{lead} / FLEX {start:02}-{start+5:02} sockets and AUX selection",
             harness, "AuxRow"+row)
        for i in range(start, start+6):
            ch = f"{i:02}"
            flex, aux = "Flex"+ch, "Aux"+ch
            socket, direction, gain, gate = before[flex]
            assert socket == f"U{100+10*i}" and gain == f"U{103+10*i}"
            join(flex, f"FLEX {ch} / XLR feed, source selection and gain",
                 "Feed"+ch, flex, banks=[
                     ("Source and preamp", [socket, gain]),
                     ("Direction and inhibit", [direction, gate])])
            filt = "Filter"+ch
            join(aux, f"AUX {ch} / converter filters, line drive and dual mono",
                 filt, aux, banks=[("Capture and playback", before[filt])])
        join("Codec"+bank, "Bank "+bank+" / "+("FLEX 01-08" if row=="L" else "FLEX 09-12, Main and cue"),
             "Capture"+bank, "Playback"+bank)

    join("Headphones_1", "DAC1 / Main and private cue reconstruction", "Headphones_1",
         banks=[("House to U242", ["U240","U241"]), ("Cue to U243", ["U244","U245"])],
         order=["U240","U241","U244","U245"])

    # W09 enters the steering stage before the local switching converters.
    # J109 supplies AC_24V, never mains. D14 and U86 remain on assembly hold.
    join("PortPower_Detail", "USB PD and W09 / shared DC to digital, audio and P48",
         "PortPower_Detail", "Supplies_Detail",
         banks=[("Common loads / either qualified input", ["U60","U61"])],
         order=["U86","U60","U61"])
    join("Rails", "Local regulators / compare setpoints, returns and power good",
         "PointOfLoad_1", "PointOfLoad_2", banks=[
             ("FPGA core and I/O", ["U62","U63"]),
             ("3.3 V digital and analog", ["U64","U67"]),
             ("PHY core and 2.5 V", ["U65","U66"])],
         order=["U62","U63","U64","U67","U65","U66"])
    join("Phantom", "P48 / shared DC, bus protection and 12 mic requests", "Phantom", "MicCutoff_Detail")
    for page in tree["sheets"]:
        if page["id"] not in taken:
            pages.append(page)
    assert Counter(b for p in pages for b in p["blocks"]) == Counter(b["id"] for b in tree["blocks"])
    tree["sheets"] = pages

