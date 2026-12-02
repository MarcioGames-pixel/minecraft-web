import sys, struct, zipfile, os, glob
sys.path.insert(0, os.path.dirname(__file__))
from classpatch import *
from patch_tess import patch as ins_patch

GSDL = ('javax/sound/sampled/AudioSystem', 'getSourceDataLine', '(Ljavax/sound/sampled/AudioFormat;)Ljavax/sound/sampled/SourceDataLine;')

def retarget_static(c, old, new_cls, new_name):
    olds = c.find_methodref(*old)
    if not olds: return 0
    new = c.add_methodref(new_cls, new_name, old[2])
    def fn(code):
        k = 0
        for pc, op, n in insns(bytes(code)):
            if op == 0xb8 and struct.unpack('>H', code[pc+1:pc+3])[0] in olds:
                code[pc+1:pc+3] = struct.pack('>H', new); k += 1
        return k
    return c.edit_code(fn)

def add_ctor(c, super_cls, desc):
    """acrescenta  <init>(desc)  { aload_0; aload_1; invokespecial super.<init>(desc); return }"""
    sup = c.add_methodref(super_cls, '<init>', desc)
    u = lambda s: c._add([1, s])
    name, d, code_attr = u('<init>'), u(desc), u('Code')
    code = bytes([0x2a, 0x2b, 0xb7]) + struct.pack('>H', sup) + bytes([0xb1])
    attr = struct.pack('>HIHHI', code_attr, 12 + len(code), 2, 2, len(code)) + code + struct.pack('>HH', 0, 0)
    minfo = struct.pack('>HHHH', 1, name, d, 1) + attr
    data = bytearray(c.tail); pos = 6
    ni = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2 + 2*ni
    for sect in range(2):
        cnt = struct.unpack('>H', data[pos:pos+2])[0]; pos += 2
        if sect == 1:
            data[pos-2:pos] = struct.pack('>H', cnt + 1)
        for _ in range(cnt):
            ac = struct.unpack('>H', data[pos+6:pos+8])[0]; pos += 8
            for _ in range(ac):
                ln = struct.unpack('>I', data[pos+2:pos+6])[0]; pos += 6 + ln
        if sect == 1:
            data[pos:pos] = minfo
    c.tail = bytes(data)

def survival(mainc, modec):
    """mainc: bytes de l.class; modec: bytes de d/c.class -> (l novo, d/c novo). troca new d/a(l) por new d/c(l)"""
    m = CF(mainc)
    ca = m.find_class('com/mojang/minecraft/d/a')
    inits = set(m.find_methodref('com/mojang/minecraft/d/a', '<init>', '(Lcom/mojang/minecraft/l;)V'))
    newref = m.add_methodref('com/mojang/minecraft/d/c', '<init>', '(Lcom/mojang/minecraft/l;)V')
    newcls = m.cp[newref][1][0]
    def fn(code):
        k = 0
        for pc, op, n in insns(bytes(code)):
            if op == 0xbb and struct.unpack('>H', code[pc+1:pc+3])[0] == ca and code[pc+3] == 0x59:
                code[pc+1:pc+3] = struct.pack('>H', newcls); k += 1
            elif op == 0xb7 and struct.unpack('>H', code[pc+1:pc+3])[0] in inits:
                code[pc+1:pc+3] = struct.pack('>H', newref)
        return k
    assert m.edit_code(fn) == 1
    d = CF(modec)
    add_ctor(d, 'com/mojang/minecraft/d/b', '(Lcom/mojang/minecraft/l;)V')
    return m.dump(), d.dump()

