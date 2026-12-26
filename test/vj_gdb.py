"""Virtual Jaguar GDB stub client: dump memory during a run.
vj_gdb.py PORT DELAY OUT ADDR:LEN [ADDR:LEN ...]   (hex) - connects (retrying), waits DELAY seconds
of host time, writes each range to OUT_ADDR.bin (read while running: no halt needed), then detaches.
Monitor commands (qRcmd): disasm <gpu|dsp> <addr> [count], regs [gpu|dsp], halt <68k|gpu|dsp>, trace, watch.
Start Virtual Jaguar with --option virtualjaguar_gdb_stub=enabled --option virtualjaguar_gdb_port=PORT."""
import socket, sys, time


def pkt(s, body):
    s.sendall(b'$%s#%02x' % (body, sum(body) & 255))
    return reply(s)


def reply(s):
    buf = b''
    while True:
        d = s.recv(65536)
        if not d:
            raise EOFError('GDB stub closed (the run ended?)')
        buf += d
        i = buf.find(b'$')
        j = buf.find(b'#', i)
        if i >= 0 and 0 <= j and len(buf) >= j + 3:
            s.sendall(b'+')
            return buf[i + 1:j]


def main():
    port, delay, out = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    while True:
        try:
            s = socket.create_connection(('127.0.0.1', port))
            break
        except OSError:
            assert time.time() - t0 < 120, 'no GDB stub'
            time.sleep(0.5)
    time.sleep(max(0, delay - (time.time() - t0)))
    for r in sys.argv[4:]:
        a, n = (int(x, 16) for x in r.split(':'))
        data = b''
        while len(data) < n:
            k = min(0x7f0, n - len(data))
            h = pkt(s, b'm%x,%x' % (a + len(data), k))
            assert not h.startswith(b'E'), (hex(a + len(data)), h)
            data += bytes.fromhex(h.decode())
        open('%s_%x.bin' % (out, a), 'wb').write(data)
        print('read %x:%x' % (a, n), flush=True)
    pkt(s, b'D')


if __name__ == '__main__':
    main()
