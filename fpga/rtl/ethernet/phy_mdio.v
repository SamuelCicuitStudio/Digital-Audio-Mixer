// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One private Clause 22 bus. At 125 MHz allow 201 ms after stable power
// and 200 us after reset release before accepting an MDC transaction.
module phy_mdio #(parameter POWER_WAIT=25125000, RESET_WAIT=25000,
                  LINK_WAIT=18750000) (
    input wire clk, rst, power_good, request, issue,
    input wire [31:0] command,
    input wire mdi,
    output wire mdo, output wire drive,
    output reg mdc, output reg reset_n,
    output wire [31:0] status,
    output reg link_up
);
    reg [24:0] age;
    reg [14:0] settle;
    reg enabled;
    reg [4:0] divider;
    reg [5:0] pos;
    reg [63:0] frame;
    reg busy,done,failed,reading;
    reg [3:0] tag;
    reg [15:0] result;
    reg poll;
    reg [24:0] link_age;
    // A registered signal drives asynchronous clears in the RX domain.
    // Never feed a multi-bit counter decode directly to reset pins.
    wire ready=reset_n && settle==RESET_WAIT;
    wire disable_now=request && command!=32'h4e455401;
    assign mdo=frame[63];
    assign drive=busy && (!reading || pos<46) && !rst;
    assign status={busy,ready,done,failed,tag,6'd0,enabled,reset_n,result};
    // Only a completed PHYSTS read may renew the 150 ms link lease.
    // Wait until the final falling edge so all 16 bits are registered.
    always @(posedge clk) begin
        if(rst || !power_good || disable_now || !ready) begin
            poll<=0; link_age<=0; link_up<=0;
        end else begin
            if(issue && !busy) poll<=!command[31] && command[20:16]==17;
            if(failed || (issue && (busy || command[31] || command[26:25]!=0 || command[15:0]!=0))) begin
                link_up<=0; link_age<=0;
            end else if(busy && poll && divider==24 && mdc && pos==63) begin
                link_up<=(result & 16'hec00)==16'hac00;
                link_age<=LINK_WAIT;
            end else if(link_up) begin
                link_age<=link_age-1'b1;
                if(link_age==1) link_up<=0;
            end
        end
    end
    always @(posedge clk) begin
        if(rst || !power_good || disable_now) begin
            age<=0; enabled<=0; reset_n<=0; settle<=0;
        end else begin
            if(request) enabled<=1;
            if(age<POWER_WAIT) age<=age+1'b1;
            if(enabled && age==POWER_WAIT) reset_n<=1;
            if(reset_n && !ready) settle<=settle+1'b1;
        end
        if(rst || !power_good || disable_now || !ready) begin
            busy<=0; done<=0; failed<=0; mdc<=0; tag<=0;
            result<=0; pos<=0; divider<=0; reading<=0; frame<=0;
        end else if(!busy) begin
            if(issue) begin
                tag<=command[30:27]; result<=0;
                // The RGZ device only decodes addresses 0 through 15.
                if(command[26:25]!=0 || (!command[31] && command[15:0]!=0)) begin
                    done<=1; failed<=1;
                end else begin
                    frame<={32'hffffffff,2'b01,command[31]?2'b01:2'b10,
                            command[25:16],2'b10,command[15:0]};
                    reading<=!command[31]; busy<=1; done<=0; failed<=0;
                    divider<=0; pos<=0;
                end
            end
        end else begin
            // Ignore overlapping starts and mark the original result invalid.
            if(issue) failed<=1;
            if(divider==24) begin
                divider<=0; mdc<=!mdc;
                if(!mdc) begin
                    if(reading && pos==47 && mdi) failed<=1;
                    if(reading && pos>=48) result<={result[14:0],mdi};
                end else if(pos==63) begin
                    busy<=0; done<=1;
                end else begin
                    pos<=pos+1'b1; frame<={frame[62:0],1'b0};
                end
            end else divider<=divider+1'b1;
        end
    end
endmodule
