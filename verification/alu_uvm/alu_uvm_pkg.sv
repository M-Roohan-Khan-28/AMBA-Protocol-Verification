`timescale 1ns/1ps
package alu_uvm_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  `uvm_analysis_imp_decl(_sample)

  class alu_item extends uvm_sequence_item;
    `uvm_object_utils(alu_item)
    int unsigned ordinal;
    bit [7:0] a,b;
    bit [2:0] op;
    bit intentional_repeat=0,hand=0;
    bit [7:0] hand_y;
    bit hand_carry,hand_zero;
    function new(string name="alu_item");super.new(name);endfunction
  endclass

  class alu_sample extends uvm_sequence_item;
    `uvm_object_utils(alu_sample)
    int unsigned ordinal;
    logic [7:0] a,b,y;
    logic [2:0] op;
    logic carry,zero;
    function new(string name="alu_sample");super.new(name);endfunction
  endclass

  class alu_scoreboard extends uvm_component;
    `uvm_component_utils(alu_scoreboard)
    uvm_analysis_imp_sample #(alu_sample,alu_scoreboard) observed_port;
    alu_item pending;
    string case_name;
    int unsigned generated=0,observed=0,checked=0,comparisons=0;
    int unsigned intentional_repeats=0,hand_vectors=0,opcode_counts[8];
    bit [18:0] previous_tuple;
    function new(string name,uvm_component parent);
      super.new(name,parent);observed_port=new("observed_port",this);
      foreach(opcode_counts[i])opcode_counts[i]=0;
    endfunction

    // This integer arithmetic model depends only on intended inputs. It never
    // reads the DUT or derives expected values from observed outputs.
    function automatic bit [9:0] reference(bit[7:0] a,b,bit[2:0] op);
      int unsigned lhs,rhs,value,carry;
      lhs=int'(a);rhs=int'(b);value=0;carry=0;
      case(op)
        0: begin value=lhs+rhs;carry=(value>=256);end
        1: value=(lhs+256-rhs)%256;
        2: value=lhs&rhs;
        3: value=lhs|rhs;
        4: value=lhs^rhs;
        5: value=(lhs*(2**(rhs%8)))%256;
        6: value=lhs/(2**(rhs%8));
        7: value=255-(lhs^rhs);
      endcase
      value=value%256;
      return {1'(value==0),1'(carry),8'(value)};
    endfunction

    // Called by the sequence before the request reaches the driver. Copy into
    // one bounded outstanding slot, never retaining the full exhaustive list.
    function void expect_item(alu_item t);
      if(pending!=null)`uvm_fatal("ALU_MISSING_OBSERVATION",$sformatf("unobserved request ordinal=%0d before next request",pending.ordinal))
      if(t.ordinal!=generated)`uvm_fatal("ALU_ENUMERATION", "Nonsequential intended request")
      if(case_name=="exhaustive" && {t.op,t.a,t.b}!==19'(generated))
        `uvm_fatal("ALU_ENUMERATION", "Intended tuple does not match independent ordinal enumeration")
      if(t.intentional_repeat)begin
        if(generated==0 || {t.op,t.a,t.b}!==previous_tuple)`uvm_fatal("ALU_REPEAT_PLAN", "Repeated request does not match previous pins")
        intentional_repeats++;
      end
      previous_tuple={t.op,t.a,t.b};
      pending=alu_item::type_id::create("pending_intent");
      pending.ordinal=t.ordinal;pending.a=t.a;pending.b=t.b;pending.op=t.op;
      pending.hand=t.hand;pending.hand_y=t.hand_y;pending.hand_carry=t.hand_carry;pending.hand_zero=t.hand_zero;
      generated++;opcode_counts[t.op]++;if(t.hand)hand_vectors++;
    endfunction

    function void write_sample(alu_sample s);
      bit [9:0] wanted;
      observed++;
      if(pending==null)`uvm_fatal("ALU_DUPLICATE_OBSERVATION",$sformatf("no pending request for observed ordinal=%0d",s.ordinal))
      if(s.ordinal<checked)`uvm_fatal("ALU_DUPLICATE_OBSERVATION", "Repeated observation ordinal")
      if(s.ordinal!=pending.ordinal || s.ordinal!=checked)`uvm_fatal("ALU_MISSING_OBSERVATION", "Observation ordinal gap")
      if({s.op,s.a,s.b}!=={pending.op,pending.a,pending.b})
        `uvm_fatal("ALU_STIMULUS_MISMATCH",$sformatf("ordinal=%0d expected op/a/b=%0d/%02h/%02h observed=%0d/%02h/%02h",s.ordinal,pending.op,pending.a,pending.b,s.op,s.a,s.b))
      wanted=reference(pending.a,pending.b,pending.op);
      if(pending.hand && wanted!=={pending.hand_zero,pending.hand_carry,pending.hand_y})
        `uvm_fatal("ALU_REFERENCE_HAND_CHECK", "Arithmetic model disagrees with hand-calculated vector")
      if(s.y!==wanted[7:0])`uvm_fatal("ALU_RESULT_MISMATCH",$sformatf("ordinal=%0d expected=%02h observed=%02h",s.ordinal,wanted[7:0],s.y))
      if(s.carry!==wanted[8])`uvm_fatal("ALU_CARRY_MISMATCH",$sformatf("ordinal=%0d expected=%b observed=%b",s.ordinal,wanted[8],s.carry))
      if(s.zero!==wanted[9])`uvm_fatal("ALU_ZERO_MISMATCH",$sformatf("ordinal=%0d expected=%b observed=%b",s.ordinal,wanted[9],s.zero))
      comparisons+=3;checked++;pending=null;
    endfunction
  endclass

  class alu_sequence extends uvm_sequence #(alu_item);
    `uvm_object_utils(alu_sequence)
    alu_scoreboard scoreboard;
    string case_name,fault;
    int unsigned next_id=0;
    function new(string name="alu_sequence");super.new(name);endfunction
    task send(int unsigned a,b,op,bit repeat_vector=0,bit hand=0,int hy=0,int hc=0,int hz=0);
      alu_item t=alu_item::type_id::create("deterministic_item");
      t.ordinal=next_id;t.a=8'(a);t.b=8'(b);t.op=3'(op);t.intentional_repeat=repeat_vector;
      t.hand=hand;t.hand_y=8'(hy);t.hand_carry=1'(hc);t.hand_zero=1'(hz);
      scoreboard.expect_item(t);next_id++;
      start_item(t);finish_item(t);
    endtask
    task smoke();
      send(0,0,0,0,1,0,0,1);
      if(fault=="premature_completion")return;
      send(255,1,0,0,1,0,1,1);
      send(127,128,0,0,1,255,0,0);
      send(255,255,0,0,1,254,1,0);
      send(0,1,1,0,1,255,0,0);
      send(1,1,1,0,1,0,0,1);
      send(170,85,2,0,1,0,0,1);
      send(170,85,3,0,1,255,0,0);
      send(170,85,4,0,1,255,0,0);
      send(129,0,5,0,1,129,0,0);
      send(129,7,5,0,1,128,0,0);
      send(129,8,5,0,1,129,0,0);
      send(128,7,6,0,1,1,0,0);
      send(128,248,6,0,1,128,0,0);
      send(170,85,7,0,1,0,0,1);
      send(255,255,7,0,1,255,0,0);
      send(255,255,7,1,1,255,0,0);
      send(255,255,7,1,1,255,0,0);
    endtask
    task body();
      int operands[6]='{0,1,127,128,254,255};
      int shifts_a[4]='{0,1,128,255};
      int high_bits[4]='{0,8,24,248};
      int logic_a[6]='{0,1,127,128,170,255};
      if(case_name=="exhaustive")begin
        for(int op=0;op<8;op++)for(int a=0;a<256;a++)for(int b=0;b<256;b++)send(a,b,op);
      end else begin
        smoke();
        if(case_name=="directed")begin
          for(int op=5;op<=6;op++)foreach(shifts_a[i])for(int shift=0;shift<8;shift++)foreach(high_bits[h])send(shifts_a[i],high_bits[h]+shift,op);
          for(int j=0;j<4;j++)foreach(logic_a[i])begin
            int op=(j==3)?7:j+2;
            send(logic_a[i],0,op);send(logic_a[i],255,op);send(logic_a[i],logic_a[i],op);send(logic_a[i],255-logic_a[i],op);
          end
          for(int op=0;op<2;op++)foreach(operands[a])foreach(operands[b])send(operands[a],operands[b],op);
          for(int round=0;round<4;round++)for(int op=0;op<8;op++)send(85+round,170-round,op);
          for(int i=0;i<8;i++)send(90,165,4,i!=0);
        end
      end
    endtask
  endclass

  class alu_driver extends uvm_driver #(alu_item);
    `uvm_component_utils(alu_driver)
    virtual alu_bus vif;string fault;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    task run_phase(uvm_phase phase);
      alu_item t;
      forever begin
        seq_item_port.get_next_item(t);
        // No DUT clock/reset/handshake exists. All drive changes occur with
        // sample low, then two ns settle before the verification-only sample.
        vif.a=t.a;vif.b=t.b;vif.op=t.op;vif.serial_id=t.ordinal;
        if(fault=="driver_operand")vif.a=t.a^8'h01;
        if(fault=="driver_opcode")vif.op=t.op^3'h01;
        vif.applied++;#2;vif.sample=1;#1;vif.sample=0;#1;
        seq_item_port.item_done();
      end
    endtask
  endclass

  class alu_monitor extends uvm_component;
    `uvm_component_utils(alu_monitor)
    virtual alu_bus vif;string fault;
    uvm_analysis_port #(alu_sample) samples;
    function new(string name,uvm_component parent);super.new(name,parent);samples=new("samples",this);endfunction
    task run_phase(uvm_phase phase);
      alu_sample s;
      forever begin
        @(posedge vif.sample);
        s=alu_sample::type_id::create("passive_public_pin_sample");
        s.ordinal=vif.serial_id;s.a=vif.a;s.b=vif.b;s.op=vif.op;
        s.y=vif.y;s.carry=vif.carry;s.zero=vif.zero;
        if(!(fault=="missing_observation" && s.ordinal==0))samples.write(s);
        if(fault=="duplicate_observation" && s.ordinal==0)samples.write(s);
      end
    endtask
  endclass

  class alu_env extends uvm_env;
    `uvm_component_utils(alu_env)
    virtual alu_bus vif;string fault="none",case_name,run_id;
    alu_driver driver;alu_monitor monitor;alu_scoreboard scoreboard;
    uvm_sequencer #(alu_item) sequencer;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if(!uvm_config_db#(virtual alu_bus)::get(this,"","vif",vif))`uvm_fatal("ALU_CONFIG","Missing public interface")
      if(!$value$plusargs("CASE=%s",case_name)||!(case_name inside {"smoke","directed","exhaustive"}))`uvm_fatal("ALU_CONFIG","Invalid case")
      if(!$value$plusargs("RUN_ID=%s",run_id)||run_id.len()==0)`uvm_fatal("ALU_CONFIG","Missing run identity")
      $display("ALU_RUN_ID %s",run_id);
      void'($value$plusargs("FAULT=%s",fault));
      if(!(fault inside {"none","result","logic_result","carry","zero","shift_alias","driver_operand","driver_opcode","missing_observation","duplicate_observation","premature_completion"}))`uvm_fatal("ALU_CONFIG","Invalid isolated fault")
      driver=alu_driver::type_id::create("driver",this);monitor=alu_monitor::type_id::create("monitor",this);
      scoreboard=alu_scoreboard::type_id::create("scoreboard",this);sequencer=new("sequencer",this);
      driver.vif=vif;monitor.vif=vif;driver.fault=fault;monitor.fault=fault;scoreboard.case_name=case_name;
      vif.active=(fault=="none");
    endfunction
    function void connect_phase(uvm_phase phase);
      driver.seq_item_port.connect(sequencer.seq_item_export);monitor.samples.connect(scoreboard.observed_port);
    endfunction
  endclass

  class alu_test extends uvm_test;
    `uvm_component_utils(alu_test)
    alu_env env;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    function void build_phase(uvm_phase phase);super.build_phase(phase);env=alu_env::type_id::create("env",this);endfunction
    task run_phase(uvm_phase phase);
      alu_sequence seq;int expected,repeats,fd;
      phase.raise_objection(this);
      seq=alu_sequence::type_id::create("deterministic_sequence");
      seq.scoreboard=env.scoreboard;seq.case_name=env.case_name;seq.fault=env.fault;
      $display("ALU_CASE_START case=%s run=%s fault=%s",env.case_name,env.run_id,env.fault);
      seq.start(env.sequencer);#2;
      expected=(env.case_name=="exhaustive")?524288:((env.case_name=="directed")?482:18);
      repeats=(env.case_name=="exhaustive")?0:((env.case_name=="directed")?9:2);
      if(env.scoreboard.pending!=null)`uvm_fatal("ALU_MISSING_OBSERVATION","Pending intended request at completion")
      if(seq.next_id!=expected||env.scoreboard.generated!=expected||env.vif.applied!=expected||env.scoreboard.observed!=expected||env.scoreboard.checked!=expected||env.scoreboard.comparisons!=3*expected||env.scoreboard.intentional_repeats!=repeats)
        `uvm_fatal("ALU_COUNT_MISMATCH",$sformatf("expected=%0d generated=%0d applied=%0d observed=%0d checked=%0d",expected,env.scoreboard.generated,env.vif.applied,env.scoreboard.observed,env.scoreboard.checked))
      if(env.fault=="none" && (env.vif.sva_count!=0 || env.vif.sva_domain!=expected || env.vif.sva_result!=expected || env.vif.sva_zero!=expected || env.vif.sva_known!=expected || env.vif.sva_add+env.vif.sva_nonadd!=expected || env.vif.sva_opcode_seen!=8'hff))
        `uvm_fatal("ALU_SVA_ACCOUNTING","Assertion domain/antecedents did not execute")
      fd=$fopen("case.json","w");if(!fd)`uvm_fatal("ALU_RESULT_FILE","Cannot open case result")
      $fwrite(fd,"{\"case\":\"%s\",\"run_id\":\"%s\",\"generated\":%0d,\"applied\":%0d,\"observed\":%0d,\"checked\":%0d,\"comparisons\":%0d,",env.case_name,env.run_id,env.scoreboard.generated,env.vif.applied,env.scoreboard.observed,env.scoreboard.checked,env.scoreboard.comparisons);
      $fwrite(fd,"\"exhaustive_tuples\":%0d,\"directed_vectors\":%0d,\"smoke_vectors\":%0d,\"intentional_repeats\":%0d,\"hand_vectors\":%0d,\"opcode_counts\":[",env.case_name=="exhaustive"?expected:0,env.case_name=="directed"?expected:0,env.case_name=="smoke"?expected:0,repeats,env.scoreboard.hand_vectors);
      for(int op=0;op<8;op++)$fwrite(fd,"%s%0d",op==0?"":",",env.scoreboard.opcode_counts[op]);
      $fdisplay(fd,"],\"sva_count\":%0d,\"sva\":{\"domain\":%0d,\"result\":%0d,\"add\":%0d,\"nonadd\":%0d,\"zero\":%0d,\"known\":%0d,\"opcode_bitmap\":%0d}}",env.vif.sva_count,env.vif.sva_domain,env.vif.sva_result,env.vif.sva_add,env.vif.sva_nonadd,env.vif.sva_zero,env.vif.sva_known,env.vif.sva_opcode_seen);
      $fclose(fd);
      $display("ALU_UVM_PASS case=%s run=%s generated=%0d applied=%0d observed=%0d checked=%0d comparisons=%0d",env.case_name,env.run_id,env.scoreboard.generated,env.vif.applied,env.scoreboard.observed,env.scoreboard.checked,env.scoreboard.comparisons);
      phase.drop_objection(this);
    endtask
  endclass
endpackage
