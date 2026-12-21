"""0x7B1520 CVidMosaic::BltMos8To16 -- differential emu case.

thiscall, 5 stack args (uint* pDest, int pitch, int res(CResMosaic*),
const CRect& rRect, uint flags), returns 1, ret 0x14.  Evidence
docs/evidence/7B1520.md.

Body: width = rRect[2]-rRect[0], rows = rRect[3]-rRect[1]; width==0
skips everything (still `return 1`, no calls).  Otherwise:
res->GetTilePalette(res) (ecx = this->pRes), m_cPalette.SetPalette(pal,
0x100, word-static<<16) (receiver = this+4, the embedded CVidPalette;
the pushed dword's upper half is the caller's stale ecx), m_cPalette.
Realize(&static16, 0x10, flags|0x400000, &m_paletteAffects, 0xff)
(receiver = this+4), res->GetTileData(res, (uchar)m_bDoubleSize) (ecx =
this->pRes) -> byte* tile.  Copy loop per row: dest row stride = pitch
- width*2 (+2 per pixel); the exe copies 1, 2 or 4 pixels at a time by
width's low bits, ours one at a time (same pixels) -> the destination
write-lane granularity differs but final bytes agree, so the expected
verdict is EQUAL(state).

Stub plan: all four callees stubbed; the stubs never deref receivers
or args.  Realize's arg0 is each side's own 16bpp temp-palette static
(exe pushes the literal 0x9064f8; ours its own) -> that lane is masked
and the palette is materialized THROUGH the pointer the body itself
pushed (rets_writes slot 0, 8 dwords = 16 palette entries), so both
sides read identical pixels.  GetTileData's returned tile bytes are
planted strictly below 0x20 so every palette index stays inside the 32
bytes Realize's writes filled -- reads past them would hit exe image
bytes vs ours .bss and diverge for reasons outside this function.

Member offsets this+4/+0x28/+0xa4/+0xb0 are asserted against ours'
layout (m_cPalette / m_paletteAffects / pRes / m_bDoubleSize).

Sets cover: 4-pixel-chunk path, 2-pixel path (width 2), 1-pixel path
(width 1, m_bDoubleSize varied), odd width (1+4-chunk path), rows=3,
pitch larger than the row (stride arithmetic), width==0 (no calls).
Expected EQUAL(state) on every set.
"""

import struct
from pathlib import Path

EXE_GETTILEPAL = 0x780530
EXE_SETPAL = 0x7BF390
EXE_REALIZE = 0x7BF150
EXE_GETTILEDATA = 0x7803A0
EXE_OFF_PRES = 0xA4
EXE_OFF_DBL = 0xB0

CASE = {
    'name': 'CVidMosaic::BltMos8To16',
    'short': 'c7b1520',
    'exe': 0x7B1520,
    'ours': ('map', '?BltMos8To16@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gettilepal_orig': EXE_GETTILEPAL,
        'gettilepal_ours': ('map',
                            '?GetTilePalette@CResMosaic@@QAEPAURGBQUAD@@I@Z'),
        'setpal_orig': EXE_SETPAL,
        'setpal_ours': ('map',
                        '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'realize_orig': EXE_REALIZE,
        'realize_ours': ('map',
                         '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_'
                         'PALETTEAFFECT@@I@Z'),
        'gettiledata_orig': EXE_GETTILEDATA,
        'gettiledata_ours': ('map', '?GetTileData@CResMosaic@@QAEPAEIH@Z'),
    },
}

_BASE = dict(w=8, rows=2, pitch=64, flags=0, dbl=7)

SETS = {
    'base':    dict(_BASE),
    'w2':      dict(_BASE, w=2),
    'w1-dbl':  dict(_BASE, w=1, rows=1, dbl=5),
    'w5':      dict(_BASE, w=5, rows=1),
    'w6':      dict(_BASE, w=6),
    'rows3':   dict(_BASE, rows=3),
    'pitch':   dict(_BASE, pitch=128),
    'w0':      dict(_BASE, w=0),
}

_OFFS = {}


def _offs(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets(pdb, 'CVidMosaic')
        off = {'pres': o['pRes'][0], 'dbl': o['m_bDoubleSize'][0]}
        # exe call sites read these exact slots (esi+0xa4 / esi+0xb0)
        assert off['pres'] == EXE_OFF_PRES, off
        assert off['dbl'] == EXE_OFF_DBL, off
    else:
        off = {'pres': EXE_OFF_PRES, 'dbl': EXE_OFF_DBL}
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    off = _offs(side, pe)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    dest = blk_alloc(0x200)
    rect = blk_alloc(0x10)
    resblk = blk_alloc(8)
    palblk = blk_alloc(0x400)
    datablk = blk_alloc(0x20)
    pc = blk_alloc(4)
    fc = blk_alloc(4)
    rc = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pDest', dest, 4, 'ref'),
                 ('pitch', pc, 4, 'val'),
                 ('res', rc, 4, 'val'),
                 ('rRect', rect, 0x10, 'ref'),
                 ('flags', fc, 4, 'val')])
    m.set_arg('pitch', 0, pack('<i', inp['pitch']))
    m.set_arg('res', 0, pack('<I', resblk))
    m.set_arg('rRect', 0, pack('<4i', 0, 0, inp['w'], inp['rows']))
    m.set_arg('flags', 0, pack('<I', inp['flags']))
    m.uc.mem_write(this + off['pres'], pack('<I', resblk))
    m.uc.mem_write(this + off['dbl'], pack('<I', inp['dbl']))
    # tile bytes strictly < 0x20: every palette index stays inside the
    # 32 bytes the Realize stub writes (see docstring)
    m.uc.mem_write(datablk, bytes((i & 0x1F) for i in range(0x20)))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    stub('CResMosaic::GetTilePalette', addrs['gettilepal_' + side],
         'thiscall', 1, 4, default={'ret': palblk})
    # 3rd param is USHORT (G): VC6 pushes it as a dword whose upper half is
    # stale ECX (the `mov cx, word ptr [static]` idiom), so compare at the
    # declared 16-bit width (machine._rec_args ABI rule)
    stub('CVidPalette::SetPalette', addrs['setpal_' + side],
         'thiscall', 3, 12, arg_masks=[None, None, None, 0xFFFF])
    # arg0 is each side's own static (per-side image address -> mask);
    # masks index raw with 0 = `this`.  The write goes through the pushed
    # pointer: 8 dwords = the 16 palette entries the loop reads
    stub('CVidPalette::Realize', addrs['realize_' + side], 'thiscall',
         5, 20, arg_masks=[0, 0, None, None, None],
         rets_writes=[[(0, [0x22221111, 0x44443333, 0x66665555,
                             0x88887777, 0xAAAA9999, 0xCCCCBBBB,
                             0xEEEEDDDD, 0x1F1F0000])]])
    stub('CResMosaic::GetTileData', addrs['gettiledata_' + side],
         'thiscall', 2, 8, default={'ret': datablk})
    return m
