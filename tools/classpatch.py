"""Pequeno editor de .class (constant pool + bytecode de mesmo tamanho). Sem dependencias."""
import re, struct

OPLEN = {}
for op in range(256): OPLEN[op] = 1
for op in (0x10, 0x12, 0x15, 0x16, 0x17, 0x18, 0x19, 0x36, 0x37, 0x38, 0x39, 0x3a, 0xa9, 0xbc): OPLEN[op] = 2
for op in (0x11, 0x13, 0x14, 0x84, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xbb, 0xbd, 0xc0, 0xc1, 0xc6, 0xc7): OPLEN[op] = 3
for op in range(0x99, 0xa9): OPLEN[op] = 3
OPLEN[0xc5] = 4; OPLEN[0xb9] = 5; OPLEN[0xba] = 5; OPLEN[0xc8] = 5; OPLEN[0xc9] = 5

def insns(code):
    """gera (pc, opcode, tamanho)"""
    pc = 0
    while pc < len(code):
        op = code[pc]
        if op == 0xaa:  # tableswitch
            p = (pc + 4) & ~3
            lo, hi = struct.unpack('>ii', code[p+4:p+12]); n = p + 12 + 4 * (hi - lo + 1) - pc
        elif op == 0xab:  # lookupswitch
            p = (pc + 4) & ~3
            npairs = struct.unpack('>i', code[p+4:p+8])[0]; n = p + 8 + 8 * npairs - pc
        elif op == 0xc4:  # wide
            n = 6 if code[pc+1] == 0x84 else 4
        else:
            n = OPLEN[op]
        yield pc, op, n
        pc += n

class CF:
    def __init__(self, data):
        self.magic_ver = data[:8]
        n = struct.unpack('>H', data[8:10])[0]
        pos = 10; self.cp = [None] * n; i = 1
        while i < n:
            t = data[pos]
            if t == 1:
                l = struct.unpack('>H', data[pos+1:pos+3])[0]
                self.cp[i] = [1, data[pos+3:pos+3+l].decode('utf8')]; pos += 3 + l
            elif t in (3, 4): self.cp[i] = [t, data[pos+1:pos+5]]; pos += 5
            elif t in (5, 6): self.cp[i] = [t, data[pos+1:pos+9]]; pos += 9; i += 1
            elif t in (7, 8, 16, 19, 20): self.cp[i] = [t, struct.unpack('>H', data[pos+1:pos+3])[0]]; pos += 3
            elif t in (9, 10, 11, 12, 17, 18): self.cp[i] = [t, struct.unpack('>HH', data[pos+1:pos+5])]; pos += 5
            elif t == 15: self.cp[i] = [t, data[pos+1:pos+4]]; pos += 4
            else: raise Exception('cp tag %d' % t)
            i += 1
        self.tail = data[pos:]  # access .. members .. attributes (nao mexemos fora do Code)

    def dump(self):
        out = bytearray(self.magic_ver) + struct.pack('>H', len(self.cp))
        for e in self.cp[1:]:
            if e is None: continue  # segunda metade de long/double
            t = e[0]
            if t == 1:
                b = e[1].encode('utf8'); out += bytes([1]) + struct.pack('>H', len(b)) + b
            elif t in (3, 4, 5, 6, 15): out += bytes([t]) + e[1]
            elif t in (7, 8, 16, 19, 20): out += bytes([t]) + struct.pack('>H', e[1])
            else: out += bytes([t]) + struct.pack('>HH', *e[1])
        return bytes(out) + self.tail

    def utf(self, i): return self.cp[i][1]
    def cls_name(self, i): return self.utf(self.cp[i][1])

    def find_methodref(self, cls, name, desc):
        r = []
        for i, e in enumerate(self.cp):
            if e and e[0] in (10, 11):
                ci, nti = e[1]
                if self.cls_name(ci) == cls:
                    n, d = self.cp[nti][1]
                    if self.utf(n) == name and self.utf(d) == desc: r.append(i)
        return r

    def find_class(self, name):
        for i, e in enumerate(self.cp):
            if e and e[0] == 7 and self.utf(e[1]) == name: return i
        return None

    def _add(self, e):
        self.cp.append(e); return len(self.cp) - 1

    def add_methodref(self, cls, name, desc):
        u = lambda s: self._add([1, s])
        c = self._add([7, u(cls)])
        nt = self._add([12, (u(name), u(desc))])
        return self._add([10, (c, nt)])

    def rename(self, pattern, repl):
        n = 0
        rx = re.compile(pattern)
        for e in self.cp:
            if e and e[0] == 1:
                s = rx.sub(repl, e[1])
                if s != e[1]: e[1] = s; n += 1
        return n

    def edit_code(self, fn):
        """fn(code: bytearray) -> n alteracoes (mesmo tamanho). Percorre todos os metodos."""
        data = self.tail
        pos = 6
        ni = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2 + 2 * ni
        buf = bytearray(data); total = 0
        for _ in range(2):  # fields, methods
            cnt = struct.unpack('>H', buf[pos:pos+2])[0]; pos += 2
            for _ in range(cnt):
                ac = struct.unpack('>H', buf[pos+6:pos+8])[0]; pos += 8
                for _ in range(ac):
                    an = self.utf(struct.unpack('>H', buf[pos:pos+2])[0])
                    ln = struct.unpack('>I', buf[pos+2:pos+6])[0]
                    if an == 'Code':
                        clen = struct.unpack('>I', buf[pos+6+4:pos+6+8])[0]
                        s = pos + 6 + 8
                        code = bytearray(buf[s:s+clen])
                        k = fn(code)
                        if k: buf[s:s+clen] = code; total += k
                    pos += 6 + ln
        self.tail = bytes(buf)
        return total

def replace_invokevirtual(code, olds, new):
    k = 0
    for pc, op, n in insns(bytes(code)):
        if op == 0xb6 and struct.unpack('>H', code[pc+1:pc+3])[0] in olds:
            code[pc] = 0xb8; code[pc+1:pc+3] = struct.pack('>H', new); k += 1
    return k

def replace_new_init(code, cls_idx, init_idxs, static_idx):
    """new C; dup; <args>; invokespecial C.<init>  ->  nop x4; <args>; invokestatic f(args)"""
    k = 0; pend = []
    for pc, op, n in insns(bytes(code)):
        if op == 0xbb and struct.unpack('>H', code[pc+1:pc+3])[0] == cls_idx and code[pc+3] == 0x59:
            pend.append(pc)
        elif op == 0xb7 and pend and struct.unpack('>H', code[pc+1:pc+3])[0] in init_idxs:
            p = pend.pop()
            code[p:p+4] = b'\x00\x00\x00\x00'
            code[pc] = 0xb8; code[pc+1:pc+3] = struct.pack('>H', static_idx); k += 1
    return k
