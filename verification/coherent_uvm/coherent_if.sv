`timescale 1ns/1ps
// Deterministic public-pin interface. Probe fields are actual-only invariants.
interface coherent_if(input logic clk);
  logic rst_n=1, core_mode=0;
  logic [1:0] req_valid=0,req_write=0,req_ready,rsp_valid,rsp_error,rsp_ready=0,inv_valid,inv_ack=0;
  logic [63:0] req_addr=0,req_wdata=0,rsp_rdata,inv_addr;
  logic [7:0] req_strb=0;
  logic mem_ready=0;
  bit allow_mem=1,allow_ack=1,allow_rsp=1,run_controls=1;
  logic [7:0] probe_valid;
  logic [15:0] probe_state;
  logic [223:0] probe_tag;
  logic [255:0] probe_data;
  logic [1:0] core_req,core_we,core_ack,core_err;
  logic [63:0] core_addr,core_wdata,core_rdata,core_pc,core_x3,core_x4;
  logic [7:0] core_mask;
endinterface
