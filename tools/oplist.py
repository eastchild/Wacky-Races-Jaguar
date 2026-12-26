"""Walk a Jaguar object list in a RAM dump. oplist.py RAM.bin OLP_HEX [max]"""
import sys, struct


def walk(ram, olp, maxn=400):
    seen, todo, out = set(), [olp], []
    while todo and len(out) < maxn:
        a = todo.pop(0)
        while a not in seen and len(out) < maxn and a + 8 <= len(ram):
            seen.add(a)
            p0 = struct.unpack('>Q', ram[a:a + 8])[0]
            t = p0 & 7
            link = ((p0 >> 24) & 0x7ffff) << 3
            if t in (0, 1):  # bitmap / scaled
                p1 = struct.unpack('>Q', ram[a + 8:a + 16])[0]
                h = (p0 >> 14) & 0x3ff
                y = (p0 >> 3) & 0x7ff
                data = ((p0 >> 43) & 0x1fffff) << 3
                x = p1 & 0xfff
                x = x - 0x1000 if x & 0x800 else x
                depth = (p1 >> 12) & 7
                pitch = (p1 >> 15) & 7
                dwidth = (p1 >> 18) & 0x3ff
                iwidth = (p1 >> 28) & 0x3ff
                idx = (p1 >> 38) & 0x7f
                flags = (p1 >> 45) & 0xf
                first = (p1 >> 49) & 0x3f
                s = ''
                if t == 1:
                    p2 = struct.unpack('>Q', ram[a + 16:a + 24])[0]
                    s = ' hs=%02x vs=%02x rem=%02x' % (p2 & 0xff, (p2 >> 8) & 0xff, (p2 >> 16) & 0xff)
                out.append('%06x %s x=%d y=%d h=%d data=%06x d=%d pitch=%d dw=%d iw=%d idx=%d fl=%x first=%d link=%06x%s' % (
                    a, 'SCBM' if t else 'BM', x, y, h, data, depth, pitch, dwidth, iwidth, idx, flags, first, link, s))
                a = link
            elif t == 2:  # gpu
                out.append('%06x GPU' % a)
                a += 8
            elif t == 3:  # branch
                y = (p0 >> 3) & 0x7ff
                cc = (p0 >> 14) & 7
                out.append('%06x BRANCH cc=%d y=%d link=%06x' % (a, cc, y, link))
                todo.append(link)
                a += 8
            else:
                out.append('%06x STOP' % a)
                break
    return out


if __name__ == '__main__':
    ram = open(sys.argv[1], 'rb').read()
    print('\n'.join(walk(ram, int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 400)))
