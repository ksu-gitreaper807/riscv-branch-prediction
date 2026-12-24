"""Instruction locations and display lines for the four measured functions."""

BRANCH_SITES = {
    ("sensor", "before"): {
        0x80000020: ("fault", "if (x == 255)", "beq  t2, t5, .Lfault", "Taken means the reading is the fault marker."),
        0x80000024: ("threshold", "if (x >= 128)", "bltu t2, t3, .Lnext", "The assembly branch takes the skip path when x is below 128."),
        0x80000034: ("loop", "for (unsigned i = 0;", "bnez t6, .Lread", "Taken repeats the loop for another reading."),
    },
    ("sensor", "after"): {
        0x80000018 + index * 0x18: ("fault", "if (x == 255)", "beq  t2, t5, .Lfault", f"Fault check for reading {index + 1} of 16.")
        for index in range(16)
    },
    ("line", "before"): {
        0x8000002C: ("loop", "} while (p != end);", "bne  t0, t1, .Lscan", "Taken scans the next byte."),
    },
    ("line", "after"): {
        0x8000002C: ("exit", "if (p == end)", "beq  t0, t1, .Ldone", "Taken exits the loop at the end of the buffer."),
        0x80000030: ("backedge", "for (;;) {", "j    .Lscan", "Unconditional jump back to the C loop for the next byte."),
    },
}

