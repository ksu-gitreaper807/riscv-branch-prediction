from pathlib import Path
import os, subprocess, tempfile, struct

tools = Path(os.environ.get("RISCV_BIN", Path.home()/"Desktop/chipyard/.conda-env/riscv-tools/bin"))
with tempfile.TemporaryDirectory() as folder:
    rom = []
    for flags in ([], ["-DMASKED"]):
        binary = Path(folder)/"filter.bin"
        subprocess.run([tools/"riscv64-unknown-elf-gcc", "-march=rv32i", "-mabi=ilp32",
                        "-nostdlib", "-Wl,-Ttext=0", *flags,
                        "filter.S", "-o", binary.with_suffix(".elf")], check=True)
        subprocess.run([tools/"riscv64-unknown-elf-objcopy", "-O", "binary", "-j", ".text", binary.with_suffix(".elf"), binary], check=True)
        data = binary.read_bytes()
        assert len(data) == (48 if flags else 44)
        rom.extend(struct.unpack("<64I", data.ljust(256, b"\0")))
    Path("firmware.mem").write_text("".join(f"{word:08x}\n" for word in rom))
