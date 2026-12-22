# SPDX-License-Identifier: MIT
"""Fastest run-length encoder.

Reads the single /input/<id>.in file (one line of lowercase letters) and
writes its run-length encoding to /output/<id>.out.

Strategy, chosen from a 32 KiB sample of the input:
  * no repeated letter at all  -> interleave the letters with '1' bytes
    using stepped slice assignment (pure C loops);
  * almost every letter starts a run (density >= 0.93) -> walk only the
    repeated runs, found with bytes.find on a start-of-run mask built by
    one big-int XOR, and interleave the stretches of single letters;
  * a run of 33+ letters shows in the sample -> split those long runs
    out with the same mask and encode the pieces between them directly;
  * otherwise -> a tight byte loop appending letter + count.
"""
from os import listdir

# Count bytes for two-digit counts; one-digit counts are appended as the
# raw digit byte, longer counts fall back to str().
CACHE = [str(i).encode() for i in range(100)]
# Maps a mask byte to 1 when nonzero (start of a run), else 0.
NZ = bytes([0] + [1] * 255)


def plain(data):
    """Encode by scanning every byte once."""
    out = bytearray()
    ap = out.append
    cache = CACHE
    prev = data[0]
    cnt = 0
    for b in data:
        if b == prev:
            cnt += 1
        else:
            ap(prev)
            if cnt < 10:
                ap(48 + cnt)
            elif cnt < 100:
                out += cache[cnt]
            else:
                out += str(cnt).encode()
            prev = b
            cnt = 1
    ap(prev)
    if cnt < 10:
        ap(48 + cnt)
    elif cnt < 100:
        out += cache[cnt]
    else:
        out += str(cnt).encode()
    return bytes(out)


def mask01(data):
    """Byte string with 1 at each run start and 0 at continuations.

    XOR of the data as a little-endian integer with itself shifted by one
    byte gives a nonzero byte exactly where a letter differs from the
    previous one (and at the first letter).
    """
    n = len(data)
    x = int.from_bytes(data, "little")
    return (x ^ (x << 8)).to_bytes(n + 1, "little")[:n].translate(NZ)


def interleave(data):
    """Encode when every run has length 1: letter, '1', letter, '1', ..."""
    n = len(data)
    out = bytearray(2 * n)
    out[::2] = data
    out[1::2] = b"1" * n
    return bytes(out)


def segment(data, mask):
    """Encode when nearly every letter is its own run.

    Stretches of single letters are interleaved in bulk; only the few
    longer runs are handled one at a time, located via the mask.
    """
    n = len(data)
    find = mask.find
    ones = memoryview(b"1" * n)
    out = bytearray(2 * n)
    pos = 0
    i = 0
    while i < n:
        z = find(0, i + 1)  # first continuation byte at or after i + 1
        if z < 0:
            seg = data[i:]
            m = len(seg)
            out[pos:pos + 2 * m:2] = seg
            out[pos + 1:pos + 2 * m:2] = ones[:m]
            pos += 2 * m
            break
        if z - 1 > i:
            seg = data[i:z - 1]
            m = len(seg)
            out[pos:pos + 2 * m:2] = seg
            out[pos + 1:pos + 2 * m:2] = ones[:m]
            pos += 2 * m
        e = find(1, z + 1)  # start of the next run
        if e < 0:
            e = n
        cnt = e - (z - 1)
        out[pos] = data[z - 1]
        pos += 1
        if cnt < 10:
            out[pos] = 48 + cnt
            pos += 1
        else:
            s = str(cnt).encode()
            out[pos:pos + len(s)] = s
            pos += len(s)
        i = e
    return bytes(out[:pos])


def longsplit(data, mask):
    """Encode when some runs are very long: emit those directly and run
    the plain loop only over the stretches between them."""
    n = len(data)
    find = mask.find
    pat = b"\x00" * 32  # 32 continuations: a run of at least 33
    parts = []
    i = 0
    while True:
        z = find(pat, i)
        if z < 0:
            break
        s = mask.rfind(1, 0, z + 1)  # start of this long run
        e = find(1, z + 32)  # start of the next run
        if e < 0:
            e = n
        if s > i:
            parts.append(plain(data[i:s]))
        parts.append(data[s:s + 1] + str(e - s).encode())
        i = e
    if i == 0:
        return plain(data)
    if i < n:
        parts.append(plain(data[i:]))
    return b"".join(parts)


def encode(data):
    n = len(data)
    if n == 0:
        return b""
    if n < 4096:
        return plain(data)
    # Sample four spread-out chunks so long runs anywhere are seen.
    starts = (0, n // 4, n // 2, 3 * n // 4) if n > 32768 else (0,)
    zeros = 0
    sampled = 0
    long_run = False
    for i in starts:
        smask = mask01(data[i:i + 8192])
        zeros += smask.count(0)
        sampled += len(smask)
        if b"\x00" * 32 in smask:
            long_run = True
    if zeros == 0:
        mask = mask01(data)
        if mask.count(0) == 0:
            return interleave(data)
        return segment(data, mask)
    if zeros * 100 <= sampled * 7:  # run-start density >= 0.93
        return segment(data, mask01(data))
    if long_run:
        if zeros == sampled - len(starts) and data == data[:1] * n:
            return data[:1] + str(n).encode()
        return longsplit(data, mask01(data))
    return plain(data)


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read().rstrip(b"\r\n")
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "wb") as f:
        f.write(encode(data))


main()
