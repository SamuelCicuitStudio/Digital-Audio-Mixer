// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Exercise the actual 72-slot stream scheduler at the shortest accepted
// live interval, with a continuous backlog of maximum-size replies.
module rgmii_budget_tb;
    reg clk=0,rst=1,tick=0;
    reg [63:0] sample=0;
    reg [15:0] left=0;
    wire writable,valid;
    wire [7:0] data;
    wire [31:0] drops,overruns;
    integer index=0,requests=0,pcm=0,control=0,bytes=0,gap=12,phase,period;
    wire write=writable && requests<12 && !rst;
    always #4 clk=~clk;
    betty_network #(72,8,1) dut(.clk(clk),.rst(rst),.tick(tick),.sample(sample),
        .ticks_left(left),.device_mac(48'd1),.peer_mac(48'd2),.device_ip(32'd3),
        .peer_ip(32'd4),.generation(32'd7),.rate(8'd1),.capture(24'd0),
        .rx_valid(1'b0),.rx_data(8'd0),.tx_valid(valid),.tx_data(data),
        .write(write),.last(index==639),.mgmt_byte(index[7:0]),.writable(writable),
        .consume(1'b0),.dropped(drops),.overruns(overruns),.serve(1'b1));
    always @(posedge clk) if(!rst) begin
        if(write) begin
            if(index==639) begin index<=0; requests<=requests+1; end
            else index<=index+1;
        end
        if(tick) begin left<=1301; sample<=sample+1; end
        else if(left) left<=left-1;
    end
    always @(negedge clk) if(!rst) begin
        if(valid) begin
            if(bytes==0 && gap<12) $fatal(1,"Short IFG");
            bytes=bytes+1; gap=0;
        end else begin
            if(bytes==366) pcm=pcm+1;
            else if(bytes==652) control=control+1;
            else if(bytes!=0) $fatal(1,"Truncated frame: %d bytes",bytes);
            bytes=0; gap=gap+1;
        end
    end
    initial begin
        repeat(10) @(negedge clk); rst=0;
        for(period=0;period<20;period=period+1) begin
            for(phase=0;phase<1297;phase=phase+1) begin
                tick=phase==0;
                @(negedge clk);
            end
            if(pcm!=period+1 || drops!==0 || overruns!==0)
                $fatal(1,"Audio deadline %d missed, pcm=%d drops=%d overruns=%d",period,pcm,drops,overruns);
        end
        if(control!=12) $fatal(1,"Management starvation: %d",control);
        $display("PASS RGMII 96 kHz budget: 20 PCM72 deadlines and 12 full management replies");
        $finish;
    end
endmodule
