# SPDX-License-Identifier: MIT
"""Board-specific decisions for TraceForge's schematic planner and note register."""


def prepare(board):
    def title(ref, text):
        next(d for d in board.parts if d["reference"] == ref)["title"] = text

    def note(ref, text, kind="design", detail=None):
        item = dict(ref=ref, kind=kind, text=text)
        if detail:
            item["detail"] = detail
        board.notes.append(item)

    if board.code == "MAIN":
        main_notes(board, note, title)
    elif board.code in ("TOP", "BOT"):
        top = board.code == "TOP"
        wire, other, letter = ("W01", "J101", "L") if top else ("W02", "J102", "R")
        first = 1 if top else 7
        board.notes.clear()
        board.policy["maxPaper"] = "A4"
        for i in range(6):
            ref = f"J{i+1}"
            title(ref, f"FLEX {i+first:02} / {wire}.{6*i+1}-{6*i+6}")
            note(ref, "XLR 1 and G to shell.")
            note(ref, "Sleeve to audio GND.")
        title("J7", f"MAIN {letter} / {wire}.37-40")
        note("J7", "Balanced left output." if top else "Balanced right output.")
        title("J8", f"{wire} / MAIN {other}")
        note("J8", f"Six groups of six plus MAIN {letter}.")
        note("J8", "1 to J101.40. No twist." if top else "1 to J102.1. Mate below.", "pcb")
    elif board.code == "HP":
        board.notes.clear()
        board.policy["maxPaper"] = "A4"
        title("J1", "PHONES / stereo TRS")
        title("J2", "W03 / MAIN J103")
        note("J1", "Tip L, ring R, sleeve return.")
        note("J1", "Leave switches open.")
        note("J2", "Pin 2 returns to MAIN.")
        note("J2", "Mate before fitting nut.", "pcb")
    elif board.code == "USB":
        board.notes.clear()
        board.policy["maxPaper"] = "A4"
        title("RV1", "LEVEL / 10k linear")
        title("J3", "W04 / MAIN J104")
        title("J1", "USB-C / USB 2.0")
        title("J2", "W08 / MAIN J108")
        note("RV1", "Wiper feeds MAIN ADC.")
        note("RV1", "Mount under board.", "pcb")
        note("J3", "Pin 1 is LEVEL_LOW.")
        note("J1", "USB 2.0 data only.")
        note("J1", "Shell to chassis.", "pcb")
        note("J2", "CC1 and CC2 to MAIN.")
        note("J2", "Keep D+ and D- paired.", "pcb")
    elif board.code == "NET":
        board.notes.clear()
        board.policy.update(maxPaper="A4", sheets="single")
        title("J1", "NETWORK / etherCON")
        title("J2", "W05 / MAIN J105")
        note("J1", "Pin SH represents G.")
        note("J1", "Check flange bond.", "pcb")
        note("J2", "1-2, 3-6, 4-5, 7-8.")
        note("J2", "Preserve all four pairs.", "pcb")
        jack = next(d for d in board.parts if d["reference"] == "J1")
        jack["fields"]["Footprint"] = "BETTY:NE8FBH-M-Gb"
        jack["fields"]["Pad review"] = "SH maps to contact G. Bonding remains open."
        for pin in jack["pins"]:
            pin["side"] = "right"
        board.parts.reverse()


