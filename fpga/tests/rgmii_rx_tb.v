// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module rgmii_rx_tb;
    reg rx=0,core=0,clear=0,run=1,ctl=0;
    reg [3:0] pins=0;
    wire valid,drop;
    wire [7:0] data;
    always #4 rx=~rx;
    always #4.013 if(run) core=~core;
    // Exercise the regional clock arriving after the input capture clock.
    // Loopback tests also exercise coincident clocks.
    wire regional;
    assign #0.6 regional = rx;
    rgmii_rx dut(regional,rx,core,clear,1'b1,pins,ctl,valid,data,drop);
    integer expected[0:31],sizes[0:31];
    integer sent=0,received=0,pos=0,idle=0,drops=0;
    always @(negedge rx) if(drop) drops=drops+1;
    always @(negedge core) begin
        if(clear) begin pos=0; idle=0; end
        else if(valid) begin
            if(received>=sent) $fatal(1,"Unexpected frame");
            if(!pos && received && idle<12) $fatal(1,"Gap %d",idle);
            if(data!==((expected[received]+pos)&255))
                $fatal(1,"Frame %d offset %d data %x",received,pos,data);
            pos=pos+1; idle=0;
        end else begin
            if(pos) begin
                if(pos!=sizes[received]) $fatal(1,"Interrupted frame %d bytes",pos);
                received=received+1; pos=0;
            end
            idle=idle+1;
        end
    end
    task octet(input [7:0] value,input dv,input err);
        begin
            @(negedge rx); #1; pins=value[3:0]; ctl=dv;
            @(posedge rx); #1; pins=value[7:4]; ctl=dv^err;
        end
    endtask
    task frame(input integer n,input integer seed,input integer fault,input accept);
        integer i;
        begin
            if(accept) begin
                expected[sent]=seed; sizes[sent]=n; sent=sent+1;
            end
            for(i=0;i<n;i=i+1) octet(seed+i,1,i==fault);
            repeat(12) octet(8'hdd,0,0);
        end
    endtask
    integer j;
    initial begin
        #1 clear=1; #31 clear=0;
        repeat(12) octet(0,0,0);
        frame(72,17,-1,1);
        frame(366,41,-1,1);
        frame(1526,128,-1,1);
        frame(1527,3,-1,0);
        frame(71,9,-1,0);
        frame(80,6,0,0);
        frame(80,7,42,0);
        frame(80,8,79,0);
        wait(sent==received);
        @(negedge core); run=0;
        for(j=0;j<6;j=j+1) frame(72,j+85,-1,j<4);
        run=1; wait(sent==received);
        if(drops!=7) $fatal(1,"Dropped %d frames",drops);
        // Reset inside a frame. Its tail is long enough to look like a
        // new frame unless the input waits for a physical idle.
        repeat(35) octet(8'h55,1,0);
        clear=1; repeat(5) octet(8'h55,1,0);
        clear=0; repeat(90) octet(8'h55,1,0);
        repeat(12) octet(0,0,0);
        for(j=0;j<12;j=j+1) frame(366,19*j,-1,1);
        wait(sent==received); repeat(100) @(posedge core);
        if(received!=19 || drops!=7) $fatal(1,"Counts");
        $display("PASS RGMII RX: 19 complete frames, 7 drops, reset, wrap, asynchronous clocks");
        $finish;
    end
    initial #500000 $fatal(1,"Timeout");
endmodule
