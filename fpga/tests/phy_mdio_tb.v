// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module phy_mdio_tb;
    reg clk=0,rst=1,power=0,request=0,issue=0,reply=0;
    reg [31:0] command=0;
    wire [31:0] status;
    wire mdo,drive,mdc,reset_n;
    wire mdi=drive ? mdo : (reply ? phy_bit : 1'b1);
    reg phy_bit=1;
    reg [15:0] value=16'hac02;
    reg [63:0] serial=0;
    reg [63:0] drivers=0;
    integer pulses=0;
    always #4 clk=~clk;
    wire link_up;
    phy_mdio #(25,16,5000) dut(clk,rst,power,request,issue,command,mdi,
        mdo,drive,mdc,reset_n,status,link_up);
    always @(posedge mdc) begin
        serial={serial[62:0],mdi};
        drivers={drivers[62:0],drive};
        pulses=pulses+1;
    end
    always @(negedge mdc) begin
        if(pulses==47) phy_bit=0;
        else if(pulses>=48 && pulses<64) phy_bit=value[63-pulses];
        else phy_bit=1;
    end
    task submit(input is_control,input [31:0] word);
        begin
            @(negedge clk); request=is_control; issue=!is_control; command=word;
            @(negedge clk); request=0; issue=0;
        end
    endtask
    task transfer(input wr,input ack);
        time start;
        begin
            pulses=0; reply=ack;
            submit(0,{wr,4'ha,1'b0,5'd3,5'd17,wr ? 16'h8255 : 16'h0000});
            start=$time;
            if(!status[31] || status[29]) $fatal(1,"No start");
            wait(status[29]); #1;
            if(pulses!=64 || $time-start!=25597 || status[31] || drive || mdc)
                $fatal(1,"Clock count or idle");
            if(status[27:24]!=10 || status[28]!==(!wr && !ack)) $fatal(1,"Status");
            if(serial[63:18]!=={32'hffffffff,2'b01,wr ? 2'b01 : 2'b10,5'd3,5'd17})
                $fatal(1,"Header");
            if(wr) begin
                if(!(&drivers) || serial[17:0]!=={2'b10,16'h8255}) $fatal(1,"Write");
            end else if(drivers!=={46'h3fffffffffff,18'd0} ||
                        (ack && status[15:0]!==value)) $fatal(1,"Read turnaround");
        end
    endtask
    initial begin
        repeat(3) @(negedge clk); rst=0; power=1;
        submit(1,32'h4e455401);
        submit(0,0);
        repeat(18) @(negedge clk);
        if(reset_n || status[31] || drive) $fatal(1,"Early release");
        wait(reset_n); repeat(14) @(negedge clk);
        if(status[30]) $fatal(1,"Early ready");
        wait(status[30]);
        transfer(0,1);
        if(!link_up) $fatal(1,"Gigabit missing");
        repeat(5000) @(posedge clk);
        #1;
        if(link_up) $fatal(1,"Stale link");
        transfer(0,1);
        value=16'h6c02; transfer(0,1);
        if(link_up) $fatal(1,"Accepted 100 Mbps");
        value=16'hac02;
        transfer(0,1); transfer(1,0); transfer(0,0);
        submit(0,32'h02000000);
        if(status[31:28]!==4'b0111 || drive) $fatal(1,"Invalid address");
        submit(0,0); repeat(60) @(negedge clk); submit(0,0);
        wait(status[29]); if(!status[28]) $fatal(1,"Overlap");
        submit(0,0); wait(mdc); power=0; repeat(2) @(negedge clk);
        if(drive || reset_n || status!==0 || mdc) $fatal(1,"Power loss");
        power=1; repeat(50) @(negedge clk);
        if(reset_n) $fatal(1,"Stale enable");
        $display("PASS MDIO power, timing, read, write, missing PHY, invalid address, overlap and revocation");
        $finish;
    end
    initial #260000 $fatal(1,"MDIO timeout");
endmodule
