"""Minimal Neuro API server (stdlib websocket) to drive Virtual Jaguar's --neuro.
usage: vj_neuro.py PORT [script.json]   script = list of [action_name, {data}] sent in order,
each after the previous action's result. Logs every message to stdout."""
import base64, hashlib, json, socket, struct, sys

def recv_exact(c, n):
    b = b''
    while len(b) < n:
        d = c.recv(n - len(b))
        if not d: raise EOFError
        b += d
    return b

def recv_msg(c):
    while True:
        h = recv_exact(c, 2)
        op, n = h[0] & 15, h[1] & 127
        if n == 126: n = struct.unpack('>H', recv_exact(c, 2))[0]
        elif n == 127: n = struct.unpack('>Q', recv_exact(c, 8))[0]
        mask = recv_exact(c, 4) if h[1] & 128 else b'\0\0\0\0'
        p = bytes(x ^ mask[i & 3] for i, x in enumerate(recv_exact(c, n)))
        if op == 8: print('CLOSE', p, flush=True); raise EOFError
        if op == 9: send(c, p, 10); continue
        if op in (1, 2, 0): return p.decode()

def send(c, data, op=1):
    if isinstance(data, str): data = data.encode()
    n = len(data)
    h = bytes([0x80 | op]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack('>H', n) if n < 65536 else bytes([127]) + struct.pack('>Q', n))
    c.sendall(h + data)

def main():
    port = int(sys.argv[1])
    script = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else []
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', port)); s.listen(1)
    c, _ = s.accept()
    req = b''
    while b'\r\n\r\n' not in req: req += c.recv(4096)
    import time; T0=time.time(); print("REQ", time.time(), req, flush=True)
    key = [l.split(':', 1)[1].strip() for l in req.decode().split('\r\n') if l.lower().startswith('sec-websocket-key')][0]
    acc = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
    c.sendall(('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
               'sec-websocket-accept: %s\r\n\r\n' % acc).encode())
    step, registered = 0, False
    import os
    if os.environ.get('EAGER'): registered = True

    def next_action():
        nonlocal step
        if step >= len(script): return
        name, data = script[step]
        send(c, json.dumps({'command': 'action', 'data': {'id': str(step), 'name': name, 'data': json.dumps(data)}}))
        print('>>', step, name, data, flush=True)
        step += 1
    if registered: next_action()
    try:
        while True:
            m = recv_msg(c)
            print('<<', round(time.time()-T0,2), m[:3000], flush=True)
            j = json.loads(m)
            if j.get('command') == 'actions/register' and not registered:
                registered = True; next_action()
            elif j.get('command') == 'action/result':
                if not j['data']['success'] and 'queued' in j['data'].get('message', ''):
                    step -= 1; time.sleep(1)  # queue full (1535 frames max): resend later
                next_action()
    except EOFError:
        print('closed', time.time()-T0, flush=True)

main()
