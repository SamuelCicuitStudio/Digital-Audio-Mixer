// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// The router owns the differential reference and endpoint reset.
// Distinct from the supervisor's mixer reset and CORE_CLK.
module betty_pcie_port(
    input wire ref_p,ref_n,perst_n,rx_p,rx_n,
    output wire tx_p,tx_n,
    input wire clk,rst,tick,rate96,allowed,command,
    input wire [31:0] control,
    input wire [287:0] capture,
    output wire [287:0] playback,
    output wire valid,active,
    output wire [31:0] status
);
    wire refclk,pclk,reset_n,up,done;
    wire [31:0] config_word;
    reg request,bus_master;
    reg [11:0] wait_cycles;
    // Read PCI command dword 1. Both memory decoding and bus mastering
    // are required. Expire a stuck configuration read, even with link up.
    always @(posedge pclk) begin
        if(!reset_n || !up) begin
            request<=0; bus_master<=0; wait_cycles<=0;
        end else if(request && done) begin
            bus_master<=&config_word[2:1]; request<=0; wait_cycles<=0;
        end else begin
            if(!(&wait_cycles)) wait_cycles<=wait_cycles+1'b1;
            else bus_master<=0;
            if(wait_cycles==63) request<=1;
        end
    end
    wire [31:0] awaddr,wdata,araddr,rdata,token,state,received,sent,value;
    wire [3:0] wstrb;
    wire [1:0] bresp,rresp;
    wire awvalid,wvalid,bready,arvalid,rready,awready,wready,arready,bvalid,rvalid,write;
    wire [63:0] hdata,cdata;
    wire [7:0] hkeep;
    wire hvalid,hlast,hready,cvalid,clast,cready;
    IBUFDS_GTE2 clock_in(.I(ref_p),.IB(ref_n),.CEB(1'b0),.O(refclk),.ODIV2());
    betty_xdma endpoint(
        .sys_clk(refclk),.sys_rst_n(perst_n),.user_lnk_up(up),
        .pci_exp_txp(tx_p),.pci_exp_txn(tx_n),.pci_exp_rxp(rx_p),.pci_exp_rxn(rx_n),
        .axi_aclk(pclk),.axi_aresetn(reset_n),.usr_irq_req(1'b0),
        .cfg_mgmt_addr(19'd1),.cfg_mgmt_write(1'b0),.cfg_mgmt_write_data(32'd0),
        .cfg_mgmt_byte_enable(4'hf),.cfg_mgmt_read(request),
        .cfg_mgmt_read_data(config_word),.cfg_mgmt_read_write_done(done),
        .cfg_mgmt_type1_cfg_reg_access(1'b0),
        .m_axil_awaddr(awaddr),.m_axil_awvalid(awvalid),.m_axil_awready(awready),
        .m_axil_wdata(wdata),.m_axil_wstrb(wstrb),.m_axil_wvalid(wvalid),.m_axil_wready(wready),
        .m_axil_bvalid(bvalid),.m_axil_bresp(bresp),.m_axil_bready(bready),
        .m_axil_araddr(araddr),.m_axil_arvalid(arvalid),.m_axil_arready(arready),
        .m_axil_rdata(rdata),.m_axil_rvalid(rvalid),.m_axil_rresp(rresp),.m_axil_rready(rready),
        .m_axis_h2c_tdata_0(hdata),.m_axis_h2c_tkeep_0(hkeep),
        .m_axis_h2c_tlast_0(hlast),.m_axis_h2c_tvalid_0(hvalid),.m_axis_h2c_tready_0(hready),
        .s_axis_c2h_tdata_0(cdata),.s_axis_c2h_tkeep_0(8'hff),
        .s_axis_c2h_tlast_0(clast),.s_axis_c2h_tvalid_0(cvalid),.s_axis_c2h_tready_0(cready)
    );
    betty_host_bar bar(pclk,reset_n,awaddr,wdata,araddr,wstrb,
        awvalid,wvalid,bready,arvalid,rready,awready,wready,arready,bvalid,rvalid,
        bresp,rresp,rdata,token,state,received,sent,write,value);
    betty_pcie_audio audio(clk,rst,tick,rate96,allowed,command,control,
        capture,playback,valid,active,status,pclk,reset_n,up && bus_master,write,value,
        token,state,received,sent,hdata,hkeep,hvalid,hlast,hready,cdata,cvalid,clast,cready);
endmodule
