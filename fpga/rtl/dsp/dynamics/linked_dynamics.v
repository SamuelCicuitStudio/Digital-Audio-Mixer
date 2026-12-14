// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One stereo-linked controller. Positively encoded gains use 15 fraction bits.
// Input values are stable from start through done. Curves are stored as Q1.15.
module linked_dynamics (
    input wire clk, rst, start, bank,
    input wire signed [31:0] l, r, key_l, key_r,
    input wire signed [23:0] external_key,
    input wire [415:0] settings,
    input wire wr,
    input wire [9:0] write_address,
    input wire [15:0] write_data,
    output reg done,
    output reg [16:0] gain,
    output reg [18:0] monitor
);
    wire [4:0] flags = settings[4:0];
    wire [23:0] gate_open = settings[55:32];
    wire [23:0] gate_close = settings[87:64];
    wire [15:0] gate_hold = settings[111:96];
    wire [15:0] attack = settings[143:128];
    wire [15:0] release_step = settings[159:144];
    wire [23:0] noise = settings[183:160];
    wire [23:0] target = settings[215:192];
    wire [15:0] auto_step = settings[239:224];
    wire [16:0] max_gain = settings[272:256];
    wire [22:0] ceiling = settings[310:288];
    wire [15:0] hold = settings[335:320];

    function [31:0] magnitude;
        input signed [31:0] x;
        begin magnitude = x[31] ? -x : x; end
    endfunction
    function [23:0] detector;
        input [31:0] x;
        begin detector = |x[31:27] ? 24'h7fffff : {1'b0,x[26:4]}; end
    endfunction
    reg [6:0] phase;
    reg [31:0] ml, mr, kl, kr, peak;
    reg [23:0] main, band, level, previous_rms;
    wire [23:0] ext = external_key[23] ? -external_key : external_key;
    wire rms_tick;
    wire [23:0] rms;
    peak_rms #(5) measure(.clk(clk),.rst(rst),.valid(phase==4),
        .sample(main==24'h800000 ? 24'h7fffff : main),.tag(16'b0),
        .snapshot(rms_tick),.rms(rms));

    // 17 restoring division steps give floor(ceiling * 2^19 / peak).
    // The zero input case produces the maximum gain.
    reg [47:0] dividend, divisor;
    reg [16:0] cap;
    wire [48:0] difference = {1'b0,dividend}-{1'b0,divisor};

    // Normalize the two detector peaks, then interpolate across 8 bins/octave.
    reg [23:0] a,b;
    reg [4:0] ea,eb;
    reg [7:0] index_a,index_b;
    reg [15:0] lut [0:1023];
    reg [9:0] index;
    reg [15:0] read_gain, a0, a1, b0, b1;
    reg signed [25:0] interp_a, interp_b;
    reg [15:0] gain_a, gain_b;
    reg [31:0] attenuated;
    reg [15:0] goal, smooth, release_wait;
    reg opened;
    reg [15:0] wait_gate;
    reg [16:0] automatic_gain;
    reg [40:0] measured;
    reg [16:0] gain_up,gain_down;
    reg adjust,below,above;
    reg [32:0] combined;
    wire [17:0] raising = automatic_gain + auto_step;
    wire [17:0] falling = {1'b0,auto_step} + 18'd8192;
    wire [23:0] auto_source = flags[4] ? main : previous_rms;
    wire [16:0] rounded_gain = combined[31:15];

    always @(posedge clk) begin
        if (wr) lut[write_address] <= write_data;
        read_gain <= lut[index];
        if (rst) begin
            done <= 0;
            phase <= 0;
            gain <= 32768;
            monitor <= 19'd32768;
            previous_rms <= 0;
            smooth <= 32768;
            release_wait <= 0;
            wait_gate <= 0;
            opened <= 0;
            automatic_gain <= 32768;
        end else begin
            done <= 0;
            if (rms_tick) previous_rms <= rms;
            if (start) begin
                ml <= magnitude(l);
                mr <= magnitude(r);
                kl <= magnitude(key_l);
                kr <= magnitude(key_r);
                phase <= 1;
            end else if (phase!=0) phase <= phase+1'b1;
            if (phase>=3 && phase<=19) begin
                divisor <= divisor >> 1;
                cap <= {cap[15:0],!difference[48]};
                if (!difference[48]) dividend <= difference[47:0];
            end
            if (phase>=5 && phase<=27) begin
                if (!a[23]) begin a<=a<<1; ea<=ea-1'b1; end
                if (!b[23]) begin b<=b<<1; eb<=eb-1'b1; end
            end
            case(phase)
                1: begin
                    peak <= ml>mr ? ml : mr;
                    band <= detector(kl>kr ? kl : kr);
                end
                2: begin
                    main <= flags[0] ? ext : detector(peak);
                    dividend <= {ceiling,19'b0};
                    divisor <= {peak,16'b0};
                    cap <= 0;
                end
                3: level <= flags[1] ? previous_rms : main;
                4: begin
                    ea<=23; eb<=23; a<=level; b<=band;
                    if (!flags[2] || level>=gate_open) begin
                        opened <= 1;
                        wait_gate <= gate_hold;
                    end else if (level<gate_close) begin
                        if (wait_gate!=0) wait_gate <= wait_gate-1'b1;
                        else opened <= 0;
                    end
                end
                // Prepare both bounded steps while the detector runs. No
                // change in sample timing or in the gain used by phase 40.
                5: begin
                    measured <= auto_source * automatic_gain;
                    adjust <= auto_source>noise;
                    gain_up <= raising>max_gain ? max_gain : raising[16:0];
                    gain_down <= automatic_gain<falling ? 17'd8192 : automatic_gain-auto_step;
                end
                7: begin
                    below <= measured[40:15]<target;
                    above <= measured[40:15]>target;
                end
                8: begin
                    if (!flags[3]) automatic_gain <= 32768;
                    else if (adjust && below) automatic_gain <= gain_up;
                    else if (adjust && above) automatic_gain <= gain_down;
                end
                28: begin
                    index_a <= a==0 ? 0 : {ea,a[22:20]}+1'b1;
                    index_b <= b==0 ? 0 : {eb,b[22:20]}+1'b1;
                end
                29: index <= {bank,1'b0,index_a};
                30: index <= {bank,1'b0,index_a+1'b1};
                31: begin index <= {bank,1'b1,index_b}; a0<=read_gain; end
                32: begin index <= {bank,1'b1,index_b+1'b1}; a1<=read_gain; end
                33: b0 <= read_gain;
                34: b1 <= read_gain;
                35: begin
                    interp_a <= ($signed({1'b0,a1})-$signed({1'b0,a0}))*$signed({1'b0,a[19:12]});
                    interp_b <= ($signed({1'b0,b1})-$signed({1'b0,b0}))*$signed({1'b0,b[19:12]});
                end
                36: begin
                    gain_a <= a0+(interp_a >>> 8);
                    gain_b <= b0+(interp_b >>> 8);
                end
                37: attenuated <= gain_a * gain_b;
                38: goal <= opened ? attenuated[30:15] : 0;
                39: begin
                    if (goal<smooth) begin
                        smooth <= smooth-goal>attack ? smooth-attack : goal;
                        release_wait <= hold;
                    end else if (release_wait!=0) release_wait<=release_wait-1'b1;
                    else smooth <= goal-smooth>release_step ? smooth+release_step : goal;
                end
                40: combined <= smooth*automatic_gain;
                41: begin
                    gain <= rounded_gain>cap ? cap : rounded_gain;
                    monitor <= {rounded_gain>cap,!opened,automatic_gain};
                end
                42: begin phase<=0; done<=1; end
            endcase
        end
    end
endmodule
