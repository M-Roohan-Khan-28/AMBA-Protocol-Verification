`timescale 1ns/1ps
// Public DUT pins plus verification-only timing/accounting. The ALU has no clock.
interface alu_bus;
  logic [7:0] a=0,b=0,y;
  logic [2:0] op=0;
  logic carry,zero;
  logic sample=0;
  bit active=0;
  int unsigned serial_id=0,applied=0;
  int unsigned sva_count=0,sva_domain=0,sva_result=0,sva_add=0;
  int unsigned sva_nonadd=0,sva_zero=0,sva_known=0;
  bit [7:0] sva_opcode_seen=0;
endinterface
