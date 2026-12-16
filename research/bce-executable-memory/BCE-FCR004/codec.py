"""Finite transducers. Interface is external, ordered, fixed at 4/8 and length <=5."""
from math import factorial
from hashlib import sha256


def require(ok):
    if not ok:
        raise ValueError("invalid finite program")


def rank(p):
    pool = list(range(len(p)))
    n = 0
    for v in p:
        i = pool.index(v)
        n = n * len(pool) + i
        pool.pop(i)
    return n


def unrank(n, size=8):
    pool = list(range(size))
    require(0 <= n < factorial(size))
    out = []
    while pool:
        i, n = divmod(n, factorial(len(pool)-1))
        out.append(pool.pop(i))
    return out


def encode(tag, fields):
    n = 0
    bits = 0
    for x, width in fields:
        require(type(x) is int and 0 <= x < 1 << width)
        n |= x << bits
        bits += width
    return tag + n.to_bytes((bits+7)//8, 'little')


def decode(raw):
    require(type(raw) is bytes and 1 <= len(raw) <= 14)
    tag = raw[:1]
    n = int.from_bytes(raw[1:], 'little')
    bits = 0

    def take(width):
        nonlocal n, bits
        x = n % (1 << width)
        n >>= width
        bits += width
        return x

    if tag in (b'T', b'P'):
        start = take(3)
        if tag == b'T':
            table = [[take(3) for _ in range(4)] for _ in range(8)]
        else:
            table = list(map(list, zip(*(unrank(take(16)) for _ in range(4)))))
    else:
        orbit = unrank(take(16))
        start = orbit[0]
        if tag == b'C':
            shifts = [take(3) for _ in range(4)]
            def apply(x, a):
                return (x + shifts[a]) % 8
        else:
            require(tag == b'F')
            special = take(2)
            offset, *cols = [take(3) for _ in range(4)]
            def apply(x, a):
                if a != special:
                    return x ^ (1 << (a - int(a > special)))
                v = offset
                for k, col in enumerate(cols):
                    if x & (1 << k):
                        v ^= col
                return v
        table = [[orbit[apply(orbit.index(q), a)] for a in range(4)] for q in range(8)]
    require(not n and len(raw) == 1 + (bits+7)//8)
    return start, table


def play(machine, word):
    require(type(word) in (tuple, list) and len(word) <= 5)
    q, table = machine
    for a in word:
        require(type(a) is int and 0 <= a < 4)
        q = table[q][a]
    return q


if __name__ == '__main__':
    import sys, itertools
    data = bytes.fromhex(sys.argv[1])
    require(sha256(data).hexdigest() == sys.argv[2])
    program = decode(data)
    sys.stdout.buffer.write(bytes(play(program, w) for k in range(6)
                                  for w in itertools.product(range(4), repeat=k)))
