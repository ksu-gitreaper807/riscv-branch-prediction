#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

flags=(--target=riscv64-linux-gnu -march=rv64i -mabi=lp64 -O2 -fno-unroll-loops -fno-builtin -g)
for source in before.c after.c fixture.c test_fixture.c start.S; do
    clang "${flags[@]}" -c "$source" -o "${source%.*}.o"
done
for phase in before after; do
    for harness in fixture test_fixture; do
        clang "${flags[@]}" -fuse-ld=lld -nostdlib -static -Wl,-Ttext=0x80000000,--no-relax,-e,_start \
            "$phase.o" "$harness.o" start.o -o "$phase-$harness.elf"
    done
done
