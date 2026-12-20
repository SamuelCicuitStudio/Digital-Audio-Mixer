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
    wire [4:0] service=data[9:5];
    wire single_class=(service & (service-5'b1))==0;
    wire valid=data[31:10]==22'h2df400 && data[0] && (ac ^ importing) &&
              (!rack || ac) && (!exporting || ac) && single_class &&
              (!(|service[4:1]) || exporting) && (!exporting || (|service));
    reg [31:0] remaining;
    reg [9:0] grant;
    assign local_permit=!rst && remaining!=0;
    assign rack_permit=local_permit && grant[4] && grant[1];
    assign usb_audio=local_permit && (grant[5] || grant[6]);
    assign status=local_permit ? {22'h2df400,grant} : 0;
    always @(posedge clk) begin
        if (rst) begin
            remaining<=0;
            grant<=0;
        end else if (wr) begin
            remaining<=valid ? LEASE_CLOCKS : 0;
            grant<=valid ? data[9:0] : 0;
        end else if (remaining!=0) remaining<=remaining-1'b1;
    end
endmodule
