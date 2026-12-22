// SPDX-License-Identifier: MIT
module tb_power;
    reg clk=0,rst=1,write=0;
    reg [31:0] word=0;
    wire mixer,rack,audio;
    wire [31:0] status;
    integer f,ok,m,r,a,n=0,i;
    always #5 clk=~clk;
    betty_power_lease #(.LEASE_CLOCKS(5)) guard(clk,rst,write,word,mixer,rack,audio,status);
    task apply;
        input [31:0] value;
        input [2:0] expected;
        begin
            word=value; write=1;
            @(negedge clk); write=0;
            if ({mixer,rack,audio}!==expected || status!==(expected[2]?value:0)) begin
                $display("FAIL word=%h expected %b flags=%b",value,expected,{mixer,rack,audio}); $finish;
            end
        end
    endtask
    initial begin
        @(negedge clk); rst=0;
        f=$fopen("firmware.txt","r");
        while (!$feof(f)) begin
            ok=$fscanf(f,"%h %d %d %d\n",word,m,r,a);
            if(ok==4) begin apply(word,{m[0],r[0],a[0]}); n=n+1; end
        end
        if(n!=22) begin $display("FAIL missing firmware vectors"); $finish; end
        for (i=0;i<1024;i=i+1) begin
            apply(32'hb7d00003,3'b100);
            // Only documented low-bit combinations are legal. Each word
            // replaces an existing valid grant, including on a failed write.
            case(i)
                5,3,139,267,523: apply(32'hb7d00000+i,3'b100);
                19,155,283,539: apply(32'hb7d00000+i,3'b110);
                37,35,75,107,171,299,555: apply(32'hb7d00000+i,3'b101);
                51,91,123,187,315,571: apply(32'hb7d00000+i,3'b111);
                default: apply(32'hb7d00000+i,0);
            endcase
        end
        apply(32'hb7d00403,0);
        apply(32'hb7d00033,3'b111);
        repeat(5) @(negedge clk);
        if(status!==0 || {mixer,rack,audio}!==0) begin $display("FAIL expiry"); $finish; end
        $display("PASS %d firmware words and 1024 mailbox states, reserved bits and lease expiry",n);
        $finish;
    end
endmodule
