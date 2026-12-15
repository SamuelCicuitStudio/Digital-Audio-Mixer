    reg [31:0] pa_digest[0:5];
    task send_pa;
        input [15:0] index;
        begin
            for(i=0;i<6;i=i+1)
                pa_digest[i]={pa_digest[i][26:0],pa_digest[i][31:27]}^d[32*i+:32];
            strobe(index);
        end
    endtask
    task upload_main;
        begin
            for(i=0;i<6;i=i+1) begin
                pa_digest[i]=32'h42545901;
                d[32*i+:32]=(1<<16)+(i<<6)+(6<<3)+pa_owner;
            end
            send_pa(16'h0a00);
            for(j=0;j<24;j=j+1) begin
                for(i=0;i<6;i=i+1)
                    d[32*i+:32]=j<12 ? 512+128*((i*12+j)*13%29) :
                                       384+128*((i*12+j-12)*17%31);
                send_pa(16'h0a01+j);
            end
            for(j=0;j<585;j=j+1) begin
                for(i=0;i<6;i=i+1) d[32*i+:32]=cfg[12*rate*585+j];
                send_pa(16'h0c00+j);
            end
            for(i=0;i<6;i=i+1) d[32*i+:32]=pa_digest[i];
            strobe(16'h0a19);
            addr=26;
            repeat(5) @(negedge clk);
            for(i=0;i<6;i=i+1)
                if(pa_status[i]!==((1<<16)+(i<<13)+(6<<10)+(pa_owner<<7)+115))begin
                    $display("ERROR PA status board=%0d status=%h",i,pa_status[i]);
                    fail;
                end
        end
    endtask
