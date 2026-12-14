// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Six complete boxes. Byte links, synchronous supervisor, ideal disciplined
// ticks with fractional periods. Generic Verilog-2001, no physical I/O.
module tb_full_line;
    reg clk=0,rst=1,tick=0,wr=0,fs=0,bclk=0;
    reg [15:0] addr;
    reg [191:0] d;
    reg [11:0] mic;
    reg [1:0] usb;
    reg [31:0] cfg[0:758];
    reg [7:0] packets[0:83447];
    reg [7:0] arp[0:59];
    reg rv=0,write=0,last=0;
    reg [7:0] din,mgmt;
    wire [21:0] link[0:5];
    wire [335:0] dac[0:5];
    wire [7:0] tx[0:5];
    wire [5:0] tv,ready,enabled,grant,bad,meter_live;
    wire [9:0] maximum[0:5];
    integer pc,rate,i,j,q,n,t,p,phase,period,residue,fraction,bytes,checks,scenario,start_at,stop_at;
    integer u,k,step,rounds;
    reg [31:0] word,digest;
    reg [23:0] expected,left;
    reg [95:0] ids;
    reg [7:0] byte_out;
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
            .usb_clk(serial_q),.usb_fs(sync_pin),.adc_in(pins[2*g+:2]),.usb_in(playback_pins),
            .link_in({east,west}),.link_out(link[g]),.rx_valid(rv && pc==g),.rx_data(din),
            .tx_valid(tv[g]),.tx_data(tx[g]),.write(write && pc==g),.last(last),
            .mgmt_byte(mgmt),.consume(1'b0),.audio_ready(ready[g]),.usb_enabled(enabled[g]),
            .network_up(1'b1),.host_session(pc==g));
        assign grant[g]=unit_box.owner;
        assign maximum[g]=unit_box.mixer.high_water;
        assign meter_live[g]=unit_box.mixer.bank_ready;
        assign dac[g]=unit_box.outputs;
        assign bad[g]=unit_box.group.elected!=12 || unit_box.mixer.misses!=0 ||
            unit_box.mixer.error || unit_box.mixer.meter_missed!=0 || unit_box.group.err_a!=0 ||
            unit_box.group.err_b!=0 || unit_box.bad!=0 || unit_box.overruns!=0 ||
            unit_box.drops!=0 || unit_box.rejected!=0 || unit_box.mixer.live!=4095;
    end endgenerate
    task fail;
        begin
            $display("FAIL line pc=%0d rate=%0d n=%0d t=%0d unit=%0d ready=%b enabled=%b owner=%b bad=%b tx=%0d",
                pc,rate,n,t,u,ready,enabled,grant,bad,bytes);
            $display("dac=%h left=%h return=%h peak=%d",dac[u],left,expected,maximum[u]);
            $display("unit0 config=%b pending=%b fault=%b masks=%h live=%h raw=%h misses=%d inputs=%h bytes=%h",
                boards[0].unit_box.mixer.configured,boards[0].unit_box.mixer.waiting,boards[0].unit_box.mixer.error,
                boards[0].unit_box.mixer.loaded,boards[0].unit_box.mixer.live,boards[0].unit_box.raw[23:0],
                boards[0].unit_box.mixer.misses,boards[0].unit_box.inputs,byte_out);
            $display("bank count=%0d rows=%0d cost=%0d digest=%h adc_err=%b line=%h",
                boards[0].unit_box.mixer.matrix.table_mem.count,boards[0].unit_box.mixer.matrix.table_mem.rows,
                boards[0].unit_box.mixer.matrix.table_mem.cost,boards[0].unit_box.mixer.matrix.table_mem.digest,
                boards[0].unit_box.adc_errors, boards[0].unit_box.active);
            $finish;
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
    initial begin
        $readmemh("system.cfg",cfg);
        $readmemh("system.arp",arp);
        $readmemh("line.hex",packets);
        if(!$value$plusargs("first=%d",start_at)) start_at=0;
        if(!$value$plusargs("stop=%d",stop_at)) stop_at=9;
        if(start_at<0 || stop_at>9 || stop_at<=start_at) fail;
        checks=0; rounds=0;
        for(scenario=start_at;scenario<stop_at;scenario=scenario+1) begin
            rate=scenario/3;
            pc=scenario%3==0 ? 0 : scenario%3==1 ? 2 : 5;
            rst=1; wr=0; tick=0; bclk=0; fs=0; write=0; rv=0;
            repeat(6) @(negedge clk); rst=0;
            configure;
            residue=0; fraction=0; p=8;
            for(n=0;n<76;n=n+1) begin
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                bytes=0;
                for(t=0;t<period;t=t+1) begin
                    tick=t==0; rv=t<366;
                    if(rv) din=packets[(rate*76+n)*366+t];
                    write=t>=5 && t<65; last=t==64;
                    if(write) mgmt=arp[t-5];
                    wr=0;
                    if(n==26 && t<90) begin
                        wr=1;
                        case(t)
                            0: begin addr=2; word=28; end
                            1: begin addr=3; word=2; end
                            2: begin addr=2304; word=0; digest=32'h42545901; end
                            89: begin addr=2306; word=digest; end
                            default: begin
                                addr=2305; word=job(t-3,1);
                                digest={digest[26:0],digest[31:27]}^word;
                            end
                        endcase
                        for(i=0;i<6;i=i+1) d[32*i+:32]=word;
                    end
                    if(n==32 && t<=585) begin
                        wr=1; addr=t==585 ? 2049 : 1024+t;
                        for(i=0;i<6;i=i+1) d[32*i+:32]=cfg[t];
                    end
                    fraction=fraction+512;
                    if(fraction>=period) begin
                        fraction=fraction-period; #1;
                        if(!bclk) begin
                            fs=p==255;
                            for(i=0;i<6;i=i+1) begin
                                word=(i+1)*65536;
                                mic[2*i+:2]=p%32<24 && word[23-p%32] ? 3 : 0;
                            end
                            usb=(p%32==3 || p%32==2) ? 3 : 0;
                            p=(p+1)%256; #1; bclk=1;
                        end else bclk=0;
                    end
                    @(negedge clk);
                    if(n>=24 && tv[pc]) begin
                        byte_out=tx[pc];
                        if(bytes>=74 && bytes<=314 && (bytes-74)%48==0 &&
                            byte_out!==(1+(bytes-74)/48)) fail;
                        bytes=bytes+1;
                    end
                end
                if(n==1 && (ready!==63 || boards[0].unit_box.mixer.error)) fail;
                if(n>=24) begin
                    expected=1262674+(n-5)*41237+6*3181-8388608;
                    step=n<28 ? 0 : n>43 ? 16 : n-27;
                    left=65536-8192*step;
                    if(bad!==0 || ready!==63 || grant!==(1<<pc) || enabled!==(1<<pc) ||
                        bytes!=438) fail;
                    for(u=0;u<6;u=u+1) begin
                        if(dac[u][311:288]!==left || dac[u][335:312]!==24'h060000 ||
                            (u!=5 && (dac[u][167:144]!==expected ||
                             dac[u][191:168]!==(u==pc ? 24'h300000 : 24'd0))) ||
                            dac[u][23:0]!==0 || (n>=28 && maximum[u]!==616)) fail;
                        checks=checks+1;
                    end
                end
            end
            if(meter_live!==63) fail;
            rounds=rounds+1;
            $display("LINE rate=%0d pc=%0d frames=76 checked=312 peak=%0d",48000<<rate,pc,maximum[pc]);
        end
        if(checks!=rounds*312) fail;
        $display("PASS full_line rounds=%0d checks=%0d",rounds,checks);
        $finish;
    end
endmodule
