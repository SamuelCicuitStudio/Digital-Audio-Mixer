// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Hierarchical taps exist only in this simulation fixture. Production
// integration would require explicit, registered observer signals.
module tb_selected_tap;
    reg clk=0, rst=1, start=0, enable=1, ready=1;
    reg [31:0] tag=0;
    reg [1199:0] taps=0;
    reg [5:0] request=0;
    wire [31:0] value, published, missed, out_tag, drops;
    wire bank_ready, valid;
    wire [23:0] out_pcm;
    wire [5:0] out_lane;
    meter_bank bank(clk,rst,start,tag,taps,50'd0,8'd0,value,published,missed,bank_ready);
    selected_tap probe(clk,rst,start,tag,enable,request,
        bank.phase==1,bank.lane,bank.queue[23:0],
        bank.phase==5 && bank.lane==49,ready,valid,out_tag,out_lane,out_pcm,drops);

    always #4 clk=~clk;
    integer errors=0, complete=0, k, n, i, fd, base;
    reg [23:0] stimulus[0:7167];

    task check;
        input condition;
        begin
            if (condition !== 1'b1) begin
                $display("ERROR frame %h tap %0d tag %h valid %b drops %0d",tag,request,out_tag,valid,drops);
                errors=errors+1;
            end
        end
    endtask
    task launch;
        input [31:0] identity;
        input [5:0] sel;
        input [23:0] x;
        begin
            tag=identity;
            request=sel;
            for (i=0;i<50;i=i+1) taps[i*24 +: 24]=24'ha00000+i[23:0];
            if (sel<50) taps[sel*24 +: 24]=x;
            start=1;
            @(negedge clk);
            start=0;
            request=~sel;
            taps=0;
            tag=~identity;
        end
    endtask
    task scan;
        input [31:0] identity;
        input [5:0] sel;
        input [23:0] x;
        begin
            launch(identity,sel,x);
            repeat (250) @(negedge clk);
            check(bank.phase==0);
            complete=complete+1;
        end
    endtask
    task expect_sample;
        input [31:0] identity;
        input [5:0] sel;
        input [23:0] x;
        begin
            check(valid && out_tag===identity && out_lane===sel && out_pcm===x);
        end
    endtask
    initial begin
        $readmemh("tone.hex",stimulus);
        fd=$fopen("capture.txt","w");
        if (fd==0) begin $display("ERROR no capture"); $finish; end
        repeat (3) @(negedge clk);
        rst=0;
        for (k=0;k<64;k=k+1) begin
            scan(k,k[5:0],24'h800000+k[23:0]);
            if (k<50) expect_sample(k,k[5:0],24'h800000+k[23:0]);
            else check(!valid);
        end
        check(bank_ready && published==63 && missed==0 && drops==0);
        enable=0;
        scan(64,0,24'h123456);
        check(!valid);
        enable=1;
        launch(65,0,24'hffffff);
        repeat (249) @(negedge clk);
        check(!valid);
        scan(66,49,24'h7fffff);
        expect_sample(66,49,24'h7fffff);
        check(drops==1 && missed==1);
        ready=0;
        for (k=0;k<63;k=k+1) begin
            scan(67+k,12,24'h000001);
            expect_sample(66,49,24'h7fffff);
            check(drops==2+k);
        end
        // The original 64-frame meter window still closes during a stall.
        check(published==129 && missed==1);
        launch(130,48,24'hfffff0);
        repeat (249) @(negedge clk);
        ready=1;
        @(negedge clk);
        expect_sample(130,48,24'hfffff0);
        check(drops==64);
        ready=0;
        launch(131,12,24'h000010);
        repeat (7) @(negedge clk);
        rst=1;
        @(negedge clk);
        check(!valid && drops==0 && !bank_ready);
        rst=0; ready=1;

        // Minimum integral sample spacing at 125 MHz for 48, 96, 192 kHz.
        base=0;
        for (k=0;k<3;k=k+1) begin
            for (n=0;n<(1024<<k);n=n+1) begin
                scan(32'hffffff80+n,6'd12,stimulus[base+n]);
                expect_sample(32'hffffff80+n,6'd12,stimulus[base+n]);
                check(missed==0 && drops==0);
                $fdisplay(fd,"%08x %02x %06x",out_tag,out_lane,out_pcm);
                repeat ((2604>>k)-251) @(negedge clk);
                check(!valid);
            end
            base=base+(1024<<k);
        end
        $fclose(fd);
        if (errors==0) $display("PASS lanes=50 invalid=14 preempt=1 stalls=63 pcm=7168");
        else $display("FAILED %0d",errors);
        $finish;
    end
endmodule
