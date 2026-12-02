import struct, sys, zipfile

def parse(data):
    pos = 8
    n = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2
    cp = [None]*n
    i = 1
    while i < n:
        t = data[pos]
        if t == 1:
            l = struct.unpack('>H', data[pos+1:pos+3])[0]
            cp[i] = ('utf8', data[pos+3:pos+3+l].decode('utf8', 'replace')); pos += 3+l
        elif t in (3,4): cp[i] = ('n',); pos += 5
        elif t in (5,6): cp[i] = ('n',); pos += 9; i += 1
        elif t in (7,8,16,19,20): cp[i] = ('r', struct.unpack('>H', data[pos+1:pos+3])[0]); pos += 3
        elif t in (9,10,11,12,17,18): cp[i] = ('r2',); pos += 5
        elif t == 15: pos += 4
        else: raise Exception('cp tag %d' % t)
        i += 1
    return cp, pos

def patch(data, mname, mdesc, at_pc, ins):
    cp, pos = parse(data)
    u = lambda i: cp[i][1]
    pos += 6                       # access, this, super
    ni = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2 + 2*ni
    def skip_members(pos):
        cnt = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2
        for _ in range(cnt):
            ac = struct.unpack('>H', data[pos+6:pos+8])[0]; pos += 8
            for _ in range(ac):
                ln = struct.unpack('>I', data[pos+2:pos+6])[0]; pos += 6+ln
        return pos
    pos = skip_members(pos)        # fields
    mcount = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2
    for _ in range(mcount):
        mstart = pos
        name = u(struct.unpack('>H', data[pos+2:pos+4])[0]); desc = u(struct.unpack('>H', data[pos+4:pos+6])[0])
        ac = struct.unpack('>H', data[pos+6:pos+8])[0]; pos += 8
        for _ in range(ac):
            an = u(struct.unpack('>H', data[pos:pos+2])[0])
            ln = struct.unpack('>I', data[pos+2:pos+6])[0]
            if name == mname and desc == mdesc and an == 'Code':
                body = bytearray(data[pos+6:pos+6+ln])
                ms, ml, clen = struct.unpack('>HHI', body[:8])
                code = bytes(body[8:8+clen]); p = 8+clen
                exc = struct.unpack('>H', body[p:p+2])[0]
                eb = bytearray(body[p+2:p+2+8*exc])
                for k in range(exc):
                    o = 8*k
                    st, en, hd = struct.unpack('>HHH', eb[o:o+6])
                    if st > at_pc: st += len(ins)
                    if en > at_pc: en += len(ins)
                    if hd > at_pc: hd += len(ins)
                    eb[o:o+6] = struct.pack('>HHH', st, en, hd)
                body[p+2:p+2+8*exc] = eb
                p += 2 + 8*exc
                subs = struct.unpack('>H', body[p:p+2])[0]; sp = p+2
                newsubs = bytearray()
                for _ in range(subs):
                    sn = u(struct.unpack('>H', body[sp:sp+2])[0]); sl = struct.unpack('>I', body[sp+2:sp+6])[0]
                    sb = bytearray(body[sp+6:sp+6+sl])
                    if sn in ('LineNumberTable',):
                        c = struct.unpack('>H', sb[:2])[0]
                        for k in range(c):
                            o = 2+4*k; spc = struct.unpack('>H', sb[o:o+2])[0]
                            if spc > at_pc: sb[o:o+2] = struct.pack('>H', spc+len(ins))
                    elif sn == 'LocalVariableTable':
                        c = struct.unpack('>H', sb[:2])[0]
                        for k in range(c):
                            o = 2+10*k; spc, ln2 = struct.unpack('>HH', sb[o:o+4])
                            if spc > at_pc: spc += len(ins)
                            elif spc + ln2 > at_pc: ln2 += len(ins)
                            sb[o:o+4] = struct.pack('>HH', spc, ln2)
                    else:
                        assert sn not in ('StackMapTable',), 'stackmap not handled'
                    newsubs += body[sp:sp+2] + struct.pack('>I', sl) + sb
                    sp += 6+sl
                newcode = code[:at_pc] + ins + code[at_pc:]
                nb = struct.pack('>HHI', ms, ml, len(newcode)) + newcode + body[8+clen:p] + struct.pack('>H', subs) + bytes(newsubs)
                return data[:pos+2] + struct.pack('>I', len(nb)) + nb + data[pos+6+ln:]
            pos += 6+ln
    raise Exception('method not found')

if __name__ == '__main__':
    src, dst, cls = sys.argv[1:4]
    zin = zipfile.ZipFile(src)
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        n = it.filename
        if n.startswith('META-INF/') and (n.endswith('.SF') or n.endswith('.DSA') or n.endswith('.RSA')): continue
        data = zin.read(n)
        if n == 'META-INF/MANIFEST.MF':
            data = b'Manifest-Version: 1.0\r\nCreated-By: patched (tesselator fix)\r\n\r\n'
        if n == cls:
            # insert at pc 15 of b()V :  aload_0; iconst_3; putfield #24 (field j:I)
            data = patch(data, 'b', '()V', 15, bytes([0x2a, 0x06, 0xb5, 0x00, 0x18]))
        zout.writestr(it, data)
    zout.close()
