`timescale 1ns/1ps
module alu_uvm_top;
  import uvm_pkg::*;import alu_uvm_pkg::*;
  alu_bus bus();
  wire [7:0] dut_y;
  wire dut_carry,dut_zero;
  string fault="none";
  alu #(.WIDTH(8)) dut(.a(bus.a),.b(bus.b),.op(bus.op),.y(dut_y),.carry(dut_carry),.zero(dut_zero));
  alu_assertions assertions(bus);
  // Explicit test-only public-output interposer. Production RTL is unchanged.
  // These qualifications disable assertions through bus.active so the intended
  // independent scoreboard diagnostic is not preempted by an assertion failure.
  always_comb begin
    bus.y=dut_y;bus.carry=dut_carry;bus.zero=dut_zero;
    if(fault=="result")bus.y=dut_y^8'h01;
    if(fault=="logic_result" && bus.op==2)bus.y=dut_y^8'h01;
    if(fault=="carry")bus.carry=0;
    if(fault=="zero")bus.zero=~dut_zero;
    if(fault=="shift_alias" && bus.op==5)bus.y=bus.a<<bus.b;
    if(fault=="shift_alias" && bus.op==6)bus.y=bus.a>>bus.b;
  end
  initial begin
    void'($value$plusargs("FAULT=%s",fault));
    uvm_config_db#(virtual alu_bus)::set(null,"*","vif",bus);
    run_test("alu_test");
  end
  initial begin #3000000;$fatal(1,"ALU_PROGRESS_TIMEOUT");end
endmodule
