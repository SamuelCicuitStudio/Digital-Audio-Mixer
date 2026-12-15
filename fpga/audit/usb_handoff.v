// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Move Ethernet service among six complete boxes. Byte links, synchronous supervisor, ideal disciplined
// ticks with fractional periods. Generic Verilog-2001, no physical I/O.
module tb_usb_handoff;
    wire [1:0] recording[0:5];
    reg clk=0,rst=1,tick=0,wr=0,fs=0,bclk=0;
    reg [15:0] addr;
    reg [191:0] d;
    reg [11:0] mic;
    reg [1:0] usb;
    reg [31:0] cfg[0:758];
    wire [21:0] link[0:5];
    wire [335:0] dac[0:5];
    wire [5:0] ready,enabled,grant,bad;
    integer pc,rate,i,j,n,t,p,period,residue,fraction,checks;
    integer u,k,trace;
    reg [31:0] word,digest;
    reg [95:0] ids;
    always #4 clk=~clk;
    // The real supervisor presents registered bus words. A uniform one-clock
    // adapter also makes setup explicit across event and compiled simulators.
    reg write_q=0;
    reg serial_q=0;
    reg [11:0] pins;
    reg [1:0] playback_pins;
    reg sync_pin;
    // Drive serial bits from registers before launching the delayed edge.
    always @(posedge clk) begin
        sync_pin<=fs; pins<=mic; playback_pins<=usb;
    end
    always @(negedge clk) serial_q<=bclk;
    reg [15:0] address_q;
    reg [191:0] data_q;
    always @(posedge clk) begin
        write_q<=wr && !rst;
        address_q<=addr;
        data_q<=d;
    end
    genvar g;
    generate for(g=0;g<6;g=g+1) begin: boards
        wire [10:0] west,east;
        if(g==0) assign west=0;
        else assign west=link[g-1][21:11];
        if(g==5) assign east=0;
        else assign east=link[g+1][10:0];
        betty_system unit_box(.clk(clk),.rst(rst),.tick(tick),.mute(1'b0),.heartbeat(1'b1),
            .attached(1'b1),.wr(write_q),.addr(address_q),.data(data_q[32*g+:32]),.adc_clk(serial_q),.adc_fs(sync_pin),
            .usb_out(recording[g]),.usb_clk(serial_q),.usb_fs(sync_pin),.adc_in(pins[2*g+:2]),.usb_in(playback_pins),
            .link_in({east,west}),.link_out(link[g]),.rx_valid(1'b0),.rx_data(8'd0),
            .write(1'b0),.last(1'b0),.mgmt_byte(8'd0),.consume(1'b0),.audio_ready(ready[g]),.usb_enabled(enabled[g]),
            .network_up(1'b1),.host_session(pc==g));
        assign grant[g]=unit_box.owner;
        assign dac[g]=unit_box.outputs;
        assign bad[g]=unit_box.group.elected!=12 || unit_box.mixer.misses!=0 ||
            unit_box.mixer.error || unit_box.mixer.meter_missed!=0 || unit_box.group.err_a!=0 ||
            unit_box.group.err_b!=0 || unit_box.bad!=0 || unit_box.overruns!=0 ||
            unit_box.drops!=0 || unit_box.rejected!=0 || unit_box.mixer.live!=4095;
    end endgenerate
    task fail;
        begin
            $display("FAIL handoff pc=%0d rate=%0d n=%0d t=%0d ready=%b enabled=%b owner=%b bad=%b",
                pc,rate,n,t,ready,enabled,grant,bad);
            $finish;
            #1;
        end
    endtask
    task strobe;
        input [15:0] a;
        begin wr=1; addr=a; @(negedge clk); wr=0; end
    endtask
    task broadcast;
        input [15:0] a;
        input [31:0] value;
        begin
            for(i=0;i<6;i=i+1) d[32*i+:32]=value;
            strobe(a);
        end
    endtask
    function [31:0] job;
        input integer id;
        input flip;
        integer src;
        begin
            // 72 nonzero terms cancel in pairs, then 14 final terms.
            case(id)
                72: src=36;
                73: src=96;
                80: src=42;
                81: src=24;
                default: src=12+(id/2)%6;
            endcase
            job=(src<<18) | (id<72 ? (id%2==0 ? 4096 : 258048) :
                32'h04000000 | (id==72 && flip ? 229376 : 32768));
        end
    endfunction
    task configure;
        begin
            for(i=0;i<6;i=i+1) d[32*i+:32]=(12<<16)+10+i;
            strobe(512);
            for(i=0;i<6;i=i+1) d[32*i+:32]=i+((5-i)<<4)+(i<<8);
            strobe(513);
            for(j=0;j<6;j=j+1) begin
                for(i=0;i<6;i=i+1) begin
                    ids=0;
                    for(k=0;k<5;k=k+1)
                        if(j<3 && k<i) ids[16*k+:16]=10+i-1-k;
                        else if(j>=3 && k<5-i) ids[16*k+:16]=10+i+1+k;
                    d[32*i+:32]=ids[32*(j%3)+:32];
                end
                strobe(514+j);
            end
            broadcast(520,1); broadcast(521,1); broadcast(522,4); broadcast(524,5);
            broadcast(526,1); broadcast(536,64);
            for(i=0;i<6;i=i+1) d[32*i+:32]=(1<<20)+(rate<<18)+(i==5 ? 4095 : 63);
            strobe(0);
            repeat(10) broadcast(532,0);
            for(j=0;j<585;j=j+1) broadcast(1024+j,cfg[j]);
            broadcast(2048,0);
            broadcast(534,4); broadcast(534,7); broadcast(533,0);
            broadcast(2304,0); digest=32'h42545901;
            for(j=0;j<86;j=j+1) begin
                word=job(j,0); broadcast(2305,word);
                digest={digest[26:0],digest[31:27]}^word;
            end
            repeat(2) @(negedge clk);
            broadcast(2306,digest);
            repeat(2) @(negedge clk);
        end
    endtask
    // PIN monitor. The PC moves at a tick eight bits into slot zero.
    // Keep every USB cable connected and each converter streaming.
    integer first_owner,first_capture,live,segments,record_frame;
    integer board,lane,idx,channel,edge_count;
    reg [31:0] source_sample,expected_sample;
    reg [5:0] target;
    function [31:0] sample;
        input integer device,frame,slot;
        begin
            sample={4'he,device[3:0],frame[11:0],slot[3:0],8'h00};
        end
    endfunction
    task exchange;
        begin
            fs=p==255;
            record_frame=n+(p<8 ? 1 : 0);
            idx=31-p%32;
            for(board=0;board<6;board=board+1)begin
                for(lane=0;lane<2;lane=lane+1)begin
                    channel=lane*8+p/32;
                    source_sample=sample(board,record_frame,channel);
                    mic[2*board+lane]=source_sample[idx];
                    expected_sample=0;
                    if(board==pc && first_owner>=0 && record_frame>=first_owner+4 &&
                       channel<(board==5 ? 12 : 6))begin
                        // The first clean tag must be later than the new
                        // grant. A complete frame takes three sample times.
                        expected_sample=sample(board,record_frame-3,channel);
                        if(p==0 && lane==0)live=live+1;
                    end
                    if(recording[board][lane]!==expected_sample[idx])begin
                        $display("PIN board=%0d frame=%0d channel=%0d bit=%0d got=%b word=%h first_owner=%0d",
                            board,record_frame,channel,idx,recording[board][lane],expected_sample,first_owner);
                        fail;
                    end
                    if(recording[board][lane]===1 && first_capture<0)first_capture=record_frame;
                end
            end
            usb=(p%32==3 || p%32==2) ? 3 : 0;
            $fdisplay(trace,"%0d %0d %0d %03x",rate,n,edge_count,
                {recording[5],recording[4],recording[3],recording[2],recording[1],recording[0]});
            edge_count=edge_count+1;
            p=(p+1)%256;
        end
    endtask
    initial begin
        $readmemh("system.cfg",cfg);
        trace=$fopen("recording.log","w");
        if(!trace)fail;
        segments=0;checks=0;u=0;
        for(rate=0;rate<2;rate=rate+1)begin
            pc=0;rst=1;wr=0;tick=0;bclk=0;fs=0;mic=0;usb=0;
            repeat(6)@(negedge clk);rst=0;
            configure;
            residue=0;fraction=0;p=8;
            // All ordered transitions among both ends and the leader.
            for(n=0;n<252;n=n+1)begin
                if(n%36==0)begin
                    case(n/36)
                        0,3,6: pc=0;
                        1,5: pc=5;
                        2,4: pc=2;
                    endcase
                    target=6'b000001<<pc;
                    first_owner=-1;first_capture=-1;live=0;
                end
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                edge_count=0;
                for(t=0;t<period;t=t+1)begin
                    tick=t==0;
                    fraction=fraction+512;
                    if(fraction>=period)begin
                        fraction=fraction-period;#1;
                        if(!bclk)begin exchange;#1;bclk=1;end
                        else bclk=0;
                    end
                    @(negedge clk);
                    if((grant & ~target)!==0 || (enabled & ~grant)!==0)fail;
                    if(grant==target && first_owner<0)first_owner=n;
                    if(first_owner>=0 && grant!==target)fail;
                end
                if(edge_count!=256 || p!=8)fail;
                if(n>=24 && (bad!==0 || ready!==63))fail;
                for(u=0;u<5;u=u+1)begin
                    if(dac[u][191:168]!==((u==pc && first_owner>=0 && n>=first_owner+2)
                       ? 24'h300000 : 24'd0))fail;
                    checks=checks+1;
                end
                if(n%36==35)begin
                    if(first_owner<0 || enabled!==target || first_capture!=first_owner+4 || live<12)fail;
                    $display("MOVE rate=%0d start=%0d pc=%0d grant=%0d fresh=%0d starts=%0d",
                        48000<<rate,n-35,pc,first_owner,first_capture,live);
                    segments=segments+1;
                end
            end
        end
        $fclose(trace);
        if(segments!=14 || checks!=2520)fail;
        $display("PASS handoff moves=12 sessions=14 frames=504 return_checks=%0d",checks);
        $finish;
    end
endmodule
