`timescale 1ns/1ps
package rv32_observation_pkg;
  typedef struct packed {
    logic rst,fetch_fault,fault,retire,we,req,wr,ready,done,error;
    logic [31:0] pc,ins,wb,addr,wd,load;
    logic [4:0] rd;
    logic [3:0] strb;
    logic av,ay,wv,wy,bv,by,arv,ary,rv,ry;
    logic [31:0] aa,ww,ar,rr;
    logic [3:0] ws;
    logic [1:0] br,rp;
    logic sen,swe;
    logic [9:0] sa;
    logic [31:0] sw,sr;
    logic [3:0] ss;
  } rv32_frame;
endpackage

interface rv32_uvm_if(input logic clk);
  import rv32_observation_pkg::*;
  logic reset_n=0;
  int mode=0,scenario=0,depth=1024;
  bit finished=0,reset_exercised=0;
  rv32_frame pins;
  logic [31:0] regs_actual[32],ram_actual[1024];
  logic slave_bvalid,slave_bready,slave_rvalid,slave_rready;
endinterface

// Verification-only transparent channel gates. Opening is sticky until the
// handshake; no payload/VALID is withdrawn under a stall.
module rv32_uvm_link(axi_lite_if.SLAVE up,axi_lite_if.MASTER dn,rv32_uvm_if v);
  int count[5],seen[5];
  // All state that drives the delay policy is an explicit function input.
  // Continuous gates therefore re-evaluate when mode or completed-transfer
  // count changes, rather than relying on implicit package/interface reads.
  function automatic int delay_for(input int mode,input int channel,input int completed);
    case(mode)
      1: return channel==1 ? 7 : channel==0 ? 0 : 3;
      2: return channel==0 ? 7 : channel==1 ? 0 : 3;
      3: return 0;
      4: return 1+(completed*3+channel*5)%11;
      5: return channel==1 ? 30 : 0;
      6: return channel==0 ? 30 : 0;
      7,9: return channel==4 ? 30 : 0;
      8: return channel==2 ? 30 : 0;
      default: return 0;
    endcase
  endfunction
  wire ao=count[0]>=delay_for(v.mode,0,seen[0]),wo=count[1]>=delay_for(v.mode,1,seen[1]);
  wire bo=count[2]>=delay_for(v.mode,2,seen[2]),aro=count[3]>=delay_for(v.mode,3,seen[3]);
  wire ro=count[4]>=delay_for(v.mode,4,seen[4]);
  assign dn.awaddr=up.awaddr;assign dn.awprot=up.awprot;
  assign dn.awvalid=up.awvalid&&ao;assign up.awready=dn.awready&&ao;
  assign dn.wdata=up.wdata;assign dn.wstrb=up.wstrb;
  assign dn.wvalid=up.wvalid&&wo;assign up.wready=dn.wready&&wo;
  assign up.bresp=dn.bresp;assign up.bvalid=dn.bvalid&&bo;assign dn.bready=up.bready&&bo;
  assign dn.araddr=up.araddr;assign dn.arprot=up.arprot;
  assign dn.arvalid=up.arvalid&&aro;assign up.arready=dn.arready&&aro;
  assign up.rdata=dn.rdata;assign up.rresp=dn.rresp;
  assign up.rvalid=dn.rvalid&&ro;assign dn.rready=up.rready&&ro;
  always @(posedge up.clk) begin
    if(!up.reset_n) begin foreach(count[k]) begin count[k]<=0;seen[k]<=0;end end
    else begin
      if(up.awvalid&&up.awready) begin count[0]<=0;seen[0]<=seen[0]+1;end else if(up.awvalid&&!ao) count[0]<=count[0]+1;
      if(up.wvalid&&up.wready) begin count[1]<=0;seen[1]<=seen[1]+1;end else if(up.wvalid&&!wo) count[1]<=count[1]+1;
      if(dn.bvalid&&dn.bready) begin count[2]<=0;seen[2]<=seen[2]+1;end else if(dn.bvalid&&!bo) count[2]<=count[2]+1;
      if(up.arvalid&&up.arready) begin count[3]<=0;seen[3]<=seen[3]+1;end else if(up.arvalid&&!aro) count[3]<=count[3]+1;
      if(dn.rvalid&&dn.rready) begin count[4]<=0;seen[4]<=seen[4]+1;end else if(dn.rvalid&&!ro) count[4]<=count[4]+1;
    end
  end
endmodule

package rv32_uvm_pkg;
  import uvm_pkg::*;
  import rv32_observation_pkg::*;
  `include "uvm_macros.svh"
  // Unchanged independent source model, provenance recorded alongside this file.
  `include "cpu_reference.sv"
  class rv32_item extends uvm_sequence_item;
    `uvm_object_utils(rv32_item)
    int mode;
    function new(string name="rv32_item");super.new(name);endfunction
  endclass
  class rv32_sequence extends uvm_sequence#(rv32_item);
    `uvm_object_utils(rv32_sequence)
    int mode;
    function new(string name="rv32_sequence");super.new(name);endfunction
    task body();rv32_item item=rv32_item::type_id::create("item");start_item(item);item.mode=mode;finish_item(item);endtask
  endclass
  class rv32_driver extends uvm_driver#(rv32_item);
    `uvm_component_utils(rv32_driver)
    virtual rv32_uvm_if v;
    function new(string n,uvm_component p);super.new(n,p);endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual rv32_uvm_if)::get(this,"","vif",v)) `uvm_fatal("SOC_CONFIG","missing interface")
    endfunction
    task run_phase(uvm_phase phase);
      rv32_item item;bit trigger;
      forever begin
        seq_item_port.get_next_item(item);
        @(negedge v.clk);v.mode=item.mode;v.reset_n=0;
        repeat(4) @(negedge v.clk);v.reset_n=1;
        if(item.mode inside {[5:10]}) begin
          trigger=0;
          for(int cycle=0;cycle<2000&&!trigger;cycle++) begin
            if(item.mode==10) @(negedge v.clk); else @(posedge v.clk);
            case(item.mode)
              5:trigger=v.pins.av&&v.pins.ay;
              6:trigger=v.pins.wv&&v.pins.wy;
              7:trigger=v.pins.arv&&v.pins.ary;
              8:trigger=v.slave_bvalid&&!v.slave_bready;
              9:trigger=v.slave_rvalid&&!v.slave_rready;
              10:trigger=v.pins.done;
            endcase
          end
          if(!trigger) `uvm_fatal("SOC_RESET_TRIGGER","bounded reset phase missing")
          // Mode 10 resets at the next falling edge while DONE is presented;
          // CPU consumption occurs at the next rising edge, which sees reset.
          if(item.mode!=10) @(negedge v.clk);
          v.reset_n=0;v.reset_exercised=1;
          repeat(3) @(negedge v.clk);v.mode=4;v.reset_n=1;
        end
        for(int cycle=0;cycle<4000&&!v.finished;cycle++) @(negedge v.clk);
        if(!v.finished) `uvm_fatal("SOC_WATCHDOG","scenario did not finish")
        seq_item_port.item_done();
      end
    endtask
  endclass
  class rv32_sample extends uvm_sequence_item;
    `uvm_object_utils(rv32_sample)
    rv32_frame f;
    function new(string n="rv32_sample");super.new(n);endfunction
  endclass
  class rv32_monitor extends uvm_component;
    `uvm_component_utils(rv32_monitor)
    virtual rv32_uvm_if v;
    uvm_analysis_port#(rv32_sample) ap;
    function new(string n,uvm_component p);super.new(n,p);ap=new("ap",this);endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual rv32_uvm_if)::get(this,"","vif",v)) `uvm_fatal("SOC_CONFIG","missing monitor interface")
    endfunction
    task run_phase(uvm_phase phase);
      forever begin
        rv32_sample item;@(posedge v.clk);item=new;item.f=v.pins;ap.write(item);
      end
    endtask
  endclass
  class rv32_scoreboard extends uvm_component;
    `uvm_component_utils(rv32_scoreboard)
    uvm_analysis_imp#(rv32_sample,rv32_scoreboard) analysis;
    virtual rv32_uvm_if v;
    cpu_reference model;
    logic [31:0] image[1024],memory[1024],qaddr,qdata;
    bit [3:0] known[1024];
    bit active=0,qwrite,qaw,qw,qar,qresponse,qcommit,was_reset=1;
    bit pending_sram=0,pending_known=0;
    logic [31:0] expected_sram;
    int accepted=0,completed=0,faulted=0,cancelled=0,commits=0,retired=0,comparisons=0,observations=0;
    int aw=0,w=0,b=0,ar=0,r=0,caw=0,cw=0,cb=0,car=0,cr=0,cc=0;
    int good_w=0,bad_w=0,good_r=0,bad_r=0,age=0,resets=0;
    int aw_first=0,w_first=0,together=0,stall[5];
    function new(string n,uvm_component p);super.new(n,p);analysis=new("analysis",this);endfunction
    function void build_phase(uvm_phase phase);
      string path;
      if(!uvm_config_db#(virtual rv32_uvm_if)::get(this,"","vif",v)) `uvm_fatal("SOC_CONFIG","missing scoreboard interface")
      if(!$value$plusargs("GOLDEN=%s",path)) `uvm_fatal("SOC_IMAGE","golden image path required")
      foreach(image[k]) image[k]=32'h13;
      $readmemh(path,image);model=new;
    endfunction
    function void demand(bit ok,string code,string detail);
      comparisons++;if(!ok) `uvm_fatal(code,detail)
    endfunction
    function bit legal(logic[31:0] address);
      return address>=32'h10000000&&address[1:0]==0&&(address-32'h10000000)/4<v.depth;
    endfunction
    function void write(rv32_sample item);
      rv32_frame f=item.f;logic[31:0] expected_address,expected_data;
      logic signed[31:0] immediate;int opcode,rs1,rs2,index;bit prior_response;
      observations++;
      if(!f.rst) begin
        if(!was_reset) begin
          resets++;
          if(active) begin cancelled++;caw+=int'(qaw);cw+=int'(qw);cb+=int'(qresponse&&qwrite);car+=int'(qar);cr+=int'(qresponse&&!qwrite);cc+=int'(qcommit);end
          model=new;
          foreach(memory[k]) begin model.memory[k]=memory[k];model.initialized[k]=known[k]==4'hf;end
        end
        active=0;qaw=0;qw=0;qar=0;qresponse=0;qcommit=0;age=0;pending_sram=0;was_reset=1;
        demand(!f.sen&&!f.req&&!f.we&&!f.retire,"SOC_RESET","activity while reset asserted");return;
      end
      was_reset=0;if(v.finished) return;
      demand(f.pc===model.expected_pc,"SOC_PC","PC differs from architectural model");
      if(!f.fetch_fault) demand(f.ins===image[f.pc/4],"SOC_FETCH_IMAGE","fetched instruction differs from independent image");
      if(pending_sram&&pending_known) demand(f.sr===expected_sram,"SOC_SRAM_READ","SRAM public read result mismatch");
      pending_sram=0;
      if(f.av&&!f.ay)stall[0]++;if(f.wv&&!f.wy)stall[1]++;if(v.slave_bvalid&&!v.slave_bready)stall[2]++;if(f.arv&&!f.ary)stall[3]++;if(v.slave_rvalid&&!v.slave_rready)stall[4]++;
      prior_response=qresponse;
      // Eligibility is checked before this edge's acceptances, regardless READY.
      if(f.bv)demand(active&&qwrite&&qaw&&qw,"SOC_B_ELIGIBILITY","response before prior AW/W acceptance");
      if(f.rv)demand(active&&!qwrite&&qar,"SOC_R_ELIGIBILITY","response before prior AR acceptance");
      if(f.req&&f.ready) begin
        demand(!active,"SOC_CPU_DUPLICATE","second request while first retained");
        opcode=int'(image[f.pc/4]&127);rs1=int'((image[f.pc/4]>>15)&31);rs2=int'((image[f.pc/4]>>20)&31);
        immediate=$signed(image[f.pc/4])>>>20;
        if(opcode=='h23) immediate=$signed({image[f.pc/4][31:25],image[f.pc/4][11:7]});
        expected_address=model.regs[rs1]+immediate;expected_data=model.regs[rs2];
        demand(opcode=='h03||opcode=='h23,"SOC_REQUEST_OPCODE","non-memory instruction issued request");
        demand(f.addr===expected_address&&f.wr===(opcode=='h23)&&f.strb===4'hf,"SOC_REQUEST","request address/direction/strobes");
        if(f.wr)demand(f.wd===expected_data,"SOC_STORE_DATA","architectural store data mismatch");
        accepted++;active=1;qwrite=f.wr;qaddr=expected_address;qdata=expected_data;qaw=0;qw=0;qar=0;qresponse=0;qcommit=0;age=0;
      end
      if(active) begin age++;demand(age<=256,"SOC_PROGRESS","CPU request exceeded finite environment bound");end
      if(f.av&&f.ay) begin
        demand(active&&qwrite&&!qaw&&!qresponse,"SOC_DUPLICATE_AW","unexpected or duplicate AW for retained request");
        demand(f.aa===qaddr,"SOC_BUS_ADDRESS","AW address differs from programmed request");
        if(f.wv&&f.wy&&!qw)together++;else if(!qw)aw_first++;
        qaw=1;aw++;
      end
      if(f.wv&&f.wy) begin
        demand(active&&qwrite&&!qw&&!qresponse,"SOC_DUPLICATE_W","unexpected or duplicate W");
        demand(f.ww===qdata&&f.ws===4'hf,"SOC_BUS_DATA","W payload mismatch");
        if(!qaw)w_first++;qw=1;w++;
      end
      if(f.arv&&f.ary) begin
        demand(active&&!qwrite&&!qar&&!qresponse,"SOC_DUPLICATE_AR","unexpected or duplicate AR for retained request");
        demand(f.ar===qaddr,"SOC_BUS_ADDRESS","AR address differs from programmed request");qar=1;ar++;
      end
      if(f.sen) begin
        index=int'(f.sa);demand(index<v.depth,"SOC_SRAM_ADDRESS","SRAM index outside configured depth");
        pending_sram=1;pending_known=known[index]==4'hf;expected_sram=memory[index];
        demand(active&&index==int'((qaddr-32'h10000000)/4),"SOC_SRAM_ADDRESS","committed address differs from request");
        if(f.swe) begin
          demand(qwrite&&qaw&&qw&&!qcommit&&f.sw===qdata&&f.ss===4'hf,"SOC_SRAM_COMMIT","wrong or duplicate SRAM commit");
          for(int lane=0;lane<4;lane++) if(f.ss[lane])begin memory[index][8*lane+:8]=f.sw[8*lane+:8];known[index][lane]=1;end
          commits++;qcommit=1;
        end
      end
      if(f.bv)demand(f.br===(legal(qaddr)?2'b00:2'b10),"SOC_B_RESPONSE","unexpected write response code");
      if(f.rv) begin
        demand(f.rp===(legal(qaddr)?2'b00:2'b10),"SOC_R_RESPONSE","unexpected read response code");
        if(legal(qaddr)) begin index=int'((qaddr-32'h10000000)/4);demand(known[index]==4'hf&&f.rr===memory[index],"SOC_READ_DATA","read data differs from independent committed memory");end
      end
      if(f.bv&&f.by)begin demand(!qresponse,"SOC_DUPLICATE_B","second B for retained request");qresponse=1;b++;end
      if(f.rv&&f.ry)begin demand(!qresponse,"SOC_DUPLICATE_R","second R for retained request");qresponse=1;r++;end
      if(f.done) begin
        demand(active&&prior_response,"SOC_CPU_COMPLETION","CPU completion without prior bus response");
        demand(f.error===!legal(qaddr),"SOC_CPU_ERROR","CPU error flag differs from independent address legality");
        if(f.error)begin faulted++;if(qwrite)bad_w++;else bad_r++;end
        else begin completed++;if(qwrite)good_w++;else good_r++;demand(f.retire,"SOC_CPU_RETIRE","successful memory response did not retire");end
        if(qwrite&&!f.error)demand(qcommit,"SOC_MISSING_COMMIT","completed write missing commit");
        if(!qwrite&&!f.error)demand(f.load===memory[int'((qaddr-32'h10000000)/4)],"SOC_CPU_LOAD","CPU load data differs from bus model");
        active=0;
      end
      if(f.retire) begin
        model.step(f.pc,image[f.pc/4],f.we,f.rd,f.wb);retired++;
        if(f.ins==32'h0000006f)v.finished=1;
      end
      if(f.fault) begin
        demand(v.scenario inside {[13:15]},"SOC_UNEXPECTED_FAULT","unexpected core fault");
        demand(f.pc===(v.scenario==13?32'd0:32'd8),"SOC_FAULT_PC","wrong faulting instruction");
        demand(!f.we&&!f.retire&&!f.req,"SOC_FAULT_EFFECT","fault did not suppress side effects");v.finished=1;
      end
    endfunction
    function void check_phase(uvm_phase phase);
      demand(v.finished&&!active,"SOC_FINISH","unfinished request/scenario");
      demand(accepted==completed+faulted+cancelled,"SOC_ACCOUNTING","CPU totals do not reconcile");
      demand(aw==good_w+bad_w+caw&&w==good_w+bad_w+cw&&b==good_w+bad_w+cb,"SOC_ACCOUNTING","write totals do not reconcile");
      demand(ar==good_r+bad_r+car&&r==good_r+bad_r+cr,"SOC_ACCOUNTING","read totals do not reconcile");
      demand(commits==good_w+cc,"SOC_ACCOUNTING","committed/cancelled writes do not reconcile");
      if(v.scenario inside {[13:15]})demand(v.pins.fault,"SOC_FAULT_MISSING","expected fault was not observed");
      foreach(model.regs[k])demand(v.regs_actual[k]===model.regs[k],"SOC_REGISTER_FINAL","final actual register differs from independent model");
      foreach(memory[k]) if(k<v.depth&&known[k]==4'hf)demand(v.ram_actual[k]===memory[k],"SOC_MEMORY_FINAL","final SRAM differs from independent committed model");
      if(v.scenario inside {[1:10]})demand(model.instruction_hits==31'h7fffffff&&model.branch_hits==12'hfff,"SOC_INSTRUCTION_INVENTORY","supported ISA/branch observations incomplete");
      if(v.scenario inside {[5:10]})demand(v.reset_exercised&&resets==1&&cancelled==1,"SOC_RESET_ACCOUNTING","planned reset/cancellation missing");
      if(v.scenario==1)demand(aw_first>0,"SOC_ORDER","AW-first missing");
      if(v.scenario==2)demand(w_first>0,"SOC_ORDER","W-first missing");
      if(v.scenario==3)demand(together>0,"SOC_ORDER","simultaneous AW/W missing");
      $display("SOC_UVM_COUNTS scenario=%0d observations=%0d comparisons=%0d retired=%0d accepted=%0d completed=%0d faulted=%0d cancelled=%0d aw=%0d w=%0d b=%0d ar=%0d r=%0d commits=%0d cancelled_commits=%0d",v.scenario,observations,comparisons,retired,accepted,completed,faulted,cancelled,aw,w,b,ar,r,commits,cc);
      $display("SOC_UVM_ACCOUNTING good_w=%0d bad_w=%0d good_r=%0d bad_r=%0d cancelled_aw=%0d cancelled_w=%0d cancelled_b=%0d cancelled_ar=%0d cancelled_r=%0d resets=%0d aw_first=%0d w_first=%0d together=%0d stall_aw=%0d stall_w=%0d stall_b=%0d stall_ar=%0d stall_r=%0d instruction_mask=%h branch_mask=%h",good_w,bad_w,good_r,bad_r,caw,cw,cb,car,cr,resets,aw_first,w_first,together,stall[0],stall[1],stall[2],stall[3],stall[4],model.instruction_hits,model.branch_hits);
      if(v.scenario==4)foreach(stall[k])demand(stall[k]>0,"SOC_STALL_INVENTORY","channel stall missing");
    endfunction
    function void report_phase(uvm_phase phase);$display("SOC_UVM_PASS scenario=%0d",v.scenario);endfunction
  endclass
  class rv32_environment extends uvm_env;
    `uvm_component_utils(rv32_environment)
    uvm_sequencer#(rv32_item) sequencer;rv32_driver driver;rv32_monitor monitor;rv32_scoreboard scoreboard;
    function new(string n,uvm_component p);super.new(n,p);endfunction
    function void build_phase(uvm_phase phase);
      sequencer=new("sequencer",this);driver=rv32_driver::type_id::create("driver",this);
      monitor=rv32_monitor::type_id::create("monitor",this);scoreboard=rv32_scoreboard::type_id::create("scoreboard",this);
    endfunction
    function void connect_phase(uvm_phase phase);driver.seq_item_port.connect(sequencer.seq_item_export);monitor.ap.connect(scoreboard.analysis);endfunction
  endclass
  class rv32_test extends uvm_test;
    `uvm_component_utils(rv32_test)
    rv32_environment env;virtual rv32_uvm_if v;
    function new(string n,uvm_component p);super.new(n,p);endfunction
    function void build_phase(uvm_phase phase);
      env=rv32_environment::type_id::create("env",this);
      if(!uvm_config_db#(virtual rv32_uvm_if)::get(this,"","vif",v)) `uvm_fatal("SOC_CONFIG","missing test interface")
    endfunction
    task run_phase(uvm_phase phase);rv32_sequence seq=rv32_sequence::type_id::create("seq");phase.raise_objection(this);seq.mode=v.scenario;seq.start(env.sequencer);phase.drop_objection(this);endtask
  endclass
endpackage

module rv32_soc_uvm;
  import uvm_pkg::*;import rv32_uvm_pkg::*;
  parameter int SCENARIO=0,DEPTH=1024;
  parameter PROGRAM="programs/integration.hex";
  localparam int AB=DEPTH>1?$clog2(DEPTH):1;
  bit clk=0;always #5 clk=~clk;
  rv32_uvm_if v(clk);axi_lite_if m(clk,v.reset_n),s(clk,v.reset_n);
  logic[31:0] pc,ins,addr,wd,load,wb,sw,sr;
  logic ff,req,wr,ready,done,error,fault,retire,we,en,swe;
  logic[3:0] strb,ss;logic[4:0] rd;logic[AB-1:0] sa;
  instruction_memory #(.INIT_FILE(PROGRAM)) imem(pc,ins,ff);
  riscv_core core(clk,v.reset_n,ins,ff,pc,req,wr,addr,wd,strb,done,error,load,fault,retire,we,rd,wb);
  axi_lite_master master(clk,v.reset_n,req,wr,addr,wd,strb,ready,done,error,load,m);
  rv32_uvm_link link(m,s,v);
  axi_lite_slave #(.SRAM_DEPTH(DEPTH)) slave(s,en,swe,sa,sw,ss,sr);
  sram #(.DEPTH(DEPTH)) ram(clk,v.reset_n,en,swe,sa,sw,ss,sr);
  rv32_soc_assertions assertions(v,m);
  rv32_soc_assertions slave_assertions(v,s);
  assign v.pins='{v.reset_n,ff,fault,retire,we,req,wr,ready,done,error,pc,ins,wb,addr,wd,load,rd,strb,
    m.awvalid,m.awready,m.wvalid,m.wready,m.bvalid,m.bready,m.arvalid,m.arready,m.rvalid,m.rready,
    m.awaddr,m.wdata,m.araddr,m.rdata,m.wstrb,m.bresp,m.rresp,en,swe,10'(sa),sw,sr,ss};
  assign v.slave_bvalid=s.bvalid;assign v.slave_bready=s.bready;
  assign v.slave_rvalid=s.rvalid;assign v.slave_rready=s.rready;
  for(genvar k=0;k<32;k++)assign v.regs_actual[k]=core.rf.regs[k];
  for(genvar k=0;k<1024;k++)begin
    if(k<DEPTH)assign v.ram_actual[k]=ram.mem[k];else assign v.ram_actual[k]=0;
  end
  initial begin
    string wave;
    v.scenario=SCENARIO;v.depth=DEPTH;
    if($value$plusargs("WAVE=%s",wave))begin $dumpfile(wave);$dumpvars(0,clk,v.reset_n,pc,ins,req,wr,ready,done,addr,wd,load,retire,we,wb,m,s,en,swe,sa,sw,sr);end
    uvm_config_db#(virtual rv32_uvm_if)::set(null,"*","vif",v);run_test("rv32_test");
  end
  initial begin #50000;$fatal(1,"SOC_WATCHDOG: global simulation bound");end
endmodule
