`timescale 1ns/1ps
package coherent_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  typedef struct packed {
    logic rst;
    logic [1:0] rv,rw,rr,sv,se,sr,iv,ia;
    logic [63:0] ra,wd,sd,iaa;
    logic [7:0] mask;
    logic mr;
    logic [7:0] cv;
    logic [15:0] cs;
    logic [223:0] ct;
    logic [255:0] cd;
    logic [1:0] cq,cw,ca,ce;
    logic [63:0] caddr,cdata,crdata,pc,x3,x4;
    logic [7:0] cmask;
  } pins;

  class request extends uvm_sequence_item;
    `uvm_object_utils(request)
    int lane; bit wr; bit[31:0] addr,data;bit[3:0] mask;
    function new(string name="request");super.new(name);endfunction
  endclass
  class one_request extends uvm_sequence#(request);
    `uvm_object_utils(one_request)
    request value;
    function new(string name="one_request");super.new(name);endfunction
    task body();start_item(value);finish_item(value);endtask
  endclass
  class event_sample extends uvm_sequence_item;
    `uvm_object_utils(event_sample)
    pins before_edge,after_edge;bit reset_event;
    function new(string name="event_sample");super.new(name);endfunction
  endclass
  `uvm_analysis_imp_decl(_intent)
  class reference_model extends uvm_component;
    `uvm_component_utils(reference_model)
    uvm_analysis_imp#(event_sample,reference_model) events;
    uvm_analysis_imp_intent#(request,reference_model) intents;
    byte unsigned ram[4096],bell[4];
    bit valid[2][4];bit[1:0] state[2][4];bit[27:0] tag[2][4];bit[31:0] line[2][4];
    request q0[$],q1[$],pending;
    int phase=0,turn=0,owner=0;
    bit error_request,mmio;
    bit[31:0] response;
    int issued=0,accepted=0,committed=0,write_commits=0,available=0,completed=0,aborted=0,pre_cancel=0,resets=0;
    int aborted_before=0,aborted_response=0,errors=0,comparisons=0,observations=0,invalidations=0,contention=0;
    int accept_with_memory=0,ack_with_memory=0,available_with_ready=0;
    int memory_waits=0,invalidation_waits=0,response_waits=0,wrong_ack=0;
    int accepts[2],consumes[2],bridge_phase[2],pulses[2];
    request core_pending[2];
    bit[31:0] reg3[2],reg4[2];
    bit core_mode;string scenario;
    function new(string name,uvm_component parent);super.new(name,parent);events=new("events",this);intents=new("intents",this);endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if(!$value$plusargs("SCENARIO=%s",scenario)) scenario="smoke";
      core_mode=(scenario=="core_stores"||scenario=="core_read_write");
      foreach(ram[i])ram[i]=0;
      foreach(bell[i])bell[i]=0;
    endfunction
    function void verify(bit ok,string code,string detail="");
      comparisons++;
      if(!ok) `uvm_fatal(code,$sformatf("time=%0t phase=%0d owner=%0d %s",$time,phase,owner,detail))
    endfunction
    function void write_intent(request t);
      issued++;
      if(t.lane==0)q0.push_back(t);else q1.push_back(t);
      $display("COH_ISSUE lane=%0d write=%0d address=%08x data=%08x mask=%x",t.lane,t.wr,t.addr,t.data,t.mask);
    endfunction
    function bit peer_hit(request t);
      return valid[1-t.lane][t.addr[3:2]] && tag[1-t.lane][t.addr[3:2]]==t.addr[31:4] && state[1-t.lane][t.addr[3:2]]!=0;
    endfunction
    function bit[31:0] ram_word(bit[31:0] a);
      return {ram[a+3],ram[a+2],ram[a+1],ram[a]};
    endfunction
    function void pins_check(pins p);
      bit[1:0] er,es,ee,ei;bit[63:0] ed,eia;int g;
      er=0;es=0;ee=0;ei=0;ed=0;eia=0;
      g=p.rv[turn]?turn:1-turn;
      if(phase==0 && |p.rv) er[g]=1;
      if(phase==1)begin ei[1-owner]=1;eia[(1-owner)*32+:32]=pending.addr;end
      if(phase==3)begin es[owner]=1;ee[owner]=error_request;ed[owner*32+:32]=response;end
      verify(p.rr===er,"COH_ARBITRATION");
      verify(p.iv===ei && p.iaa===eia,"COH_INVALIDATION_ORDER");
      verify(p.sv===es && p.se===ee,"COH_RESPONSE_ORDER");
      verify(p.sd===ed,"COH_READ_DATA",$sformatf("got=%016x expected=%016x",p.sd,ed));
      for(int c=0;c<2;c++)for(int i=0;i<4;i++)begin
        verify(p.cv[c*4+i]===valid[c][i] && p.cs[(c*4+i)*2+:2]===state[c][i],"COH_CACHE_STATE");
        verify(p.ct[(c*4+i)*28+:28]===tag[c][i],"COH_CACHE_TAG");
        verify(p.cd[(c*4+i)*32+:32]===line[c][i],"COH_CACHE_DATA");
      end
    endfunction
    function void core_check(pins p);
      for(int c=0;c<2;c++)begin
        verify(p.rv[c]==(bridge_phase[c]==1),"COH_BRIDGE_CAPTURE");
        verify(p.sr[c]==(bridge_phase[c]==2),"COH_BRIDGE_RESPONSE_READY");
        verify(p.ca[c]==((bridge_phase[c]==2)&&p.sv[c]),"COH_BRIDGE_COMPLETION");
        verify(p.ce[c]===((bridge_phase[c]==2)&&p.sv[c]&&error_request),"COH_BRIDGE_ERROR");
        if(p.ca[c])verify(p.crdata[c*32+:32]===response,"COH_BRIDGE_READ_DATA");
        if(bridge_phase[c]==1)begin
          verify(p.rw[c]===core_pending[c].wr && p.ra[c*32+:32]===core_pending[c].addr &&
                p.wd[c*32+:32]===core_pending[c].data && p.mask[c*4+:4]===core_pending[c].mask,"COH_BRIDGE_HOLD");
        end
      end
    endfunction
    function void core_step(pins p,pins post);
      request t;int k;bit expected_write;bit[31:0] expected_addr,expected_data;
      for(int c=0;c<2;c++)begin
        if(p.cq[c]) begin
          k=pulses[c];
          verify(bridge_phase[c]==0 && k<4,"COH_CORE_DUPLICATE");
          expected_write=(k==0 || k==2);
          if(c==1 && scenario=="core_read_write")expected_write=!expected_write;
          expected_addr=k<2?0:4;expected_data=(c==0?17:29)+(k>=2?16:0);
          verify(p.cw[c]===expected_write && p.caddr[c*32+:32]===expected_addr && p.cmask[c*4+:4]===4'hf,"COH_CORE_REQUEST");
          if(expected_write)verify(p.cdata[c*32+:32]===expected_data,"COH_CORE_WRITE_DATA");
          t=request::type_id::create("core_intent");t.lane=c;t.wr=expected_write;t.addr=expected_addr;
          // Read write-data is a held payload field, not expected response data.
          t.data=p.cdata[c*32+:32];t.mask=15;
          write_intent(t);core_pending[c]=t;bridge_phase[c]=1;pulses[c]++;
        end else if(p.rv[c]&&p.rr[c])bridge_phase[c]=2;
        else if(p.ca[c])begin
          verify(bridge_phase[c]==2 && phase==3 && owner==c,"COH_CORE_UNASSOCIATED_COMPLETION");
          if(!core_pending[c].wr)begin
            if(core_pending[c].addr==0)reg3[c]=response;else reg4[c]=response;
          end
          bridge_phase[c]=0;
        end
        if((p.cq[c] || p.rv[c] || p.sr[c]) && !p.ca[c])verify(post.pc[c*32+:32]===p.pc[c*32+:32],"COH_CORE_STALL_PC");
        verify(post.x3[c*32+:32]===reg3[c] && post.x4[c*32+:32]===reg4[c],"COH_CORE_REGISTER");
      end
    endfunction
    function void write(event_sample ev);
      pins p;request expected;int i,c;bit hit;bit[31:0] value;
      p=ev.before_edge;observations++;
      if(ev.reset_event)begin
        resets++;
        if(phase!=0)begin aborted++;if(phase==3)aborted_response++;else aborted_before++;end
        pre_cancel+=q0.size()+q1.size();q0.delete();q1.delete();
        phase=0;turn=0;owner=0;error_request=0;response=0;
        foreach(bell[b])bell[b]=0;
        for(c=0;c<2;c++)begin
          bridge_phase[c]=0;reg3[c]=0;reg4[c]=0;
          for(i=0;i<4;i++)begin valid[c][i]=0;state[c][i]=0;tag[c][i]=0;line[c][i]=0;end
        end
        pins_check(ev.after_edge);
        return;
      end
      if(!p.rst)return;
      pins_check(p);
      if(core_mode)begin core_check(p);core_step(p,ev.after_edge);end
      if(p.rv==3)contention++;
      case(phase)
        0:if(|(p.rv&p.rr))begin
          owner=p.rv[1]&&p.rr[1];turn=1-owner;
          if(owner==0)begin verify(q0.size()==1,"COH_UNISSUED_REQUEST");expected=q0.pop_front();end
          else begin verify(q1.size()==1,"COH_UNISSUED_REQUEST");expected=q1.pop_front();end
          verify(expected.wr===p.rw[owner] && expected.addr===p.ra[owner*32+:32] &&
            expected.data===p.wd[owner*32+:32] && expected.mask===p.mask[owner*4+:4],"COH_REQUEST_PAYLOAD");
          pending=expected;accepted++;accepts[owner]++;if(p.mr)accept_with_memory++;
          mmio=pending.addr==32'h10000000;
          error_request=pending.addr[1:0]!=0 || (pending.addr>=4096 && !mmio);
          if(error_request)begin phase=3;response=0;available++;errors++;if(p.sr[owner])available_with_ready++;end
          else if(pending.wr && !mmio && peer_hit(pending))begin phase=1;invalidations++;end
          else phase=2;
          $display("COH_ACCEPT lane=%0d ordinal=%0d address=%08x write=%0d error=%0d",owner,accepted,pending.addr,pending.wr,error_request);
        end
        1:begin
          if(p.ia[owner]&&!p.ia[1-owner])wrong_ack++;
          if(p.ia[1-owner])begin if(p.mr)ack_with_memory++;valid[1-owner][pending.addr[3:2]]=0;state[1-owner][pending.addr[3:2]]=0;phase=2;end
          else invalidation_waits++;
        end
        2:if(p.mr)begin
          committed++;if(pending.wr)write_commits++;
          response=0;i=pending.addr[3:2];c=1-owner;
          if(mmio)begin
            if(pending.wr)for(int b=0;b<4;b++)if(pending.mask[b])bell[b]=pending.data[b*8+:8];
            else begin end
            if(!pending.wr)response={bell[3],bell[2],bell[1],bell[0]};
          end else begin
            if(pending.wr)begin
              for(int b=0;b<4;b++)if(pending.mask[b])ram[pending.addr+b]=pending.data[b*8+:8];
              line[owner][i]=ram_word(pending.addr);tag[owner][i]=pending.addr[31:4];valid[owner][i]=1;state[owner][i]=2;
            end else begin
              value=ram_word(pending.addr);response=value;
              hit=valid[owner][i] && tag[owner][i]==pending.addr[31:4] && state[owner][i]!=0;
              if(hit)verify(line[owner][i]===value,"COH_MODEL_COHERENCE");
              else begin
                line[owner][i]=value;tag[owner][i]=pending.addr[31:4];valid[owner][i]=1;state[owner][i]=1;
                if(valid[c][i] && tag[c][i]==pending.addr[31:4] && state[c][i]==2)state[c][i]=1;
              end
            end
          end
          available++;if(p.sr[owner])available_with_ready++;phase=3;
          $display("COH_COMMIT lane=%0d ordinal=%0d address=%08x response=%08x",owner,committed,pending.addr,response);
        end else memory_waits++;
        3:if(p.sr[owner])begin
          completed++;consumes[owner]++;phase=0;
          $display("COH_CONSUME lane=%0d ordinal=%0d",owner,completed);
        end else response_waits++;
      endcase
      pins_check(ev.after_edge);
      if(core_mode)core_check(ev.after_edge);
    endfunction
  endclass

  class global_monitor extends uvm_component;
    `uvm_component_utils(global_monitor)
    virtual coherent_if b;
    uvm_analysis_port#(event_sample) ap;
    function new(string name,uvm_component parent);super.new(name,parent);ap=new("ap",this);endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual coherent_if)::get(this,"","vif",b))`uvm_fatal("VIF","missing")
    endfunction
    function pins sample();pins p;
      p.rst=b.rst_n;p.rv=b.req_valid;p.rw=b.req_write;p.rr=b.req_ready;p.sv=b.rsp_valid;p.se=b.rsp_error;p.sr=b.rsp_ready;
      p.iv=b.inv_valid;p.ia=b.inv_ack;p.ra=b.req_addr;p.wd=b.req_wdata;p.sd=b.rsp_rdata;p.iaa=b.inv_addr;p.mask=b.req_strb;p.mr=b.mem_ready;
      p.cv=b.probe_valid;p.cs=b.probe_state;p.ct=b.probe_tag;p.cd=b.probe_data;
      p.cq=b.core_req;p.cw=b.core_we;p.ca=b.core_ack;p.ce=b.core_err;p.caddr=b.core_addr;p.cdata=b.core_wdata;
      p.crdata=b.core_rdata;p.cmask=b.core_mask;p.pc=b.core_pc;p.x3=b.core_x3;p.x4=b.core_x4;return p;
    endfunction
    task run_phase(uvm_phase phase);
      fork
        forever begin event_sample e;@(posedge b.clk);e=event_sample::type_id::create("clock_event");e.before_edge=sample();#1;e.after_edge=sample();ap.write(e);end
        forever begin event_sample e;@(negedge b.rst_n);e=event_sample::type_id::create("reset_event");e.reset_event=1;e.before_edge=sample();#1;e.after_edge=sample();ap.write(e);end
      join
    endtask
  endclass
  class lane_monitor extends uvm_component;
    `uvm_component_utils(lane_monitor)
    virtual coherent_if b;int lane,accepted=0,completed=0;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual coherent_if)::get(this,"","vif",b))`uvm_fatal("VIF","missing")
      void'(uvm_config_db#(int)::get(this,"","lane",lane));
    endfunction
    task run_phase(uvm_phase phase);
      forever begin @(posedge b.clk);if(b.rst_n)begin
        if(b.req_valid[lane]&&b.req_ready[lane])accepted++;
        if(b.rsp_valid[lane]&&b.rsp_ready[lane])completed++;
      end end
    endtask
  endclass
  class requester_driver extends uvm_driver#(request);
    `uvm_component_utils(requester_driver)
    virtual coherent_if b;int lane;
    uvm_analysis_port#(request) intent;
    function new(string name,uvm_component parent);super.new(name,parent);intent=new("intent",this);endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual coherent_if)::get(this,"","vif",b))`uvm_fatal("VIF","missing")
      void'(uvm_config_db#(int)::get(this,"","lane",lane));
    endfunction
    task run_phase(uvm_phase phase);
      request t;bit accepted,cancelled,done;
      forever begin
        seq_item_port.get_next_item(t);wait(b.rst_n);@(negedge b.clk);
        intent.write(t);b.req_write[lane]=t.wr;b.req_addr[lane*32+:32]=t.addr;b.req_wdata[lane*32+:32]=t.data;b.req_strb[lane*4+:4]=t.mask;b.req_valid[lane]=1;
        accepted=0;cancelled=0;done=0;
        while(!accepted&&!cancelled)begin @(posedge b.clk or negedge b.rst_n);if(!b.rst_n)cancelled=1;else if(b.req_ready[lane])accepted=1;end
        if(cancelled)b.req_valid[lane]=0;else begin @(negedge b.clk);b.req_valid[lane]=0;end
        while(!done&&!cancelled)begin @(posedge b.clk or negedge b.rst_n);if(!b.rst_n)cancelled=1;else if(b.rsp_valid[lane]&&b.rsp_ready[lane])done=1;end
        #2;seq_item_port.item_done();
      end
    endtask
  endclass
  class requester_agent extends uvm_agent;
    `uvm_component_utils(requester_agent)
    uvm_sequencer#(request) seqr;requester_driver driver;lane_monitor monitor;bit active;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    function void build_phase(uvm_phase phase);
      void'(uvm_config_db#(bit)::get(this,"","active",active));monitor=lane_monitor::type_id::create("monitor",this);
      if(active)begin seqr=new("seqr",this);driver=requester_driver::type_id::create("driver",this);end
    endfunction
    function void connect_phase(uvm_phase phase);if(active)driver.seq_item_port.connect(seqr.seq_item_export);endfunction
  endclass
  class coherent_env extends uvm_env;
    `uvm_component_utils(coherent_env)
    requester_agent agents[2];reference_model model;global_monitor monitor;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    function void build_phase(uvm_phase phase);
      model=reference_model::type_id::create("model",this);monitor=global_monitor::type_id::create("monitor",this);
      for(int c=0;c<2;c++)begin
        uvm_config_db#(int)::set(this,$sformatf("agent%0d.*",c),"lane",c);
        agents[c]=requester_agent::type_id::create($sformatf("agent%0d",c),this);
      end
    endfunction
    function void connect_phase(uvm_phase phase);
      monitor.ap.connect(model.events);
      foreach(agents[c])if(agents[c].active)agents[c].driver.intent.connect(model.intents);
    endfunction
  endclass
  class coherent_test extends uvm_test;
    `uvm_component_utils(coherent_test)
    coherent_env env;virtual coherent_if b;string scenario,plan_path;int cycle=0;
    function new(string name,uvm_component parent);super.new(name,parent);endfunction
    function void build_phase(uvm_phase phase);
      if(!uvm_config_db#(virtual coherent_if)::get(this,"","vif",b))`uvm_fatal("VIF","missing")
      if(!$value$plusargs("SCENARIO=%s",scenario))scenario="smoke";
      uvm_config_db#(bit)::set(this,"env.agent*","active",!(scenario=="core_stores"||scenario=="core_read_write"));
      env=coherent_env::type_id::create("env",this);
    endfunction
    task reset_shared();@(negedge b.clk);#2;b.rst_n=0;repeat(2)@(negedge b.clk);#2;b.rst_n=1;endtask
    task control_signals();
      forever begin @(negedge b.clk);cycle++;
        b.mem_ready=b.allow_mem && cycle%5>=2;
        // Both lanes acknowledge independently, including wrong-lane-only edges.
        b.inv_ack[0]=b.allow_ack && cycle%5==3;b.inv_ack[1]=b.allow_ack && cycle%5==1;
        if(!b.core_mode)begin b.rsp_ready[0]=b.allow_rsp && cycle%4==2;b.rsp_ready[1]=b.allow_rsp && cycle%4==0;end
      end
    endtask
    task do_plan();
      int fd,n,act,active,w0,a0,d0,m0,w1,a1,d1,m1;one_request s0,s1;
      if(!$value$plusargs("PLAN=%s",plan_path))`uvm_fatal("PLAN","missing")
      fd=$fopen(plan_path,"r");if(!fd)`uvm_fatal("PLAN","open")
      while(!$feof(fd))begin
        n=$fscanf(fd,"%h %h %h %h %h %h %h %h %h %h\n",active,w0,a0,d0,m0,w1,a1,d1,m1,act);
        if(n!=10)`uvm_fatal("PLAN","parse")
        s0=one_request::type_id::create("lane0_sequence");s0.value=request::type_id::create("lane0_request");
        s1=one_request::type_id::create("lane1_sequence");s1.value=request::type_id::create("lane1_request");
        s0.value.lane=0;s0.value.wr=w0;s0.value.addr=a0;s0.value.data=d0;s0.value.mask=m0;
        s1.value.lane=1;s1.value.wr=w1;s1.value.addr=a1;s1.value.data=d1;s1.value.mask=m1;
        b.allow_mem=!(act==2||act==6||act==7);b.allow_ack=act!=5;b.allow_rsp=act!=3;
        fork
          begin if(active&1)s0.start(env.agents[0].seqr);end
          begin if(active&2)s1.start(env.agents[1].seqr);end
          begin
            case(act)
              1:begin wait(|b.req_valid);#2;b.rst_n=0;repeat(2)@(negedge b.clk);#2;b.rst_n=1;end
              2:begin wait(env.model.phase==2);reset_shared();end
              3:begin wait(|b.rsp_valid);reset_shared();end
              5:begin wait(|b.inv_valid);reset_shared();end
              7:begin wait(|b.inv_valid);wait(env.model.phase==2);reset_shared();end
              8:begin reset_shared();reset_shared();end
            endcase
          end
        join
        if(act==4)reset_shared();
        b.allow_mem=1;b.allow_ack=1;b.allow_rsp=1;
        repeat(2)@(negedge b.clk);
      end
      $fclose(fd);
    endtask
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      fork control_signals(); join_none
      #2;b.rst_n=0;repeat(3)@(negedge b.clk);#2;b.rst_n=1;
      if(b.core_mode)begin wait(env.model.completed==8);repeat(4)@(negedge b.clk);end
      else do_plan();
      #2;
      env.model.verify(env.model.phase==0 && env.model.q0.size()==0 && env.model.q1.size()==0,"COH_OUTSTANDING");
      env.model.verify(env.model.accepted==env.model.completed+env.model.aborted,"COH_ACCOUNT_ACCEPT");
      env.model.verify(env.model.issued==env.model.accepted+env.model.pre_cancel,"COH_ACCOUNT_ISSUED");
      env.model.verify(env.model.available==env.model.completed+env.model.aborted_response,"COH_ACCOUNT_RESPONSE");
      env.model.verify(env.model.committed==env.model.accepted-env.model.errors-env.model.aborted_before,"COH_ACCOUNT_COMMIT");
      env.model.verify(env.model.available==env.model.committed+env.model.errors,"COH_ACCOUNT_AVAILABILITY");
      foreach(env.agents[c])env.model.verify(env.agents[c].monitor.accepted==env.model.accepts[c] &&
        env.agents[c].monitor.completed==env.model.consumes[c],"COH_MONITOR_RECONCILIATION");
      $display("COH_UVM_PASS scenario=%s issued=%0d accepted=%0d committed=%0d writes=%0d available=%0d completed=%0d aborted=%0d pre_cancel=%0d resets=%0d observations=%0d comparisons=%0d invalidations=%0d contention=%0d mem_waits=%0d inv_waits=%0d rsp_waits=%0d wrong_ack=%0d core_pulses=%0d outstanding=0 errors=%0d aborted_before=%0d aborted_response=%0d accept_mem=%0d ack_mem=%0d available_ready=%0d",
        scenario,env.model.issued,env.model.accepted,env.model.committed,env.model.write_commits,env.model.available,env.model.completed,
        env.model.aborted,env.model.pre_cancel,env.model.resets,env.model.observations,env.model.comparisons,
        env.model.invalidations,env.model.contention,env.model.memory_waits,env.model.invalidation_waits,env.model.response_waits,
        env.model.wrong_ack,env.model.pulses[0]+env.model.pulses[1],env.model.errors,env.model.aborted_before,env.model.aborted_response,
        env.model.accept_with_memory,env.model.ack_with_memory,env.model.available_with_ready);
      phase.drop_objection(this);
    endtask
  endclass
endpackage
