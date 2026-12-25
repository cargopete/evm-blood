"""Differential check: every step (pc, gas, stack depth, stack top) and the result, against revm via anvil.

Usage: python3 scripts/diff_anvil.py [random-cases]. Starts its own anvil and stops it afterwards.
"""
import json
import os
import random
import re
import socket
import subprocess
import sys
import time
import urllib.request

from asm import OPS, PROGRAMS, asm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BIN = os.path.join(ROOT, "build", "evm-blood")
TARGET = "0x00000000000000000000000000000000000c0de1"
LINE = re.compile(r"pc=(\d+) op=\S+ gas=(\d+) depth=(\d+)(?: top=(0x[0-9a-f]+))?")


def rpc(url, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(req, timeout=60))
    if "error" in reply:
        raise RuntimeError(reply["error"])
    return reply["result"]


def theirs(url, code, data, gas):
    rpc(url, "anvil_setCode", [TARGET, code])
    call = {"to": TARGET, "data": data, "gas": hex(gas), "from": "0x" + "00" * 20}
    r = rpc(url, "debug_traceCall", [call, "latest", {"enableMemory": False}])
    steps = [
        (s["pc"], s["gas"], len(s["stack"]), int(s["stack"][-1], 16) if s["stack"] else None)
        for s in r["structLogs"]
    ]
    return steps, r["failed"], r["returnValue"].removeprefix("0x")


def ours(code, data, gas):
    p = subprocess.run(
        [BIN, "run", "--code", code, "--calldata", data, "--gas", str(gas), "--trace", "--json"],
        capture_output=True, text=True, timeout=60,
    )
    if p.returncode not in (0, 1):
        raise RuntimeError("exit %d: %s" % (p.returncode, p.stderr[-500:]))
    steps = []
    for m in LINE.finditer(p.stderr):
        top = int(m[4], 16) if m[4] else None
        steps.append((int(m[1]), int(m[2]), int(m[3]), top))
    out = json.loads(p.stdout)
    return steps, not out["success"], out["output"][2:]


def compare(url, label, code, data="0x", gas=1_000_000):
    a, failed, ret = theirs(url, code, data, gas)
    if not a:
        return 0
    b, our_failed, our_ret = ours(code, data, a[0][1])
    # Running off the end is an implicit STOP, which both sides may or may not list.
    end = (len(code) - 2) // 2
    a = [s for s in a if s[0] < end]
    b = [s for s in b if s[0] < end]
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            raise SystemExit("%s: step %d differs\nrevm %s\nours %s\ncode %s data %s" % (label, i, x, y, code, data))
    if len(a) != len(b) or failed != our_failed or ret != our_ret:
        raise SystemExit(
            "%s: result differs: steps %d/%d failed %s/%s output %s/%s\ncode %s data %s"
            % (label, len(a), len(b), failed, our_failed, ret, our_ret, code, data)
        )
    return len(a)


BINARY = "ADD MUL SUB DIV SDIV MOD SMOD EXP SIGNEXTEND LT GT SLT SGT EQ AND OR XOR BYTE SHL SHR SAR".split()


def random_program(rng):
    def value():
        k = rng.randrange(5)
        if k == 0:
            return rng.randrange(0, 40)
        if k == 1:
            return (1 << 256) - 1 - rng.randrange(0, 3)
        if k == 2:
            return 1 << rng.randrange(0, 256)
        return rng.getrandbits(rng.randrange(1, 257))

    def small():
        return rng.randrange(0, 200)

    words = []
    for _ in range(6):
        words.append(str(value()))
    for _ in range(rng.randrange(5, 40)):
        k = rng.randrange(14)
        if k < 4:
            words += [str(value()), str(value()), rng.choice(BINARY)]
        elif k == 4:
            words += [str(value()), str(value()), str(value()), rng.choice(["ADDMOD", "MULMOD"])]
        elif k == 5:
            words += [str(value()), str(small()), rng.choice(["MSTORE", "MSTORE8"]), str(small()), "MLOAD"]
        elif k == 6:
            words += [str(small()), str(small()), "KECCAK256"]
        elif k == 7:
            words += [str(small()), str(small()), str(small()), rng.choice(["MCOPY", "CALLDATACOPY", "CODECOPY"]), "MSIZE"]
        elif k == 8:
            words += [str(rng.randrange(3)), str(rng.randrange(3)), "SSTORE", str(rng.randrange(3)), "SLOAD"]
        elif k == 9:
            words += [str(value()), str(rng.randrange(3)), "TSTORE", str(rng.randrange(3)), "TLOAD"]
        elif k == 10:
            n = rng.randrange(5)
            words += [str(value()) for _ in range(n)] + [str(small()), str(small()), "LOG%d" % n]
        elif k == 11:
            words += [rng.choice(["DUP1", "DUP2", "SWAP1", "SWAP3", "POP", "PC", "GAS", "ISZERO", "NOT"])]
        elif k == 12:
            words += [str(small()), "CALLDATALOAD", "CALLDATASIZE", "CODESIZE"]
        else:
            words += [rng.choice(["ADD", "XOR", "MUL", "POP", "DUP7", "SWAP5"])]
    if rng.random() < 0.3:
        words += [str(small()), str(small()), rng.choice(["RETURN", "REVERT"])]
    code = asm(" ".join(words))
    if rng.random() < 0.2:
        # Raw bytes on the end reach truncated PUSHes, bad jumps and undefined opcodes.
        allowed = [v for v in OPS.values()] + [0x60, 0x7F]
        code += bytes(rng.choice(allowed) for _ in range(rng.randrange(1, 12))).hex()
    return code


def main():
    cases = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    anvil = subprocess.Popen(
        ["anvil", "--port", str(port), "--hardfork", "cancun", "--silent"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = "http://127.0.0.1:%d" % port
    try:
        for _ in range(100):
            try:
                rpc(url, "eth_chainId", [])
                break
            except OSError:
                time.sleep(0.1)
        steps = 0
        word = lambda v: "%064x" % v
        named = [
            ("fib", PROGRAMS["fib"], "0x" + word(60)),
            ("keccak_loop", PROGRAMS["keccak_loop"], "0x" + word(50)),
            ("arith_loop", PROGRAMS["arith_loop"], "0x" + word(50)),
            ("counter", PROGRAMS["counter"], "0x"),
            ("transfer", PROGRAMS["dispatch"], "0xa9059cbb" + word(0xCAFE) + word(100)),
            ("balanceOf", PROGRAMS["dispatch"], "0x70a08231" + word(0xCAFE)),
            ("unknown selector", PROGRAMS["dispatch"], "0xdeadbeef"),
        ]
        for label, code, data in named:
            steps += compare(url, label, code, data)
            # Agreeing on a failure proves nothing about a sample program that is meant to work.
            if label != "unknown selector" and ours(code, data, 1_000_000)[1]:
                raise SystemExit("%s: sample program failed" % label)
        rng = random.Random(7)
        for i in range(cases):
            data = "0x" + bytes(rng.getrandbits(8) for _ in range(rng.randrange(0, 80))).hex()
            # A third of the cases run on a short budget so that out-of-gas is exercised too.
            gas = 1_000_000 if i % 3 else rng.randrange(24_000, 60_000)
            steps += compare(url, "random %d" % i, random_program(rng), data, gas)
        print("ok: %d named and %d random programs, %d steps identical to revm" % (len(named), cases, steps))
    finally:
        anvil.terminate()
        anvil.wait()


if __name__ == "__main__":
    main()
