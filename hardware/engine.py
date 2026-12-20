# SPDX-License-Identifier: MIT
"""MAIN board electrical intent. All numbers are physical contacts."""

from pathlib import Path
from collections import defaultdict
from studio.intent import lower


def populate(b, rows, profile, facts):
    domains = defaultdict(list)

    def section(key, *ids):
        domains[key].extend(ids)

    section("Front_L", "J101")
    section("Front_R", "J102")
    section("Headphones", "J103")
    section("Control", "J104", "J108")
    section("Network", "J105")
    section("Link_A", "J106")
    section("Link_B", "J107")
    section("Supplies", "J109")
    pins = rows("fpga/contracts/physical-pins.csv")
    gpio = {r["ball"]: r["net"] for r in pins if r["net"] != "NC"}
    # Respond only to the physical pin map. In particular E22 is held in reserve.
    key = "XC7A200T-FBG484"
    power = {
        "GND": "GND",
        "GNDADC": "GND",
        "VCCO": "1V8",
        "VCCINT": "1V0",
        "VCCAUX": "1V8",
        "VCCBRAM": "1V0",
        "CFGBVS": "GND",
        "VCCADC": "1V8",
        "VCCBATT": "GND",
        "VREFN": "GND",
        "VREFP": "GND",
        "VN": "GND",
        "VP": "GND",
        "M0": "1V8",
        "M1": "GND",
        "M2": "GND",
    }
    cfg = {"TDI", "TDO", "TCK", "TMS", "CCLK", "DONE", "PROGRAM_B", "INIT_B"}

    def fpga(p):
        name = p["name"].removesuffix("_0")
        return gpio.get(p["number"], "CFG_" + name if name in cfg else power.get(name.split("_")[0]))

    balls = {p["number"]: fpga(p) for p in profile(key)["pins"]}
    assert len(balls) == 484 and all(balls[r["ball"]] == gpio.get(r["ball"]) for r in pins)
    chip = b.stock(
        "U1",
        "Audio fabric",
        key,
        balls,
        facts(
            "AMD",
            "XC7A200T-2FBG484I",
            "https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout",
            "Package_BGA:Xilinx_FBG484",
        ),
    )
    for p in chip["pins"]:
        # UG475 pin definitions for dedicated mode straps, voltage select,
        # analog inputs and references. Preserve the physical library pad IDs.
        if p[1] in {"M0_0", "M1_0", "M2_0", "CFGBVS_0", "VP_0", "VN_0", "VREFP_0", "VREFN_0"}:
            p[3] = "input"
        if p[2] in gpio.values() or (p[2] or "").startswith("CFG_"):
            group = p[2].split("_")[0]
            p.append(
                group
                if group in {"NET", "LA", "LB", "SUP", "CFG", "USB", "ADC", "DAC", "DIAG", "RAM"}
                else "Monitoring"
            )
    section("Fabric", "U1")
    b.note(
        "U1", "1.8 V I/O. E22 held. Check unused transceivers and boot straps.", "FPGA physical map", "design"
    )
    # ST package and peripheral choices in the interconnect guide.
    ctrl = rows("fpga/contracts/controller-pins.csv")

    def local(n):
        return (
            "MCU_" + n
            if n.startswith(("SUP_", "USB_", "CODEC_", "ADC0_", "DAC0_", "ADC1_", "DAC1_"))
            or n in ("CTRL_READY", "HOST_ALIVE")
            else n
        )

    mc = {r["ball"]: local(r["net"]) for r in ctrl}
    sd = "SD_D1 SD_D0 SD_CK SD_CMD SD_D3 SD_D2".split()
    for ball, signal in zip("E14 D15 D12 A14 B15 B14".split(), sd):
        mc[ball] = signal
    for ball, signal in zip(
        "E1 F5 M12 M6 F4 P14 E2 N13".split(), "REC0 REC1 PLAY0 PLAY1 BCLK BCLK FS FS".split()
    ):
        mc[ball] = "MCU_USB_" + signal
    mc.update(A9="USB_DP", B9="USB_DM", N7="MCU_WDI", M1="LEVEL_ADC", E12="SWDIO", D13="SWCLK")
    from update_storage import PADS, populate as updates
    assert not set(PADS).intersection(mc)
    mc.update(PADS)
    import cooling
    assert all(mc[ball]==net for ball,net in cooling.PADS.items())
    key = "STM32H7S3L8Hx"
    mcu = {}
    for p in profile(key)["pins"]:
        f = p["name"]
        ball = p["number"]
        if f.startswith("VSS") or f in ("BOOT0", "VREFM", "VFBSMPS"):
            net = "GND"
        elif f.startswith("VCAP"):
            net = "VCAP"
        elif f == "VDDA" or f == "VREFP":
            net = "3V3_A"
        elif f.startswith("VDD") or f == "VBAT":
            net = "3V3"
        elif f == "DVDD":
            net = "VCAP"
        elif f == "NRST":
            net = "MCU_NRST"
        else:
            net = mc.get(ball)
        mcu[ball] = net
    assert len(mcu) == 225 and all(mcu[ball] == s for ball, s in mc.items())
    chip = b.stock(
        "U2", "Supervisor and USB", key, mcu, {"Manufacturer": "STMicroelectronics", "MPN": "STM32H7S3L8H6"}
    )
    for p in chip["pins"]:
        # AN5935 table 4 ties all VCAP pins to one regulator output. VCAP1
        # represents the single LDO driver and the other balls share that node.
        if p[2] == "VCAP" and p[1] != "VCAP1":
            p[3] = "passive"
        # The library importer splits combined JTAG/SWD names at a slash.
        # Keep the port name intact. The connected net gives the SWD role.
        if p[2] in ("SWCLK", "SWDIO"):
            p[1] = {"SWCLK": "PA14", "SWDIO": "PA13"}[p[2]]
        if p[2] in mc.values():
            p.append(p[2].removeprefix("MCU_").split("_")[0])
    section("Control", "U2")
    b.note(
        "U2",
        "LDO proposal. Check SMPS pins, DVDD and reset. Start with internal flash.",
        "ST AN5935",
        "design",
    )

    def ic(ref, title, fields, names, nets, **opt):
        names = names.split()
        if isinstance(nets, str):
            nets = nets.split()
        assert len(names) == len(nets), (ref, len(names), len(nets))
        pins = [
            [str(i), label, n if n != "-" else None, "passive"]
            for i, (label, n) in enumerate(zip(names, nets), 1)
        ]
        return b.part(ref, title, fields, pins, **opt)

    def ti(code, data, land=""):
        return facts("Texas Instruments", code, "https://www.ti.com/lit/ds/symlink/" + data + ".pdf", land)

    esp = facts(
        "Espressif",
        "ESP32-C5-MINI-1U-N4",
        "https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf",
    )
    ic(
        "U3",
        "Wireless control",
        esp,
        "GND GND 3V3 IO28 NC IO2 IO3 IO4 IO5 IO6 NC NC NC NC NC IO0 IO1 NC "
        "IO7 IO8 IO9 IO10 IO13 IO14 NC IO15 NC NC NC NC IO23 IO24 IO25 IO26 IO27 "
        "NC NC NC TX0 RX0 NC GND GND NC EN GND GND GND ANT2 " + "GND " * 16,
        ["GND", "GND", "3V3"] + ["-"] * 15 + sd + ["-"] * 17 +
        ["GND", "GND", "-", "RADIO_EN", "GND", "GND", "GND", "-"] + ["GND"] * 16,
    )
    b.note(
        "U3",
        "W10 to ANT1 via MHF IV. Leave ANT2 open. Check EN and boot pulls.",
        "ESP32-C5-MINI-1U table 3-2",
    )
    section("Control", "U3")

    # A side always faces the supervisor. Each DIR bit high selects A to B.
    def translate(index, title, sig, sense):
        ref = "U" + str(index)
        section("Translation", ref)
        a = [local(n) if n != "-" else "GND" for n in sig.split()]
        d = ["3V3" if x == "A" else "GND" for x in sense]
        signals = sig.split()
        ic(
            ref,
            title,
            ti("SN74AXC4T774PWR", "sn74axc4t774", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"),
            "DIR1 DIR2 A1 A2 A3 A4 DIR3 DIR4 OE_N GND B4 B3 B2 B1 VCCB VCCA",
            d[:2] + a + d[2:] + ["GND", "GND"] + signals[::-1] + ["1V8", "3V3"],
        )

    translate(10, "SAI audio", "USB_REC0 USB_REC1 USB_PLAY0 USB_PLAY1", "BBAA")
    translate(11, "Supervisor SPI", "SUP_SCK SUP_CS_N SUP_MOSI SUP_MISO", "AAAB")
    translate(12, "Supervision", "SUP_IRQ_N CTRL_READY HOST_ALIVE -", "BAAA")
    translate(13, "Converter SPI", "CODEC_SCK CODEC_MOSI CODEC_MISO -", "AABA")
    translate(14, "Converter selects", "ADC0_CS_N ADC1_CS_N DAC0_CS_N DAC1_CS_N", "AAAA")
    translate(15, "SAI clocks", "USB_BCLK USB_FS - -", "BBAA")
    # TI table 5-1, VQFN column. Internal VDDA1P8 option, no external load.
    for i, (stem, page) in enumerate(zip(("NET", "LA", "LB"), ("Network", "Link_A", "Link_B"))):
        ref = "U" + str(20 + i)
        section(page, ref)
        rg = {int(r["peer"].split(".")[1]): r["net"] for r in pins if r["peer"].startswith("U_" + stem + ".")}
        assert len(rg) == 16
        a = [stem + "_LINE_" + pair + sign for pair in "ABCD" for sign in "PN"]
        n = (
            a[:2]
            + ["2V5"]
            + a[2:4]
            + ["1V0_PHY"]
            + a[4:6]
            + ["2V5"]
            + a[6:]
            + [stem + "_BIAS", "-", "-", stem + "_25M"]
        )
        n += ["-"] * 34
        for pin, v in {
            **rg,
            19: "1V8",
            24: "1V0_PHY",
            30: "1V8",
            31: "1V0_PHY",
            41: "1V8",
            42: "1V0_PHY",
            49: "GND",
        }.items():
            n[pin - 1] = v
        ic(
            ref,
            stem + " Gigabit PHY",
            ti(
                "DP83867IRRGZR",
                "dp83867ir",
                "Package_DFN_QFN:Texas_RGZ0048A_VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm",
            ),
            "AP AN AV2 BP BN VDD1 CP CN AV2 DP DN RBIAS AV18 XO XI MDC MDIO CLK_OUT VDDIO TCK TDO TMS TDI VDD1 TX3 TX2 TX1 TX0 GTX VDDIO VDD1 RXCLK RX0 RX1 RX2 RX3 TXCTL RXCTL GPIO0 GPIO1 VDDIO VDD1 RST_N INT_N LED2 LED1 LED0 AV18 EP",
            n,
        )
        b.note(
            ref,
            "Verify integrated magnetics, G and strap levels. XI needs 25 MHz.",
            "TI DP83867IR table 5-1",
            "design",
        )
    from conversion import codecs

    codecs(b, ic, facts, section)
    from networks import Support
    from audio import audio, cue

    s = Support(b, facts)
    amplifier = audio(b, ic, ti, section, s)
    from supervision import control
    from supplies import supplies
    from filtering import filters

    control(b, ic, ti, facts, section, s)
    supplies(b, ic, ti, facts, section, s)
    filters(b, s)
    # Append after existing support to keep every previous reference stable.
    # Infineon S27KS0642 standard FBGA, top view, figure 34. A1 is absent.
    section("Fabric", "U6")
    memory = []
    for row, labels in zip("ABCDE", [
        "- RFU CS_N RESET_N RFU", "CK_N CK VSS VCC RFU",
        "VSSQ RFU RWDS DQ2 RFU", "VCCQ DQ1 DQ0 DQ3 DQ4", "DQ7 DQ6 DQ5 VCCQ VSSQ"
    ],strict=True):
        for col,pin in enumerate(labels.split(),1):
            if pin=="-":
                continue
            name = pin.replace("_N","#")
            if pin=="RFU":
                net, kind = None, "passive"
            elif pin in ("VSS","VSSQ","VCC","VCCQ"):
                net, kind = ("GND" if pin.startswith("VSS") else "1V8"), "power_in"
            elif pin=="CK_N":
                net, kind = "GND","input"
            else:
                net = "RAM_"+pin
                kind = "bidirectional" if pin.startswith("DQ") or pin=="RWDS" else "input"
            memory.append([row+str(col),name,net,kind])
    b.part("U6","8 MiB HyperRAM",facts(
        "Infineon","S27KS0642GABHI020","https://www.infineon.com/part/S27KS0642GABHI020",
        "Package_BGA:BGA-24_6x8mm_Layout5x5_P1.0mm",Package="FBGA-24",Voltage="1.8V",
        Capacity="64 Mbit",Interface="HyperBus x8, single-ended clock"),memory)
    b.note("U6","Unused until PHY qualification. Keep CS# high. CK# tied low.",
           "Infineon S27KS0642, note 2 and Fig. 34","design")
    for pin,value in (("B4","100n"),("D1","100n"),("E4","100n"),("B4","1u")):
        s.c(value,"1V8",owner="U6")
        b.passives[-1]["fields"]["Bypass target"] = "U6."+pin
    for net,rail in (("RAM_CS_N","1V8"),("RAM_RESET_N","1V8"),("RAM_CK","GND")):
        s.r("10K",net,rail,"U6")
    from phantom import populate_phantom
    populate_phantom(b, ic, ti, facts, section, s)
    from aux_phones import populate as populate_aux, bypass as aux_bypass
    populate_aux(b, ic, ti, facts, section, s)
    from port_power import populate as populate_port
    populate_port(b, ic, ti, facts, section, s)
    updates(b,ic,ti,facts,section,s)
    # One side-actuated contact on MAIN. The two pads per pole share a number.
    section("Control", "SW1")
    b.part("SW1", "Rear Wi-Fi setup", facts(
        "Panasonic", "EVQP7A01P",
        "https://na.industrial.panasonic.com/products/switches-encoders-interface-devices/switches/series/79247/model/79335",
        "Button_Switch_SMD:SW_SPST_EVQP7A", Contact="SPST normally open",
        Travel="0.2 mm", Force="2.2 N", Rating="10 uA at 2 V to 50 mA at 12 V"),
        [["1","A","WIFI_SETUP_N","passive"],["2","B","GND","passive"]])
    s.r("10K","WIFI_SETUP_N","3V3","SW1")
    b.note("SW1","Rear setup access. Check actuator alignment and ESD. No MCU reset.","C1 panel schedule","pcb")
    cooling.populate(b,ic,ti,facts,section,s)
    cue(b, ic, ti, section, s, amplifier)
    aux_bypass(b, s)
    # Compile support-heavy control and supply circuits before the replicated channels.
    # Page order is defined separately below.
    b.parts.sort(key=lambda d: d["reference"].startswith("U") and 110 <= int(d["reference"][1:]) <= 225)
    b.data["intent"]["autoSupport"] = False
    b.set_domain_nets()
    allblocks = lower(b.data, Path.cwd())["blocks"]
    assigned = [x for members in domains.values() for x in members]
    assert len(assigned) == len(set(assigned))
    for block in allblocks:
        if block["id"] not in assigned:
            if block["id"].startswith("I2C_"):
                section("ControlFilters", block["id"])
                continue
            assert block["id"].startswith("Group_"), block["id"]
            nets = block["model"]["signal_nets"]
            lead = nets[0] if nets else ""
            if lead.startswith(("FAN_","BAY_NTC")):
                section("Cooling",block["id"])
                continue
            if lead.startswith(("STORE_", "LOAD_")):
                section("Updates",block["id"])
                continue
            if lead.startswith(("PH_OV","PH_LIMIT","PH_ON","PH_SLEW")):
                section("MicCutoff", block["id"])
                continue
            if lead.startswith(("P48_", "PH_", "AC_SENSE")):
                section("Phantom", block["id"])
                continue
            if lead.startswith("F") and lead[1:3].isdigit() and lead[3:].startswith(("_ISO","_XLR","_P48")):
                section("Feed"+lead[1:3],block["id"])
                continue
            if lead.startswith(("MON_", "LISTEN_", "HP_")):
                section("Headphones", block["id"])
                continue
            if lead.startswith(("NET_", "LA_", "LB_")):
                section({"NET": "Network", "LA": "Link_A", "LB": "Link_B"}[lead.split("_")[0]], block["id"])
                continue
            if lead == "RADIO_EN":
                section("RadioBias", block["id"])
                continue
            if lead.startswith("LEVEL"):
                section("Control", block["id"])
                continue
            group = (
                "Bypass"
                if not lead
                else "CaptureFilters"
                if lead.startswith("ADC")
                else "PlaybackFilters"
                if lead.startswith("DAC")
                else "ControlFilters"
                if lead.startswith(("PD_", "VCAP"))
                else "BootBias"
                if lead.startswith(("CFG_", "PUDC", "MCU_NRST"))
                else "Bias"
            )
            section(group, block["id"])
    b.policy.update(buses="auto", sheets="hierarchy", maxPaper="A0")
    # One gain path and its matched playback path per channel. Keep row sockets
    # on the row overview's own cable page. The three PHYs have distinct jacks.
    pages = []

    def page(key, title, refs):
        pages.append(dict(id=key, title=title, blocks=refs))

    for k, items in domains.items():
        if k in ("CaptureFilters", "PlaybackFilters", "RadioBias", "BootBias"):
            continue
        if k.startswith("Front_"):
            page(k + "_Cable", "Row " + k[-1] + " harness", [items[0]])
            for i in range(1 if k[-1] == "L" else 7, 7 if k[-1] == "L" else 13):
                page(
                    f"Flex{i:02}",
                    f"FLEX {i:02} / jack selection, inhibit and gain",
                    [f"U{100 + i * 10 + j}" for j in range(4)],
                )
                page(
                    f"Filter{i:02}",
                    f"FLEX {i:02} / ADC input and DAC line driver",
                    [f"U{100 + i * 10 + j}" for j in (4,5)],
                )
        elif k.startswith("Aux"):
            page(k, "AUX / " + ("row "+k[-1]+" controls" if k.startswith("AuxRow") else "FLEX "+k[3:]+" mono headphones"), items)
        elif k.startswith("Feed"):
            page(k, "FLEX "+k[4:]+" / XLR phantom and DC isolation", items)
        elif k == "Phantom":
            page("Phantom", "Microphone power / supply and channel requests", items)
        elif k in ("Capture", "Playback"):
            for index, item in enumerate(items):
                page(k + str(index), k + " bank " + str(index), [item])
        elif k == "Bypass":
            for j, block in enumerate(items, 1):
                page("Rail_" + str(j), "Supply bypass " + str(j), [block])
        elif k in ("Inhibit", "PointOfLoad", "Timing", "Translation", "Control", "Headphones"):
            groups = {
                "Inhibit": [["U70", "U71", "U72", "U73"], ["U74", "U75", "U76", "J203"]],
                "Timing": [["Y1", "U40"], ["U41", "U42", "U43"]],
                "Control": [
                    ["U2", "SW1"],
                    ["J108", "U5", "U85"],
                    ["J104"] + [i for i in items if i.startswith("Group_")],
                    ["U3"],
                ],
                "Headphones": [
                    ["U240", "U241", "U244", "U245"],
                    ["U242", "U243", "U246", "J103"] + [i for i in items if i.startswith("Group_")]
                ],
            }
            subsets = groups.get(k, [items[j : j + 3] for j in range(0, len(items), 3)])
            for j, subset in enumerate(subsets, 1):
                page(k + "_" + str(j), k.replace("_", " ") + " " + str(j), subset)
        else:
            page(k + "_Detail", k.replace("_", " "), items)
    # Keep every converter reference, filter and LDO capacitor on the same
    # circuit sheet as its converter. Keep bias networks beside their owners.
    byid = {entry["id"]: entry for entry in pages}
    model = {entry["id"]: entry["model"] for entry in allblocks}
    for typ, prefix in (("Capture", "ADC"), ("Playback", "DAC")):
        for block in domains.pop(typ + "Filters"):
            name = model[block]["signal_nets"][0]
            assert name.startswith(prefix)
            byid[typ + name[3]]["blocks"].append(block)
    for key, host, dest in (("RadioBias", "Control", "Control_4"), ("BootBias", "Boot", "Boot_Detail")):
        extra = domains.pop(key)
        domains[host] = domains[host] + extra
        byid[dest]["blocks"].extend(extra)
    # The root carries inter-subsystem nets only. Put the converter banks
    # behind the row interfaces, keeping channels 7 and 8 visible across rows.
    branches = defaultdict(list)
    for key, members in domains.items():
        if key.startswith("Aux"):
            row=key[-1] if key.startswith("AuxRow") else ("L" if int(key[3:])<=6 else "R")
            branches["Audio_"+row].extend(members)
            continue
        if key.startswith("Feed"):
            branches["Audio_L" if int(key[4:])<=6 else "Audio_R"].extend(members)
            continue
        if key in ("Capture", "Playback"):
            for j, ref in enumerate(members):
                branches[("Audio_L", "Audio_R")[j]].extend(byid[key + str(j)]["blocks"])
            continue
        parent = next(
            name
            for name, keys in {
                "Audio_L": ("Front_L",),
                "Audio_R": ("Front_R", "Headphones"),
                "Fabric_IO": ("Network", "Link_A", "Link_B", "Fabric", "Boot", "BootBias"),
                "Supervisor": ("Control", "ControlFilters", "RadioBias", "Translation", "Updates"),
                "Clock_Inhibit": ("Inhibit", "Bias", "Timing"),
                "DC_Rails": ("Bypass", "Supplies", "PointOfLoad", "Phantom", "PortPower", "MicCutoff", "Cooling"),
            }.items()
            if key in keys
        )
        branches[parent].extend(members)
    b.policy["domains"] = branches
    b.data["sheets"] = pages
    for dev in b.parts:
        if dev["reference"] in ("U1", "U2"):
            dev["layout"] = {"partition": "split"}
        if dev["reference"] in ("U20", "U21", "U22", "U30", "U31", "U32", "U33"):
            dev["layout"] = {"partition": "single"}
