# SPDX-License-Identifier: MIT
"""Cirrus Logic QFN-48 exposed pad is 49. All channels count from one."""


def codecs(b, ic, facts, section):
    for k in range(2):
        adc, dac = f"ADC{k}", f"DAC{k}"

        def stereo(label, channels):
            return [label + str(n) + "_" + s if n <= 12 else "-" for n in channels for s in "NP"]

        def inputs(*nums):
            return stereo("IN", [k * 8 + n for n in nums])

        def outputs(*nums):
            names = [
                ("OUT" + str(k * 8 + n) if k * 8 + n <= 12 else {5: "MIX_L", 6: "MIX_R", 7: "CUE_L", 8: "CUE_R"}.get(n)) for n in nums
            ]
            return [ch + "_" + s if ch else "-" for ch in names for s in "NP"]

        ar, dr = "U" + str(30 + k), "U" + str(32 + k)
        section("Capture", ar)
        section("Playback", dr)
        ic(
            ar,
            adc + " / capture",
            facts(
                "Cirrus Logic",
                "CS5308P-DN",
                "https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf",
            ),
            "MID1 CFG1 CFG2 CFG3 AV1 AGND LDOA AGND AV2 CFG4 CFG5 MID2 IN5N IN5P IN6N IN6P FN2 FP2 IN7N IN7P IN8N IN8P RST_N FS DOUT1 DOUT2 DOUT3 DOUT4 BCLK DGND VIO LDOD VDD MCLK SDO SCK SDI CS_N IN1N IN1P IN2N IN2P FP1 FN1 IN3N IN3P IN4N IN4P EP",
            [
                adc + "_MID1",
                "3V3_A",
                "-",
                "-",
                "3V3_A",
                "GND",
                adc + "_LDOA",
                "GND",
                "3V3_A",
                "-",
                "GND",
                adc + "_MID2",
            ]
            + inputs(5, 6)
            + ["GND", adc + "_FP2"]
            + inputs(7, 8)
            + [
                "CODEC_RST_N",
                "ADC_FS",
                "ADC_SD" + str(k),
                "-",
                "-",
                "-",
                "ADC_BCLK",
                "GND",
                "1V8",
                adc + "_LDOD",
                adc + "_LDOD",
                "MCLK",
                "CODEC_MISO",
                "CODEC_SCK",
                "CODEC_MOSI",
                adc + "_CS_N",
            ]
            + inputs(1, 2)
            + [adc + "_FP1", "GND"]
            + inputs(3, 4)
            + ["GND"],
        )
        ic(
            dr,
            dac + " / playback",
            facts(
                "Cirrus Logic",
                "CS4308P-DN",
                "https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf",
            ),
            "CFG5 AV1 AGND LDOA RST_N LDOD VDD MCLK BCLK FS VIO DGND DIN4 DIN3 DIN2 DIN1 SCK SDO SDI CS_N CFG3 CFG2 CFG4 OUT8N OUT8P OUT7N OUT7P OUT6N OUT6P OUT5N OUT5P MID OUT4N OUT4P OUT3N OUT3P AGND AV2 FP FN NC NC OUT2N OUT2P OUT1N OUT1P NC CFG1 EP",
            [
                "GND",
                "3V3_A",
                "GND",
                dac + "_LDOA",
                "CODEC_RST_N",
                dac + "_LDOD",
                dac + "_LDOD",
                "MCLK",
                "ADC_BCLK",
                "ADC_FS",
                "1V8",
                "GND",
                "-",
                "-",
                "-",
                "DAC_SD" + str(k),
                "CODEC_SCK",
                "CODEC_MISO",
                "CODEC_MOSI",
                dac + "_CS_N",
                "-",
                "-",
                "-",
            ]
            + outputs(8, 7, 6, 5)
            + [dac + "_MID"]
            + outputs(4, 3)
            + ["GND", "3V3_A", "3V3_A", "GND", "-", "-"]
            + outputs(2, 1)
            + ["-", "3V3_A", "GND"],
        )
