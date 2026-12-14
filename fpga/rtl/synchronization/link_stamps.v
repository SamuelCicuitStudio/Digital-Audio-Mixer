// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// t1 master transmit, t2 peer receive, t3 peer transmit, t4 master receive.
// Signed modulo differences permit wrap. Each leg must fit in 2^31 ticks.
module link_stamps(
    input wire clk,rst,valid,
    input wire [31:0] t1,t2,t3,t4,
    output reg strobe,fault,
    output reg signed [15:0] phase,
    output reg [15:0] propagation
);
    reg signed [31:0] a,b;
    reg signed [32:0] twice_delay,twice_phase;
    reg [1:0] enable;
    wire bad=twice_delay<0 || twice_delay>131071 || twice_phase< -33'sd65536 || twice_phase>65535;
    always @(posedge clk) begin
        a<=t2-t1; b<=t4-t3;
        twice_phase<=a-b; twice_delay<=a+b;
        if(rst) begin
            enable<=0; strobe<=0; fault<=0;
            phase<=0; propagation<=0;
        end else begin
            enable<={enable[0],valid};
            fault<=enable[1] && bad;
            strobe<=enable[1] && !bad;
            if(enable[1] && !bad) begin
                phase<=twice_phase[16:1];
                propagation<=twice_delay[16:1];
            end
        end
    end
endmodule
