`timescale 1ns/1ps
interface rv32_cap_bus(input bit clk);
  bit reset_n=0, req=0, ack=0;
  int detections=0;
  bit negative=0;
endinterface

module rv32_cap_assertions(rv32_cap_bus b);
  assert property (@(posedge b.clk) disable iff(!b.reset_n) b.req |=> b.ack)
    else begin
      b.detections++;
      $display("RV32_ASSERT_DETECTED CAP_ACK time=%0t",$time);
    end
endmodule

package rv32_cap_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  class rv32_cap_test extends uvm_test;
    `uvm_component_utils(rv32_cap_test)
    virtual rv32_cap_bus vif;
    function new(string name="rv32_cap_test",uvm_component parent=null);
      super.new(name,parent);
    endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual rv32_cap_bus)::get(this,"","vif",vif))
        `uvm_fatal("CAP_VIF","interface absent")
    endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      repeat(2) @(negedge vif.clk);
      vif.reset_n=1;
      @(negedge vif.clk); vif.req=1;
      @(negedge vif.clk); vif.req=0; vif.ack=!vif.negative;
      repeat(3) @(negedge vif.clk);
      if(vif.detections != int'(vif.negative))
        `uvm_fatal("CAP_DETECTION","wrong assertion execution count")
      $display("RV32_CAPABILITY_PASS negative=%0d detections=%0d",vif.negative,vif.detections);
      phase.drop_objection(this);
    endtask
  endclass
endpackage

module rv32_capability;
  import uvm_pkg::*;
  import rv32_cap_pkg::*;
  bit clk=0; always #5 clk=~clk;
  rv32_cap_bus bus(clk);
  rv32_cap_assertions checker_i(bus);
  initial begin
    bus.negative=$test$plusargs("NEGATIVE");
    uvm_config_db#(virtual rv32_cap_bus)::set(null,"*","vif",bus);
    run_test("rv32_cap_test");
  end
  initial begin #1000; $fatal(1,"RV32_CAPABILITY_TIMEOUT"); end
endmodule
