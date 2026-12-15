// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Simultaneous cold start, carrier on every member. Exercise complete and
// broken scans in both directions using the actual kind-8 serial byte stream.
module tb_idle_scan;
    reg clk=0,rst=1,tick=0;
    integer units,leader,pc,gap,damage,round,scenario;
    integer checks,idles,claims,breaks,restores,slowest;
    integer first,depth,travel,err;
    reg quick;
    reg [2:0] last_member;
    reg [5:0] target,coordinators,break_a,break_b;
    reg [1:0] injection;
    reg [31:0] seq;
    reg [5:0] sessions,members;
    wire [5:0] owner,windows;
    wire [5:0] selected[0:5];
    wire [31:0] errors[0:5];
    wire [21:0] line[0:5];
    wire [5:0] active=owner & members;
    wire [6:0] present={1'b0,members};
    always #4 clk=~clk;

    // Damage only the direction carrying requests from the far endpoint
    // towards the leader. Leave the grant path in the other direction intact.
    function [10:0] inject;
        input [10:0] msg;
        input [1:0] fault;
        begin
            if(fault==0) inject=msg;
            else if(fault==1) inject=0;
            else inject=msg ^ (msg[10] && msg[8] ? 11'd1 : 11'd0);
        end
    endfunction
    genvar g;
    generate for(g=0;g<6;g=g+1)begin: nodes
        wire [10:0] a,b;
        if(g==0) assign a=0;
        else assign a=inject(line[g-1][21:11],break_a[g] ? injection : 2'd0);
        if(g==5) assign b=0;
        else assign b=!present[g+1] ? 0 :
            inject(line[g+1][10:0],break_b[g] ? injection : 2'd0);
        localparam [2:0] INDEX=g;
        wire [2:0] slot_number=scenario[0] ? last_member-INDEX : INDEX;
        gateway unit_gateway(clk,rst || !members[g],tick,coordinators[g],1'b1,sessions[g],
`ifndef OLD_GATEWAY
            g!=0,present[g+1],
`endif
            slot_number,32'd17,seq,16'd9,{b,a},line[g],windows[g],owner[g],
            selected[g],errors[g]);
    end endgenerate

    task fail;
        input integer reason;
        begin
            $display("FAIL idle_scan reason=%0d units=%0d leader=%0d pc=%0d link=%0d damage=%0d round=%0d owner=%b",
                reason,units,leader,pc,gap,damage,round,owner);
            $finish;
        end
    endtask
    always @(negedge clk) if(!rst) begin
        if((^active===1'bx) || (active & (active-1'b1))!=0)fail(1);
        if((active & ~target)!=0)fail(2);
    end
    task trial;
        integer rounds,expected;
        begin
            rst=1;tick=0;seq=32'hfffffffd;first=-1;
            // Drive the DUT from stable test inputs only. Simulator loop
            // variables must never also serve as DUT port signals.
            members=(6'd1<<units)-1'b1;
            last_member=units[2:0]-1'b1;
            coordinators=6'd1<<leader;
            break_a=gap>=0 && gap<leader ? 6'd1<<(gap+1) : 6'd0;
            break_b=gap>=leader ? 6'd1<<gap : 6'd0;
            injection=0;
            sessions=pc<0 ? 6'd0 : 6'd1<<pc;
            target=pc<0 ? coordinators : sessions;
            depth=(leader>units-1-leader) ? leader : units-1-leader;
            travel=(pc>leader) ? pc-leader : leader-pc;
            // Round zero launches the first edge reports. A remote claim
            // waits for both request paths then travels back to the PC.
            expected=pc<0 ? depth : pc==leader ? 0 : depth+travel;
            rounds=damage==0 ? 14 : 70;
            repeat(4)@(negedge clk);
            rst=0;
            for(round=0;round<rounds;round=round+1)begin
                injection=(round<14 || (round>=30 && round<50)) ? damage[1:0] : 2'd0;
                tick=1;@(negedge clk);tick=0;
                if(active!=0 && first<0)first=round;
                if(damage==0)begin
                    if(active!==(round>=expected ? target : 6'd0))fail(3);
                end else begin
                    if((round<14 || (round>=42 && round<50)) && active!==0)fail(4);
                    if(((round>=25 && round<30) || round>=64) && active!==target)fail(5);
                    if(round==13)begin
                        err=gap<leader ? gap+1 : gap;
                        if(damage==2 && errors[err]==0)fail(6);
                        if(damage==1 && errors[err]!=0)fail(7);
                    end
                end
                repeat(650)@(negedge clk);seq=seq+1'b1;
                checks=checks+1;
            end
            if(damage==0)begin
                if(first!=expected)fail(8);
                if(pc<0)idles=idles+1;
                else claims=claims+1;
                if(first>slowest)slowest=first;
            end else begin
                breaks=breaks+1;restores=restores+2;
            end
            rst=1;
            scenario=scenario+1;
        end
    endtask
    initial begin
        scenario=0;checks=0;idles=0;claims=0;breaks=0;restores=0;slowest=0;
        quick=$test$plusargs("quick")!=0;
        for(units=2;units<=6;units=units+1)
            for(leader=0;leader<units;leader=leader+1)begin
                if(!quick || (units==6 && leader==2))begin
                    gap=-1;damage=0;
                    for(pc=units-1;pc>=-1;pc=pc-1)trial;
                    for(gap=0;gap<units-1;gap=gap+1)
                        for(damage=1;damage<=2;damage=damage+1)begin
                            pc=gap<leader ? 0 : units-1;
                            trial;
                            pc=-1;
                            trial;
                        end
                end
            end
        if(quick)begin
            if(claims!=6 || idles!=1 || breaks!=20 || slowest!=6)fail(9);
        end else if(claims!=90 || idles!=20 || breaks!=280 || slowest!=10)fail(10);
        $display("PASS idle_scan claims=%0d idle=%0d faults=%0d restores=%0d frames=%0d slowest=%0d",
            claims,idles,breaks,restores,checks,slowest);
        $finish;
    end
endmodule
