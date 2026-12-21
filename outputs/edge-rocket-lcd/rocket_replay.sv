// Issue one fetch, speculative advance, resolution and target install per event.
// The raw direction, history and index come from the generated Rocket block.
module rocket_replay(
    input logic clk, reset, start, allow_resolution,
    input logic [38:0] fetch_pc, target,
    input logic [1:0] kind,  // branch, jump, call, return (Rocket CFIType)
    input logic upper_slot, actual, target_known, length_known, short_insn,
    output logic ready, done, preview_ready, ras_target, target_matches,
    output logic [7:0] history,
    output logic [8:0] index_used,
    output logic predicted, btb_hit, target_valid,
    output logic trainer_valid, trainer_same, trainer_by_pc,
    output logic [38:0] trainer_address,
    output logic [38:0] predicted_target
);
    typedef enum logic [2:0] {INIT, IDLE, LOOKUP, PREVIEW, RESOLVE, INSTALL} phase_t;
    phase_t phase = INIT;
    logic [9:0] init_count = 0;
    logic [38:0] pc_q, target_q;
    logic [1:0] kind_q;
    logic slot_q, actual_q, known_q, length_known_q, short_q;
    logic [4:0] entry, entry_q;
    logic [7:0] raw_history;
    logic [8:0] raw_index;
    logic raw_value, hit, taken, ras_valid, raw_ras_target;
    logic [38:0] raw_target, ras_head;

    wire [38:0] lookup_addr = phase == INSTALL ? target_q : pc_q;
    wire [38:0] parcel_pc = {pc_q[38:2], slot_q, 1'b0};
    wire target_wrong = actual_q && known_q &&
                        (!target_valid || predicted_target != target_q);
    wire redirect = predicted != actual_q || target_wrong;
    wire resolving = phase == RESOLVE && !reset;
    wire fetching = phase == LOOKUP && !reset;
    assign target_matches = predicted_target == target_q;
    assign preview_ready = phase == PREVIEW;
    assign ready = phase == IDLE && !reset;

    // Observation memory, separate from Rocket's direction bits. Use the same
    // saved lookup index for training that Rocket hashes from pc_q and history.
    typedef struct packed {
        logic valid;
        logic length_known;
        logic short_insn;
        logic [38:1] last_parcel;
    } trainer_t;
    (* ram_style = "block" *) trainer_t trainers [0:511];
    trainer_t previous;
    always_ff @(posedge clk) begin
        if (fetching) previous <= trainers[raw_index];
        if (!reset && phase == INIT && !init_count[9])
            trainers[init_count[8:0]] <= '0;
        else if (resolving && kind_q == 0)
            trainers[index_used] <= {1'b1, length_known_q, short_q, parcel_pc[38:1]};
    end
    // Legacy UART senders omit length. In that case only a final-parcel
    // identity is available for comparing the two instructions.
    assign trainer_valid = previous.valid;
    assign trainer_by_pc = previous.length_known && length_known_q;
    wire [38:0] previous_end = {previous.last_parcel, 1'b0};
    assign trainer_address = trainer_by_pc && !previous.short_insn ? previous_end - 39'd2 : previous_end;
    wire [38:0] current_address = trainer_by_pc && !short_q ? parcel_pc - 39'd2 : parcel_pc;
    assign trainer_same = trainer_address == current_address;

    BTB predictor(
        .clock(clk), .reset(reset), .io_req_bits_addr(lookup_addr),
        .io_resp_valid(hit), .io_resp_bits_taken(taken), .io_resp_bits_bridx(),
        .io_resp_bits_target(raw_target), .io_resp_bits_entry(entry),
        .io_resp_bits_bht_history(raw_history), .io_resp_bits_bht_value(raw_value),
        .demo_read_index(raw_index), .demo_ras_target(raw_ras_target),
        .io_btb_update_valid(resolving && actual_q && known_q && redirect),
        .io_btb_update_bits_prediction_entry(entry_q),
        .io_btb_update_bits_pc(pc_q), .io_btb_update_bits_isValid(1'b1),
        .io_btb_update_bits_br_pc(parcel_pc), .io_btb_update_bits_cfiType(kind_q),
        .io_bht_update_valid(resolving), .io_bht_update_bits_prediction_history(history),
        .io_bht_update_bits_pc(pc_q), .io_bht_update_bits_branch(kind_q == 0),
        .io_bht_update_bits_taken(actual_q), .io_bht_update_bits_mispredict(redirect),
        .io_bht_advance_valid(fetching && kind_q == 0),
        .io_bht_advance_bits_bht_value(raw_value),
        .io_ras_update_valid(fetching && kind_q[1]),
        .io_ras_update_bits_cfiType(kind_q), .io_ras_update_bits_returnAddr(parcel_pc + 39'd2),
        .io_ras_head_valid(ras_valid), .io_ras_head_bits(ras_head), .io_flush(1'b0)
    );

    always_ff @(posedge clk) begin
        done <= 0;
        if (reset) begin
            phase <= INIT;
            init_count <= 0;
            pc_q <= 0;
        end else case (phase)
            INIT: begin // allow Rocket's sequential table scrub to finish
                if (init_count == 512) phase <= IDLE;
                else init_count <= init_count + 1'b1;
            end
            IDLE: if (start) begin
                pc_q <= fetch_pc;
                target_q <= target;
                actual_q <= actual;
                slot_q <= upper_slot;
                length_known_q <= length_known;
                short_q <= short_insn;
                kind_q <= kind;
                known_q <= target_known;
                phase <= LOOKUP;
            end
            LOOKUP: begin
                index_used <= raw_index;
                history <= raw_history;
                predicted <= kind_q == 0 ? raw_value : 1'b1;
                btb_hit <= hit;
                entry_q <= hit ? entry : 5'd28;
                target_valid <= (kind_q == 3 && ras_valid) || (hit && taken);
                ras_target <= (kind_q == 3 && ras_valid) || (hit && taken && raw_ras_target);
                predicted_target <= kind_q == 3 && ras_valid ? ras_head : raw_target;
                phase <= PREVIEW;
            end
            PREVIEW: if (allow_resolution) phase <= RESOLVE;
            RESOLVE: phase <= INSTALL;
            INSTALL: begin done <= 1; phase <= IDLE; end
            default: phase <= INIT;
        endcase
    end
endmodule
