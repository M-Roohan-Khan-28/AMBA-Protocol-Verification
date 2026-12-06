`timescale 1ns/1ps
// Public-pin assertions. Progress assumes the deterministic environment grants
// memory, acknowledgement and response within 80 cycles; not a protocol limit.
module coherent_sva(coherent_if b);
  bit busy=0,owner=0,eligible=0,inv_seen=0,inv_done=0;
  integer age=0;
  integer detections=0;
  task automatic detected(input string code);
    detections++;
    $display("COH_ASSERT %s at=%0t",code,$time);
  endtask
  always @(posedge b.clk or negedge b.rst_n) begin
    if(!b.rst_n) begin busy<=0;owner<=0;eligible<=0;age<=0;inv_seen<=0;inv_done<=0; end
    else begin
      if(!busy && |(b.req_valid & b.req_ready)) begin
        busy<=1; owner<=b.req_valid[1] && b.req_ready[1]; age<=0;
        eligible<=((b.req_valid[1] && b.req_ready[1]) ?
          ((b.req_addr[33:32]!=0)||((b.req_addr[63:32]>=4096)&&(b.req_addr[63:32]!=32'h10000000))) :
          ((b.req_addr[1:0]!=0)||((b.req_addr[31:0]>=4096)&&(b.req_addr[31:0]!=32'h10000000))));
        inv_seen<=0;inv_done<=0;
      end else if(busy) begin
        age<=age+1;
        if(|b.inv_valid) begin
          inv_seen<=1;
          if(b.inv_ack[!owner]) inv_done<=1;
        end
        // An acknowledgement edge itself never establishes commitment.
        if(!eligible && b.mem_ready && !(|b.inv_valid) && (!inv_seen || inv_done)) eligible<=1;
        if(b.rsp_valid[owner] && b.rsp_ready[owner]) begin busy<=0;age<=0; end
      end
    end
  end
  for(genvar c=0;c<2;c++) begin: lane
    a_request: assert property(@(posedge b.clk) disable iff(!b.rst_n)
      b.req_valid[c] && !b.req_ready[c] |=> b.req_valid[c] &&
      $stable({b.req_write[c],b.req_addr[c*32+:32],b.req_wdata[c*32+:32],b.req_strb[c*4+:4]}))
      else detected("REQUEST_HOLD");
    a_response: assert property(@(posedge b.clk) disable iff(!b.rst_n)
      b.rsp_valid[c] && !b.rsp_ready[c] |=> b.rsp_valid[c] &&
      $stable({b.rsp_error[c],b.rsp_rdata[c*32+:32]})) else detected("RESPONSE_HOLD");
    a_inv: assert property(@(posedge b.clk) disable iff(!b.rst_n)
      b.inv_valid[c] && !b.inv_ack[c] |=> b.inv_valid[c] && $stable(b.inv_addr[c*32+:32]))
      else detected("INV_HOLD");
  end
  a_owner: assert property(@(posedge b.clk) disable iff(!b.rst_n)
    |b.rsp_valid |-> $onehot(b.rsp_valid) && b.rsp_valid[owner]) else detected("RESPONSE_OWNER");
  a_eligible: assert property(@(posedge b.clk) disable iff(!b.rst_n)
    |b.rsp_valid |-> busy && eligible) else detected("RESPONSE_ELIGIBLE");
  a_inv_owner: assert property(@(posedge b.clk) disable iff(!b.rst_n)
    |b.inv_valid |-> busy && $onehot(b.inv_valid) && b.inv_valid[!owner]) else detected("INV_OWNER");
  a_reset: assert property(@(posedge b.clk) !b.rst_n |-> b.rsp_valid==0 && b.inv_valid==0)
    else detected("RESET_RESPONSE");
  a_progress: assert property(@(posedge b.clk) disable iff(!b.rst_n)
    busy |-> age<80) else detected("PROGRESS");
endmodule
