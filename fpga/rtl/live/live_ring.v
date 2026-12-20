// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Advisory ring-out meter. Report the duration of 16 consecutive periods
// on one bus, only after three similar windows with a rising envelope.
// No path from detection to active coefficients. A held note can fool this.
module live_ring(
    input wire clk,rst,tick,valid,
    input wire [335:0] pcm,
    input wire select,
    input wire [31:0] data,
    output wire [31:0] report
);
    reg [3:0] bus;
    reg [15:0] elapsed,last;
    reg [4:0] cycles;
    reg low,started;
    reg [23:0] peak,previous;
    reg [1:0] growth;
    reg [15:0] suggestion;
    reg signed [23:0] sample;
    reg fire;
    wire [23:0] level=sample[23] ? -sample : sample;
    wire [15:0] delta=elapsed>last ? elapsed-last : last-elapsed;
    wire stable=delta<=((last>>6)+2);
    wire rising=peak>65536 && {1'b0,peak}>{1'b0,previous}+(previous>>4);
    assign report={bus,10'd0,growth,suggestion};
    always @(posedge clk) begin
        fire<=tick && valid && !select && bus<14;
        sample<=pcm[24*bus+:24];
        if(rst) bus<=15;
        else if(select) bus<=data<14 ? data[3:0] : 15;
        if(rst || !valid || select || elapsed==65535) begin
            started<=0; low<=0; cycles<=0; elapsed<=0; last<=0;
            peak<=0; previous<=0; growth<=0; suggestion<=0;
        end else if(fire) begin
            elapsed<=elapsed+1'b1;
            if(level>peak) peak<=level;
            if(sample< -4096) low<=1;
            if(low && sample>4096) begin
                low<=0;
                if(!started || cycles==15) begin
                    if(started && stable && rising && last>=48) begin
                        if(growth!=3) growth<=growth+1'b1;
                        if(growth>=2) suggestion<=elapsed;
                    end else growth<=0;
                    if(started) begin last<=elapsed; previous<=peak; end
                    started<=1; peak<=0; cycles<=0; elapsed<=1;
                end else cycles<=cycles+1'b1;
            end
        end
    end
endmodule
