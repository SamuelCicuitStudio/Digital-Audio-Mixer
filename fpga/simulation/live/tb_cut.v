// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Exercise the quantized, manually accepted cut at its center. The second
// output is left untouched and checked for sample-exact isolation.
module tb_cut;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [31:0] data,words[0:101];
    reg [7:0] addr;
    reg [23:0] tone[0:95],sample;
    wire [47:0] pcm;
    wire done;
    wire [31:0] status;
    integer rate,k,n,peak,power,j;
    real energy_in,energy_out,ratio;
    always #4 clk=~clk;
    live_pair pair(clk,rst,tick,1'b1,2'b11,{sample,sample},wr,addr,data,pcm,done,status);
    initial begin
        $readmemh("cut.cfg",words); $readmemh("cut.pcm",tone);
        for(rate=0;rate<2;rate=rate+1) begin
            rst=1; repeat(4) @(negedge clk); rst=0;
            for(k=0;k<51;k=k+1) begin
                addr=k==50 ? 64 : k; wr=1; data=words[rate*51+k]; @(negedge clk);
            end
            wr=0; energy_in=0; energy_out=0; peak=0;
            for(n=0;n<2400;n=n+1) begin
                sample=tone[(n*(2-rate))%96]; tick=1; @(negedge clk); tick=0;
                j=0;
                while(!done && j<390) begin @(negedge clk); j=j+1; end
                if(!done || pcm[47:24]!==sample || ^pcm===1'bx || status[0]) begin
                    $display("FAIL cut isolation or bank n=%d status=%h pcm=%h",n,status,pcm); $finish;
                end
                if(n>=1440) begin
                    power=$signed(pcm[23:0]);
                    energy_in=energy_in+1.0*$signed(sample)*$signed(sample);
                    energy_out=energy_out+1.0*power*power;
                    if(power>peak) peak=power;
                end
            end
            ratio=energy_out/energy_in;
            if(ratio<0.123 || ratio>0.129) begin $display("FAIL cut power=%f",ratio); $finish; end
            $display("CUT rate=%0d hz=1000 power=%f peak=%0d",48000<<rate,ratio,peak);
        end
        $display("PASS cut rates=2 applied_db=-9 neighbor_bit_exact=1");
        $finish;
    end
endmodule
