// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Compare against the frozen AE implementation, including history flush,
// adjacent writes, read-after-write, signed overflow and both EQ schedules.
module tb_eq_compare;
    reg clk=0;
    always #4 clk = !clk;
    wire stereo, mono;
    compare_strip #(0) a(clk, stereo);
    compare_strip #(1) b(clk, mono);
    initial begin
        wait(stereo && mono);
        $display("PASS EQ equivalence, 512 mono and 512 stereo frames");
        $finish;
    end
    initial begin #1200000; $fatal(1,"EQ did not finish"); end
endmodule

module compare_strip #(parameter MONO=0)(input wire clk, output reg finished);
    reg rst=1, start=0, bank=0, wr=0;
    reg [4:0] row;
    reg [159:0] coeff;
    reg [31:0] l,r;
    wire done0, done1, clip0, clip1;
    wire [127:0] out0,out1;
    integer i,j,clipped=0,forwarded=0,checked=0;
    integer seed=9301+MONO;
    previous_strip_eq #(MONO) gold(clk,rst,start,bank,l,r,wr,row,coeff,
        done0,clip0,out0[127:96],out0[95:64],out0[63:32],out0[31:0]);
    strip_eq #(MONO) trial(clk,rst,start,bank,l,r,wr,row,coeff,
        done1,clip1,out1[127:96],out1[95:64],out1[63:32],out1[31:0]);
    always @(negedge clk) if (!rst && !finished) begin
        if ({done0,clip0,gold.hit,gold.issue} !== {done1,clip1,trial.hit,trial.issue})
            $fatal(1,"schedule mismatch frame %0d",i);
        if (gold.issue) begin
            if ({gold.correction,gold.coeff,gold.sample,gold.past} !==
                {trial.correction,trial.coeff,trial.sample,trial.past})
                $fatal(1,"state mismatch frame %0d slot %0d",i,gold.slot);
            checked=checked+1;
        end
        if (gold.hit && {gold.y,gold.remainder,gold.overflow} !==
                        {trial.y,trial.remainder,trial.overflow})
            $fatal(1,"arithmetic mismatch frame %0d",i);
        if (done0 && ((out0 !== out1) || (^out1 === 1'bx)))
            $fatal(1,"output mismatch frame %0d",i);
    end
    task update_row;
        input [4:0] address;
        begin
            row=address;
            coeff={$random(seed),$random(seed),$random(seed),$random(seed),$random(seed)};
            if (i%4!=0) coeff=coeff & {5{32'h07ffffff}};
            wr=1;
        end
    endtask
    initial begin
        finished=0;
        repeat(3) @(negedge clk);
        for(i=0;i<32;i=i+1) begin
            update_row(i);
            @(negedge clk);
        end
        for(i=0;i<512;i=i+1) begin
            if(i%29==0) begin
                rst=1;
                update_row({bank,4'd3});
                @(negedge clk);
            end
            rst=0;
            bank=i[2];
            l=$random(seed);
            r=$random(seed);
            start=1;
            update_row({bank,4'd0});
            @(negedge clk);
            start=0;
            // Read the row just written while overwriting that same row.
            update_row({bank,4'd0});
            forwarded=forwarded+1;
            @(negedge clk);
            wr=0;
            j=0;
            while(!done0) begin
                if(j<24) update_row({~bank,j[3:0]});
                else wr=0;
                @(negedge clk);
                j=j+1;
            end
            if(clip0) clipped=clipped+1;
            wr=0;
            @(negedge clk);
        end
        if(checked!=512*(MONO ? 12 : 14) || clipped==0 || clipped==512 || forwarded!=512)
            $fatal(1,"insufficient coverage %d %d %d",checked,clipped,forwarded);
        $display("MONO=%d comparisons=%d clipped=%d",MONO,checked,clipped);
        finished=1;
    end
endmodule
