// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_pcie;
`ifdef BETTY_HOST_FIXTURE
    // Export one completed 96 kHz H2C period followed by its C2H period.
    // Each line is one AXI beat. The low byte occupies the lowest address.
    integer fixture, grants;
    initial begin
        fixture=$fopen("build/native/pcie-v1.txt","w");
        grants=$fopen("build/native/pcie-grants.txt","w");
        if(!grants) $fatal(1,"cannot create grant trace");
        if(!fixture) $fatal(1,"cannot create host fixture");
    end
`endif
    reg clk=0,pclk=0,clock_ok=1,rst=1,reset_n=0,operational=0;
    reg tick=0,allowed=0,command=0,rate96=1;
    reg [31:0] control=0,awaddr=0,wdata=0,araddr=0;
    reg [3:0] wstrb=0;
    reg awvalid=0,wvalid=0,bready=0,arvalid=0,rready=0;
    wire awready,wready,arready,bvalid,rvalid,write;
    wire [1:0] bresp,rresp;
    wire [31:0] rdata,token,state,received,sent,value,status;
    reg [287:0] capture=0;
    wire [287:0] playback;
    wire valid,active;
    reg [63:0] hdata=0;
    reg [7:0] hkeep=255;
    reg hvalid=0,hlast=0,cready=0;
    wire hready,cvalid,clast;
    wire [63:0] cdata;
    integer seq,lane,n;
    always #4 clk=!clk;
    always #5 if(clock_ok) pclk=!pclk;
    betty_host_bar bar(pclk,reset_n,awaddr,wdata,araddr,wstrb,
        awvalid,wvalid,bready,arvalid,rready,awready,wready,arready,bvalid,rvalid,
        bresp,rresp,rdata,token,state,received,sent,write,value);
    betty_pcie_audio #(30000,6000) dut(clk,rst,tick,rate96,allowed,command,control,
        capture,playback,valid,active,status,pclk,reset_n,operational,write,value,
        token,state,received,sent,hdata,hkeep,hvalid,hlast,hready,cdata,cvalid,clast,cready);
    task check;
        input cond;
        input [319:0] reason;
        begin
            if(cond!==1) begin
                $display("FAIL %s t=%0t status=%h state=%h seq=%0d",reason,$time,status,state,seq);
                $finish;
            end
        end
    endtask
    task spi;
        input [31:0] word;
        begin
            @(negedge clk);control=word;command=1;
            @(negedge clk);command=0;
        end
    endtask
    task post;
        input [31:0] word;
        input [3:0] mask;
        input first;
        begin
            @(negedge pclk);wdata=word;wstrb=mask;awaddr=20;
            awvalid=first;wvalid=!first;
            @(negedge pclk);awvalid=!first;wvalid=first;
            @(negedge pclk);awvalid=0;wvalid=0;
            repeat(3) @(negedge pclk);
            check(bvalid && bresp==(mask==15 ? 0 : 2),"BAR response or strobe");
            bready=1;@(negedge pclk);bready=0;
        end
    endtask
    task pulse;
        begin
            @(negedge clk);tick=1;
            @(negedge clk);tick=0;
        end
    endtask
    task prepare;
        input [15:0] id;
        begin
            repeat(20) @(negedge clk);
