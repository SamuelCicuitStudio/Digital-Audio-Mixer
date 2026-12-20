# SPDX-License-Identifier: MIT
"""BETTY detail sheets constructed with TraceForge Studio's functional renderer."""
from collections import defaultdict
from pathlib import Path
import hashlib


BASE = Path(__file__).resolve().parent
PAGES = {"Control_4":"U3", "Control_1":"U2", "Control_2":"U5", "Inhibit_1":"U70", "Headphones_2":"U242"}
PAGES["Cooling_Detail"]="U90"
PAGES.update({"AuxRowL":"U83", "AuxRowR":"U84"})
PAGES.update({f"Aux{i:02}":f"U{300+10*i}" for i in range(1,13)})
PAGES.update({"Phantom":"U81","PortPower_Detail":"U86","MicCutoff_Detail":"U87","Updates_Detail":"U88"})
PAGES.update({f"Feed{i:02}":f"U{106+10*i}" for i in range(1,13)})


def organize(tree):
    # The original inventory remains the electrical contract. Repartition
    # the explicit Studio block graph only, preserving all off-page endpoints.
    index = {b["id"]: b for b in tree["blocks"]}
    # Keep the physical W09 connector on D13's actual input wire. Its two
    # contacts are supplies, so there is no signal port to move between pages.
    pages = {p["id"]:p for p in tree["sheets"]}
    pages["Supplies_Detail"]["blocks"].remove("J109")
    pages["PortPower_Detail"]["blocks"].append("J109")
    for page in tree["sheets"]:
        owner = PAGES.get(page["id"])
        if not owner:
            continue
        block = index[owner]
        members = [b for b in page["blocks"] if b != owner]
        target = block["model"]
        block.update(renderer="circuit",title=page["title"])
        for name in members:
            other = index[name]["model"]
            target["devices"].extend(other.get("devices", ()))
            target["components"].extend(other.get("components", ()))
            for key in ("power_nets","ground_nets","signal_nets"):
                target[key] = sorted(set(target[key]) | set(other[key]))
        for net,ends in list(tree["links"].items()):
            if net=="WIFI_SETUP_N" and owner=="U2":
                assert set(ends)=={"SW1","U2"}
                del tree["links"][net]
                continue
            for member in members:
                if member in ends:
                    role = ends.pop(member)
                    assert ends.setdefault(owner,role) == role
            if set(ends)=={owner}:
                del tree["links"][net]
        tree["blocks"] = [b for b in tree["blocks"] if b["id"] not in members]
        for group in tree["policy"]["domains"].values():
            group[:] = [b for b in group if b not in members]
        page["blocks"] = [owner]
    for note in tree["annotations"]:
        if note.get("ref")=="U72":
            note["text"]="Review rail sequencing, watchdog latch and mute timing before release."


class Circuit:
    def __init__(self, model, work):
        from studio import functional
        self.model, self.work = model, work
        self.project, self.b, self.missing = functional.begin(model,work)
        self.pins = self.project.pins
        self.parts = {p["ref"]:p for p in model["components"]}
        self.units = defaultdict(list)

    def wire(self,*points):
        for a,b in zip(points,points[1:]):
            if a!=b:
                self.b.wire(*a,*b)

    def dot(self,x,y):
        from studio import connections
        from studio.folio import mm
        connections.tap(self.b.items,(mm(x),mm(y)),self.project.name)

    def port(self,x,y,net,side,span=13):
        self.b.wire(x,y,x+span*side,y)
        self.b.label(x+span*side,y,net,-side)

    def unit(self,ref,x,y,half,height,caption=None):
        from studio.folio import pt
        shapes, pads = [], []
        shapes.append(f"(rectangle(start {pt(-half,0)})(end {pt(half,-height)})(stroke(width 0.254)(type default))(fill(type background)))")
        self.units[ref].append((x,y,half,height,shapes,pads))
        if caption:
            self.b.note(x-half,y-8,caption,1.45)

        def edge(numbers,side,row):
            ns = str(numbers).split() if not isinstance(numbers,list) else numbers
            ns = list(map(str,ns))
            net, = {self.pins[ref][n][1] for n in ns}
            pads.extend(ns)
            start = self.b.edge(ref,(ns,net,None,None,None),side,x+side*(half+4),row,shapes,
                                center=x,mid=y,length=4)
            if net:
                for i in range(1,len(ns)-1):
                    self.dot(start,row+i*3)
            return start,net
        return edge

    def vertical(self,ref,net,x,y,d=1,side=1,run=4):
        self.b.wire(x,y,x,y+d*run)
        rail,u,v = self.b.two(ref,net,x,y+d*run,0,d,text_side=side)
        self.b.wire(u,v,u,v+2*d)
        self.b.power(u,v+2*d,rail)

    def rail(self,x,y,net,side):
        d = 1 if net in self.project.ground else -1
        t = x+side*5
        self.wire((x,y),(t,y),(t,y+d*2))
        self.b.power(t,y+d*2,net)
        return t

    def decouple(self,x,y,net,side,caps,pitch=10):
        t = self.rail(x,y,net,side)
        for cap in caps:
            self.dot(t,y)
            self.b.wire(t,y,t+side*pitch,y)
            t += side*pitch
            self.vertical(cap,net,t,y,side=side)
            target = self.parts[cap]["fields"].get("Placement pin") or self.parts[cap]["fields"].get("Bypass target") or self.parts[cap]["fields"].get("Reference target")
            if target:
                self.b.note(t-2,y-1,target)

    def header(self,ref,x,y,right=True,fy=-14):
        from studio import connectors
        from studio.native import node
        from sexpdata import Symbol, dumps
        device, = [d for d in self.model["devices"] if d["reference"]==ref]
        library=connectors.definition(device["symbol"])
        geometry, = connectors.contacts(library,device).values()
        ident="Studio_Connector:"+device["symbol"].split(":")[1]
        # Contacts carry electrical roles from the reviewed intent. J109
        # drives two supply nets, whereas the same 1x02 body at J111 is
        # passive. Studio omits libraries containing conflicting definitions.
        if ref=="J109":
            ident+="_"+hashlib.sha256(dumps(library).encode()).hexdigest()[:16]
        self.project.rename(library,ident)
        self.project.lib[ident]=library
        self.b.stamp(ref,ident,x,y,list(self.pins[ref]),fy=fy)
        if right:
            self.b.items[-1].insert(3,node("mirror",Symbol("y")))
        return {int(n):(x-u if right else x+u,y+v) for (u,v,_),(n,) in geometry.items()}

    def finish(self):
        from sexpdata import Symbol
        from studio import functional, native
        for ref,units in self.units.items():
            ident = "Studio_BETTY:"+self.project.parts[ref]["Value"]+"_"+ref
            for n,(_,_,_,_,shapes,_) in enumerate(units,1):
                self.project.unit(ident,ref,n,"".join(shapes))
            for n,(x,y,half,height,_,pads) in enumerate(units,1):
                self.b.stamp(ref,ident,x,y,pads,unit=n,fy=-10 if (ref=="U243" and n<3) or (ref.startswith("U") and int(ref[1:])>=300 and n>1) or (ref.startswith("K") and n<3) else -5)
                # Studio's functional stamp defaults to fitted. Reflect the
                # explicit assembly hold while building this symbol so KiCad
                # and the Studio purchasing BOM agree. Retain lands and nets.
                if self.project.parts[ref].get("Assembly") == "HOLD / do not fit":
                    symbol = self.b.items[-1]
                    if native.props(symbol).get("Reference") != ref:
                        raise ValueError(f"Unexpected Studio stamp for {ref}")
                    native.get(symbol, "dnp")[1] = Symbol("yes")
                self.b.limit(x-half,y,2*half,height)
        return functional.finish(self.model,self.work,self.b,self.missing)


