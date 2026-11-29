`timescale 1ns/1ps
// WIDTH=8, known two-state public inputs only. sample/active are verification
// infrastructure, not ALU ports. The driver settles pins for 2 ns before sample.
// Oracle-fault sessions deliberately deassert active to qualify the independent
// UVM scoreboard; normal UVM sessions and every SVA control keep active asserted.
module alu_assertions(alu_bus bus);
  string expected = "";
  initial void'($value$plusargs("EXPECT_SVA=%s", expected));

  // Integer arithmetic and per-bit truth tables, independent of DUT internals.
  function automatic logic [7:0] expected_result(input logic [7:0] a,b,
                                                input logic [2:0] op);
    int unsigned lhs, rhs, value;
    lhs = a; rhs = b; value = 0;
    case (op)
      0: value = (lhs + rhs) % 256;
      1: value = (lhs + 256 - rhs) % 256;
      2: for (int k=0;k<8;k++) if (a[k] && b[k]) value += (1<<k);
      3: for (int k=0;k<8;k++) if (a[k] || b[k]) value += (1<<k);
      4: for (int k=0;k<8;k++) if (a[k] != b[k]) value += (1<<k);
      5: value = (lhs * (2 ** (rhs % 8))) % 256;
      6: value = lhs / (2 ** (rhs % 8));
      7: for (int k=0;k<8;k++) if (a[k] == b[k]) value += (1<<k);
    endcase
    return 8'(value);
  endfunction

  task automatic violation(input string id);
    bus.sva_count++;
    $display("ALU_SVA_DETECTED %s time=%0t", id, $time);
    if (expected != id) $fatal(1,"ALU_SVA_UNEXPECTED %s",id);
  endtask

  // These are execution receipts for the *same* sampled antecedents used below,
  // not coverage bins. Unknown INPUTS are unsupported and fail the harness.
  always @(posedge bus.sample) if (bus.active) begin
    if ($isunknown({bus.a,bus.b,bus.op})) $fatal(1,"ALU_ASSERT_DOMAIN");
    else begin
      bus.sva_domain++;
      bus.sva_known++;
      bus.sva_opcode_seen[bus.op] = 1'b1;
      if (!$isunknown({bus.y,bus.carry,bus.zero})) begin
        bus.sva_result++;
        bus.sva_zero++;
        if (bus.op == 0) bus.sva_add++;
        else bus.sva_nonadd++;
      end
    end
  end

  // A separate known-output assertion owns X/Z OUTPUT detection under known
  // inputs. Other properties gate on known outputs to isolate that negative
  // control, rather than counting collateral arithmetic/flag detections.
  a_result: assert property (@(posedge bus.sample)
    (bus.active && !$isunknown({bus.a,bus.b,bus.op,bus.y,bus.carry,bus.zero}))
    |-> (bus.y === expected_result(bus.a,bus.b,bus.op)))
    else violation("RESULT");
  a_add: assert property (@(posedge bus.sample)
    (bus.active && !$isunknown({bus.a,bus.b,bus.op,bus.y,bus.carry,bus.zero}) && bus.op==0)
    |-> (bus.carry === ((int'(bus.a)+int'(bus.b)) > 255)))
    else violation("ADD_CARRY");
  a_nonadd: assert property (@(posedge bus.sample)
    (bus.active && !$isunknown({bus.a,bus.b,bus.op,bus.y,bus.carry,bus.zero}) && bus.op!=0)
    |-> (bus.carry === 1'b0))
    else violation("NONADD_CARRY");
  a_zero: assert property (@(posedge bus.sample)
    (bus.active && !$isunknown({bus.a,bus.b,bus.op,bus.y,bus.carry,bus.zero}))
    |-> (bus.zero === (bus.y==8'h00)))
    else violation("ZERO_FLAG");
  a_known: assert property (@(posedge bus.sample)
    (bus.active && !$isunknown({bus.a,bus.b,bus.op}))
    |-> (!$isunknown({bus.y,bus.carry,bus.zero})))
    else violation("KNOWN_OUTPUTS");
endmodule
