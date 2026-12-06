`timescale 1ns/1ps
module coherent_sva_control;
  bit clk=0;always #5 clk=~clk;
  coherent_if b(clk);
  coherent_sva assertions(b);
  string name,property_name;bit negative;
  task tick();@(posedge clk);#1;endtask
  task drive();@(negedge clk);endtask
  task accept();drive();b.req_valid=1;b.req_ready=1;tick();drive();b.req_valid=0;b.req_ready=0;endtask
  task commit_memory();drive();b.mem_ready=1;tick();drive();b.mem_ready=0;endtask
  initial begin
    b.req_ready=0;b.rsp_valid=0;b.rsp_error=0;b.rsp_rdata=0;b.inv_valid=0;b.inv_addr=0;
    if(!$value$plusargs("CONTROL=%s",name))$fatal(1,"CONTROL_REQUIRED");
    if(!$value$plusargs("PROPERTY=%s",property_name))$fatal(1,"PROPERTY_REQUIRED");
    negative=$test$plusargs("NEGATIVE");
    #2;b.rst_n=0;tick();drive();b.rst_n=1;
    case(property_name)
      "REQUEST_HOLD":begin
        drive();b.req_valid=1;b.req_addr=32'h100;tick();drive();if(negative)b.req_addr=32'h104;
        tick();drive();b.req_ready=1;tick();
      end
      "INV_HOLD":begin
        accept();drive();b.inv_valid=2;b.inv_addr=64'h10000000000;tick();drive();if(negative)b.inv_addr=64'h10400000000;
        tick();drive();b.inv_ack=2;tick();
      end
      "RESPONSE_HOLD":begin
        accept();commit_memory();drive();b.rsp_valid=1;b.rsp_rdata=32'h1234;tick();drive();if(negative)b.rsp_rdata=32'h5678;
        tick();drive();b.rsp_ready=1;tick();
      end
      "RESPONSE_OWNER":begin
        accept();commit_memory();drive();b.rsp_valid=negative?2:1;b.rsp_ready=3;tick();
      end
      "RESPONSE_ELIGIBLE":begin
        accept();if(!negative)commit_memory();drive();b.rsp_valid=1;b.rsp_ready=1;tick();
      end
      "INV_OWNER":begin
        accept();drive();b.inv_valid=negative?1:2;b.inv_ack=3;tick();
      end
      "RESET_RESPONSE":begin
        drive();b.rst_n=0;b.rsp_valid=negative?1:0;tick();
      end
      "PROGRESS":begin
        accept();if(negative)repeat(81)tick();else begin repeat(4)tick();commit_memory();drive();b.rsp_valid=1;b.rsp_ready=1;tick();end
      end
      default:$fatal(1,"UNKNOWN_PROPERTY");
    endcase
    if(assertions.detections!=(negative?1:0))$fatal(1,"COH_SVA_CONTROL_COUNT expected=%0d actual=%0d",negative?1:0,assertions.detections);
    $display("COH_SVA_PASS name=%s expected=%0d observed=%0d",name,negative?1:0,assertions.detections);
    $finish;
  end
  initial begin #2000;$fatal(1,"COH_SVA_CONTROL_WATCHDOG");end
endmodule
