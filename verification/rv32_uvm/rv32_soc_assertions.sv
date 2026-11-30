`timescale 1ns/1ps
module rv32_soc_assertions(rv32_uvm_if v,axi_lite_if a);
  bit aw_seen=0,w_seen=0,ar_seen=0;
  string expected="";
  int detections=0;
  function void detected(string code);
    if(expected!=code)$fatal(1,"SOC_ASSERT_UNEXPECTED %s expected=%s",code,expected);
    detections++;$display("SOC_ASSERT_DETECTED code=%s time=%0t",code,$time);
  endfunction
  always @(posedge a.clk) begin
    if(!a.reset_n)begin aw_seen<=0;w_seen<=0;ar_seen<=0;end
    else begin
      if(a.awvalid&&a.awready)aw_seen<=1;
      if(a.wvalid&&a.wready)w_seen<=1;
      if(a.arvalid&&a.arready)ar_seen<=1;
      if(a.bvalid&&a.bready)begin aw_seen<=0;w_seen<=0;end
      if(a.rvalid&&a.rready)ar_seen<=0;
    end
  end
  // Nonblocking state updates preserve pre-edge eligibility. READY is irrelevant
  // to whether an asserted response is eligible.
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.bvalid |-> aw_seen&&w_seen)
    else detected("B_ELIGIBILITY");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.rvalid |-> ar_seen)
    else detected("R_ELIGIBILITY");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.awvalid&&!a.awready |=> a.awvalid&&$stable({a.awaddr,a.awprot}))
    else detected("AW_HOLD");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.wvalid&&!a.wready |=> a.wvalid&&$stable({a.wdata,a.wstrb}))
    else detected("W_HOLD");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.arvalid&&!a.arready |=> a.arvalid&&$stable({a.araddr,a.arprot}))
    else detected("AR_HOLD");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.bvalid&&!a.bready |=> a.bvalid&&$stable(a.bresp))
    else detected("B_HOLD");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) a.rvalid&&!a.rready |=> a.rvalid&&$stable({a.rdata,a.rresp}))
    else detected("R_HOLD");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) v.pins.req&&!v.pins.done |=> $stable({v.pins.pc,v.pins.req,v.pins.wr,v.pins.addr,v.pins.wd,v.pins.strb}))
    else detected("CPU_HOLD");
  assert property(@(posedge a.clk) disable iff(!a.reset_n) v.pins.req&&!v.pins.done |-> !v.pins.retire&&!v.pins.we)
    else detected("CPU_EARLY");
endmodule

module rv32_sva_controls;
  bit clk=0;always #5 clk=~clk;
  rv32_uvm_if v(clk);axi_lite_if a(clk,v.reset_n);
  rv32_soc_assertions assertion_checker(v,a);
  task tick;@(posedge clk);#1;endtask
  task edge_drive;@(negedge clk);endtask
  task clear;
    edge_drive();v.reset_n=0;v.pins='0;
    a.awvalid=0;a.awready=0;a.awaddr=0;a.awprot=0;
    a.wvalid=0;a.wready=0;a.wdata=0;a.wstrb=15;
    a.bvalid=0;a.bready=0;a.bresp=0;
    a.arvalid=0;a.arready=0;a.araddr=0;a.arprot=0;
    a.rvalid=0;a.rready=0;a.rdata=0;a.rresp=0;
    repeat(2)tick();edge_drive();v.reset_n=1;
  endtask
  task aw_w;
    a.awvalid=1;a.awready=1;a.wvalid=1;a.wready=1;tick();edge_drive();a.awvalid=0;a.wvalid=0;
  endtask
  task ar;
    a.arvalid=1;a.arready=1;tick();edge_drive();a.arvalid=0;
  endtask
  initial begin
    static string codes[12]='{"","B_ELIGIBILITY","R_ELIGIBILITY","B_ELIGIBILITY","R_ELIGIBILITY","AW_HOLD","W_HOLD","AR_HOLD","B_HOLD","R_HOLD","CPU_HOLD","CPU_EARLY"};
    for(int id=0;id<12;id++)begin
      clear();assertion_checker.expected=codes[id];assertion_checker.detections=0;
      case(id)
        0:begin
          a.awvalid=1;a.wvalid=1;repeat(2)tick();edge_drive();a.awready=1;a.wready=1;tick();edge_drive();a.awvalid=0;a.wvalid=0;
          a.bvalid=1;repeat(2)tick();edge_drive();a.bready=1;tick();edge_drive();a.bvalid=0;
          a.arvalid=1;repeat(2)tick();edge_drive();a.arready=1;tick();edge_drive();a.arvalid=0;
          a.rvalid=1;repeat(2)tick();edge_drive();a.rready=1;tick();edge_drive();a.rvalid=0;
          v.pins.req=1;repeat(2)tick();edge_drive();v.pins.done=1;tick();edge_drive();v.pins.req=0;v.pins.done=0;v.pins.pc=4;
          a.awaddr=32'hfeed;a.wdata=32'hface;a.araddr=32'hbeef;tick();
        end
        1:begin a.bvalid=1;tick();end
        2:begin a.rvalid=1;tick();end
        3:begin a.awvalid=1;a.awready=1;a.wvalid=1;a.wready=1;a.bvalid=1;tick();end
        4:begin a.arvalid=1;a.arready=1;a.rvalid=1;tick();end
        5:begin a.awvalid=1;tick();edge_drive();a.awaddr=4;tick();end
        6:begin a.wvalid=1;tick();edge_drive();a.wdata=4;tick();end
        7:begin a.arvalid=1;tick();edge_drive();a.araddr=4;tick();end
        8:begin aw_w();a.bvalid=1;tick();edge_drive();a.bresp=2;tick();end
        9:begin ar();a.rvalid=1;tick();edge_drive();a.rdata=4;tick();end
        10:begin v.pins.req=1;tick();edge_drive();v.pins.pc=4;tick();end
        11:begin v.pins.req=1;v.pins.retire=1;tick();end
      endcase
      if(assertion_checker.detections!=(id==0?0:1))$fatal(1,"SOC_ASSERT_COUNT case=%0d got=%0d",id,assertion_checker.detections);
      $display("SOC_ASSERT_CASE_PASS case=%0d detections=%0d code=%s",id,assertion_checker.detections,codes[id]);
    end
    clear();$display("SOC_ASSERT_QUALIFICATION_PASS legal=1 negative=11");$finish;
  end
  initial begin #10000;$fatal(1,"SOC_ASSERT_CONTROL_TIMEOUT");end
endmodule
