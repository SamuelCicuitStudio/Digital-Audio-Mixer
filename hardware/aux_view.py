# SPDX-License-Identifier: MIT
"""TraceForge functional layouts for one row controller and one dual-mono FLEX."""
from studio.folio import line, pin


def row_controller(c):
    ref=c.model["devices"][0]["reference"]
    row=int(ref[1:])-83
    e=c.unit(ref,0,0,10,75,"Row "+("L" if not row else "R")+" / independent mode and enable")
    x,n=e(24,-1,5)
    c.decouple(x,5,n,-1,["C"+str(633+row)])
    for number,y in ((22,24),(23,29)):
        x,n=e(number,-1,y)
        c.port(x,y,n,-1,19)
    for number,y in ((21,37),(2,46),(3,55),(12,66)):
        x,n=e(number,-1,y)
        c.rail(x,y,n,-1)
    e(1,-1,59)
    for bank,base in enumerate((4,13)):
        for i in range(8):
            y=6+bank*36+i*4
            x,n=e(base+i,1,y)
            if n:
                c.port(x,y,n,1,20)
    for j,note in enumerate(("Mute before changing SEL.","Check route, load and DC before ARM.","Apply ARM only after confirmation.",
        "Clear ARM first on exit. Do not restore it.","Address 0x%02X. Input latches are not proof."%(33+row))):
        c.b.note(-35,82+j*4,note)


