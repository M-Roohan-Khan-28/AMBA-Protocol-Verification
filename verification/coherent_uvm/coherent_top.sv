`timescale 1ns/1ps
module coherent_top;
  import uvm_pkg::*;
  import coherent_pkg::*;
  bit clk=0; always #5 clk=~clk;
  coherent_if b(clk);
  string scenario;
  logic [1:0] a_valid,a_write,a_rspready;
  logic [63:0] a_addr,a_data;
  logic [7:0] a_strb;
  logic [31:0] program0[0:7],program1[0:7];
  wire [31:0] pc0,pc1;
  wire [31:0] ins0=pc0<32?program0[pc0[4:2]]:32'h0000006f;
  wire [31:0] ins1=pc1<32?program1[pc1[4:2]]:32'h0000006f;
  wire core_reset=b.rst_n && b.core_mode;
  rv32i_core core0(.clk(clk),.rst_n(core_reset),.imem_addr(pc0),.imem_rdata(ins0),
    .dmem_req(b.core_req[0]),.dmem_we(b.core_we[0]),.dmem_addr(b.core_addr[31:0]),.dmem_wdata(b.core_wdata[31:0]),
    .dmem_wmask(b.core_mask[3:0]),.dmem_rdata(b.core_rdata[31:0]),.dmem_ack(b.core_ack[0]),.dmem_err(b.core_err[0]));
  rv32i_core core1(.clk(clk),.rst_n(core_reset),.imem_addr(pc1),.imem_rdata(ins1),
    .dmem_req(b.core_req[1]),.dmem_we(b.core_we[1]),.dmem_addr(b.core_addr[63:32]),.dmem_wdata(b.core_wdata[63:32]),
    .dmem_wmask(b.core_mask[7:4]),.dmem_rdata(b.core_rdata[63:32]),.dmem_ack(b.core_ack[1]),.dmem_err(b.core_err[1]));
  assign b.core_pc={pc1,pc0};
  assign b.core_x3={core1.u_rf.regs[3],core0.u_rf.regs[3]};
  assign b.core_x4={core1.u_rf.regs[4],core0.u_rf.regs[4]};
  for(genvar c=0;c<2;c++) begin: bridges
    core_request_bridge bridge(.clk(clk),.rst_n(core_reset),.core_req(b.core_req[c]),.core_we(b.core_we[c]),
      .core_addr(b.core_addr[c*32+:32]),.core_wdata(b.core_wdata[c*32+:32]),.core_wmask(b.core_mask[c*4+:4]),
      .core_ack(b.core_ack[c]),.core_err(b.core_err[c]),.core_rdata(b.core_rdata[c*32+:32]),
      .req_valid(a_valid[c]),.req_write(a_write[c]),.req_addr(a_addr[c*32+:32]),.req_wdata(a_data[c*32+:32]),
      .req_strb(a_strb[c*4+:4]),.req_ready(b.req_ready[c]),.rsp_valid(b.rsp_valid[c]),
      .rsp_error(b.rsp_error[c]),.rsp_rdata(b.rsp_rdata[c*32+:32]),.rsp_ready(a_rspready[c]));
    always @* if(b.core_mode) begin
      b.req_valid[c]=a_valid[c];b.req_write[c]=a_write[c];b.req_addr[c*32+:32]=a_addr[c*32+:32];
      b.req_wdata[c*32+:32]=a_data[c*32+:32];b.req_strb[c*4+:4]=a_strb[c*4+:4];b.rsp_ready[c]=a_rspready[c];
    end
  end
  coherent_word_memory dut(.clk(clk),.rst_n(b.rst_n),.req_valid(b.req_valid),.req_write(b.req_write),
    .req_addr(b.req_addr),.req_wdata(b.req_wdata),.req_strb(b.req_strb),.req_ready(b.req_ready),
    .rsp_valid(b.rsp_valid),.rsp_error(b.rsp_error),.rsp_rdata(b.rsp_rdata),.rsp_ready(b.rsp_ready),
    .mem_ready(b.mem_ready),.inv_valid(b.inv_valid),.inv_addr(b.inv_addr),.inv_ack(b.inv_ack));
  for(genvar c=0;c<2;c++) for(genvar i=0;i<4;i++) begin: probes
    assign b.probe_valid[c*4+i]=dut.line_valid[c][i];
    assign b.probe_state[(c*4+i)*2+:2]=dut.line_state[c][i];
    assign b.probe_tag[(c*4+i)*28+:28]=dut.line_tag[c][i];
    assign b.probe_data[(c*4+i)*32+:32]=dut.line_data[c][i];
  end
  coherent_sva assertions(b);
  initial begin
    if(!$value$plusargs("SCENARIO=%s",scenario)) scenario="smoke";
    b.core_mode=(scenario=="core_stores" || scenario=="core_read_write");
    program0[0]=32'h00000093;program0[1]=32'h01100113;program0[2]=32'h0020a023;program0[3]=32'h0000a183;
    program0[4]=32'h01010113;program0[5]=32'h0020a223;program0[6]=32'h0040a203;program0[7]=32'h0000006f;
    program1[0]=32'h00000093;program1[1]=32'h01d00113;program1[2]=32'h0020a023;program1[3]=32'h0000a183;
    program1[4]=32'h01010113;program1[5]=32'h0020a223;program1[6]=32'h0040a203;program1[7]=32'h0000006f;
    if(scenario=="core_read_write") begin program1[2]=32'h0000a183;program1[3]=32'h0020a023;program1[5]=32'h0040a203;program1[6]=32'h0020a223;end
    uvm_config_db#(virtual coherent_if)::set(null,"*","vif",b);
    run_test("coherent_test");
  end
  initial begin #2000000;$fatal(1,"COH_TOP_WATCHDOG");end
endmodule
