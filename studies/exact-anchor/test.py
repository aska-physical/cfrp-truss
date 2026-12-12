"""Replay the fixed study and test both verifier CLIs against the same mutations."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
MODES = (("-I", "-B"), ("-I", "-O", "-B"), ("-I", "-B", "-W", "error"),
         ("-I", "-O", "-B", "-W", "error"))
ENV = dict(os.environ, CUDA_VISIBLE_DEVICES="", ASAN_OPTIONS="halt_on_error=1",
           UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")


def mutants(data):
    """Perturb exact claims, then attack row coverage, syntax and integer bounds."""
    rows = data.splitlines(keepends=True)
    cells = [row[:-1].split(b" ") for row in rows]
    if len(rows) < 2 or min(map(len, cells)) < 8:
        raise ValueError("expected several complete cases")
    if any(row[-1:] != b"\n" for row in rows) or any(
            str(int(x)).encode() != x for row in cells for x in row):
        raise ValueError("fixture is not canonical")

    # Deduplicate by the full certificate bytes, independent of the diagnostic.
    bad = {}

    def replace(i, j, value):
        tokens = cells[i].copy()
        tokens[j] = value
        return b"".join(rows[:i] + [b" ".join(tokens) + b"\n"] + rows[i + 1:])

    # Touch every row and every column, then fill out a sweep of at least
    # 64 distinct signed perturbations in each direction.
    columns = [[i for i, row in enumerate(cells) if j < len(row)]
               for j in range(max(map(len, cells)))]
    positions = {(i, i % len(row), 1) for i, row in enumerate(cells)}
    k = 0
    while k == 0 or len(positions) < 64:
        for j, indices in enumerate(columns):
            positions.add((indices[(j + k) % len(indices)], j, 1 + k // len(indices)))
        k += 1
    for i, j, step in sorted(positions):
        for delta in (-step, step):
            changed = str(int(cells[i][j]) + delta).encode()
            bad[replace(i, j, changed)] = f"row {i+1}, column {j+1}, {delta:+d}"

    x = cells[0][0]
    for token in (b"-0", b"+" + x, b"0" + x, b"-", b"", x + b".0", x + b"e0",
                  b"NaN", b"\xff", b"\x00" + x, x + b"\x00", b"\t" + x, x + b"\r",
                  b"0_" + x):
        bad[replace(0, 0, token)] = f"invalid token {token!r}"
    for bits in (63, 127, 128):
        for n in (2**bits - 1, 2**bits, -(2**bits), -(2**bits) - 1):
            for i, j in ((0, 0), (len(rows) - 1, -1)):
                bad[replace(i, j, str(n).encode())] = f"limit {n} at {i}, {j}"
    # A wrapping parser could turn this into the original field value.
    for offset in (-2**128, 2**128):
        bad[replace(0, 0, str(int(x) + offset).encode())] = "wraparound"
    bad[replace(0, 0, b"9" * 65536)] = "oversized integer"
    bad[b""] = "empty"
    bad[data[:-1]] = "missing final LF"
    bad[data + b"\n"] = "trailing blank line"
    bad[data + b"\x00"] = "trailing NUL"
    bad[data.replace(b"\n", b"\r\n")] = "CRLF"
    bad[data.replace(b" ", b"  ", 1)] = "doubled space"
    bad[data.replace(b" ", b"\t", 1)] = "tab separator"
    bad[data.split(b" ", 1)[1]] = "missing field"
    bad[b"0 " + data] = "extra field"
    bad[b"".join(rows[:-1])] = "missing case"
    bad[data + rows[0]] = "extra case"
    bad[rows[1] + b"".join(rows[1:])] = "duplicate case"
    bad[rows[1] + rows[0] + b"".join(rows[2:])] = "out of order"
    # Exercise checked addition, multiplication and common-denominator overflow.
    for j, x in ((2, 2**127 - 1), (2, 2**127 - 2), (4, 2**127 - 1)):
        bad[replace(0, j, str(x).encode())] = "anchor arithmetic overflow"
    forged = cells[0].copy()
    forged[3:5] = [str(2*int(x)).encode() for x in forged[3:5]]
    bad[b" ".join(forged) + b"\n" + b"".join(rows[1:])] = "unreduced share"
    equal = b"1 0 107400 " + b"1 6 " * 6 + b"1 1 1 1\n"
    bad[b"".join(rows[:4] + [equal] + rows[5:])] = "fictitious equal loads"
    bad[replace(13, -1, b"1")] = "reduction before ceiling"
    bad[replace(16, 13, b"1")] = "inadequate pressure"
    bad[replace(30, -1, b"1")] = "false guarantee at 513 ppm"
    if data in bad or len(bad) < 100:
        raise ValueError("mutation coverage failure")
    return bad


def run(command, label, reject=False):
    result = subprocess.run(command, cwd=HERE, env=ENV, capture_output=True, timeout=60)
    expected = (1, b"invalid certificate\n") if reject else (0, b"")
    if (result.returncode, result.stderr) != expected or (reject and result.stdout):
        raise RuntimeError(f"{label} {command}: exit {result.returncode}, "
                           f"stdout {result.stdout[:256]!r}, stderr {result.stderr[:1024]!r}")
    return result.stdout


def replay(command, temp, bad):
    # Use the same path for valid and invalid payloads.
    path = temp / "candidate.txt"
    path.write_bytes((HERE / "cert.txt").read_bytes())
    outputs = [run([*command, path], "valid") for _ in range(3)]
    if not outputs[0] or len(set(outputs)) != 1:
        raise RuntimeError(f"empty or inconsistent stdout from {command}")
    for data, reason in bad.items():
        path.write_bytes(data)
        run([*command, path], reason, reject=True)
    return outputs[0]


def main():
    fixture = (HERE / "cert.txt").read_bytes()
    bad = mutants(fixture)
    with TemporaryDirectory() as work:
        temp = Path(work).resolve()
        outputs = []
        for flags in MODES:
            command = [sys.executable, *flags, "verify.py"]
            if run([*command, "--generate"], "generation") != fixture:
                raise RuntimeError(f"fixture mismatch under {flags}")
            outputs.append(replay(command, temp, bad))
        if len(set(outputs)) != 1:
            raise RuntimeError("Python modes disagree")

        builds = (("-O3",), ("-O3", "-g", "-fno-omit-frame-pointer", "-no-pie",
                             "-fsanitize=address,undefined", "-fno-sanitize-recover=all"))
        c_outputs = []
        for flags in builds:
            binary = temp / "verify"
            run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", *flags,
                 "verify.c", "-o", binary], "compile")
            run([binary, "--self-test"], "arithmetic checks")
            c_outputs.append(replay([binary], temp, bad))
        if len(set(c_outputs + outputs)) != 1:
            raise RuntimeError("C and Python outputs disagree")
    print(f"Python (4 modes), C11 (-O3 and ASan+UBSan) each rejected "
          f"{len(bad)}/{len(bad)} distinct mutants. Valid stdout identical across 3 runs per mode.")


if __name__ == "__main__":
    main()
