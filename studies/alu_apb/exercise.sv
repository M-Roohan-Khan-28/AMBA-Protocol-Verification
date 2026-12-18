`timescale 1ns/1ps
// Only the subset exercised by the separate solver probe is required here.
class vector_t;
    rand bit [7:0] a, b, addr;
    rand bit [2:0] op;
    rand bit [31:0] payload;
    constraint shift_range { (op == 5 || op == 6) -> b < 8; }
    constraint legal { addr[1:0] == 0; payload[7:0] == (a ^ b); a != b; }
endclass

module exercise;
    bit [7:0] a,b;
    bit [2:0] op;
    wire [7:0] y;
    wire carry,zero;
    bit clk;
    apb_if pins(clk);
    alu arithmetic(.*);
    apb_ram dut(pins);
    int vectors, accesses;
    bit [31:0] model [64];
    bit [255:0] seen_a;
    vector_t t;
    bit fault_alu, fault_ram;

    task automatic math_check(input bit [7:0] x,z, input bit [2:0] operation);
        int unsigned left, right, expected;
        bit [7:0] observed;
        a=x; b=z; op=operation;
        #1;
        left=int'(x); right=int'(z);
        case (op)
            0: expected=left+right;
            1: expected=(256+left-right)%256;
            2: expected=left & right;
            3: expected=left | right;
            4: expected=left ^ right;
            5: expected=left*(2**(right%8))%256;
            6: expected=left/(2**(right%8));
            7: expected=255-(left ^ right);
        endcase
        observed = y ^ {7'b0,fault_alu};
        if ({zero,carry,observed} !== {expected%256==0,expected>255,expected[7:0]})
            $fatal(1,"ALU_ORACLE_FAIL vector=%0d",vectors);
        alu_add: cover (op==0);
        alu_sub: cover (op==1);
        alu_and: cover (op==2);
        alu_or: cover (op==3);
        alu_xor: cover (op==4);
        alu_lsl: cover (op==5);
        alu_lsr: cover (op==6);
        alu_xnor: cover (op==7);
        alu_overflow: cover (carry);
        alu_zero: cover (zero);
        alu_sub_wrap: cover (op==1 && a<b);
        alu_shift_max: cover ((op==5 || op==6) && b==7);
        vectors++;
    endtask

    task automatic sample_bus(input logic [31:0] value);
        if ({pins.PREADY,pins.PSLVERR,pins.PRDATA} !== {2'b10,value})
            $fatal(1,"BUS_ORACLE_FAIL transfer=%0d",accesses);
    endtask
    task automatic access(input bit wr, input bit [7:0] addr, input bit [31:0] data);
        bit [31:0] value;
        value = wr ? 0 : model[addr[7:2]];
        pins.PSEL=1; pins.PENABLE=0; pins.PWRITE=wr;
        pins.PADDR=addr; pins.PWDATA=wr ? data : 0;
        #1; sample_bus(value);
        clk=1; #1; clk=0; pins.PENABLE=1;
        #1; sample_bus(value);
        clk=1; #1; sample_bus(value);
        if (wr) model[addr[7:2]]=data;
        if (!wr && ((pins.PRDATA ^ {31'b0,fault_ram}) !== value))
            $fatal(1,"RAM_READ_FAIL transfer=%0d",accesses);
        ram_write: cover (wr);
        ram_read: cover (!wr);
        ram_alias: cover (!wr && addr[1:0]!=0);
        ram_first: cover (addr[7:2]==0);
        ram_last: cover (addr[7:2]==63);
        ram_read_zero: cover (!wr && pins.PRDATA==0);
        ram_read_nonzero: cover (!wr && pins.PRDATA!=0);
        accesses++;
        clk=0; pins.PSEL=0; pins.PENABLE=0; #1;
    endtask
    task automatic reset_ram;
        pins.PRESETn=0; #1;
        foreach(model[i]) model[i]=0;
        sample_bus(0);
        pins.PRESETn=1; #1;
    endtask
    initial begin
        fault_alu=$test$plusargs("flip_alu");
        fault_ram=$test$plusargs("flip_read");
        pins.PRESETn=1; pins.PSEL=0; pins.PENABLE=0; pins.PWRITE=0;
        #1; reset_ram();
        math_check(255,1,0);
        math_check(0,1,1);
        for(int i=2;i<8;i++) math_check(8'h81,7,i[2:0]);
        access(1,0,32'hfeedbeef); access(0,3,0);
        access(1,252,32'h80000001); access(0,253,0);
        t=new;
        for(int i=0;i<256;i++) begin
            if (t.randomize()!=1) $fatal(1,"RANDOMIZE_FAILED");
            if (t.a==t.b || t.addr%4!=0 || (t.payload[7:0]!=(t.a^t.b)) ||
                ((t.op==5 || t.op==6) && t.b>7)) $fatal(1,"CONSTRAINT_FAIL");
            seen_a[t.a]=1;
            $display("DRAW %0d %0d %0d %0d %0d %08h",i,t.a,t.b,t.op,t.addr,t.payload);
            math_check(t.a,t.b,t.op);
            access(1,t.addr,t.payload);
            access(0,t.addr+{6'b0,i[1:0]},0);
        end
        // Populate all words before readback so aliasing between words is visible.
        for(int i=0;i<64;i++) access(1,8'(i*4),32'h5a000001+2*i);
        for(int i=0;i<256;i++) access(0,i[7:0],0);
        $display("DIRECTED words=64 byte_addresses=256");
        reset_ram();
        for(int i=0;i<64;i++) access(0,8'(i*4),0);
        if (vectors!=264 || accesses!=900 || $countones(seen_a)<2) $fatal(1,"INVENTORY");
        $display("CHECKED draws=256 alu=264 transfers=900 resets=2");
        $finish;
    end
    initial #20000 $fatal(1,"WATCHDOG");
endmodule
