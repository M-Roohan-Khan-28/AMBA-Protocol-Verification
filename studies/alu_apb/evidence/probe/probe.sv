class pair_t;
    rand bit [7:0] x,y;
    constraint selected { x inside {[3:19]}; y == x + 8'd11; }
endclass

module probe;
    pair_t t;
    bit [255:0] seen;
    int i;
    initial begin
        t = new;
        for(i=0;i<32;i++) begin
            if (t.randomize() != 1) $fatal(1,"SOLVER_FAILED");
            if (t.x < 3 || t.x > 19 || int'(t.y)-int'(t.x) != 11) $fatal(1,"CONSTRAINT_FAILED");
            seen[t.x] = 1;
            legal_pair: cover (t.y > t.x);
            impossible_pair: cover (t.y == t.x);
        end
        if ($countones(seen)<2) $fatal(1,"NO_DIVERSITY");
        $display("PROBE_PASS draws=32 distinct=%0d",$countones(seen));
        $finish;
    end
endmodule
