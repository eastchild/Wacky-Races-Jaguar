"""Minimal JagMCP (v0.1.7) MCP-stdio client. import jag; e=jag.Emu(rom); e.call('emu_run_frames',count=10)"""
import json, subprocess, os, base64

EXE = os.environ.get('JAGEXE', r'D:\source_codes\JagMCP-v0.1.7-windows-x64\jagmcp-cli.exe')
BIOS = r'D:\source_codes\convert_room\Wacky Races\tools\jagroms\jaguar\jagboot.rom'


class Emu:
    def __init__(self, rom=None, bios=BIOS):
        self.p = subprocess.Popen([EXE, '--mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.n = 0
        self.rpc('initialize', protocolVersion='2024-11-05', capabilities={},
                 clientInfo={'name': 'c', 'version': '1'})
        self.p.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}) + '\n')
        if rom:
            self.call('emu_load', args=['--m68k', '--bios', bios, '--cart', rom])

    def rpc(self, method, **params):
        self.n += 1
        self.p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params}) + '\n')
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError('jagmcp died')
            j = json.loads(line)
            if j.get('id') == self.n:
                if 'error' in j:
                    raise RuntimeError(j['error'])
                return j['result']

    def call(self, tool, **args):
        r = self.rpc('tools/call', name=tool, arguments=args)
        if r.get('isError'):
            raise RuntimeError(r)
        if 'structuredContent' in r:
            return r['structuredContent']
        for c in r.get('content', []):
            if c['type'] == 'text':
                try:
                    return json.loads(c['text'])
                except ValueError:
                    return c['text']
        return r

    def read(self, addr, size):
        out = b''
        while size > 0:
            n = min(size, 0x10000)
            r = self.call('memory_read', address=addr, size=n)
            out += bytes.fromhex(r['data_hex'])
            addr += n
            size -= n
        return out

    def shot(self, path):
        return self.call('video_screenshot', path=path)

    def close(self):
        self.p.stdin.close()
        self.p.wait(10)
