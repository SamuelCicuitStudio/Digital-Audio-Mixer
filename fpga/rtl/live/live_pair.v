// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One MAC per pair. Ten cascaded sections on each half, no cross-channel
// filter state. The stereo master uses the larger of the two peak estimates.
module live_pair #(parameter LINKED=0)(
    input wire clk,rst,tick,enable,
    input wire [1:0] allow,
    input wire [47:0] source,
    input wire write,
    input wire [7:0] index,
    input wire [31:0] data,
    output reg [47:0] result,
    output reg done,
    output reg [31:0] status
);
    // Sequential 50-word download per side. Commit only a complete bank.
    // y = b0*x + b1*x1 + b2*x2 + f1*y1 + f2*y2. Strict Jury test
    // after quantization, including both end points of the unit interval.
    reg [159:0] coef[0:63];
    reg [187:0] memory[0:31];
    reg [1:0] bank,configured,pending,failed;
    reg [5:0] count[0:1];
    reg [2:0] field_no[0:1];
    reg [3:0] row[0:1];
    reg [127:0] partial[0:1];
    reg [23:0] ceiling[0:1];
    reg [15:0] target[0:1],trim[0:1];
    genvar i;
    generate for(i=0;i<2;i=i+1) begin: channel
        wire addressed=write && index[7]==i;
        wire signed [32:0] f1=$signed(partial[i][127:96]);
        wire signed [32:0] f2=$signed(data);
        wire stable=f2 > -33'sd536870912 && f2 < 33'sd536870912 &&
                    f1+f2 < 33'sd536870912 && f2-f1 < 33'sd536870912;
        wire [15:0] goal=pending[i] ? 16'd0 : target[i];
        always @(posedge clk) begin
            if(rst) begin
                bank[i]<=0; configured[i]<=0; pending[i]<=0; failed[i]<=0;
                count[i]<=0; field_no[i]<=0; row[i]<=0;
                ceiling[i]<=24'h7fffff; target[i]<=32768; trim[i]<=32768;
            end else begin
                if(tick) begin
                    if(trim[i]<goal) trim[i]<=goal-trim[i]>1024 ? trim[i]+1024 : goal;
                    if(trim[i]>goal) trim[i]<=trim[i]-goal>1024 ? trim[i]-1024 : goal;
                    if(pending[i] && trim[i]==0) begin
                        pending[i]<=0; bank[i]<=~bank[i]; configured[i]<=1;
                    end
                end
                if(addressed && index[6:0]==65)
                    ceiling[i]<=data<=32'h7fffff ? data[23:0] : 0;
                if(addressed && index[6:0]==66)
                    target[i]<=data<=32768 ? data[15:0] : 0;
                if(addressed && index[6:0]<=64 && !pending[i]) begin
                    if(index[6:0]==0) begin
                        failed[i]<=0; partial[i][31:0]<=data;
                        count[i]<=1; field_no[i]<=1; row[i]<=0;
                    end else if(index[6:0]==64) begin
                        if(count[i]==50 && !failed[i] && data==1) pending[i]<=1;
                        else failed[i]<=1;
                        count[i]<=0;
                    end else if(index[6:0]!=count[i] || count[i]>=50) failed[i]<=1;
                    else begin
                        count[i]<=count[i]+1'b1;
                        if(field_no[i]==4) begin
                            if(!stable) failed[i]<=1;
                            row[i]<=row[i]+1'b1; field_no[i]<=0;
                        end else begin
                            partial[i][32*field_no[i]+:32]<=data;
                            field_no[i]<=field_no[i]+1'b1;
                        end
                    end
                end
            end
        end
    end endgenerate
    wire port=index[7];
    always @(posedge clk)
        if(write && !pending[port] && index[6:0]==count[port] &&
           count[port]<50 && field_no[port]==4)
            coef[{bank[port]^1'b1,port,row[port]}]<={data,partial[port]};

    reg [4:0] slot;
    reg [187:0] history;
    reg signed [31:0] x,right;
    reg [159:0] coefficients;
    // A synchronous RAM read, a local operand register and a dedicated
    // residue register separate block RAM clock-to-out from the MAC.
    reg [187:0] history_q;
    reg [159:0] coefficients_q;
    reg fetch,stage,prepare,issue,busy,overrun,saturated;
    wire hit,clip,ready;
    wire signed [31:0] y;
    wire signed [29:0] residue;
    wire signed [30:0] e1={history[157],history[157:128]};
    wire signed [30:0] e2={history[187],history[187:158]};
    reg signed [30:0] correction;
    wire side=slot[4];
    reg [1:0] valid_history;
    wire abort=rst || !enable || (tick && busy);
    dot_with_error #(5,1) mac(clk,abort,issue,ready,{history[127:0],x},
                              coefficients,hit,y,clip,correction,residue);
    always @(posedge clk) begin
        if(fetch) begin
            history_q<=memory[slot];
            coefficients_q<=coef[{bank[side],slot}];
        end
        if(stage) begin
            history<=valid_history[side] ? history_q : 0;
            coefficients<=configured[side] ? coefficients_q : {128'd0,32'h20000000};
        end
        if(prepare) correction<=(e1<<<1)-e2;
        if(hit) memory[slot]<={clip ? 30'd0 : history[157:128],residue,
                                history[95:64],y,history[31:0],x};
    end

    reg [1:0] accepted;
    reg signed [31:0] filtered[0:1];
    reg [31:0] magnitude[0:1];
    reg [31:0] limit[0:1];
    reg [15:0] level[0:1];
    reg [6:0] phase;
    wire pick=phase>=32;
    wire [4:0] step=phase[4:0];
    reg [31:0] divisor;
    reg [32:0] numerator;
    reg [15:0] ratio,release_gain[0:1],gain;
    wire [32:0] diff=numerator-{1'b0,divisor};
    wire [15:0] previous=release_gain[pick];
    wire [15:0] recover=previous>32760 ? 16'd32768 : previous+16'd8;
    reg signed [31:0] operand;
    reg signed [48:0] product;
    wire signed [31:0] scaled=product>>>15;
    // Divide the ceiling by the peak, rounding the quotient down. Use a
    // slow release. Round toward zero to enforce the same negative bound.
    wire signed [31:0] quantized=(product>>>19)+(product[48] && |product[18:0]);
    always @(posedge clk) begin
        product<=operand*$signed({1'b0,gain});
        status<={release_gain[port],count[port],overrun,saturated,
                 configured,pending,bank,failed};
        if(rst) overrun<=0;
        else if(tick && busy) overrun<=1;
        if(abort) begin
            busy<=0; done<=0; result<=0; fetch<=0; stage<=0; prepare<=0; issue<=0; valid_history<=0;
            phase<=0; saturated<=0; release_gain[0]<=32768; release_gain[1]<=32768;
        end else begin
            issue<=prepare; prepare<=stage; stage<=fetch; fetch<=0;
            if(tick) begin
                accepted<=allow; valid_history<=valid_history & allow &
                    ~{pending[1] && trim[1]==0,pending[0] && trim[0]==0};
                busy<=1; done<=0; slot<=0; fetch<=1; saturated<=0;
                x<=allow[0] ? {{4{source[23]}},source[23:0],4'd0} : 0;
                right<=allow[1] ? {{4{source[47]}},source[47:24],4'd0} : 0;
                limit[0]<={4'd0,ceiling[0],4'd0}; limit[1]<={4'd0,ceiling[1],4'd0};
                level[0]<=trim[0]; level[1]<=trim[1];
            end
            if(hit) begin
                saturated<=saturated || clip;
                fetch<=1; slot<=slot+1'b1; x<=y;
                if(slot[3:0]==9) begin
                    filtered[side]<=y;
                    valid_history[side]<=accepted[side];
                    if(!side) begin slot<=16; x<=right; end
                    else begin fetch<=0; phase<=1; end
                end
            end
            if(phase!=0) begin
                phase<=phase+1'b1;
                case(step)
                    1: begin operand<=filtered[pick]; gain<=level[pick]; end
                    3: begin
                        filtered[pick]<=scaled;
                        magnitude[pick]<=scaled[31] ? -scaled : scaled;
                    end
                    4: if(!pick) phase<=33;
                    5: if(pick) phase<=6;
                    6: begin
                        divisor<=LINKED && magnitude[!pick]>magnitude[pick] ?
                                 magnitude[!pick] : magnitude[pick];
                        numerator<=LINKED && limit[!pick]<limit[pick] ? limit[!pick] : limit[pick];
                        ratio<=0;
                    end
                    7: begin
                        if(numerator>=divisor) begin ratio<=32768; phase<=phase+16; end
                        else numerator<=numerator<<1;
                    end
                    23: begin
                        gain<=ratio<recover ? ratio : recover;
                        release_gain[pick]<=ratio<recover ? ratio : recover;
                        operand<=filtered[pick];
                    end
                    25: begin
                        result[24*pick+:24]<=accepted[pick] ? quantized[23:0] : 0;
                        if(pick) begin busy<=0; done<=1; phase<=0; end
                        else phase<=38;
                    end
                    default: if(step>=8 && step<=22) begin
                        numerator<=diff[32] ? numerator<<1 : diff<<1;
                        ratio<={ratio[14:0],!diff[32]};
                    end
                endcase
            end
        end
    end
endmodule
