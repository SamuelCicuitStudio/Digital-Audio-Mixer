// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module line_trial #(parameter U=6, C=12)(output reg finished);
    localparam N=6*C;
    localparam PERIOD=28+(N+7)/8+4*N+15;
    localparam [2:0] SIZE=U;
    localparam [63:0] BASE=64'h00000000fffffffc;
    reg clk=0,rst=1,tick=0,poll=0,arm=0,cut=0,duplicate=0;
    reg heartbeat=1,corrupt=0;
    reg signed [15:0] skew=0;
    reg [31:0] epoch=0;
    reg [63:0] now;
    reg [15:0] preferred;
    wire [U-1:0] valid_a,valid_b,first_a,first_b,last_a,last_b;
    wire [U-1:0] good,changed,fault,run,hold,aligned_a,aligned_b;
    wire [7:0] ba[0:U-1],bb[0:U-1];
    wire [2:0] left[0:U-1],right[0:U-1],position[0:U-1],units[0:U-1];
    wire [95:0] path_a[0:U-1],path_b[0:U-1];
    wire [15:0] who[0:U-1];
    wire [31:0] missed[0:U-1],errors[0:U-1];
    wire [N-1:0] ma[0:U-1],mb[0:U-1];
    wire [24*N-1:0] xa[0:U-1],xb[0:U-1];
    wire [24*N-1:0] mix[0:U-1];
    wire [N-1:0] mask[0:U-1];
    integer master,j,k,p,t,age,checks;
    reg [23:0] expected;
    reg active;
    always #4 clk=~clk;
    function [23:0] value;
        input integer channel;
        input [63:0] tag;
        begin value={channel[7:0],tag[15:0]}; end
    endfunction
    genvar g,h;
    generate
        for(g=0;g<U;g=g+1) begin: box
            localparam A=(g==0 ? 0 : g-1);
            localparam B=(g==U-1 ? g : g+1);
            localparam [2:0] INDEX=g;
            localparam [2:0] REVERSE=U-1-g;
            wire up=g!=0 && !(cut && g==1);
            wire down=g!=U-1 && !(cut && g==0);
            wire [15:0] ident=duplicate && g==1 ? 16'd10 : 16'd10+g;
            wire [24*C-1:0] pcm;
            wire [C-1:0] present;
            wire [7:0] inbound=bb[A] ^ ((corrupt && g==1 && first_b[A]) ? 8'd1 : 8'd0);
            wire [9:0] trim;
            wire [31:0] losses, west_errors,west_missed;
            for(h=0;h<C;h=h+1) begin: channel
                assign pcm[24*h+:24]=value(g*C+h,now);
                assign present[h]=h!=C-1 || !now[0];
            end
            line_map discover(clk,rst,poll,ident,preferred,up ? right[A]:3'b0,down ? left[B]:3'b0,
                up ? path_b[A]:96'b0,down ? path_a[B]:96'b0,left[g],right[g],path_a[g],path_b[g],
                position[g],units[g],who[g],good[g],changed[g],fault[g]);
            link_sync lock(clk,rst,good[g],arm,tick,heartbeat,epoch,BASE,now,skew,run[g],hold[g],trim,losses);
            link_path #(C) east(clk,rst || !run[g],tick,epoch,now,16'd1,SIZE,INDEX,INDEX,present,pcm,
                up && valid_b[A],first_b[A],last_b[A],inbound,valid_b[g],first_b[g],last_b[g],bb[g],
                aligned_b[g],mb[g],xb[g],missed[g],errors[g],{N{1'b0}},{24*N{1'b0}});
            link_path #(C) west(clk,rst || !run[g],tick,epoch,now,16'd1,SIZE,REVERSE,INDEX,present,pcm,
                down && valid_a[B],first_a[B],last_a[B],ba[B],valid_a[g],first_a[g],last_a[g],ba[g],
                aligned_a[g],ma[g],xa[g],west_missed,west_errors,{N{1'b0}},{24*N{1'b0}});
            assign mask[g]=ma[g]|mb[g];
            assign mix[g]=xa[g]|xb[g];
        end
    endgenerate
    task fail;
        begin
            $display("FAIL chain U=%d master=%d k=%d j=%d t=%d map=%b fault=%b run=%b a=%b b=%b expected=%h",
                     U,master,k,j,t,good,fault,run,aligned_a,aligned_b,expected);
            $display("mask=%h mix=%h epoch=%d now=%h missed=%d errors=%d",mask[k],mix[k],epoch,now,missed[1],errors[1]);
            $finish;
        end
    endtask
    task survey;
        begin
            poll=1; repeat(16) @(negedge clk); poll=0;
            repeat(2) @(negedge clk);
        end
    endtask
    task step;
        begin
            tick=1; @(negedge clk); tick=0;
        end
    endtask
    task acquire;
        begin
            epoch=epoch+1; heartbeat=1; skew=0; now=BASE-4;
            arm=1; @(negedge clk); arm=0;
            repeat(4) begin
                step;
                if(run!==0) fail;
                now=now+1;
            end
            step;
            if(run!=={U{1'b1}}) fail;
            @(negedge clk);
            now=BASE+1;
        end
    endtask
    initial begin
        finished=0; checks=0; k=0;
        repeat(4) @(negedge clk); rst=0;
        for(master=0;master<U;master=master+1) begin
            preferred=10+master;
            survey;
            if(good!=={U{1'b1}} || fault!==0) fail;
            for(k=0;k<U;k=k+1)
                if(who[k]!==preferred || units[k]!==SIZE || position[k]!==k[2:0]) fail;
            acquire;
            for(t=0;t<U+6;t=t+1) begin
                corrupt=t==2;
                step;
                age=t-(U-1);
                for(k=0;k<U;k=k+1) begin
                    if(aligned_a[k]!==(age>=0) || aligned_b[k]!==(age>=0)) fail;
                    if(age>=0) begin
                        for(j=0;j<N;j=j+1) begin
                            active=j<U*C && (j%C!=C-1 || !(BASE[0]^(age+1)%2)) &&
                                   !(k!=0 && j<C && age==2);
                            expected=active ? value(j,BASE+1+age) : 0;
                            if(mask[k][j]!==active || mix[k][24*j+:24]!==expected) fail;
                            checks=checks+1;
                        end
                    end
                end
                repeat(PERIOD) @(negedge clk);
                now=now+1;
            end
            if(errors[1]!==1 || missed[1]!==1) fail;
            heartbeat=0;
            repeat(2) begin
                step; if(hold!=={U{1'b1}} || run!=={U{1'b1}}) fail;
                repeat(PERIOD) @(negedge clk);
                now=now+1;
            end
            step; if(run!==0) fail;
        end
        // Split the line, rediscover, reject duplicate IDs, restore and relock.
        cut=1; survey;
        if(units[0]!==1 || units[1]!=U-1 || who[0]!=10) fail;
        cut=0; duplicate=1; survey;
        if(good!==0 || fault!=={U{1'b1}}) fail;
        duplicate=0; preferred=16'hffff; survey;
        if(good!=={U{1'b1}} || who[U-1]!=10) fail;
        acquire;
        skew=9; step; if(run!==0) fail;
        $display("CHAIN units=%0d positions=%0d checks=%0d hops=%0d",U,U,checks,U-1);
        finished=1;
    end
endmodule

module tb_chain;
    wire two,three,six;
    line_trial #(2,12) a(two);
    line_trial #(3,12) b(three);
    line_trial #(6,12) c(six);
    initial begin
        wait(two && three && six);
        $display("PASS chain masters=11 slots=72 directions=2 recovery=1");
        $finish;
    end
    initial begin #600000; $display("FAIL chain timeout"); $finish; end
endmodule
