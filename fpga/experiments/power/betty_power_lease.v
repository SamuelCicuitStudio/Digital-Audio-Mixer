// SPDX-License-Identifier: MIT
// Supervisory mailbox, synchronous to clk. No authority over VBUS, AC or
// phantom switches. An invalid write cancels the entire previous grant.
module betty_power_lease #(parameter LEASE_CLOCKS=1250000)(
    input wire clk,rst,wr,
    input wire [31:0] data,
    output wire local_permit, rack_permit, usb_audio,
    output wire [31:0] status
);
    wire ac=data[1], importing=data[2], exporting=data[3], rack=data[4];
    // Bit 5 authorizes COMPUTER independently. Each HOST service
    // consumes the AC source budget, including charge-only operation.
    wire [3:0] host_service=data[9:6];
    wire single_class=(host_service & (host_service-4'b1))==0;
    wire valid=data[31:10]==22'h2df400 && data[0] && (ac ^ importing) &&
              (!rack || ac) && (!exporting || ac) && single_class &&
              (exporting == (|host_service));
    reg [31:0] remaining;
    reg [9:0] grant;
    // Track the post-edge count so the permit drops on the exact expiry
    // edge. Keep the 32-bit reduction off the distributed mixer enable.
    (* MAX_FANOUT = 128 *) reg active;
    assign local_permit=!rst && active;
    assign rack_permit=local_permit && grant[4] && grant[1];
    assign usb_audio=local_permit && (grant[5] || grant[6]);
    assign status=local_permit ? {22'h2df400,grant} : 0;
    always @(posedge clk) begin
        if (rst) begin
            active<=0;
            remaining<=0;
            grant<=0;
        end else if (wr) begin
            active<=valid && LEASE_CLOCKS!=0;
            remaining<=valid ? LEASE_CLOCKS : 0;
            grant<=valid ? data[9:0] : 0;
        end else if (active) begin
            active<=remaining>1;
            remaining<=remaining-1'b1;
        end
    end
endmodule
