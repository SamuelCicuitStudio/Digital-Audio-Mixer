// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Sample-event model. One unit in phase = one 125 MHz timestamp clock.
// Compare the current RTL trim pin with an external frequency pre-lock.
// Deliberately omit PHY noise and the analog response of a real oscillator.
module tb_drift;
    reg clk=0,rst=0,stable=1,arm=0,tick=0,heartbeat=1;
    reg [63:0] now;
    reg signed [15:0] phase;
    wire signed [9:0] trim;
    wire running,holdover;
    wire [31:0] losses;
    link_sync sync(clk,rst,stable,arm,tick,heartbeat,32'd1,64'd8,now,
        phase,running,holdover,trim,losses);
    integer mode,r,k,i,ppm,fs,failed,peak,adjust,passes,tests,magnitude,delta;
    real pos,open_loop,step,correction,measured;
    task pulse;
        begin #1; clk=1; #1; clk=0; end
    endtask
    task fail;
        begin $display("FAIL drift mode=%0d fs=%0d ppm=%0d n=%0d",mode,fs,ppm,i); $finish; end
    endtask
    initial begin
        tests=0; passes=0;
        for(mode=0;mode<3;mode=mode+1)
        for(r=0;r<3;r=r+1)
        for(k=0;k<8;k=k+1) begin
            fs=48000<<r;
            case(k%4)
                0:ppm=10;
                1:ppm=50;
                2:ppm=100;
                default:ppm=200;
            endcase
            if(k<4)ppm=-ppm;
            now=0; phase=0; tick=0; rst=1; heartbeat=1; arm=0; pulse;
            rst=0; arm=1; pulse; arm=0; tick=1;
            failed=-1; peak=0; adjust=0; delta=0;
            step=125.0/fs;
            // Simulate two compensated timestamps 4096 samples apart.
            // End point quantized to whole clocks, then rebase to zero.
            pos=ppm*4096.0*step;
            measured=$rtoi(pos+(pos<0 ? -0.5:0.5))/(4096.0*step);
            pos=0.0; open_loop=0.0; correction=0.0;
            for(i=0;i<65536;i=i+1) begin
                now=i;
                heartbeat=i!=3100 && i!=3101;
                // Mode 0 reads phase each sample, mode 1 once in 64,
                // mode 2 uses independent pre-lock then corrects residual.
                if(mode==0 || i%64==0) phase=$rtoi(pos+(pos<0 ? -0.5:0.5));
                pulse;
                if(^trim===1'bx || trim>250 || trim< -250)fail;
                if(i>=8 && running!==1 && failed<0)failed=i;
                if(mode==2 && (failed>=0 || holdover!==(!heartbeat) || losses!=0))fail;
                if(failed>=0)correction=0.0;
                if(failed<0) begin
                    magnitude=phase<0 ? -phase:phase;
                    if(magnitude>peak)peak=magnitude;
                    adjust=$signed(trim);
                    // External phase/frequency servo contract. Only a
                    // hypothetical calibrated model, unavailable in RTL.
                    if(mode==2) begin
                        if(heartbeat && i%64==0)correction=-measured-2.0*$signed(phase);
                    end else correction=adjust;
                end
                pos=pos+(ppm+correction)*step;
                open_loop=open_loop+ppm*step;
                delta=$rtoi(pos*fs/125000000.0+(pos<0 ? -0.5:0.5));
                if(mode==2 && (delta!=0 || pos>2.0 || pos< -2.0))fail;
            end
            if(failed<0)passes=passes+1;
            tests=tests+1;
            $display("DRIFT %0d %0d %0d %0d %0d %0d %0d",mode,fs,ppm,failed,peak,delta,$rtoi(open_loop));
        end
        $display("PASS drift tests=%0d held=%0d ticks=65536",tests,passes);
        $finish;
    end
endmodule