def build(src, dst, tess, game, surv, web, snd, log=print):
    zin = zipfile.ZipFile(src); zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    names = set(zin.namelist())
    mainn = 'com/mojang/minecraft/%s.class' % game
    modec = None
    for it in zin.infolist():
        n = it.filename
        if n.startswith('META-INF/') and n.split('.')[-1] in ('SF', 'DSA', 'RSA'): continue
        data = zin.read(n)
        if n == 'META-INF/MANIFEST.MF':
            data = b'Manifest-Version: 1.0\r\nCreated-By: web adaptation (signatures removed)\r\n\r\n'
        elif n == tess:
            data = ins_patch(data, 'b', '()V', 19, bytes([0x2a, 0x06, 0xb5, 0x00, 0x16])); log('  tesselator ok')
        elif n.startswith('com/mojang/') and n.endswith('.class'):
            if surv and n == mainn:
                data, newd = survival(data, zin.read('com/mojang/minecraft/d/c.class')); modec = newd; log('  survival: l -> d/c')
            if surv and n == 'com/mojang/minecraft/d/c.class': continue
            c = CF(data)
            nd = 0
            tcp = set()
            for mn, md in (('setTcpNoDelay', '(Z)V'), ('setTrafficClass', '(I)V'), ('setKeepAlive', '(Z)V'), ('setReuseAddress', '(Z)V'), ('setSoTimeout', '(I)V')):
                tcp |= set(c.find_methodref('java/net/Socket', mn, md) or [])
            if tcp:
                def fnd(code):
                    k = 0
                    for pc, op, n_ in insns(bytes(code)):
                        if op == 0xb6 and struct.unpack('>H', code[pc+1:pc+3])[0] in tcp:
                            code[pc:pc+3] = bytes([0x57, 0x57, 0x00]); k += 1
                    return k
                nd = c.edit_code(fnd)
            if n == 'com/mojang/minecraft/MinecraftApplet.class':
                ew = set(c.find_methodref('java/lang/String', 'endsWith', '(Ljava/lang/String;)Z') or [])
                def fnh(code):
                    k = 0; prev = None; ins_l = list(insns(bytes(code)))
                    for i, (pc, op, n_) in enumerate(ins_l):
                        if op == 0x9a and i + 1 < len(ins_l) and ins_l[i+1][1] == 0xb1 and i > 0:
                            pp, pop_, _ = ins_l[i-1]
                            if pop_ == 0xb6 and struct.unpack('>H', code[pp+1:pp+3])[0] in ew and struct.unpack('>h', code[pc+1:pc+3])[0] == 4:
                                code[pc:pc+4] = bytes([0x57, 0xa7, 0x00, 0x03]); k += 1
                    return k
                nh = c.edit_code(fnh); log('  MinecraftApplet: trava minecraft.net removida x%d' % nh)
                if nh: nd += nh
            for gn, gd in (('gluBuild2DMipmaps', '(IIIIIILjava/nio/ByteBuffer;)I'), ('gluPickMatrix', '(FFFFLjava/nio/IntBuffer;)V')):
                gj = retarget_static(c, ('org/lwjgl/util/glu/GLU', gn, gd), 'com/mojang/minecraft/GluShim', gn)
                if gj: nd += gj; log('  %s: %s -> GluShim' % (n, gn))
            k = c.rename(r'^level\.dat$', '/files/level.dat')
            j = retarget_static(c, GSDL, 'com/mojang/minecraft/JsAudio', 'getSourceDataLine')
            if k or j or nd:
                data = c.dump(); log('  %s: level.dat x%d, audio x%d, tcpnodelay x%d' % (n, k, j, nd))
        zi = zipfile.ZipInfo(n, (2026, 11, 29, 12, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = it.external_attr
        zout.writestr(zi, data)
    if modec: zout.writestr('com/mojang/minecraft/d/c.class', modec)
    for f in glob.glob(web + '/com/mojang/minecraft/*.class'):
        zout.writestr('com/mojang/minecraft/' + os.path.basename(f), open(f, 'rb').read())
    for f in glob.glob(snd + '/*.raw'):
        zout.writestr('mcsnd/' + os.path.basename(f), open(f, 'rb').read())
    zout.close()

if __name__ == '__main__':
    A = '/mnt/user-data/attachments/244a3711-0aeb-5745-912d-f0962d86b397/'
    H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    O = H + '/built/'; os.makedirs(O, exist_ok=True)
    snd = H + '/c/v27/mcsnd'
    for out, id, tess, game, surv in (
        ('minecraft-c0.0.15a.jar', '6dbd385d-c0.0.15a-05311904', 'a', 'c', False),
        ('minecraft-c0.0.23a_01.jar', '912089bb-c0.0.23a_01', 'a', 'k', False),
        ('minecraft-c0.24_st_03.jar', '55170102-c0.24_st_03', 'a', 'k', False),
        ('minecraft-c0.25_05_st.jar', 'c5802a5b-c0.25_05_st', 'a', 'l', False),
        ('minecraft-c0.27_st.jar', 'acb48ef5-c0.27_st', 'a', 'l', False),
        ('minecraft-c0.28_01.jar', 'd602784e-c0.28_01', 'b', 'l', True),
        ('minecraft-c0.29_01.jar', 'f5e37ae4-c0.29_01', 'b', 'l', True)):
        print('==', out)
        import re
        web = H + ('/ty/c%s/out' % re.search(r'c0\.(\d\d)', out).group(1) if game == 'l' else '/lite/out')
        build(A + id + '.jar', O + out, 'com/mojang/minecraft/%s/c.class' % tess, game, surv, web, snd)
