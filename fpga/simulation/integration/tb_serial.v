// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_serial;
    wire [8:0] complete;
    genvar i;
    generate
        for(i=0;i<3;i=i+1) begin: by_rate
            serial_peer #(48000<<i,2,1,1,0,1) stereo(complete[3*i]);
            serial_peer #(48000<<i,4,4,0,1,0) four(complete[3*i+1]);
            serial_peer #(48000<<i,8,2,0,0,1) eight(complete[3*i+2]);
        end
    endgenerate
    initial begin
        wait(&complete);
        $display("PASS serial rates=3 formats=3 frames=108 channels=1224");
        $finish;
    end
    initial begin #500000; $display("FAIL serial timeout"); $finish; end
endmodule
