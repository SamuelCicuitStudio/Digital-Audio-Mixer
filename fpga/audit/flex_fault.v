// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One forced cycle at the actual three-bit state node, then release it.
// Run identically on RTL and the independently mapped xc7 guard.
module tb_flex_fault;
    reg clk=0, rst=1, tick=0, request=0, confirm=0;
    reg [31:0] data=0;
    wire [11:0] active,changed;
    wire [1:0] rate;
    wire linked,started;
    wire [5:0] level;
    wire [31:0] txn,summary;
    flex_guard dut(clk,rst,tick,request,confirm,data,active,rate,linked,started,
        changed,level,txn,summary);
    wire [2:0] state=txn[26:24];
    reg [11:0] held;
    reg [23:0] identity;
    integer origin,strobe,command,i,checked,cases;
    always #5 clk=~clk;
    task advance; begin @(posedge clk); @(negedge clk); end endtask
    task fail;
        begin
            $display("FAIL flex_fault origin=%0d tick=%b command=%0d state=%d level=%d active=%h changed=%h",
                origin,tick,command,state,level,active,changed);
            $finish;
            #1;
        end
    endtask
    task observe;
        begin
            if(state!==7 || level!==0 || changed!==4095 || active!==held ||
               started!==1 || rate!==1 || linked!==0 || txn[23:0]!==identity ||
               summary[19:0]!=={8'b0,held})fail;
            checked=checked+1;
        end
    endtask
    initial begin
        cases=0;checked=0;
        for(origin=0;origin<=6;origin=origin+1)
        for(strobe=0;strobe<2;strobe=strobe+1)
        for(command=0;command<4;command=command+1)begin
            rst=1;tick=0;request=0;confirm=0;data=0;
            repeat(4)advance;rst=0;tick=1;advance;
            if(state!==0 || active!==63 || changed!==0 || level!==32)fail;
            if(origin>0)begin
                request=1;data=32'h0004007e;
                advance;request=0;
                if(origin>1)repeat(32)advance;
                if(origin>2)advance;
                if(origin>3)begin
                    confirm=1;data={8'h51,txn[23:0]};advance;confirm=0;
                end
                if(origin>4)begin
                    confirm=1;data={8'ha2,txn[23:0]};advance;confirm=0;
                end
                if(origin>5)repeat(10)advance;
            end
            if(state!==origin[2:0])fail;
            identity=txn[23:0];held=active;
            tick=strobe[0];
            request=command[0];confirm=command[1];
            data=request ? 32'h00040fff : {origin==4 ? 8'ha2 : 8'h51,identity};
            force dut.state=3'd7;
            advance;release dut.state;#1;observe;
            // Both valid acknowledgements and an ordinary request must fail.
            for(i=0;i<8;i=i+1)begin
                request=i[0];confirm=!request;
                data=request ? 32'h00040fff : {i[1] ? 8'ha2 : 8'h51,identity};
                advance;observe;
            end
            tick=!tick;request=0;confirm=0;repeat(4)begin advance;observe;end
            rst=1;advance;
            if(state!==0 || started!==0 || active!==63 || changed!==0 || level!==32)fail;
            cases=cases+1;
        end
        if(cases!=56 || checked!=728)fail;
        $display("PASS flex_fault origins=7 tick=2 commands=4 cases=%0d held=%0d resets=56",cases,checked);
        $finish;
    end
endmodule
