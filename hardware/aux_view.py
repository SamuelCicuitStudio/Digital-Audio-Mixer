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
    for j,note in enumerate(("Select the contact while muted.","Wait for relay transfer and verify DC.","Apply ARM only after confirmation.",
        "Clear ARM first on exit. Do not restore it.","Address 0x%02X. Input latches are not proof."%(33+row))):
        c.b.note(-35,82+j*4,note)


def headphone(c):
    b=c.b
    gate,buf,amp,k,q,d=[dev["reference"] for dev in c.model["devices"]]
    i=int(k[1:])
    cap=lambda j: "C"+str(635+(i-1)*4+j)
    rr=lambda j: "R"+str(380+(i-1)*15+j)
    e=c.unit(gate,0,3,9,56,"TRS output permit")
    x,n=e(16,-1,7)
    c.decouple(x,7,n,-1,[cap(0)])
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
    c.port(x,36,n,1,19)
    # The two tri-state gates isolate the original TRS selection and ARM.
    e=c.unit(buf,66,3,8,56,"Line veto and arm")
    x,n=e(8,-1,7)
    c.decouple(x,7,n,-1,[cap(1)])
    for num,y in [(1,23),(2,27),(7,36),(5,42)]:
        x,n=e(num,-1,y)
        if num!=5:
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
    # of its own isolation resistor. Use only the respective NO contact.
    for j,(neg,pos,out,nc,no,com) in enumerate(((10,1,9,12,14,11),(6,5,7,22,24,21))):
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
        b.wire(u,y,63,y)
        b.label(u+1,y,jack,1)
        # IEC changeover contact, drawn at rest. COM goes to the jack.
        shapes=[line((-5,-4),(4,0),(5,0)),line((-5,4),(-4,4)),
                pin(str(no),"NO",-8,4,0), pin(str(nc),"NC",-8,-4,0),
                pin(str(com),"~",8,0,180)]
        c.units[k].append((71,y-4,8,8,shapes,list(map(str,[no,nc,com]))))
        c.wire((63,y-8),(53,y-8),(53,y-23),(-15,y-23))
        c.port(-15,y-23,c.pins[k][str(nc)][1],-1,20)
        exit_y = 162 if j else 68
        c.wire((79,y-4),(86,y-4),(86,exit_y),(134,exit_y))
        c.port(134,exit_y,c.pins[k][str(com)][1],1,20)
        b.note(78,y-12,"Ring" if j else "Tip")
    e=c.unit(q,126,80,6,18,"Coil / active low")
    x,n=e(2,-1,84)
    c.rail(x,84,n,-1)
    x,n=e(1,-1,94)
    c.port(x,94,n,-1,20)
    c.dot(106,94)
    c.vertical(rr(2),n,106,94)
    x,n=e(3,1,94)
    c.wire((x,94),(145,94),(145,115))
    b.label(x+1,94,n,1)
    e=c.unit(k,126,111,7,17)
    x,v=e("A1",1,115)
    assert n==v
    b.wire(x,115,145,115)
    c.dot(145,115)
    x,v=e("A2",1,124)
    c.rail(x,124,v,1)
    e=c.unit(d,126,140,6,14,"Flyback")
    x,v=e(1,1,144)
    assert n==v
    c.wire((145,115),(155,115),(155,144),(x,144))
    x,v=e(2,1,150)
    c.rail(x,150,v,1)
    b.note(-42,65,"One differential return / identical polarity at both ears",1.35)
    b.note(40,104,"NC to line. NO to headphone drivers.")
    b.note(40,108,"Keep both outputs muted during transfer.")
    b.note(40,112,"Never parallel the two amplifier outputs.")
