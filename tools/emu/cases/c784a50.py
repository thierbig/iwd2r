"""0x784A50 CDimm::CompressDirectory(sTempDir, sSaveDir): packs every file of
the folder except the save itself, the GAM, the pictures and the two world
maps into ICEWIND2.SAV and deletes them.  Any failure removes the save and
keeps the files."""
import struct

import gfx_model as gm
import lib_model

STUBS = {'Compress': (0x780AD0, '?Compress@CUtil@@SAHPAEPAIPBEIH@Z', 'cdecl', 5)}
CASE = gm.case(0x784A50, '?CompressDirectory@CDimm@@QAEHABVCString@@0@Z', 'CDimm::CompressDirectory', 'u32', STUBS)
CASE['extra'].update(lib_model.extra('cstring', 'crt', 'cfile', 'cfile_static', 'win32', 'mem', 'alias'))
F = {'T\\AR1000.ARE': b'area' * 50, 'T\\ICEWIND2.GAM': b'g', 'T\\Portrt0.bmp': b'b', 'T\\icewind2.sav': b's',
     'T\\WorldMap.wmp': b'w', 'T\\EXPMAP.WMP': b'e', 'T\\expmap.wmpx': b'e2', 'T\\ICEWIND2.GAMX': b'g2', 'T\\x.sto': b'sto'}
_B = dict(files=F, alias={'hd0:temp\\': 'T\\'}, rc=(), dirs=(), name=b'hd0:temp\\')
SETS = {'folder': {}, 'no-alias': dict(name=b'T\\', alias={}), 'nothing': dict(files={}),
        'two-sizes': dict(files={'T\\a.are': b'a' * 70000, 'T\\b.are': b'b' * 200, 'T\\c.are': b'c' * 80000}),
        # huge: the draft had a 1100000-byte file, but malloc's scratch bump
        # shares [HEAP+0x1000, HEAP+0x36000) with the case OBJECTS arena, so
        # pSrc+pDest (~2x the size) must fit in ~208 KB.  90000 still forces
        # the grow arm (> 65536: nMaxSrcSize jumps straight to the file size,
        # one allocation pair, no realloc) that the set exists to pin.
        'huge': dict(files={'T\\a.are': b'a' * 90000}), 'compress-fails': dict(rc=(0, 5)),
        'cannot-write': dict(deny=('t\\icewind2.sav',)), 'subfolder': dict(dirs=('T\\sub', 'T\\..')),
        'only-kept': dict(files={'T\\ICEWIND2.GAM': b'g'})}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS, crt=False)
    dimm = gm.CHITIN + g.off('CChitin', 'cDimm')
    rc = list(inp['rc'])

    def compress(dst, plen, src, n, level):
        room = g.read(plen, 'I')[0]
        data = b'packed%d' % n
        g.write(plen, 'I', len(data))
        g.m.uc.mem_write(dst, data)
        return (rc.pop(0) if rc else 0), [room, bytes(g.m.uc.mem_read(src, min(n, 40))), n, level]
    g.on('Compress', compress)
    m = g.start([g.string(inp['name']), g.string(b'save')], this=dimm)
    lib = lib_model.Lib(m, side, addrs, files=inp['files'], alias=inp['alias'], dirs=inp['dirs'],
                        deny=inp.get('deny', ()))
    m.at_end.append(lambda: ['files', dict(lib.files)])
    return m
