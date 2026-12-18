module cg_probe;
    bit item;
    covergroup cg;
        cp: coverpoint item { bins low = {0}; bins high = {1}; }
    endgroup
    cg c = new;
    initial begin
        item=0; c.sample();
        item=1; c.sample();
        $display("COVERGROUP_SAMPLED");
        $finish;
    end
endmodule
