module rv32_stall_link_qualification;
  timeunit 1ns; timeprecision 1ps;
  bit clk=0;
  always #5 clk=~clk;

  rv32_uvm_if v(clk);
  axi_lite_if up(clk,v.reset_n),dn(clk,v.reset_n);
  rv32_uvm_link dut(up,dn,v);
  int accepted[5];
  logic test_failed=0,test_passed=0;
  wire [31:0] wave_mode=v.mode;
  wire [4:0] wave_valid={dn.rvalid,up.arvalid,dn.bvalid,up.wvalid,up.awvalid};
  wire [4:0] wave_ready={dn.rready,up.arready,dn.bready,up.wready,up.awready};
  wire [4:0] wave_gate={dut.ro,dut.aro,dut.bo,dut.wo,dut.ao};
  wire [4:0] wave_fire={dn.rvalid&&dn.rready,up.arvalid&&up.arready,dn.bvalid&&dn.bready,
                         up.wvalid&&up.wready,up.awvalid&&up.awready};
  wire [31:0] wave_count_aw=dut.count[0],wave_count_w=dut.count[1],wave_count_b=dut.count[2];
  wire [31:0] wave_count_ar=dut.count[3],wave_count_r=dut.count[4];
  wire [31:0] wave_seen_aw=dut.seen[0],wave_seen_w=dut.seen[1],wave_seen_b=dut.seen[2];
  wire [31:0] wave_seen_ar=dut.seen[3],wave_seen_r=dut.seen[4];

  function automatic bit fire(int ch);
    case(ch)
      0:return up.awvalid&&up.awready;
      1:return up.wvalid&&up.wready;
      2:return dn.bvalid&&dn.bready;
      3:return up.arvalid&&up.arready;
      4:return dn.rvalid&&dn.rready;
      default:return 0;
    endcase
  endfunction
  function automatic bit stalled(int ch);
    case(ch)
      0:return up.awvalid&&!up.awready;
      1:return up.wvalid&&!up.wready;
      2:return dn.bvalid&&!dn.bready;
      3:return up.arvalid&&!up.arready;
      4:return dn.rvalid&&!dn.rready;
      default:return 0;
    endcase
  endfunction
  function automatic bit valid(int ch);
    case(ch)
      0:return up.awvalid;
      1:return up.wvalid;
      2:return dn.bvalid;
      3:return up.arvalid;
      4:return dn.rvalid;
      default:return 0;
    endcase
  endfunction
  function automatic bit payload_ok(int ch);
    case(ch)
      0:return dn.awaddr===up.awaddr&&dn.awprot===up.awprot;
      1:return dn.wdata===up.wdata&&dn.wstrb===up.wstrb;
      2:return up.bresp===dn.bresp;
      3:return dn.araddr===up.araddr&&dn.arprot===up.arprot;
      4:return up.rdata===dn.rdata&&up.rresp===dn.rresp;
      default:return 0;
    endcase
  endfunction
  function automatic bit gate_value(int ch);
    case(ch)
      0:return dut.ao;
      1:return dut.wo;
      2:return dut.bo;
      3:return dut.aro;
      4:return dut.ro;
      default:return 0;
    endcase
  endfunction
  function automatic int count_value(int ch); return dut.count[ch]; endfunction
  function automatic int seen_value(int ch); return dut.seen[ch]; endfunction

  task automatic fail(string code,string detail);
    test_failed=1;
    $display("STALL_LINK_DIAGNOSTIC %s %s",code,detail);
    $fatal(1,"%s",code);
  endtask
  task automatic clear_bus();
    up.awvalid=0;up.awaddr=0;up.awprot=0;dn.awready=0;
    up.wvalid=0;up.wdata=0;up.wstrb=0;dn.wready=0;
    dn.bvalid=0;dn.bresp=0;up.bready=0;
    up.arvalid=0;up.araddr=0;up.arprot=0;dn.arready=0;
    dn.rvalid=0;dn.rdata=0;dn.rresp=0;up.rready=0;
  endtask
  task automatic drive_channel(int ch,int transfer_number);
    clear_bus();
    case(ch)
      0:begin up.awvalid=1;up.awaddr=32'h1000+transfer_number*4;up.awprot=3'(transfer_number);dn.awready=1;end
      1:begin up.wvalid=1;up.wdata=32'hA500_0000+transfer_number;up.wstrb=4'hf;dn.wready=1;end
      2:begin dn.bvalid=1;dn.bresp=2'(transfer_number%3);up.bready=1;end
      3:begin up.arvalid=1;up.araddr=32'h2000+transfer_number*4;up.arprot=3'(transfer_number);dn.arready=1;end
      4:begin dn.rvalid=1;dn.rdata=32'h5A00_0000+transfer_number;dn.rresp=2'(transfer_number%3);up.rready=1;end
      default:fail("BAD_CHANNEL","channel index outside 0..4");
    endcase
  endtask
  task automatic check_transfer(int ch,int transfer_number,bit first_mode_transition);
    int expected_delay,stalls_seen,cycle_index,accepted_here,prior_seen;
    expected_delay=1+(dut.seen[ch]*3+ch*5)%11;
    prior_seen=dut.seen[ch];stalls_seen=0;accepted_here=0;
    if(first_mode_transition) begin
      if(ch!=0||prior_seen!=0||dut.count[ch]!=0)fail("MODE_TRANSITION_PRECONDITION","not zeroed first AW");
      v.mode=0;#1;
      if(!gate_value(ch))fail("MODE0_GATE_UNEXPECTED_CLOSED","mode 0 should be open");
      v.mode=4;#1;
      if(gate_value(ch))fail("MODE4_GATE_DID_NOT_REEVALUATE","mode 0 to 4 transition left the first channel open");
    end
    for(cycle_index=0;cycle_index<20&&!accepted_here;cycle_index++) begin
      @(posedge clk);
      $display("STALL_LINK_TRACE mode=%0d channel=%0d transfer=%0d cycle=%0d count=%0d seen=%0d gate=%0b valid=%0b stalled=%0b fire=%0b",
               v.mode,ch,transfer_number,cycle_index,count_value(ch),seen_value(ch),gate_value(ch),valid(ch),stalled(ch),fire(ch));
      if(valid(ch)&&!payload_ok(ch))fail("PAYLOAD_CHANGED","transparent channel payload mismatch");
      if(stalled(ch))stalls_seen++;
      if(fire(ch))begin
        if(!gate_value(ch))fail("GATE_CLOSED_ON_ACCEPTANCE","gate closed on handshake");
        accepted_here++;
        accepted[ch]++;
        #1;
        if(dut.seen[ch]!=prior_seen+1||dut.count[ch]!=0)
          fail("HANDSHAKE_ACCOUNTING","seen/count did not advance/reset exactly once");
      end
    end
    if(accepted_here!=1)fail("TRANSFER_TIMEOUT","no exactly-once handshake within bound");
    if(stalls_seen!=expected_delay)
      fail("DELAY_COUNT_MISMATCH",$sformatf("ch=%0d transfer=%0d expected=%0d got=%0d",ch,transfer_number,expected_delay,stalls_seen));
    @(negedge clk);clear_bus();
    repeat(2)begin @(posedge clk);if(fire(ch))fail("DUPLICATE_HANDSHAKE","one request produced another handshake");end
    @(negedge clk);
  endtask

  initial begin
    clear_bus();v.mode=0;v.scenario=0;v.reset_n=0;
    repeat(2)@(posedge clk);
    @(negedge clk);v.reset_n=1;
    @(negedge clk);drive_channel(0,0);
    #1;
    if(dut.count[0]!=0||dut.seen[0]!=0)fail("MODE_TRANSITION_PRECONDITION","first counters not zero");
    check_transfer(0,0,1);
    for(int ch=1;ch<5;ch++)begin drive_channel(ch,ch);check_transfer(ch,ch,0);end
    for(int ch=0;ch<5;ch++)begin drive_channel(ch,ch+5);check_transfer(ch,ch+5,0);end

    // Reset the link's counters after real traffic, then verify one channel's
    // first-transfer delay is restored without requiring any bus handshake.
    clear_bus();
    @(negedge clk);v.reset_n=0;
    repeat(2)@(posedge clk);
    #1;
    for(int ch=0;ch<5;ch++)if(dut.count[ch]!=0||dut.seen[ch]!=0)
      fail("RESET_DID_NOT_CLEAR_LINK_STATE",$sformatf("channel=%0d",ch));
    @(negedge clk);v.reset_n=1;v.mode=4;drive_channel(4,10);
    check_transfer(4,10,0);
    if(accepted[0]!=2||accepted[1]!=2||accepted[2]!=2||accepted[3]!=2||accepted[4]!=3)
      fail("TRANSFER_TOTALS",$sformatf("%0d,%0d,%0d,%0d,%0d",accepted[0],accepted[1],accepted[2],accepted[3],accepted[4]));
    $display("STALL_LINK_PASS transfers_aw=%0d transfers_w=%0d transfers_b=%0d transfers_ar=%0d transfers_r=%0d mode_transition=1 reset=1",
             accepted[0],accepted[1],accepted[2],accepted[3],accepted[4]);
    test_passed=1;
    $finish;
  end
  initial begin
    string wave;
    if($value$plusargs("WAVE=%s",wave))begin
      $dumpfile(wave);
      $dumpvars(0,rv32_stall_link_qualification);
    end
  end
  initial begin #5000;fail("STALL_LINK_WATCHDOG","focused link qualification timed out");end
endmodule
