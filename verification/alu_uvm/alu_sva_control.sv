`timescale 1ns/1ps
// No DUT or UVM scoreboard here: direct, hand-calculated public-pin controls
// individually qualify actual concurrent assertions without an earlier abort.
module alu_sva_control;
  alu_bus bus();
  alu_assertions assertions(bus);
  string scenario, run_id, target, expected, configured_expected;
  bit has_expected;
  bit negative;
  int expected_result_count, expected_add_count, expected_nonadd_count;

  task automatic drive(input logic [7:0] a,b, input logic [2:0] op,
                       input logic [7:0] y, input logic carry,zero);
    bus.sample=0;
    bus.a=a; bus.b=b; bus.op=op;
    bus.y=y; bus.carry=carry; bus.zero=zero;
    bus.serial_id++;
    #2; bus.sample=1;
    // Concurrent assertions complete in the reactive region before this delay
    // expires. Inputs and outputs are held throughout the sampling interval.
    #1; bus.sample=0; #1;
  endtask

  initial begin
    if (!$value$plusargs("SCENARIO=%s",scenario)) $fatal(1,"ALU_SVA_NO_SCENARIO");
    if (!$value$plusargs("RUN_ID=%s",run_id) || run_id.len()==0) $fatal(1,"ALU_SVA_NO_RUN_ID");
    $display("ALU_RUN_ID %s",run_id);
    negative=1; target=scenario;
    if (scenario=="legal_result") begin negative=0; target="result"; end
    if (scenario=="legal_add_carry") begin negative=0; target="add_carry"; end
    if (scenario=="legal_nonadd_carry") begin negative=0; target="nonadd_carry"; end
    if (scenario=="legal_zero_flag") begin negative=0; target="zero_flag"; end
    if (scenario=="legal_known_outputs") begin negative=0; target="known_outputs"; end
    case(target)
      "result": expected="RESULT";
      "add_carry": expected="ADD_CARRY";
      "nonadd_carry": expected="NONADD_CARRY";
      "zero_flag": expected="ZERO_FLAG";
      "known_outputs": expected="KNOWN_OUTPUTS";
      default: $fatal(1,"ALU_SVA_BAD_SCENARIO %s",scenario);
    endcase
    #1;
    // Keep configuration validation local. A hierarchical dynamic-string
    // ternary caused an observed Questa 2025.2 SIGSEGV in the legal control.
    // Separate branches preserve the exact expected-diagnostic contract.
    has_expected=$value$plusargs("EXPECT_SVA=%s",configured_expected);
    if (negative) begin
      if (!has_expected || configured_expected!=expected)
        $fatal(1,"ALU_SVA_EXPECTATION_CONFIG");
    end else if (has_expected) $fatal(1,"ALU_SVA_EXPECTATION_CONFIG");
    bus.active=1;
    // 16 hand-calculated legal samples: all eight opcodes, four ADD and twelve
    // non-ADD antecedents, both flags, and upper-b shift alias examples.
    drive(8'h00,8'h00,0,8'h00,0,1);
    drive(8'hff,8'h01,0,8'h00,1,1);
    drive(8'h7f,8'h80,0,8'hff,0,0);
    drive(8'hff,8'hff,0,8'hfe,1,0);
    drive(8'h00,8'h01,1,8'hff,0,0);
    drive(8'h80,8'h80,1,8'h00,0,1);
    drive(8'ha5,8'h3c,2,8'h24,0,0);
    drive(8'ha5,8'h3c,3,8'hbd,0,0);
    drive(8'ha5,8'h3c,4,8'h99,0,0);
    drive(8'ha5,8'ha5,7,8'hff,0,0);
    drive(8'ha5,8'h5a,7,8'h00,0,1);
    drive(8'h81,8'h00,5,8'h81,0,0);
    drive(8'h81,8'h01,5,8'h02,0,0);
    drive(8'h81,8'hf9,5,8'h02,0,0);
    drive(8'h81,8'h07,6,8'h01,0,0);
    drive(8'h81,8'hff,6,8'h01,0,0);
    case(target)
      "result": drive(8'hf0,8'h0f,2,negative?8'h01:8'h00,0,negative?0:1);
      "add_carry": drive(8'hff,8'h01,0,8'h00,negative?0:1,1);
      "nonadd_carry": drive(8'h00,8'h01,1,8'hff,negative?1:0,0);
      "zero_flag": drive(8'h01,8'h01,0,8'h02,0,negative?1:0);
      "known_outputs": drive(8'h01,8'h01,0,negative?8'hxx:8'h02,0,0);
    endcase
    bus.active=0;
    expected_result_count=(negative && target=="known_outputs")?16:17;
    expected_add_count=((target=="result" || target=="nonadd_carry") ||
                        (negative && target=="known_outputs"))?4:5;
    expected_nonadd_count=(target=="result" || target=="nonadd_carry")?13:12;
    if (bus.sva_count != int'(negative)) $fatal(1,"ALU_SVA_WRONG_DETECTIONS %0d",bus.sva_count);
    if (bus.sva_domain!=17 || bus.sva_known!=17 || bus.sva_result!=expected_result_count ||
        bus.sva_zero!=expected_result_count || bus.sva_add!=expected_add_count ||
        bus.sva_nonadd!=expected_nonadd_count || bus.sva_opcode_seen!=8'hff)
      $fatal(1,"ALU_SVA_ANTECEDENT_ACCOUNTING");
    $display("ALU_SVA_COUNTS domain=%0d result=%0d add=%0d nonadd=%0d zero=%0d known=%0d opmask=%02h run=%s",
             bus.sva_domain,bus.sva_result,bus.sva_add,bus.sva_nonadd,bus.sva_zero,bus.sva_known,bus.sva_opcode_seen,run_id);
    $display("ALU_SVA_CONTROL_PASS name=%s detections=%0d run=%s",scenario,bus.sva_count,run_id);
    $finish;
  end
  initial begin #1000; $fatal(1,"ALU_SVA_PROGRESS_TIMEOUT"); end
endmodule