def main_notes(board, note, title):
    for part in board.parts:
        fields = part["fields"]
        fp = {
            "ESP32-C5-MINI-1U-N4": "BETTY:ESP32-C5-MINI-1U",
            "LMK03328RHSR": "BETTY:LMK03328_RHS",
            "TMUX7412FRRPR": "BETTY:TMUX7412F_RRP",
            "CS5308P-DN": "Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.6x4.6mm",
            "CS4308P-DN": "Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.3x4.3mm",
        }.get(fields["MPN"])
        if fp:
            fields["Footprint"] = fp
    for jack in (d for d in board.parts if d["reference"] in ("J106","J107")):
        jack["fields"]["Footprint"] = "BETTY:NE8FDH-M-Gb"
        jack["fields"]["Pad review"] = "SH maps to contact G. Bonding remains open."
    pages = {
        "Cooling_Detail":"Power bay / fan and temperature",
        "Control_1":"STM32 / supervisor, SAI and USB",
        "Control_2":"USB-C / CC detection and PD",
        "Control_3":"LEVEL / knob to ADC",
        "Control_4":"Radio / SDIO and reset",
        "ControlFilters_Detail":"Control / I2C bias",
        "Headphones_1":"DAC1 / house and private cue buffers",
        "Headphones_2":"Output / house mute and private phones",
        "Inhibit_1":"Permit / rail checks and mute",
        "Inhibit_2":"Inhibit / faults and watchdog",
        "Timing_1":"Master / clock synthesis",
        "Timing_2":"SAI / frame division",
        "PointOfLoad_1":"Logic / core and I/O rails",
        "PointOfLoad_2":"PHY and analog / local rails",
        "Bias_Detail":"Logic / default states",
        "Translation_1":"SAI and control / 3V3 to 1V8",
        "Translation_2":"Codecs / SPI and clocks",
        "Front_L_Cable":"W01 / TOP upper row",
        "Front_R_Cable":"W02 / BOT lower row",
        "Boot_Detail":"Boot / flash, JTAG and SWD",
        "Supplies_Detail":"DC input / primary conversion",
        "Fabric_Detail":"Artix-7 / audio and link fabric",
        "Network_Detail":"Network / front PHY",
        "Link_A_Detail":"Link A / rear PHY",
        "Link_B_Detail":"Link B / rear PHY",
        "Capture0":"ADC0 / FLEX 01 to 08",
        "Capture1":"ADC1 / FLEX 09 to 12",
        "Playback0":"DAC0 / FLEX 01 to 08",
        "Playback1":"DAC1 / FLEX 09-12, Main and cue",
    }
    for page in board.data["sheets"]:
        if page["id"] in pages:
            page["title"] = pages[page["id"]]
    messages = {
        "J101":"TOP J8.1 to pin 40. No twist.",
        "J102":"BOT J8.1 to pin 1. Mate below at BOT.",
        "J103":"Return to star via 0R.",
        "J104":"Wiper on contact 2.",
        "J105":"Pairs 12, 36, 45, 78. G via 9.",
        "J108":"W08 from USB. Keep D pair short.",
    }
    for entry in board.notes:
        if entry["ref"] in messages:
            entry["text"] = messages[entry["ref"]]
            entry.pop("source", None)
    for n in range(1,13):
        ref = 100+n*10
        title("U"+str(ref+5), f"F{n:02} DAC driver")
        for j, msg in enumerate((
            "Select XLR or TRS. Never both.",
            "Receive or drive. Break first.",
            "Disable forces switches off.",
            "Serial gain and switch requests.",
            "300R feedback senses past 10R.",
            "1K2 and 620p close each loop.",
        )):
            note(f"U{ref+j}",msg)
        for j in (4,5):
            note(f"U{ref+j}", "Bypass pins 8 and 4 locally.", "pcb")
    for ref, msg in {
        "U10":"SAI data. Two lanes each way.",
        "U11":"SPI commands and readback.",
        "U12":"IRQ, ready and heartbeat.",
        "U13":"Converter serial interface.",
        "U14":"One select per converter.",
        "U15":"Translate audio timing.",
        "U30":"FLEX 01 to 08 into ADC_SD0.",
        "U31":"FLEX 09 to 12 into ADC_SD1.",
        "U32":"First eight line drivers.",
        "U33":"OUT5/6 house. OUT7/8 cue.",
        "U41":"Count low four clock bits.",
        "U42":"Upper four bits. Divide by 256.",
        "U43":"Match clock logic levels.",
        "U70":"All local rails must be valid.",
        "U71":"Combine permits before unmute.",
        "U73":"Set active levels at reset.",
        "U74":"Force mute during a fault.",
        "U75":"Check service pulse window.",
        "U76":"Enable one PGA return at a time.",
        "U240":"Main L from U33 OUT5.",
        "U241":"Main R from U33 OUT6.",
        "J201":"Program U1 at 1V8.",
        "J202":"Debug U2 at 3V3.",
    }.items():
        note(ref,msg)
