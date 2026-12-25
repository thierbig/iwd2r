"""0x79E9F0 CVidInf::SaveScreen(): writes the front surface to the next free
name in the screenshot folder, making the folder first."""
import struct

import gfx_model as gm
import lib_model

SC = ('stdcall', 'cdecl')
STUBS = {'MakeDir': (('iat', 0x847118), '?CreateDirectoryA@@YAHPBDPAX@Z', SC, 2),
         'Prefix': (None, '?GetScreenShotFilePrefix@CBaldurChitin@@UAEXAAVCString@@@Z', 'thiscall', 1),
         'Print': (0x79EC20, '?PrintSurfaceToBmp@CVidInf@@UAEEAAPAEHABVCRect@@AAHF@Z', 'thiscall', 5)}
CASE = gm.case(0x79E9F0, '?SaveScreen@CVidInf@@UAEEXZ', 'CVidInf::SaveScreen', 'u8', STUBS,
               data={'vt_ours': (None, '??_7CBaldurChitin@@6B@'), 'dir': (0x8FB95C, '?SCREEN_SHOT_DIR_NAME@CVidMode@@2VCString@@B'),
                     'ext': (0x8FB964, '?SCREEN_SHOT_EXTENSION@CVidMode@@2VCString@@B')})
CASE['extra'].update(lib_model.extra('cstring', 'cfile', 'win32', 'mem'))
_B = dict(dirs=('\\ScrnShot',), files=(), make=1, image=1, ok=1, n=0, deny=())
SETS = {'first': {}, 'taken': dict(files=('ScrnShot\\Baldr000.bmp', 'ScrnShot\\Baldr001.bmp')), 'later': dict(n=999),
        'makes-folder': dict(dirs=()), 'cannot-make': dict(dirs=(), make=0), 'print-fails': dict(ok=0),
        'print-fails-empty': dict(ok=0, image=0), 'no-image': dict(image=0), 'no-open': dict(deny=('scrnshot\\baldr000.bmp',))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS, crt=False)

    def show(this, pdata, surf, r, psize, scale):
        data = 0
        if inp['image']:
            data = m._bump(16)
            lib.blocks[data] = 'image'
            m.uc.mem_write(data, b'BM the picture..')
        g.write(pdata, 'I', data)
        g.write(psize, 'I', 14)
        return inp['ok'], [this == gm.MODE, surf, g.rd_rect(r), scale & 0xFFFF]
    g.on('MakeDir', lambda p, a: (inp['make'], [lib.chars(p), a]))
    g.on('Prefix', lambda this, s: (lib.put(s, b'Baldr') or 0, ['prefix']))
    g.on('Print', show)
    m = g.start([], this=gm.MODE)
    lib = lib_model.Lib(m, side, addrs, files={f: b'' for f in inp['files']}, dirs=[d.lstrip('\\') for d in inp['dirs']],
                        deny=inp['deny'])
    lib._matches = lambda pat, real=lib._matches: (
        [(b'ScrnShot', 0x10)] if pat == b'ScrnShot' and inp['dirs'] else real(pat) if b'\\' in pat else [])
    g.write(g.a('dir'), 'I', lib.new_chars(b'ScrnShot'))
    g.write(g.a('ext'), 'I', lib.new_chars(b'bmp'))
    g.write(gm.MODE + g.off('CVidMode', 'm_nPrintFile'), 'I', inp['n'])
    if side == 'orig':
        vt = g.blob(b'')
        g.write(vt + 0x44, 'I', g._model('Prefix', 'thiscall', 1, g.on_Prefix))
        g.write(gm.CHITIN, 'I', vt)
    else:
        g.write(gm.CHITIN, 'I', g.a('vt_ours'))
    m.at_end.append(lambda: ['files', dict(lib.files), g.read(gm.MODE + g.off('CVidMode', 'm_nPrintFile'), 'I')[0]])
    return m
