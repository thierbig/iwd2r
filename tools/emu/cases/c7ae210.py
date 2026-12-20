"""0x7AE210 CVidCell::RealizePalette(DWORD dwFlags)
-- conditional m_cPalette reload from pRes, then unconditional Realize.

exe (0x7AE210): `mov eax,[esi+0xcc]` / `test` / `jne 0x7ae25e`
(0x7AE213-0x7AE21B) gates on !m_bPaletteChanged.  Reload arm:
pRes NULL check `mov eax,[esi+0xa8]` / `test` / `jne 0x7ae240`
(0x7AE21D-0x7AE225), NULL falls into UtilAssert 0x780C00 with
__LINE__ 0x601 (=1537, ChVidImage.cpp) / __FILE__ 0x8afc08 /
expression 0x8bac90 / NULL (0x7AE227-0x7AE238, cdecl 4 args, add
esp,0x10).  Live arm reads pRes->m_pPalette `mov edx,[ecx+0x6a]`
(0x7AE252), nType := word [0x85E848] (CVidPalette::TYPE_RESOURCE,
the exe .data word reads 0; ours' static const in
src/CVidPalette.cpp:15 is also 0 -- verified both, no mutation set)
(0x7AE246-0x7AE24C -- NOTE the 16-bit `mov ax` leaves eax's UPPER
16 bits dirty: they carry stale pRes bits from `mov eax,[esi+0xa8]`
0x7AE21D, so the exe pushes nType = (pRes & 0xFFFF0000) | word;
that upper half is runtime-address garbage in the real game and
ours' codegen pushes the static const zero-extended -- the stub
compares nType's LOW WORD only, see the SetPalette stub below),
and calls CVidPalette::SetPalette 0x7BF390 on
&this->m_cPalette (`lea ecx,[esi+8]` 0x7AE255) with (pPalette,
0x100, TYPE_RESOURCE) -- a trivial 3-store forwarder ret 0xc.
Then UNCONDITIONALLY (flag-gate join 0x7AE25E): dwFlags := [esp+8]
(0x7AE262), and CVidPalette::Realize 0x7BF150 (real body, ret 0x14
at 0x7BF188) on &m_cPalette with (rgbTempPal 0x9064F8, nBpp :=
zero-extended word [g_pChitin 0x8CF6D8 + 0x7EA] via xor edx,edx /
mov dx,word (0x7AE26B-0x7AE27D), dwFlags, &this->m_paletteAffects
`lea eax,[esi+0x2c]` 0x7AE262, 0xFF).  `pop esi` / `ret 4`
(0x7AE288-0x7AE289).  The function writes NO member state -- the
flag is read, never stored -- so the contract lives entirely in the
compared call sequences.

Both callees are stubbed name-matched on BOTH sides, compared:
SetPalette (arg 0 &m_cPalette unmasked -- the compare pins ours'
m_cPalette at this+8, like c7ae2b0), Realize (arg0 rgbTempPal is a
per-image static whose exe address 0x9064F8 differs from ours' --
masked; &m_cPalette, nBpp, dwFlags, &m_paletteAffects and 255 stay
fully compared, so the compare pins ours' m_paletteAffects offset
and the raw 16-bit nBpp / 32-bit dwFlags pass-through).  UtilAssert
is stubbed noreturn (ours' is __declspec(noreturn) per src/CUtil.h;
the exe's post-assert code is dead) with all four per-image string
args masked.

Offsets: exe flag 0xCC / pRes 0xA8 / pRes->m_pPalette 0x6A /
cVideo.m_nBpp 0x7EA pinned from the disassembly above; ours' are
resolved live (layout.our_offsets CVidCell m_bPaletteChanged /
pRes / m_paletteAffects, CResCell m_pPalette, layout.nested_offset
CChitin cVideo m_nBpp -- ours' CVidImage is a DIFFERENT class;
resolving from it silently seeds the wrong member, see c7ad3a0).

Sets cover: the plain reload (flag 0, live pRes, bpp 16 -- both
callees fire in order); raw pass-through (dwFlags 0x83, bpp 0x1234
through the zero-extend); flag preset 1 (SetPalette ABSENT from the
call seq, Realize still fires); flag preset 1 with NULL pRes (the
pRes deref arm is unreached, no assert, Realize only); and the
assert arm (flag 0 + NULL pRes -- UtilAssert noreturn terminates
both sides, terminated-compare EQUAL).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidCell::RealizePalette',
    'short': 'VidCell::RealizePal',
    'exe': 0x7AE210,
    'ours': ('map', '?RealizePalette@CVidCell@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'setp_orig': 0x7BF390,
        'setp_ours': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'realize_orig': 0x7BF150,
        'realize_ours': ('map',
                         '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

# exe CVidCell flag/pRes, CResCell m_pPalette, CChitin cVideo m_nBpp --
# pinned from the 0x7AE210 disassembly above
_EXE = dict(flag=0xCC, pres=0xA8, ppal=0x6A, bpp=0x7EA)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x80)
    pal = blk_alloc(0x400)
    chitin = BLK_LO + 0x2000
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('dwFlags', a1, 4, 'val')])
    m.uc.mem_write(a1, p('<I', inp['flags']))

    if side == 'orig':
        off = dict(_EXE)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        vc = layout.our_offsets(pdb, 'CVidCell')
        rc = layout.our_offsets(pdb, 'CResCell')
        off = dict(flag=vc['m_bPaletteChanged'][0],
                   pres=vc['pRes'][0],
                   ppal=rc['m_pPalette'][0],
                   bpp=layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')))

    if inp['pres']:
        m.uc.mem_write(this + off['pres'], p('<I', pres))
        # pRes->m_pPalette (exe [ecx+0x6a] 0x7AE252) -> palette block
        m.uc.mem_write(pres + off['ppal'], p('<I', pal))
    if inp['preset']:
        m.uc.mem_write(this + off['flag'], p('<I', 1))

    # g_pChitin -> fake chitin; cVideo.m_nBpp word read at chitin+bpp
    # (exe 0x7AE26B/0x7AE27D), zero-extended by xor edx,edx 0x7AE26F
    m.uc.mem_write(addrs['gpchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + off['bpp'], p('<H', inp['bpp']))

    m.add_stub({'name': 'CVidPalette::SetPalette', 'kind': 'code',
                'addr': addrs['setp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xC,
                # callee ret 0xc (0x7BF390 tail); arg 0 (&m_cPalette,
                # this+8) deliberately unmasked -- the call-seq arg
                # compare pins ours' m_cPalette offset.  nType is
                # masked to its LOW WORD: exe 0x7AE246 is a 16-bit
                # `mov ax, word [0x85E848]` leaving eax's upper 16
                # bits = stale pRes bits (0x7AE21D) -- runtime-address
                # garbage, not semantics; ours pushes the static const
                # zero-extended.  The low word is TYPE_RESOURCE = 0
                # on both sides.
                'arg_masks': [None, None, None, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidPalette::Realize', 'kind': 'code',
                'addr': addrs['realize_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                # callee ret 0x14 (0x7BF188).  arg0 rgbTempPal is a
                # per-image static whose exe address 0x9064F8 differs
                # from ours' -- masked; &m_cPalette, nBpp, dwFlags,
                # &m_paletteAffects and 255 stay fully compared
                'arg_masks': [None, 0, None, None, None, None],
                'default': {'ret': 0}})
    # assert arm: pRes NULL with !m_bPaletteChanged -- __LINE__ /
    # __FILE__ / expression strings are per-image addresses, mask all
    # four args; ours' UtilAssert is __declspec(noreturn) (src/CUtil.h)
    # and the exe's post-assert code is dead, so noreturn terminates
    # both sides at the call (terminated-compare EQUAL)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'func',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}, 'noreturn': True})
    return m


def _s(flags, bpp, pres=True, preset=False):
    return dict(flags=flags, bpp=bpp, pres=pres, preset=preset)


SETS = {
    'reload': _s(0, 16),
    'passthrough': _s(0x83, 0x1234),
    'nochange': _s(0, 24, pres=True, preset=True),
    'nochange_pnull': _s(0, 16, pres=False, preset=True),
    'assert_pnull': _s(0, 16, pres=False, preset=False),
}
