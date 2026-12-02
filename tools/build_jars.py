import sys, zipfile, re
sys.path.insert(0, '/tmp/claude-0/-home-claude/244a3711-0aeb-5745-912d-f0962d86b397/scratchpad/tools')
from classpatch import *
from patch_tess import patch as tess_insert

GRS = '(Ljava/lang/String;)Ljava/io/InputStream;'
RENAMES = [
    (r'java/awt/FileDialog(?![A-Za-z0-9_$])', 'web/FileDialog'),
    (r'javax/swing/JFileChooser(?![A-Za-z0-9_$])', 'web/JFileChooser'),
    (r'javax/swing/filechooser/FileNameExtensionFilter(?![A-Za-z0-9_$])', 'web/ExtFilter'),
    (r'javax/swing/filechooser/FileFilter(?![A-Za-z0-9_$])', 'web/ExtFilter'),
    (r'paulscode/sound/SoundSystem(?![A-Za-z0-9_$])', 'web/SoundSystem'),
]
SAVE_CLASSES = {'net/minecraft/client/b/t.class', 'net/minecraft/client/c/o.class'}

def build(src, dst, tess_class=None, log=print, lvl=None):
    zin = zipfile.ZipFile(src); zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    stats = {'res': 0, 'out': 0, 'ren': 0}
    for it in zin.infolist():
        n = it.filename
        if n.startswith('META-INF/') and n.split('.')[-1] in ('SF', 'DSA', 'RSA'): continue
        data = zin.read(n)
        if n == 'META-INF/MANIFEST.MF':
            data = b'Manifest-Version: 1.0\r\nCreated-By: web adaptation (signatures removed)\r\n\r\n'
        elif n.startswith('net/minecraft/') and n.endswith('.class'):
            if n == tess_class:   # Tesselator: contador j nunca zerava
                data = tess_insert(data, 'b', '()V', 15, bytes([0x2a, 0x06, 0xb5, 0x00, 0x18])); stats['tess'] = 1
            if lvl and n == 'net/minecraft/client/d.class':
                # anti-hospedagem: d.d (Level) so era atribuido se documentBase = minecraft.net -> NPE. Atribui sempre, no inicio.
                data = tess_insert(data, 'a', lvl[0], 0, bytes([0x2a, 0x2b, 0xb5, lvl[1] >> 8, lvl[1] & 255])); stats['lvl'] = 1
            c = CF(data); changed = False
            olds = c.find_methodref('java/lang/Class', 'getResourceAsStream', GRS)
            if olds:
                new = c.add_methodref('web/Res', 'open', '(Ljava/lang/Class;' + GRS[1:])
                k = c.edit_code(lambda code: replace_invokevirtual(code, set(olds), new))
                assert k, n; stats['res'] += k; changed = True; log('  getResourceAsStream x%d  %s' % (k, n))
            if n in SAVE_CLASSES:
                ci = c.find_class('java/io/FileOutputStream')
                inits = set(c.find_methodref('java/io/FileOutputStream', '<init>', '(Ljava/io/File;)V'))
                new = c.add_methodref('web/Res', 'out', '(Ljava/io/File;)Ljava/io/FileOutputStream;')
                k = c.edit_code(lambda code: replace_new_init(code, ci, inits, new))
                assert k == 1, (n, k); stats['out'] += k; changed = True; log('  new FileOutputStream -> Res.out  %s' % n)
            for pat, rep in RENAMES:
                k = c.rename(pat, rep)
                if k: stats['ren'] += k; changed = True; log('  rename %s -> %s (%d utf8)  %s' % (pat.split('(')[0], rep, k, n))
            if changed: data = c.dump()
        zout.writestr(it, data)
    zout.close(); return stats

if __name__ == '__main__':
    A = '/mnt/user-data/attachments/244a3711-0aeb-5745-912d-f0962d86b397/'
    O = '/tmp/claude-0/-home-claude/244a3711-0aeb-5745-912d-f0962d86b397/scratchpad/built/'
    import os; os.makedirs(O, exist_ok=True)
    for name, src, tess, lv in (('minecraft-in-20100128-2304.jar', A + '4b768ed8-in-20100128-2304.jar', 'net/minecraft/client/a/c.class', ('(Lnet/minecraft/a/a/f;)V', 166)),
                            ('minecraft-in-20100223.jar', A + 'f41ff4d6-in-20100223.jar', None, ('(Lnet/minecraft/a/a/g;)V', 194))):
        print('==', name); print(build(src, O + name, tess, lvl=lv))
