"""Validate a model-written, read-only RV64I kernel before passing it to the assembler."""
import re

REG = r"(?:t[0-6]|a[0-7]|zero)"
IMM = r"-?(?:0x[0-9a-fA-F]+|[0-9]+)"
LABEL = r"\.L[A-Za-z0-9_]+"
TARGET = rf"(?:{LABEL}|region_end|region_begin)"
FORMS = [
    ("add sub and or xor slt sltu sll srl sra", [REG, REG, REG]),
    ("addi andi ori xori slti sltiu slli srli srai", [REG, REG, IMM]),
    ("li lui", [REG, IMM]), ("mv neg not seqz snez", [REG, REG]),
    ("lbu", [REG, rf"(?:{IMM})?\({REG}\)"]),
    ("beq bne blt bge bltu bgeu bgt ble bgtu bleu", [REG, REG, TARGET]),
    ("beqz bnez bltz bgez bgtz blez", [REG, TARGET]), ("j", [TARGET]),
]
OPS = {op: tokens for ops, tokens in FORMS for op in ops.split()}
CONTRACT = ("Write the replacement assembly between region_begin and region_end. "
    "t0 is the start, t1 is the exclusive end, t2 starts at zero and must return the "
    "number of unsigned bytes <32. All rows are nonempty. t3-t6 and a0-a7 are scratch. "
    "Use lbu only within the row. Use .Lname labels on separate lines. No directives, "
    "stores, calls or preprocessor. Allowed mnemonics: " + " ".join(OPS))


def clean_body(body):
    if not isinstance(body, str) or len(body) > 32000:
        raise ValueError("Supply an assembly string of at most 32000 characters")
    lines = []
    labels = set()
    targets = set()
    for raw in body.splitlines():
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        if re.fullmatch(LABEL + ":", line):
            if line[:-1] in labels:
                raise ValueError("Repeated label: " + line)
            labels.add(line[:-1])
            lines.append(line)
            continue
        words = line.split(None, 1)
        fields = [s.strip() for s in words[1].split(",")] if len(words) == 2 else []
        pattern = OPS.get(words[0])
        if (pattern is None or len(pattern) != len(fields) or
                any(not re.fullmatch(p, x) for p, x in zip(pattern, fields))):
            raise ValueError("Unsupported instruction or operands: " + line)
        if pattern[-1] == TARGET:
            targets.add(fields[-1])
        lines.append("    " + words[0] + " " + ", ".join(fields))
    if not lines or targets - labels - {"region_end", "region_begin"}:
        raise ValueError("Empty kernel or undefined branch target")
    return "\n".join(lines) + "\n"
