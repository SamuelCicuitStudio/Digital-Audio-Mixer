# SPDX-License-Identifier: MIT
"""The exhaust and probe terminate on MAIN. No AC contact is in this circuit."""
PADS = {"E5":"FAN_PWM_N","F3":"FAN_TACH","M2":"BAY_NTC"}


def populate(b,ic,ti,facts,section,s):
    section("Cooling", "U90","J110","J111","F1")
    ic("U90","Fan command inverter",ti("SN74LVC1G14DBVR","sn74lvc1g14",
        "Package_TO_SOT_SMD:SOT-23-5"),"NC A GND Y VCC","- FAN_PWM_N GND FAN_DRIVE 3V3")
    ic("F1","Fan branch resettable fuse",facts("Littelfuse","1206L020YR",
        "https://www.littelfuse.com/assetdocs/littelfuse-ptc-1206l-datasheet?assetguid=2b6a1515-d4ee-4c83-8bd4-152b4901b8f5",
        "Fuse:Fuse_1206_3216Metric",Current="0.20 A hold at 20 C",Voltage="24 V"),
        "IN OUT","5V FAN_5V")
    b.stock("J110","Exhaust / 5 V only","Conn_01x04",["GND","FAN_5V","FAN_TACH","FAN_PWM"],
        facts("Molex","470531000","https://www.molex.com/en-us/products/part-detail/470531000",
        "Connector:FanPinHeader_1x04_P2.54mm_Vertical",Contact="4 pin, keyed PWM fan"))
    b.stock("J111","Bay air probe","Conn_01x02",["BAY_NTC","GND"],
        facts("JST","B2B-PH-K-S","https://www.jst-mfg.com/product/pdf/eng/ePH.pdf",
        "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",Contact="PHR-2, passive sensor"))
    s.r("10K","FAN_PWM_N","GND","U90")   # R573
    s.r("33R","FAN_DRIVE","FAN_PWM","U90")
    s.r("10K","FAN_TACH","3V3","U90")
    s.r("10K","BAY_NTC","3V3_A","U90")
    s.c("100n","3V3",owner="U90")        # C697
    s.c("10u","FAN_5V",owner="U90")
    s.c("100n","BAY_NTC",owner="U90")
    b.note("U90","PWM low gives full speed. Tach loss or bad probe blocks power grants.",
           "Cooling policy","design")
    b.note("J110","NF-A4x10 5V PWM only. Verify startup, return currents and cable restraint.")
    b.note("J111","10k NTCLE100E3103JB0 at supply air. Keep within insulated low voltage zone.")
    b.note("F1","Review 0.20 A hold vs temperature, starting surge and loop protection.",
           "1206L data","design")
    # Local storage and high frequency bypass, directly at the dual converter.
    # Keep the 24 V bus undivided until source impedance measurements justify a filter.
    s.c("10u50","24V_IN",owner="U61")
    s.c("100n","24V_IN",owner="U61")
    b.note("U61","C700 and C701 at VIN. Check both audio rails under asymmetric loading.",
           "Noise review","pcb")


def draw(c):
    b=c.b
    # The fan header has a real contact symbol. Fan return leaves above the
    # power wire, and the tachometer returns independently of the driver.
    j=c.header("J110",68,19,right=False,fy=-11)
    x,y=j[1]
    c.wire((x,y),(x-5,y),(x-5,y-11),(x-10,y-11),(x-10,y-9))
    b.power(x-10,y-9,"GND")
    x,y=j[2]
    f=c.unit("F1",-28,y-5,6,10,"Resettable fuse / 0.20 A hold")
    a,n=f(1,-1,y)
    c.rail(a,y,n,-1)
    a,n=f(2,1,y)
    c.wire((a,y),j[2])
    c.dot(19,y)
    c.vertical("C698",n,19,y)
    b.label(32,y,n,1)
    x,y=j[3]
    c.wire((x,y),(49,y),(49,39),(-45,39))
    b.label(-45,39,"FAN_TACH",1)
    c.dot(39,39)
    c.vertical("R575","FAN_TACH",39,39,-1)
    # Bring PWM beneath the tachometer signal with no crossing.
    x,y=j[4]
    c.wire((x,y),(56,y),(56,72),(44,72))
    u=c.unit("U90",-8,49,8,36,"Fail-high fan drive")
    u(1,-1,54)
    a,n=u(5,1,54)
    c.decouple(a,54,n,1,["C697"],13)
    a,n=u(3,1,81)
    c.rail(a,81,n,1)
    a,n=u(2,-1,72)
    c.port(a,72,n,-1,25)
    c.dot(a-12,72)
    c.vertical("R573",n,a-12,72)
    a,n=u(4,1,72)
    c.wire((a,72),(32,72))
    net,end,row=b.two("R574",n,32,72,1,0,text_side=1)
    assert net=="FAN_PWM"
    c.wire((end,row),(44,72))
    b.label(48,72,net,1)
    b.label(8,72,n,1)
    b.note(-45,94,"PB6 / TIM4 CH1, 25 kHz inverted. Reset pulls A low.")
    b.note(-45,99,"PG11 / two falling edges per revolution. Verify startup.")
    b.note(22,4,"Noctua / 5 V PWM only")
    b.note(-45,111,"Remote 10k NTC / inlet air")
    j=c.header("J111",65,124,right=False,fy=-10)
    x,y=j[1]
    c.wire((x,y),(-45,y))
    b.label(-45,y,"BAY_NTC",1)
    for r,t,d in [("R576",1,-1),("C699",28,1)]:
        c.dot(t,y)
        c.vertical(r,"BAY_NTC",t,y,d)
    x,y=j[2]
    c.wire((x,y),(48,y),(48,y+6))
    b.power(48,y+6,"GND")
    b.note(-45,144,"PA1 / ADC2 IN1. Open or short forces full speed.")
    b.note(-45,149,"Keep the probe and fan leads clear of the AC bay.")