`ifdef BETTY_HOST_FIXTURE
            if(id==2) $fdisplay(grants,"%08x %08x %08x",status,token,state);
`endif
            spi({16'hb701,id});
            repeat(9) @(negedge pclk);
            check(token=={8'hb1,7'd0,rate96,id},"session offer");
`ifdef BETTY_HOST_FIXTURE
            if(id==2) $fdisplay(grants,"%08x %08x %08x",status,token,state);
`endif
        end
    endtask
    function [23:0] sample;
        input integer frame,slot;
        begin sample=24'h800123+frame*128+slot; end
    endfunction
    task frame;
        input integer id;
        integer i;
        begin
            for(i=0;i<8;i=i+1) begin
                @(negedge pclk);
                hdata=i==0 ? {id,token} : i==7 ? 0 :
                    {sample(id,2*i-1),8'd0,sample(id,2*i-2),8'd0};
                hlast=id%32==31 && i==7; hvalid=1;
                check(hready,"playback rejected");
`ifdef BETTY_HOST_FIXTURE
                if(token==32'hb1010002) $fdisplay(fixture,"%016x",hdata);
`endif
            end
            @(negedge pclk); hvalid=0; hlast=0;
        end
    endtask
    task start;
        begin
            post(token,15,0);
            for(seq=0;seq<32;seq=seq+1) frame(seq);
            repeat(9) @(negedge clk);
            check(status[4] && !active && received==32,"prefill and no implicit start");
`ifdef BETTY_HOST_FIXTURE
            if(token==32'hb1010002) $fdisplay(grants,"%08x %08x %08x",status,token,state);
`endif
            spi({16'hb703,token[15:0]});
            check(!active,"mid-frame grant");
            pulse;
            check(active && !valid,"sample boundary");
        end
    endtask
    reg [63:0] held;
    initial begin
        #2000000;
        check(0,"timeout");
    end
    initial begin
        repeat(10) @(negedge clk);rst=0;reset_n=1;
        repeat(600) @(negedge pclk);
        allowed=1;spi(32'hb7010001);
        check(!status[1],"absent endpoint");
        operational=1;allowed=0;
        repeat(10) @(negedge clk);
        spi(32'hb7010001);check(!status[1],"permission missing");
        allowed=1;
        prepare(1);
        post(token,7,0);check(!state[2],"partial BAR write accepted");
        @(negedge pclk);araddr=4;arvalid=1;
        @(negedge pclk);arvalid=0;araddr=0;
        repeat(3) @(negedge pclk);check(rvalid && rdata==token && !rresp,"read under stall");
        rready=1;@(negedge pclk);rready=0;
        spi(32'hb7030001);pulse;check(!active,"no driver");
        post(32'hb1010002,15,1);
        repeat(12) @(negedge clk);
        check(!active && status[7],"stale host key");
        prepare(2);start;
        for(seq=0;seq<32;seq=seq+1) begin
            for(lane=0;lane<12;lane=lane+1)
                capture[24*lane+:24]=sample(seq+10,lane);
            pulse;
            check(valid,"no playback");
            for(lane=0;lane<12;lane=lane+1)
                check(playback[24*lane+:24]==sample(seq,lane),"playback slot");
            repeat(6) @(negedge pclk);
`ifdef BETTY_HOST_FIXTURE
            if(seq==0) $fdisplay(grants,"%08x %08x %08x",status,token,state);
`endif
            for(n=0;n<8;n=n+1) begin
                held=cdata;
                repeat(2) @(negedge pclk);
                check(cvalid && cdata==held && clast==(seq==31 && n==7),"AXIS capture stall");
`ifdef BETTY_HOST_FIXTURE
                $fdisplay(fixture,"%016x",held);
`endif
                if(n==0) check(cdata=={seq,token},"capture header");
                if(n>0 && n<7) check(cdata==(seq<16 ? 64'd0 :
                    {sample(seq+10,n*2-1),8'd0,sample(seq+10,n*2-2),8'd0}),"capture slot or warmup");
                cready=1;@(negedge pclk);cready=0;
            end
        end
        check(sent==32,"capture counter");
`ifdef BETTY_HOST_FIXTURE
        $fclose(fixture);
`endif
        pulse;check(!active && !valid && status[7],"underrun");
`ifdef BETTY_HOST_FIXTURE
        $fdisplay(grants,"%08x %08x %08x",status,token,state);
        $fclose(grants);
`endif
        spi(32'hb7010002);check(!status[1],"replay");
        prepare(3);post(token,15,1);
        hvalid=1;hlast=1;hdata={32'd0,token};
        @(negedge pclk);hvalid=0;hlast=0;
        repeat(12) @(negedge clk);
        check(!status[1] && status[7],"malformed TLAST");
        rate96=0;prepare(4);start;
        allowed=0;
        repeat(3) @(negedge clk);
        check(!active && !status[1],"power revoke");
        allowed=1;prepare(5);start;
        operational=0;
        repeat(8) @(negedge clk);
        check(!active && !status[1],"link loss");
        operational=1;prepare(6);start;
        repeat(6010) @(negedge pclk);
        check(!active && !status[1],"heartbeat expiry");
        prepare(7);start;
        clock_ok=0;
        repeat(4120) @(negedge clk);
        check(!active && !status[1],"stopped user clock");
        clock_ok=1;
        repeat(660) @(negedge pclk);
        prepare(8);start;
        pulse;repeat(8) @(negedge pclk);
        check(cvalid,"outstanding capture");
        held=cdata;
        spi(0);check(!active && !status[7],"intentional stop");
        repeat(8) @(negedge pclk);
        check(cvalid && cdata==held && state[5],"stalled word changed on revoke");
        cready=1;@(negedge pclk);cready=0;
        check(!cvalid && !state[5],"capture did not drain");
        prepare(9);
        repeat(30010) @(negedge clk);
        check(!status[1] && status[7],"expired supervisor");
        // Reset the endpoint between mixer edges while the user clock
        // is frozen. Both queue ends must be held until local release.
        prepare(10);start;
        @(negedge pclk);clock_ok=0;
        #1 reset_n=0;
        repeat(4) @(negedge clk);
        check(!active && !valid && !status[1] && dut.creset && dut.preset,
              "endpoint reset with stopped user clock");
        clock_ok=1;
        repeat(6) @(negedge pclk);
        reset_n=1;
        repeat(660) @(negedge pclk);
        check(!state[4] && !token && !hready && !cvalid,"stale session after reset");
        prepare(11);start;
        pulse;check(valid,"new session silent after reset");
        spi(0);
        $display("PASS pcie two rates, 384 bidirectional slots, BAR stalls, authority, expiry and fault isolation");
        $finish;
    end
endmodule
