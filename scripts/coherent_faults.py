"""Finite disposable RTL mutations; original pinned source is never edited."""
MEMORY='rtl/coherent/coherent_word_memory.sv'
BRIDGE='rtl/coherent/core_request_bridge.sv'
FAULTS={
 'read_data':(MEMORY,'response_data <= memory[pending_addr[11:2]];','response_data <= memory[pending_addr[11:2]] ^ 32\'h1;','smoke','COH_READ_DATA'),
 'mask':(MEMORY,'if (pending_strb[b]) memory','if (1\'b1) memory','strobes','COH_READ_DATA'),
 'skip_invalidation':(MEMORY,'chosen_write && !chosen_mmio && other_hit','chosen_write && !chosen_mmio && other_hit && 1\'b0','coherence','COH_INVALIDATION_ORDER'),
 'wrong_ack':(MEMORY,'WAIT_INV: if (inv_ack[~owner])','WAIT_INV: if (inv_ack[owner] || inv_ack[~owner])','coherence','COH_INVALIDATION_ORDER'),
 'wrong_owner':(MEMORY,"rsp_valid[owner] = 1'b1;","rsp_valid[~owner] = 1'b1;",'smoke','COH_RESPONSE_ORDER'),
 'duplicate_response':(MEMORY,'RESP: if (rsp_ready[owner]) phase <= IDLE;','RESP: if (rsp_ready[owner]) phase <= RESP;','smoke','COH_RESPONSE_ORDER'),
 'reset_ram':(MEMORY,"mmio_doorbell <= 32'b0;","mmio_doorbell <= 32'b0;\n      for(integer f=0;f<1024;f++) memory[f]<=0;",'reset_edges','COH_READ_DATA'),
 'reset_commit':(MEMORY,"mmio_doorbell <= 32'b0;","mmio_doorbell <= 32'b0;\n      if(phase==WAIT_MEM && pending_write && !pending_mmio) memory[pending_addr[11:2]]<=pending_data;",'reset_edges','COH_READ_DATA'),
 'doorbell_reset':(MEMORY,"mmio_doorbell <= 32'b0;","mmio_doorbell <= mmio_doorbell;",'reset_edges','COH_READ_DATA'),
 'bridge_capture':(BRIDGE,'core_req && !pending && !in_flight','core_req && !pending && !in_flight && 1\'b0','core_stores','COH_BRIDGE_CAPTURE'),
 'bridge_hold':(BRIDGE,'if (pending && req_ready) begin',"if(pending && !req_ready) req_wdata <= req_wdata ^ 1;\n      if (pending && req_ready) begin",'core_stores','COH_BRIDGE_HOLD'),
 'bridge_early_ack':(BRIDGE,'assign core_ack = in_flight && rsp_valid;','assign core_ack = in_flight;','core_stores','COH_BRIDGE_COMPLETION'),
 'progress':(MEMORY,'WAIT_MEM: if (mem_ready)','WAIT_MEM: if (mem_ready && 1\'b0)','smoke','COH_RESPONSE_ORDER'),
}
