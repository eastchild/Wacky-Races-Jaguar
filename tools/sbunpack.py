"""Super Burnout packer format (GPU unpacker at cart $9f226c, run by trap #1).
unpack(rom, cart_addr) -> bytes.  Header long = size (negative: stored raw, longs)."""
import struct

ROMBASE = 0x800000
_TBL = 0x9f226c - 0xf03000  # cart address of GPU address 0


def _tables(rom):
    def t(a):
        o = a + _TBL - ROMBASE
        return struct.unpack('>8I', rom[o:o + 32])
    return t(0xf031fc), t(0xf031dc), t(0xf031bc), t(0xf0319c)  # base, bits (len>2) / base, bits (len 2)


def unpack(rom, addr, tables=None):
    base_n, bits_n, base_2, bits_2 = tables or _tables(rom)
    o = addr - ROMBASE
    size = struct.unpack('>i', rom[o:o + 4])[0]
    o += 4
    if size < 0:
        return rom[o:o - size], addr - size + 4
    out = bytearray()
    pos = [o, 0, 0]  # byte offset, bit buffer, bits left

    def bit():
        if pos[2] == 0:
            pos[1] = struct.unpack('>I', rom[pos[0]:pos[0] + 4])[0]
            pos[0] += 4
            pos[2] = 32
        pos[2] -= 1
        return (pos[1] >> pos[2]) & 1

    def bits(n):
        v = 0
        for _ in range(n):
            v = v * 2 + bit()
        return v

    while len(out) < size:
        n = 0
        while bit():
            n += 1
        if n == 0:
            out.append(bits(8))
            continue
        while True:
            base, nb = (base_2, bits_2) if n == 1 else (base_n, bits_n)
            i = bits(3)
            off = (base[i] + bits(nb[i] + 1)) & 0xffffffff
            if off:
                break
            # extended length
            r0, r1 = 11, 2
            for _ in range(n - 1):
                r0 += r1
                r1 *= 2
            n = r0 + bits(n)
        for _ in range(n + 1):
            out.append(out[len(out) - off])
    return bytes(out[:size]), pos[0] + ROMBASE  # data, end address of the packed stream


# the game's tables (_tables of the original cart): offset classes for lengths > 2 and = 2
TABLES = ((0x0, 0x20, 0x60, 0x160, 0x360, 0x760, 0xf60, 0x1f60), (4, 5, 7, 8, 9, 10, 11, 12),
          (0x0, 0x20, 0x60, 0xe0, 0x1e0, 0x3e0, 0x5e0, 0x7e0), (4, 5, 6, 7, 8, 8, 8, 8))


def pack(data):
    """-> packed file (positive size header: the game reads it as the data size). Greedy LZ:
    literal = 0 + 8 bits; match of n+1 bytes = n ones, 0, offset code (3-bit class + value);
    n > 10: escape (offset code 0), then n in k more bits (k = the ones count)."""
    base_n, bits_n, base_2, bits_2 = TABLES
    out = []

    def offcode(o, short):
        base, nb = (base_2, bits_2) if short else (base_n, bits_n)
        for i in range(8):
            if base[i] <= o < base[i] + (2 << nb[i]):
                out.append(format(i, '03b') + format(o - base[i], '0%db' % (nb[i] + 1)))
                return True
        return False

    def fits(n, o):
        return o <= (base_2[7] + (2 << bits_2[7]) - 1 if n == 1 else base_n[7] + (2 << bits_n[7]) - 1)

    heads, i = {}, 0
    while i < len(data):
        best_n, best_o = 0, 0
        key = data[i:i + 3]
        if len(key) == 3:
            for j in reversed(heads.get(key, [])[-64:]):
                o = i - j
                if o > 0x5f5f:
                    break
                n = 0
                while i + n < len(data) and data[j + n] == data[i + n] and n < 4000:
                    n += 1
                if n > best_n + 1 or (n > best_n and o < best_o):
                    best_n, best_o = n, o
        if best_n >= 3 and fits(best_n - 1, best_o):
            n = best_n - 1  # copy n+1 bytes
            if n <= 10:
                out.append('1' * n + '0')
                offcode(best_o, n == 1)
            else:
                k = 1
                while n > 8 + (2 << k):
                    k += 1
                out.append('1' * k + '0')
                offcode(0, k == 1)  # escape
                out.append(format(n - 9 - (1 << k), '0%db' % k))
                offcode(best_o, False)
            step = best_n
        else:
            out.append('0' + format(data[i], '08b'))
            step = 1
        for x in range(i, i + step):
            heads.setdefault(data[x:x + 3], []).append(x)
        i += step
    bits = ''.join(out)
    bits += '0' * (-len(bits) % 32 + 32)  # whole longs, plus one: the GPU reads ahead
    packed = struct.pack('>i', len(data)) + int(bits, 2).to_bytes(len(bits) // 8, 'big')
    assert unpack(packed, ROMBASE, TABLES)[0] == bytes(data), 'pack: round trip failed'
    return packed


if __name__ == '__main__':
    import sys
    rom = open(sys.argv[1], 'rb').read()
    data, end = unpack(rom, int(sys.argv[2], 16))
    print(len(data), hex(end))
    if len(sys.argv) > 3:
        open(sys.argv[3], 'wb').write(data)