def headphone(c):
    b=c.b
    gate,buf,amp,sw=[dev["reference"] for dev in c.model["devices"]]
    i=(int(sw[1:])-303)//10
    pump=lambda j: 'C'+str(719+(i-1)*3+j)
    cap=lambda j: "C"+str(635+(i-1)*4+j)
    rr=lambda j: "R"+str(380+(i-1)*15+j)
    e=c.unit(gate,0,3,9,56,"TRS output permit")
    x,n=e(16,-1,5)
    c.decouple(x,5,n,-1,[cap(0)])
    for j in range(6):
        y=22+j*4
        x,n=e(j+1,-1,y)
        c.port(x,y,n,-1,21)
        if j==5:
            c.dot(x-9,y)
            c.vertical(rr(0),n,x-9,y,side=-1)
    x,n=e(8,1,54)
    c.rail(x,54,n,1)
    for j,num in enumerate((7,9,10,11,13,14,15)):
        e(num,1,7+3*j)
    x,n=e(12,1,36)
    inhibit=x,n
    # The two tri-state gates isolate the original TRS selection and ARM.
    e=c.unit(buf,66,3,8,56,"Line veto and arm")
    x,n=e(8,-1,7)
    c.decouple(x,7,n,-1,[cap(1)])
    for num,y in [(1,23),(2,27),(7,36),(5,42)]:
        x,n=e(num,-1,y)
        if num==7:
            a,v=inhibit
            assert v==n
            b.wire(a,y,x,y)
            b.label(32,y,n,1)
            c.dot(24,y)
            c.vertical(rr(2),n,24,y,d=-1)
        elif num!=5:
            c.port(x,y,n,-1,21)
        else:
            c.wire((x,y),(34,y),(34,61),(-13,61))
            c.port(-13,61,n,-1,21)
            c.dot(x-10,y)
            c.vertical(rr(1),n,x-10,y)
    x,n=e(4,1,54)
    c.rail(x,54,n,1)
    x,n=e(6,1,19)
    c.dot(x+5,19)
    c.vertical(rr(3),n,x+5,19)
    c.wire((x,19),(98,19),(98,-13),(127,-13))
    c.port(127,-13,n,1,21)
    x,n=e(3,1,47)
    supply=c.unit(amp,126,3,8,56,"Driver / exposed pad")
    for num,j,y in [(2,2,7),("4 11",3,25)]:
        a,v=supply(num,1,y)
        c.decouple(a,y,v,1,[cap(j)])
    a,v=supply(8,-1,47)
    assert v==n
    b.wire(x,47,a,47)
    b.label(x+1,47,n,1)
    c.dot(101,47)
    c.vertical(rr(4),n,101,47)
    x,n=supply(3,1,53)
    c.rail(x,53,n,1)

    # Identical differential amplifiers. Each feedback loop closes ahead
    # of its own isolation resistor. Each ear has a separate switch pole.
    edge=c.unit(sw,74,78,10,76,"TRS / break before make")
    for j,(neg,pos,out,balanced,ear,com) in enumerate(((10,1,9,7,8,5),(6,5,7,19,18,1))):
        y=93+j*46
        base=5+5*j
        shapes=[line((-4,-6),(-4,6),(5,0),(-4,-6),fill="background"),
                pin(str(neg),"-",-7,-2,0), pin(str(pos),"+",-7,2,0),pin(str(out),"~",8,0,180)]
        c.units[amp].append((6,y,7,7,shapes,list(map(str,[neg,pos,out]))))
        for v,h in [(y-2,2),(y+11,0)]:
            net=c.parts[rr(base+h)]["between"][0]
            c.port(-29,v,net,-1,15)
            fb,u,_=b.two(rr(base+h),net,-29,v,1,0)
            b.wire(u,v,-15,v)
            c.dot(-15,v)
            b.label(-14,v,fb,1)
        b.wire(-15,y-2,-1,y-2)
        c.wire((-15,y+11),(-4,y+11),(-4,y+2),(-1,y+2))
        c.vertical(rr(base+1),c.pins[amp][str(pos)][1],-15,y+11)
        c.wire((-15,y-2),(-15,y-16),(3,y-16))
        hp,u,_=b.two(rr(base+3),c.pins[amp][str(neg)][1],3,y-16,1,0)
        c.wire((u,y-16),(20,y-16),(20,y))
        b.wire(14,y,20,y)
        c.dot(20,y)
        b.label(21,y,hp,1)
        b.wire(20,y,36,y)
        jack,u,_=b.two(rr(base+4),hp,36,y,1,0)
        x,n=edge(ear,-1,y)
        assert jack==n
        b.wire(u,y,x,y)
        b.label(u+1,y,jack,1)
        x,n=edge(balanced,-1,y-8)
        # Ring must pass below both address pairs and above the feedback loop.
        entry=y-23
        c.wire((x,y-8),(53,y-8),(53,entry),(-15,entry))
        c.port(-15,entry,n,-1,20)
        edge(20 if j else 6,-1,y-4)
        edge(17 if j else 9,-1,y+4)
        x,n=edge(com,1,y)
        exit_y=162 if j else 68
        c.wire((x,y),(97,y),(97,exit_y),(134,exit_y))
        c.port(134,exit_y,n,1,20)
        b.note(89,y-2,"Ring" if j else "Tip")
    for num,y in (("10 16",100),("11 15",106),("12 14",112)):
        x,n=edge(num,-1,y)
        c.port(x,y,n,-1,20)
    supply=c.unit(sw,121,82,8,69)
    b.note(113,71,"Charge pumps / pad to VN",1.45)
    x,n=supply(13,1,87)
    c.decouple(x,87,n,1,[pump(2)])
    for num,y,j in ((2,108,0),("4 21",132,1)):
        x,n=supply(num,1,y)
        b.wire(x,y,148,y)
        b.label(x+1,y,n,1)
        c.vertical(pump(j),n,148,y)
    x,n=supply(3,-1,146)
    c.rail(x,146,n,-1)
    b.note(-42,65,"One differential return / identical polarity at both ears",1.35)
    b.note(86,104,"T enables both poles.")
    b.note(86,109,"01  Balanced TRS")
    b.note(86,114,"10  Tip and ring")
    b.note(86,119,"00 / 11  No load")
    b.note(86,124,"Mute during transfer.")
