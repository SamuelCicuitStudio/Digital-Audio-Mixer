// SPDX-License-Identifier: MIT
module tb_pd;
    reg clk=0,rst=1,wr=0;
    reg [15:0] addr=0;
    reg [31:0] data=0;
    wire [15:0] a;
    wire [31:0] d,echo,status;
    wire mixer,rack,audio;
    integer i,j,n;
    always #5 clk=~clk;
    betty_pd_guard #(.CLOCKS(5)) guard(clk,rst,wr,addr,data,a,d,echo);
    betty_power_lease #(.LEASE_CLOCKS(5)) lease(clk,rst,wr && a==16'h0c00,d,mixer,rack,audio,status);
    task send;
        input [15:0] port;
        input [31:0] word,expected;
        begin
            addr=port; data=word; wr=1;
            @(negedge clk); wr=0;
            if(status!==expected || rack!==1'b0 || mixer!==(expected!=0) ||
               audio!==expected[5]) begin
                $display("FAIL %h status %h expected %h",word,status,expected); $finish;
            end
        end
    endtask
    initial begin
        @(negedge clk); rst=0;
        for(i=0;i<4096;i=i+1) begin
            n=0;
            for(j=0;j<12;j=j+1) n=n+((i>>j)&1);
            send('h0c00,'hb8000000 | ((i&'haaa)<<12) | (i&'h555),n<=4?'hb7d00005:0);
            if(echo!==(n<=4?data:0)) begin $display("FAIL mask %h",i); $finish; end
            send('h0c00,0,0);
        end
        send('h0c00,'hb900a005,'hb7d00025);
        send('h0b10,10,'hb7d00025);
        send('h0b10,11,0);
        send('h0c00,'hb8001001,0);
        send('h0c00,'hb7d00005,'hb7d00005);
        send('h0c00,'hb900a005,0);
        send('h0c00,'hb900a005,'hb7d00025);
        send('h0c00,'hb9002005,0);
        send('h0c00,'hb900a005,'hb7d00025);
        repeat(5) @(negedge clk);
        if(echo!==0 || status!==0) begin $display("FAIL expiry"); $finish; end
        $display("PASS 4096 powered masks, split, collision, AUX revoke, mode change and expiry");
        $finish;
    end
endmodule
