// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Saturated management writer facing the actual 72-channel packetizer.
module tb_priority;
    reg clk=0,rst=1,tick=0,wr=0,last=0;
    reg [63:0] sample;
    reg [15:0] left;
    reg [7:0] rate;
    wire writable,tx_valid;
    wire [31:0] drops,overruns;
    reg prior;
    integer n,t,period,len,phase,sent,messages,frames,bytes,dropped;
    always #4 clk=~clk;
    betty_network #(72) dut(.clk(clk),.rst(rst),.tick(tick),.sample(sample),
        .ticks_left(left),.device_mac(48'd1),.peer_mac(48'd2),.device_ip(1),.peer_ip(2),
        .generation(7),.rate(rate),.capture(1728'd0),.rx_valid(1'b0),.rx_data(8'd0),
        .tx_valid(tx_valid),.write(wr),.last(last),.mgmt_byte(8'h11),.writable(writable),
        .consume(1'b0),.dropped(drops),.overruns(overruns),.serve(1'b1));
    task fail;
        begin
            $display("FAIL priority rate=%0d frame=%0d audio=%0d mgmt=%0d phase=%0d writable=%b drops=%0d",
                rate,n,frames,messages,phase,writable,drops);
            $finish;
        end
    endtask
    initial begin
        dropped=0;
        for(rate=0;rate<3;rate=rate+1) begin
            rst=1; wr=0; tick=0; sample=0;
            repeat(5) @(negedge clk); rst=0;
            period=125000000/(48000<<rate);
            sent=0; prior=0; messages=0; frames=0;
            for(n=0;n<12;n=n+1) begin
                sample=n;
                for(t=0;t<period;t=t+1) begin
                    tick=t==0; left=period-t;
                    // Deliberately submit a maximum mailbox then short frames.
                    // Oversized low-priority traffic must never wedge the queue.
                    wr=writable && sent<256+60*8;
                    last=wr && (sent==255 || (sent>=256 && (sent-256)%60==59));
                    if(wr) sent=sent+1;
                    @(negedge clk);
                    if(tx_valid && !prior) begin bytes=0; phase=t; end
                    if(tx_valid) bytes=bytes+1;
                    if(!tx_valid && prior) begin
                        if(bytes==366) begin
                            if(phase!=160) fail;
                            frames=frames+1;
                        end else if(bytes==72 || bytes==268) messages=messages+1;
                        else fail;
                    end
                    prior=tx_valid;
                end
            end
            if(frames!=12 || messages!=(rate==2 ? 8 : 9) || !writable ||
               drops!==(rate==2 ? 1 : 0) || overruns!==0) fail;
            dropped=dropped+drops;
        end
        $display("PASS priority audio=36 management=26 oversize=%0d launch=160",dropped);
        $finish;
    end
endmodule
