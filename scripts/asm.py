"""Tiny EVM assembler and the sample programs used by tests, benches and the differential check."""

OPS = {
    "STOP": 0x00, "ADD": 0x01, "MUL": 0x02, "SUB": 0x03, "DIV": 0x04, "SDIV": 0x05, "MOD": 0x06,
    "SMOD": 0x07, "ADDMOD": 0x08, "MULMOD": 0x09, "EXP": 0x0A, "SIGNEXTEND": 0x0B, "LT": 0x10,
    "GT": 0x11, "SLT": 0x12, "SGT": 0x13, "EQ": 0x14, "ISZERO": 0x15, "AND": 0x16, "OR": 0x17,
    "XOR": 0x18, "NOT": 0x19, "BYTE": 0x1A, "SHL": 0x1B, "SHR": 0x1C, "SAR": 0x1D, "KECCAK256": 0x20,
    "CALLER": 0x33, "CALLDATALOAD": 0x35, "CALLDATASIZE": 0x36, "CALLDATACOPY": 0x37,
    "CODESIZE": 0x38, "CODECOPY": 0x39, "POP": 0x50, "MLOAD": 0x51, "MSTORE": 0x52,
    "MSTORE8": 0x53, "SLOAD": 0x54, "SSTORE": 0x55, "JUMP": 0x56, "JUMPI": 0x57, "PC": 0x58,
    "MSIZE": 0x59, "GAS": 0x5A, "JUMPDEST": 0x5B, "TLOAD": 0x5C, "TSTORE": 0x5D, "MCOPY": 0x5E,
    "PUSH0": 0x5F, "RETURN": 0xF3, "REVERT": 0xFD, "INVALID": 0xFE,
}
for i in range(1, 17):
    OPS["DUP%d" % i] = 0x7F + i
    OPS["SWAP%d" % i] = 0x8F + i
for i in range(5):
    OPS["LOG%d" % i] = 0xA0 + i


def asm(source):
    """Words are mnemonics, numbers (shortest PUSH), `name:` labels and `@name` (PUSH2)."""
    words = source.split()
    labels = {}
    for _ in range(2):
        out = bytearray()
        for w in words:
            if w.endswith(":"):
                labels[w[:-1]] = len(out)
                out.append(OPS["JUMPDEST"])
            elif w.startswith("@"):
                out.append(0x61)
                out += labels.get(w[1:], 0).to_bytes(2, "big")
            elif w in OPS:
                out.append(OPS[w])
            else:
                v = int(w, 0)
                b = v.to_bytes((v.bit_length() + 7) // 8, "big")
                out.append(0x5F + len(b))
                out += b
    return "0x" + out.hex()


RET_TOP = "PUSH0 MSTORE 32 PUSH0 RETURN"

FIB = asm("""
PUSH0 CALLDATALOAD PUSH0 1
loop: DUP3 ISZERO @end JUMPI
DUP1 SWAP2 ADD SWAP2 1 SWAP1 SUB SWAP2 @loop JUMP
end: POP """ + RET_TOP)

KECCAK_LOOP = asm("""
PUSH0 CALLDATALOAD PUSH0
loop: DUP2 ISZERO @end JUMPI
PUSH0 MSTORE 32 PUSH0 KECCAK256 SWAP1 1 SWAP1 SUB SWAP1 @loop JUMP
end: """ + RET_TOP)

ARITH_LOOP = asm("""
PUSH0 CALLDATALOAD 3
loop: DUP2 ISZERO @end JUMPI
DUP1 MUL 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f SWAP1
MOD 7 ADD SWAP1 1 SWAP1 SUB SWAP1 @loop JUMP
end: """ + RET_TOP)

COUNTER = asm("PUSH0 SLOAD 1 ADD DUP1 PUSH0 SSTORE " + RET_TOP)

TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

DISPATCH = asm("""
PUSH0 CALLDATALOAD 224 SHR
DUP1 0xa9059cbb EQ @transfer JUMPI
DUP1 0x70a08231 EQ @balance JUMPI
PUSH0 PUSH0 REVERT
transfer: 36 CALLDATALOAD 4 CALLDATALOAD
DUP2 DUP2 SSTORE DUP2 PUSH0 MSTORE
CALLER """ + TRANSFER_TOPIC + """ 32 PUSH0 LOG3
1 """ + RET_TOP + """
balance: 4 CALLDATALOAD SLOAD """ + RET_TOP)

PROGRAMS = {
    "fib": FIB,
    "keccak_loop": KECCAK_LOOP,
    "arith_loop": ARITH_LOOP,
    "counter": COUNTER,
    "dispatch": DISPATCH,
}

if __name__ == "__main__":
    for name, code in PROGRAMS.items():
        print(name, code)