def supervisor(c):
    from studio.reading import natural
    names, nets, targets = defaultdict(list),defaultdict(list),defaultdict(list)
    for ball,(name,net) in c.pins["U2"].items():
        names[name].append(ball)
        nets[net].append(ball)
    for ref,part in c.parts.items():
        pin = part["fields"].get("Bypass target") or part["fields"].get("Reference target")
        if pin:
            targets[pin.split(".")[1]].append(ref)
    # Keep the ports on the outside. The supply units occupy the space
    # between them, leaving a dedicated row for each group of BGA balls.
    def io(x,y,side,title,signals):
        groups = [nets[net] for net in signals.split()]
        assert all(groups)
        depth = sum(4+3*(len(g)-1) for g in groups)
        edge = c.unit("U2",x,y,7,depth+1,title)
        row = y+4
        for balls in groups:
            start,net = edge(balls,side,row)
            c.port(start,row,net,side,12)
            row += 4+3*(len(balls)-1)
    io(0,10,-1,"Analog control","AFE_SCK AFE_MOSI AFE_MISO AFE_L_CS_N AFE_R_CS_N AFE_L_FAULT_N AFE_R_FAULT_N")
    io(0,52,-1,"Converter SPI","MCU_CODEC_SCK MCU_CODEC_MOSI MCU_CODEC_MISO MCU_ADC0_CS_N MCU_ADC1_CS_N MCU_DAC0_CS_N MCU_DAC1_CS_N")
    io(0,94,-1,"USB and SAI","USB_DP USB_DM MCU_USB_BCLK MCU_USB_FS MCU_USB_REC0 MCU_USB_REC1 MCU_USB_PLAY0 MCU_USB_PLAY1")
    io(124,10,1,"Supervisor","MCU_SUP_SCK MCU_SUP_MOSI MCU_SUP_MISO MCU_SUP_CS_N MCU_SUP_IRQ_N MCU_CTRL_READY MCU_HOST_ALIVE MCU_WDI")
    io(124,56,1,"SDIO and RF","SD_CK SD_CMD SD_D0 SD_D1 SD_D2 SD_D3 RADIO_EN")
    io(124,98,1,"USB PD, debug and cooling","PD_SCL PD_SDA LEVEL_ADC SWCLK SWDIO MCU_NRST FAN_PWM_N FAN_TACH BAY_NTC")
    # The left column carries VDD and LDO. Each row is at most two
    # bypass sites. Keep each USB and reference reservoir at its own pin.
    def supply(edge,balls,y,side=1):
        from local_power import bank_at_pin
        start,net = edge(balls,side,y)
        local = [(p,"U2."+n) for n in balls for p in targets[n]]
        if local:
            bank_at_pin(c.b,"U2",start,y,net,local,side)
        else:
            c.rail(start,y,net,side)

    left = c.unit("U2",22,10,7,126,"Core and LDO")
    right = c.unit("U2",69,10,8,126,"USB, XSPI and SMPS")
    vdd = names["VDD"]+names["VDDLDO"]
    assert len(vdd)==14
    for i in range(7):
        supply(left,vdd[i*2:i*2+2],15+18*i)
    supply(right,names["VDD50USB"],23)
    supply(right,names["VDD33USB"],51)
    supply(right,names["VDDXSPI1"],69)
    supply(right,names["VDDXSPI2"][:2],87)
    supply(right,names["VDDXSPI2"][2:],105)
    supply(right,names["VDDSMPS"]+names["VBAT"],123)
    analog = c.unit("U2",85,149,8,20,"Analog reference")
    supply(analog,["J6"],154,-1)
    supply(analog,["K5"],154)
    regulator = c.unit("U2",-10,150,7,19,"Internal regulator")
    start,net = regulator("L7 K11 F11 E6 D8",1,154)
    assert net == "VCAP"
    c.b.label(start+2,154,net,1)
    for x,ref in [(16,"C472"),(26,"C473"),(36,"C474")]:
        c.b.wire(start,154,x,154)
        c.vertical(ref,net,x,154)
        if x!=36:
            c.dot(x,154)
        start=x
    c.b.note(1,173,"VCAP / check DVDD and count.")
    grounded = sorted(nets["GND"],key=lambda n:(c.pins["U2"][n][0]!="VSS",natural(n)))
    assert len(grounded)==40
    edge = c.unit("U2",55,184,10,63,"Return and boot")
    for side,group in [(-1,grounded[:20]),(1,grounded[20:])]:
        start,net=edge(group,side,187)
        c.rail(start,187,net,side)
    io(0,265,-1,"Update storage","STORE_CS_N STORE_CLK STORE_IO0 STORE_IO1 STORE_IO2 STORE_IO3")
    io(124,265,1,"FPGA maintenance","LOAD_TCK LOAD_TMS LOAD_TDI LOAD_TDO LOAD_OE_N")
    # Use Studio's normally-open button primitives on the same sheet as U2.
    from studio.folio import line, pin, pt
    edge=c.unit("U2",30,265,7,19,"Rear Wi-Fi setup")
    x,n=edge("R13",1,278)
    assert n=="WIFI_SETUP_N"
    c.b.wire(x,278,52,278)
    c.b.label(x+1,278,n,1)
    c.dot(52,278)
    c.vertical("R572",n,52,278,-1)
    c.b.wire(52,278,71,278)
    art=[line((-3,-1.3),(3,-1.3)),line((-1,-3),(1,-3)),line((0,-3),(0,-1.3))]
    for i,sign in enumerate((-1,1),1):
        art.append(f"(circle(center {pt(sign*3,0)})(radius 0.44)(stroke(width 0.254)(type default))(fill(type none)))")
        art.append(pin(str(i),"A" if i==1 else "B",sign*5,0,180 if sign>0 else 0,2))
    ident="Studio:SW1_PushNO"
    c.project.unit(ident,"SW1",1,"".join(art),True)
    c.b.stamp("SW1",ident,76,278,["1","2"],fy=-8)
    c.b.limit(71,275,10,6)
    c.rail(81,278,"GND",1)
    c.b.note(24,288,"Release after 5 s for hotspot or 15 s for network defaults only.")
    unused = sorted(nets[None],key=natural)
    assert len(unused)==94
    for i,balls in enumerate([unused[:49],unused[49:]]):
        edge=c.unit("U2",i*110,184,14,63,"Unused / "+balls[0]+" to "+balls[-1])
        for j,n in enumerate(balls):
            edge(n,-1 if j<28 else 1,187+(j%28)*2+(j%28)//6)


def policy(c):
    b=c.b
    # The first two data contacts exit above the controller. Fan CC1 and
    # CC2 down in contact order and put both shunts at the receiving pins.
    pins=c.header("J108",-52,15)
    assert pins[1]==(-48,7) and pins[10]==(-48,25)
    c.wire(pins[1],(-32,7),(-32,-2),(-26,-2),(-26,0))
    b.power(-26,0,"GND")
    # Preserve the designer's direct horizontal D-/D+ exits.
    for pad in (2,3):
        x,y=pins[pad]
        c.port(x,y,c.pins["J108"][str(pad)][1],1,span=31)
    c.wire(pins[4],(-25,13),(-25,16))
    b.power(-25,16,"GND")
    b.note(-69,-4,"W08 / USB-C")
    b.note(-15,2,"D pair to U2")
    for pad,x,y in [(7,-39,21),(10,-45,33)]:
        c.wire(pins[pad],(x,pins[pad][1]),(x,y))
        b.power(x,y,c.pins["J108"][str(pad)][1])
    for pad in [8,9]:
        c.wire(pins[pad],(-43,pins[pad][1]))
    c.wire((-43,21),(-43,23),(-43,34),(-37,34),(-37,33))
    c.dot(-43,23)
    b.power(-37,33,"VBUS")
    e=c.unit("U5",0,24,11,108)
    for n,row,cap,tap in [(28,38,"C381",-29),(29,56,"C382",-33)]:
        x,net=e(n,-1,row)
        start=pins[n-23]
        c.wire(start,(tap,start[1]),(tap,row),(x,row))
        b.label(x-6,row,net,1)
        # Bend continues directly into the shunt.
        c.vertical(cap,net,tap,row,side=1 if n==28 else -1)
    for pins_,row in [("23 24 25",73),("38",88)]:
        x,net=e(pins_,-1,row)
        if pins_=="38":
            c.decouple(x,row,net,-1,["C383"])
            b.note(-61,row+4,"VIN33 bypass")
        else:
            c.rail(x,row,net,-1)
            b.note(-56,row,"Cable VBUS / input")
    for pins_,row in [("20 21 22",106),("34 35",117),("15 30 40",124)]:
        x,net=e(pins_,-1,row)
        if pins_.startswith("15"):
            c.port(x,row,net,-1,15)
        else:
            c.rail(x,row,net,-1)
    for pins_,row,ref in [("1",51,"C586"),("4",68,"C587"),("32 33",81,"C588"),
                          ("2",104,"R285"),("3",122,"R286")]:
        x,net=e(pins_,1,row)
        if pins_ in ("1","32 33"):
            c.decouple(x,row,net,1,[ref])
        else:
            b.wire(x,row,31,row)
            b.label(x+2,row,net,1)
            c.vertical(ref,net,31,row)
    for n,y,ref in [(9,28,"R258"),(8,46,"R257")]:
        x,net=e(n,1,y)
        t=27
        b.wire(x,y,t,y)
        c.dot(t,y)
        c.vertical(ref,net,t,y,-1)
        c.port(t,y,net,1,11)
    # A separate small unit keeps grounded GPIOs and the IRQ_C strap
    # explicit, without a wall of ground wires through the control pins.
    e2=c.unit("U5",-55,104,9,29,"Straps and returns")
    for side,numbers in [(-1,"5 6 7 10 13 19"),(1,"11 12 14 26 27 31 36 37 39")]:
        x,net=e2(numbers,side,107)
        c.rail(x,107,net,side)
    x,net=e2(18,-1,131)
    c.port(x,131,net,-1,11)
    c.vertical("R256",net,x-11,131,-1,side=-1)
    b.note(-57,141,"ADC straps 0 / 0. SafeMode until patch from U85.")
    b.note(-57,145,"PPHV to D14 / sheet 49. PP5V from U86 on AC only.")
    b.note(-57,149,"Both on hold. W08 pins 8 and 9 cannot carry 3 A together.")
    mem=c.unit("U85",76,61,8,62,"Boot / 0x50")
    for a,d,y,t,r in [(17,6,98,45,"R561"),(16,5,117,55,"R560")]:
        x,n=e(a,1,y)
        u,v=mem(d,-1,y)
        assert n==v
        c.wire((x,y),(t,y),(u,y))
        c.dot(t,y)
        b.label(x+1,y,n,1)
        c.vertical(r,n,t,y,-1)
    x,n=mem("8 7",-1,66)
    c.decouple(x,66,n,-1,["C683"])
    x,n=mem("1 2 3 4",1,100)
    c.rail(x,100,n,1)
    b.note(45,134,"I2Cc only. Program before assembly.")
    b.note(45,138,"Write protect high. Dedicated EEPROM.")


def interlock(c):
    from studio import connectors
    b=c.b
    devices={d["reference"]:d for d in c.model["devices"]}
    gates={}
    for ref,device in devices.items():
        # Match the complete SO/TSSOP contact map before using the KiCad
        # ANSI gate art. The ordered LVC parts and their ratings stay intact.
        symbol = connectors.definition("74xx:74LS04" if ref=="U73" else "74xx:74LS08")
        symbol[:] = [s for s in symbol if not (isinstance(s,list) and str(s[0])=="symbol" and s[1].endswith("_2"))]
        ident="Studio_Logic:"+device["part"]
        geometry=connectors.contacts(symbol,device)
        c.project.rename(symbol,ident)
        c.project.lib[ident]=symbol
        gates[ref]=(ident,geometry)
    def stamp(num,unit,x,y,power=False):
        ref="U"+str(num)
        lib,shapes=gates[ref]
        pads = [n for ns in shapes[unit].values() for n in ns]
        b.stamp(ref,lib,x,y,pads,unit=unit,fx=4 if power else 0,
                fy=4 if power else -9,align="left" if power else "")
        return {int(ns[0]):(x+a,y+v) for (a,v,_),ns in shapes[unit].items()}
    def label(x,y,net):
        b.label(x,y,net,1)
    def run(points,net):
        c.wire(*points)
        label(points[0][0]+1,points[0][1],net)
    # Independent rail comparators. Each pull-up is a real tee, located
    # immediately before the gate input instead of consuming a whole column.
    for i,y in enumerate([50,84,16]):
        pins=stamp(70,i+1,0,y)
        for j,res in enumerate([["R275","R276"],["R277","R280"],["R278","R279"]][i]):
            net=c.parts[res]["between"][0]
            start = pins[[1,4,9][i]+j]
            target = y-2 if j==0 else y+15
            c.wire(start,(-13,start[1]),(-13,target),(-24,target))
            c.vertical(res,net,-24,target,-1)
            c.dot(-24,target)
            c.port(-24,target,net,-1,16)
    stamp(70,4,32,67)
    run([(6,50),(19,50),(19,65),(26,65)],"RAIL_A")
    run([(6,84),(19,84),(19,69),(26,69)],"RAIL_B")
    stamp(71,1,65,54)
    run([(38,67),(51,67),(51,56),(59,56)],"RAIL_D")
    # U71.1 takes C and U71.2 takes D. Keep their order by placing C
    # above the combining gate in the drawing.
    run([(6,16),(48,16),(48,52),(59,52)],"RAIL_C")
    c.port(71,54,"POWER_GOOD",1,20)
    b.note(22,5,"Rail qualification")
    b.note(22,10,"All six inputs must be valid.")
    # Local power units stay with their corresponding logic.
    for i,(x,y) in enumerate([(-12,124),(24,124),(60,124),(96,124)]):
        pins=stamp(70+i,7 if i==3 else 5,x,y,True)
        assert pins[7]==(x,y+10) and pins[14]==(x,y-10)
        c.wire(pins[14],(x,y-14),(x+15,y-14))
        b.power(x,y-14,"1V8")
        c.vertical("C"+str(347+i),"1V8",x+15,y-14)
        b.note(x+11,y-15,"U"+str(70+i)+".14")
        b.wire(x,y+10,x,y+12)
        b.power(x,y+12,"GND")

    # Second lane starts from the exported POWER_GOOD, with no long
    # return wires. The two fault inputs share a physical AND stage.
    stamp(71,2,0,156)
    c.port(-6,154,"POWER_GOOD",-1,18)
    c.port(-6,158,"WATCHDOG_OK",-1,18)
    c.port(6,156,"BROWNOUT_N",1,20)
    stamp(71,3,0,203)
    c.port(-6,201,"FAULT_L_N",-1)
    c.port(-6,205,"FAULT_R_N",-1)
    stamp(71,4,36,201)
    c.wire((30,199),(15,199),(15,190))
    c.port(15,190,"THERM_TRIP_N",-1,24)
    c.wire((6,203),(20,203),(30,203))
    c.dot(20,203)
    b.wire(20,203,20,213)
    c.port(20,213,"AFE_FAULT_N",-1,26)
    stamp(72,1,0,178)
    c.port(-6,176,"BROWNOUT_N",-1,16)
    c.port(-6,180,"CLOCK_LOCK",-1,16)
    # High fan-out node also drives the active-low codec reset and the
    # inverter. The two branches feed U72.12 and .13 from the same net.
    c.wire((6,178),(34,178),(56,178),(56,185),(63,185))
    c.dot(34,178)
    c.wire((34,178),(34,167),(34,151),(48,151))
    c.dot(34,167)
    c.wire((34,167),(57,167))
    c.wire((48,151),(57,151))
    c.wire((48,151),(48,155))
    c.dot(48,151)
    c.wire((48,155),(57,155))
    label(9,178,"SYSTEM_OK")
    stamp(73,1,63,167)
    c.port(69,167,"RESET",1)
    stamp(72,4,63,153)
    c.port(69,153,"CODEC_RST_N",1,16)
    stamp(72,2,69,187)
    run([(42,201),(57,201),(57,189),(63,189)],"FRONT_OK")
    stamp(72,3,65,219)
    run([(75,187),(88,187),(88,206),(51,206),(51,217),(59,217)],"PATH_OK")
    c.port(59,221,"CTRL_READY",-1,16)
    c.wire((71,219),(83,219),(94,219))
    c.dot(83,219)
    b.wire(83,219,83,229)
    c.port(83,229,"AUDIO_PERMIT",1,18)
    stamp(73,2,100,219)
    c.port(106,219,"HW_MUTE",1,12)
    for i in range(4):
        y=[13,34,72,92][i]
        pins=stamp(73,3+i,103,y)
        c.rail(97,y,"GND",-1)
        b.nc(109,y)
    b.note(82,100,"Unused inverters / inputs low")
    b.note(28,95,"POWER_GOOD also reports to U1.")
    b.note(-23,236,"CLOCK_LOCK and the watchdog qualify SYSTEM_OK. Confirm reset polarity.")


def phones(c):
    from studio.folio import line, pin
    b=c.b
    e=c.unit("U242",0,4,8,53,"Balanced mute")
    for side,n,cap in [(-1,11,"C341"),(1,2,"C342")]:
        x,net=e(n,side,8)
        c.decouple(x,8,net,side,[cap])
    for i,(a,d) in enumerate([(1,16),(12,13),(9,8),(4,5)]):
        y=26+4*i
        for n,side in [(a,-1),(d,1)]:
            x,net=e(n,side,y)
            c.port(x,y,net,side,17)
    x,net=e("15 14 7 6",-1,43)
    c.port(x,43,net,-1,17)
    x,net=e(10,-1,55)
    b.wire(x,55,-24,55)
    c.dot(-24,55)
    c.vertical("R217",net,-24,55,1,side=-1)
    c.port(-24,55,net,-1,17)
    x,net=e("3 17",1,43)
    c.rail(x,43,net,1)

    # Two feedback paths in the same orientation, with shunt and series
    # ratings kept together. Use a third unit for the exposed pad and rails.
    for i,(y,neg,pos,out) in enumerate([(93,10,1,9),(135,6,5,7)]):
        x=6
        shapes=[line((-4,-6),(-4,6),(5,0),(-4,-6),fill="background"),
                pin(str(neg),"-",-7,-2,0), pin(str(pos),"+",-7,2,0),
                pin(str(out),"~",8,0,180)]
        c.units["U243"].append((x,y,7,7,shapes,list(map(str,[neg,pos,out]))))
        rr=lambda n:"R"+str(218+4*i+n)
        for n,v,j in [(2,y-2,neg),(0,y+11,pos)]:
            net=c.parts[rr(n)]["between"][0]
            c.port(-29,v,net,-1,15)
            hp,u,_=b.two(rr(n),net,-29,v,1,0)
            b.wire(u,v,-15,v)
            c.dot(-15,v)
            b.label(-14,v,hp,1)
        b.wire(-15,y-2,-1,y-2)
        c.wire((-15,y+11),(-4,y+11),(-4,y+2),(-1,y+2))
        c.vertical(rr(1),c.pins["U243"][str(pos)][1],-15,y+11)
        c.wire((-15,y-2),(-15,y-16),(3,y-16))
        hp,u,_=b.two(rr(3),c.pins["U243"][str(neg)][1],3,y-16,1,0)
        c.wire((u,y-16),(20,y-16),(20,y))
        b.wire(14,y,20,y)
        c.dot(20,y)
        b.label(21,y,hp,1)
        c.wire((20,y),(42,y),(42,112+i*4),(50,112+i*4))
    j=c.header("J103",54,114,right=False,fy=-9)
    assert j[2]==(50,114)
    c.project.visible["R226"].extend(["Current","Resistance limit"])
    b.wire(50,114,31,114)
    b.label(32,114,"HP_RETURN",1)
    c.vertical("R226","HP_RETURN",31,114,run=8)
    e=c.unit("U243",84,49,7,40,"Phones / supply")
    for side,n,cap,y in [(-1,2,"C343",53),(-1,"4 11","C344",71)]:
        x,net=e(n,side,y)
        c.decouple(x,y,net,side,[cap])
    x,net=e(8,1,57)
    c.port(x,57,net,1,14)
    x,net=e(3,1,80)
    c.rail(x,80,net,1)
    b.note(10,65,"J103 to HP board")
    b.note(10,69,"Pin 2 returns via R226.")
    b.note(10,73,"Cue level is digital. Start muted.")
    e=c.unit("U246",98,100,8,55,"House and cue / independent requests")
    x,n=e(8,-1,103)
    c.decouple(x,103,n,-1,["C718"])
    for pad,row in ((1,108),(5,135)):
        x,n=e(pad,1,row)
        c.port(x,row,n,1,18)
    x,n=e("2 6",1,114)
    b.wire(x,114,121,114)
    c.dot(121,114)
    c.vertical("R591",n,121,114)
    c.port(121,114,n,1,14)
    for pad,row,res in ((7,119,"R589"),(3,136,"R590")):
        x,n=e(pad,-1,row)
        b.wire(x,row,79,row)
        c.dot(79,row)
        c.vertical(res,n,79,row,side=-1)
        c.port(79,row,n,-1,14)
    x,n=e(4,1,150)
    c.rail(x,150,n,1)
    b.note(23,151,"LINE_EN = P15 AND OUT_PERMIT")
    b.note(23,155,"PHONES_EN = P16 AND OUT_PERMIT")


def radio(c):
    """MINI variant. Keep the SDIO, enable and unused contacts together."""
    e = c.unit("U3", 0, 4, 9, 112, "Wi-Fi 6 / SDMMC1")
    x,n=e(3,-1,9)
    c.decouple(x,9,n,-1,["C385","C386"],10)
    for j,(p,r) in enumerate(((21,0),(22,259),(20,260),(19,261),(24,262),(23,263))):
        y=26+16*j
        x,n=e(p,-1,y)
        c.port(x,y,n,-1,30)
        if r:
            c.dot(x-9,y)
            c.vertical("R"+str(r),n,x-9,y,d=-1)
    idle = [p for p in range(1,66) if not c.pins["U3"][str(p)][1]]
    for j,p in enumerate(idle[:20]):
        e(p,1,10+4*j)
    e=c.unit("U3",73,4,9,112,"Radio enable / ground")
    x,n=e(45,1,20)
    c.port(x,20,n,1,33)
    for j,(r,d) in enumerate((("R264",-1),("C384",1))):
        c.dot(x+10+j*10,20)
        c.vertical(r,n,x+10+j*10,20,d=d)
    for j,p in enumerate(idle[20:]):
        e(p,1,38+4*j)
    ground=[p for p in range(1,66) if c.pins["U3"][str(p)][1]=="GND"]
    x,n=e(ground,-1,10)
    c.rail(x,10,n,-1)
    c.b.note(-41,122,"W10 / one external antenna on ANT1. Keep ANT2 (49) open.")
    c.b.note(-41,126,"Pin 3 bypass at U3. Short return to exposed pad 61.")
    c.b.note(-41,130,"PG6 controls only this radio. Check boot straps and SDIO pull-ups.")


def install():
    from studio import project, paired, connectors
    stock, render, signature = paired.recognize, paired.render, connectors.signature
    connect = project.connect_ports
    def reviewed_ports(doc,ports,ink,key):
        # J108.2 and .3 are already in pin order. Give each its own direct
        # Studio exit so the four-grid fan-out does not bend the reviewed pair.
        pair = ("USB_DM","USB_DP")
        if key!="U5" or not all(n in ports for n in pair):
            return connect(doc,ports,ink,key)
        changes = []
        for net in pair:
            changes.extend(connect(doc,{net:ports[net]},ink,key))
        others = {n:shape for n,shape in ports.items() if n not in pair}
        return changes+connect(doc,others,ink,key)
    project.connect_ports = reviewed_ports
    def recognize(model):
        devs=model.get("devices",[])
        if devs and devs[0]["reference"] in DRAW and (len(devs[0]["pins"])>12 or devs[0]["reference"] in ("U86","U88","U90")):
            return "betty-detail"
        return stock(model)
    def draw(model,work,found):
        if found != "betty-detail":
            return render(model,work,found)
        c=Circuit(model,work)
        DRAW[model["devices"][0]["reference"]](c)
        return c.finish()
    def version(dev):
        base=signature(dev)
        if dev["reference"] in DRAW:
            source = (BASE/"aux_view.py") if DRAW[dev["reference"]] in (headphone,row_controller) else Path(__file__)
            contents = source.read_bytes()
            if dev["reference"] in ("U2","U86"):
                contents += (BASE/"local_power.py").read_bytes()
            if dev["reference"] == "U90":
                contents += (BASE/"cooling.py").read_bytes()
            return (base or "")+hashlib.sha256(contents).hexdigest()
        return base
    paired.recognize, paired.render, connectors.signature = recognize,draw,version


def mic_feed(c):
    b = c.b
    gate, relay = (d["reference"] for d in c.model["devices"])
    i = (int(gate[1:])-106)//10
    r = lambda k: "R"+str(296+7*(i-1)+k)
    cap = lambda k: "C"+str(597+3*(i-1)+k)
    e = c.unit(gate,0,12,9,57,"Receive interlock")
    x,n = e(16,-1,16)
    c.decouple(x,16,n,-1,[cap(0)])
    for p,y in [(1,32),(2,36),(3,40),(4,44),(5,48),(6,53)]:
        x,n = e(p,-1,y)
        c.port(x,y,n,-1,22)
    c.dot(x-9,y)
    c.vertical(r(0),n,x-9,y,side=-1)
    x,n = e(8,-1,66)
    c.rail(x,66,n,-1)
    for j,p in enumerate([7,9,10,11,13,14,15]):
        e(p,1,15+3*j)
    x,n = e(12,1,45)
    out = c.unit(relay,43,31,7,19,"Optical switch")
    u,v = out(2,-1,45)
    assert n==v
    b.wire(x,45,u,45)
    b.label(x+2,45,n,1)
    x,n = out(1,-1,35)
    b.wire(x,35,x-5,35)
    b.label(x-5,35,n,-1)
    c.vertical(r(1),n,x-5,35,-1,side=-1,run=6)
    x,n = out(4,1,35)
    c.rail(x,35,n,1)
    x,n = out(3,1,45)
    b.wire(x,45,85,45)
    b.label(x+1,45,n,1)
    c.dot(71,45)
    c.vertical(r(2),n,71,45,side=-1)
    c.dot(85,45)
    for leg,sign in enumerate((-1,1)):
        y = 45+sign*48
        b.wire(85,45,85,45+sign*17)
        raw,u,v = b.two(r(3+2*leg),n,85,45+sign*17,0,sign)
        b.wire(u,v,u,y)
        c.dot(u,y)
        c.port(u,y,raw,-1,32)
        b.wire(u,y,103,y)
        low,u,v = b.two(cap(1+leg),raw,103,y,1,0)
        b.wire(u,y,119,y)
        c.dot(119,y)
        c.port(119,y,low,1,17)
        c.vertical(r(4+2*leg),low,119,y)
    b.note(67,-19,"XLR pins 2 / 3",1.45)
    b.note(103,-19,"To protected selector",1.45)
    b.note(-25,78,"Default off. Clear the request before changing mode.")
    b.note(-25,82,"Confirm discharge at the socket. The bleed is passive.")


def mic_supply(c):
    b = c.b
    dc = c.unit("U80",-18,9,9,38,"Shared DC / 9-36 V")
    reg = c.unit("U81",42,9,9,38,"P48 supply")
    x,n = dc(1,-1,14)
    c.decouple(x,14,n,-1,["C593"])
    x,n = dc(2,-1,37)
    c.rail(x,37,n,-1)
    dc(6,-1,42)
    dc(4,1,28)
    x,n = dc(5,1,38)
    c.rail(x,38,n,1)
    x,n = dc(3,1,14)
    u,v = reg("13 14 11",-1,14)
    assert n==v
    b.wire(x,14,u,14)
    b.label(x+2,14,n,1)
    c.dot(9,14)
    c.vertical("C594",n,9,14)
    for p,y in [(2,26),(7,29),(10,32),(12,35),(15,38)]:
        reg(p,-1,y)
    x,n = reg("3 4",1,14)
    c.wire((x,14),(68,14),(85,14),(85,11))
    b.power(85,11,n)
    c.dot(68,14)
    b.wire(68,14,68,18)
    fb,u,v = b.two("R290",n,68,18,0,1)
    b.wire(u,v,68,28)
    x,n = reg(5,1,28)
    assert n==fb
    b.wire(x,28,68,28)
    b.label(x+1,28,n,1)
    c.dot(68,28)
    c.vertical("R291",fb,68,28)
    c.dot(85,14)
    c.vertical("C595","PH_REG",85,14)
    x,n = reg("1 6 8 9 16 17",1,31)
    c.rail(x,31,n,1)
    b.note(-52,54,"Sheet 49 / D13 or qualified D14 to U80. D14 held open.")
    b.note(-52,58,"U80 pins 3 and 5 in series. Midpoint open. XLR 1 to CHASSIS.")
    b.note(-52,62,"Remote open is ON. Check cold start before connecting PD.")
    bank = c.unit("U82",49,77,11,85,"Mic and output requests")
    x,n = bank(24,-1,81)
    c.decouple(x,81,n,-1,["C596"])
    for pin,y in [(22,98),(23,102)]:
        x,n = bank(pin,-1,y)
        c.port(x,y,n,-1)
    bank(1,-1,106)
    x,n = bank("2 3 21 12",-1,110)
    c.rail(x,110,n,-1)
    for i,p in enumerate([*range(4,12),*range(13,17)]):
        y = 81+i*4
        x,n = bank(p,1,y)
        c.port(x,y,n,1,17)
    for i in (0,3):
        x,n = bank(17+i,-1,124+4*i)
        b.label(x-1,124+4*i,n,-1)
        b.wire(x,124+4*i,-14+12*i,124+4*i)
        c.vertical("R"+str(292+i),n,-14+12*i,124+4*i,run=16-4*i)
    for pad,row,ref in ((18,131,"R293"),(19,148,"R294")):
        x,n=bank(pad,1,row)
        b.wire(x,row,75,row)
        c.dot(75,row)
        c.vertical(ref,n,75,row)
        c.port(75,row,n,1,14)
    b.note(-48,78,"U82 at 0x20",1.45)
    b.note(-48,84,"Ports start as inputs.")
    b.note(-48,88,"Write zeros before")
    b.note(-48,92,"enabling outputs.")
    b.note(-48,110,"P00-P07 / FLEX 01-08")
    b.note(-48,114,"P10-P13 / FLEX 09-12")
    b.note(-48,118,"P14 reads AC only")
    b.note(-48,126,"P15 / Main enable")
    b.note(-48,130,"P16 / cue enable")
    c.dot(-14,124)
    c.vertical("R562","AC_SENSE",-14,124,-1)



def buck(c):
    """Split VIN and bypass by physical pad, keep FB compensation together."""
    b=c.b
    e=c.unit("U60",0,4,9,96,"Common bus to 5 V")
    for n,y,parts in ((1,9,["C389","C388"]),(16,31,["C392","C391"])):
        x,rail=e(n,-1,y)
        c.decouple(x,y,rail,-1,parts,pitch=10)
        b.note(x-29,y-1,f"VIN {n} / local pair")
    x,rail=e(14,-1,53)
    c.rail(x,53,rail,-1)
    for i,pin in enumerate((2,3,4,7,15)):
        e(pin,-1,60+4*i)
    x,rail=e("6 11 17 18 19 20",-1,83)
    c.rail(x,83,rail,-1)
    for n,y,cap in ((8,9,"C390"),(9,30,"C393")):
        x,rail=e(n,1,y)
        c.decouple(x,y,rail,1,[cap])
    x,rail=e(5,1,48)
    c.rail(x,48,rail,1)
    x,net=e(10,1,64)
    c.wire((x,64),(26,64),(40,64))
    c.dot(26,64)
    c.vertical("R265",net,26,64,-1)
    c.vertical("C387",net,40,64,-1)
    c.vertical("R266",net,40,64)
    c.dot(40,64)
    b.label(x+1,64,net,1)
    x,net=e(12,1,69)
    b.wire(x,69,26,69)
    c.vertical("R267",net,26,69)
    b.label(x+1,69,net,1)
    x,net=e(13,1,95)
    b.wire(x,95,40,95)
    c.dot(40,95)
    c.vertical("R274",net,40,95,-1)
    c.port(40,95,net,1,12)
    b.note(-36,108,"24V_IN varies with source. Check startup before enabling loads.")
    b.note(-36,112,"Keep the two VIN pairs by pins 1 and 16. Sense 5 V after filtering.")


def dc_entry(c):
    b=c.b
    # Only W09 can feed PP5V. The sink side cannot feed the source converter.
    pins = c.header("J109",-50,5)
    assert pins[1]==(-46,5) and pins[2]==(-46,7), pins
    c.wire(pins[2],(-39,7),(-39,11))
    b.power(-39,11,"GND")
    b.note(-65,-12,"W09 / isolated DC from RPS")
    for ref,y in [("D13",0),("D14",42)]:
        edge=c.unit(ref,0,y,6,10,"W09 / DC" if y==0 else "USB PD / HOLD")
        x,n=edge(2,-1,y+5)
        if ref=="D14":
            c.decouple(x,y+5,n,-1,["C690","C689"],pitch=10)
        else:
            assert n==c.pins["J109"]["1"][1]=="AC_24V"
            c.wire(pins[1],(-25,5),(x,5))
            c.dot(-25,5)
            c.wire((-25,5),(-25,-1))
            b.power(-25,-1,n)
        x,n=edge(1,1,y+5)
        c.wire((x,y+5),(30,y+5))
    c.wire((30,47),(30,5),(30,-4))
    c.dot(30,5)
    b.power(30,-4,"24V_IN")
    b.note(39,5,"Shared bus / unregulated",1.5)
    b.note(39,11,"U60 and U61 / this sheet")
    b.note(39,16,"U80 / P48 on sheet 51")
    b.note(39,32,"Sheet 36 / U5 PPHV",1.5)
    b.note(39,38,"D14 open. Prove boot, UVLO")
    b.note(39,43,"and a sufficient PD contract.")
    b.note(39,48,"One mixer only. LINK off.")
    reg=c.unit("U86",0,88,8,28,"W09 to PP5V / HOLD")
    x,n=reg(2,-1,93)
    c.decouple(x,93,n,-1,["C684"])
    reg(1,-1,110)
    reg(5,1,110)
    x,n=reg(4,1,93)
    from local_power import bank_at_pin
    bank_at_pin(b,"U86",x,93,n,[(r,"") for r in ("C685","C686","C687","C688")])
    x,n=reg(3,-1,114)
    c.rail(x,114,n,-1)
    b.note(-55,129,"AC only / U86 feeds PP5V on sheet 36. Keep U86 off the assembly.")
    b.note(-55,134,"W08 cannot carry 3 A. Check inrush, source isolation, drop and heat.")


def mic_cutoff(c):
    b=c.b
    e=c.unit("U87",0,5,11,72,"Phantom / bus cut-off")
    x,n=e("1 2",-1,11)
    c.rail(x,11,n,-1)
    for num,y,top,bot in [(5,32,"R563","R564"),(7,63,"R565","R566")]:
        x,n=e(num,-1,y)
        b.wire(x,y,-36,y)
        b.label(x-1,y,n,-1)
        c.dot(-36,y)
        c.vertical(top,n,-36,y,-1,side=-1)
        c.vertical(bot,n,-36,y)
    x,n=e("15 16",1,11)
    c.decouple(x,11,n,1,["C692"])
    for num,y,ref in [(11,31,"R567"),(12,50,"C691")]:
        x,n=e(num,1,y)
        b.wire(x,y,35,y)
        b.label(x+1,y,n,1)
        c.vertical(ref,n,35,y)
    for j,p in enumerate((4,6,10,13,14)):
        e(p,1,60+3*j)
    x,n=e("3 8 17",-1,68)
    c.rail(x,68,n,-1)
    x,n=e(9,1,76)
    c.rail(x,76,n,1)
    b.note(-44,89,"U81 feeds PH_REG. U87 feeds all twelve isolated relays.")
    b.note(-44,94,"Separate RTN and CHASSIS. Leave MODE open for latch-off.")
    b.note(-44,99,"47.84 V nominal trip. Measure fault overshoot before release.")
    b.note(-44,112,"P48 distribution / all twelve FLEX sheets",1.5)
    b.note(-44,118,"FLEX 01 example / sheet 4. U116 selects U117.")
    b.note(-44,123,"Only XLR receive may request phantom. Keep it disabled.")
    b.note(-44,128,"No jack voltage sensing. Bleed alone cannot verify discharge.")


def maintenance(c):
    b=c.b
    flash=c.unit("U88",0,4,8,85,"XSPI2 / 64 MiB")
    x,n=flash(8,1,10)
    c.decouple(x,10,n,1,["C693","C694"],10)
    for num,y,pull in [(1,19,"R568"),(6,25,None),(5,31,None),(2,37,None),
                       (3,57,"R569"),(7,77,"R570")]:
        x,n=flash(num,-1,y)
        c.port(x,y,n,-1,27)
        if pull:
            c.dot(x-10,y)
            c.vertical(pull,n,x-10,y,-1)
    x,n=flash("4 9",1,79)
    c.rail(x,79,n,1)
    b.note(17,37,"Two complete package banks.")
    b.note(17,42,"Keep metadata copies separate.")
    b.note(17,47,"Use four-byte addresses.")
    b.note(17,52,"Never erase the running image.")
    buf=c.unit("U89",0,115,11,84,"3.3 V to 1.8 V / FPGA TAP")
    for num,side,cap in [(16,-1,"C695"),(15,1,"C696")]:
        x,n=buf(num,side,120)
        c.decouple(x,120,n,side,[cap],12)
    for j in range(4):
        y=140+j*4
        for num,side in [(3+j,-1),(14-j,1)]:
            x,n=buf(num,side,y)
            c.port(x,y,n,side,23)
    x,n=buf(9,-1,172)
    c.port(x,172,n,-1,27)
    c.dot(x-10,172)
    c.vertical("R571",n,x-10,172,-1)
    for group,side,y in [("1 2 7",1,165),("8 10",1,185)]:
        x,n=buf(group,side,y)
        c.rail(x,y,n,side)
    b.note(-41,211,"Disable before reset. J201 and U89 must never drive together.")
    b.note(-41,216,"U4 starts the factory image. U2 loads a verified volatile image.")
from aux_view import headphone, row_controller
from cooling import draw as exhaust
DRAW={"U60":buck,"U90":exhaust,"U3":radio,"U88":maintenance,"U86":dc_entry,"U87":mic_cutoff,"U83":row_controller,"U84":row_controller,"U2":supervisor,"U5":policy,"U70":interlock,"U242":phones,"U81":mic_supply}
DRAW.update({f"U{300+i*10}":headphone for i in range(1,13)})
DRAW.update({f"U{106+10*i}":mic_feed for i in range(1,13)})
