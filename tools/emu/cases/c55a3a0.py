"""Differential emu case for exe 0x55A3A0 CWorldMap::sub_55A3A0.

Body (exe listing 0x55a3db..0x55a445): walk the live chitin chain
-- [0x8cf6dc] -> chitin, [chitin+0x1c54] -> game, cl = byte
[game+0x37e0] (visible-area index, 0x55a3e2), area = [game+ecx*4+0x37e2]
(0x55a3e7) -- then copy the area's 8-byte resref ([area+0x1f0],
[area+0x1f4] at 0x55a3ea/0x55a3f0) into a fresh CString sResArea via
CResRef::CopyToString 0x78a9f0 (call 0x55a404), make a by-value temp
with the CString copy ctor 0x7fc98f (call 0x55a415), forward to
CWorldMap::sub_55A450 0x55a450 (call 0x55a41c, callee pops its temp
arg, ret 4), destroy the local (dtor 0x7fcc1a, call 0x55a42f) and
return the result (eax -> esi -> eax, 0x55a431/0x55a443).  Ours
(src/CWorldMap.cpp // 0x55A3A0) is the same chain expressed through
g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_resRef (the
CInfGame offsets are pinned equal by static_asserts in src/CInfGame.h),
CopyToString, and an out-of-line call to ours' sub_55A450 (the exe
inlines GetVisibleArea's chain; ours calls it -- one-sided native reads
on ours, no stub fires on exe).

Fixture: the chitin chain is planted on BOTH sides, exe side at frozen
literals, ours side via layout-resolved offsets, so the chain walk
executes natively and identically.  Only slot idx of CInfGame::
m_gameAreas carries an area pointer (blk_alloc zero-fills the rest), so
a wrong index, stride or resref offset on ours derefs NULL/GARBAGE
reading [area+0x1f0] and the run ERRORs -- never a silent EQUAL: the
chain is verified by native execution + fault-freedom.  The forwarder's
CString boundary is split: CopyToString stays a no-op inline_ok stub on
both sides (exe's real CString machinery ends in unresolved IAT slots,
c559b40 precedent) -- the chain's output BYTES are not flowed into
sResArea; that link is the trusted boundary here.  The by-value temp
passed to sub_55A450 IS made real: the copy ctor is RECORDED on both
sides with the init_cstr action, which stores a case-planted CStringData
buffer (12-byte header {nRefs=1, nDataLength=strlen, alloc} + the set's
resref bytes, c55a450's plant shape) through ECX as the temp's m_pchData
-- nDataLength mirrors what the real CopyToString would have produced
(first-NUL strlen).  sub_55A450 then runs NATIVE on both sides (row
0x55A450/c55a450's stub suite): its gate (len<=3 / NUL in bytes 0..2),
the Mid mechanism stub (sret ret:'arg0' with the substring planted at an
identical per-side blk address, so the m_pchData handed to atoi compares
natively) and the recorded atoi (rets scripted from the parsed integer)
all execute, and the final 0/1/2 verdict is computed by each side's own
native compare arms and compared in the return lane.  The CString dtor
is inline_ok on both sides, which intercepts EVERY call site -- the
local's dtor in the forwarder AND the by-value param dtor inside native
sub_55A450 -- so no native CString teardown (and its unresolved-IAT free
arm) ever runs.  ours' default ctor is one-sided inline_ok (ours calls
it out of line; the exe inlines its empty-string static store).

Sets: ar2000/ar4500/ar6100 drive the three native compare arms
(<4000 -> 0, <6000 -> 1, else 2); short3 hits the len<=3 gate before
Mid/atoi ever fire; idx1 exercises the indexed stride form
[game+0x37e2+idx*4] (it pins stride fault-freedom, NOT decoy
discrimination -- with CopyToString a no-op, an unselected-area content
decoy would be unobservable).

Expected verdicts: all five sets EQUAL -- chain, recorded cctor lanes,
native gate/compare arms and return lane compare token-for-token.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: layout-resolved live.
EXE_GBC = 0x8CF6DC        # g_pBaldurChitin
EXE_OBJG_REL = 0x1C54     # CBaldurChitin::m_pObjectGame
EXE_VIS_REL = 0x37E0      # CInfGame::m_visibleArea (byte index)
EXE_GA_REL = 0x37E2       # CInfGame::m_gameAreas (dword/area)
EXE_RES_REL = 0x1F0       # CGameArea::m_resRef (8 bytes)

CASE = {
    'name': 'CWorldMap::sub_55A3A0',
    'short': 'CWorldMap-sub_55A3A0',
    'exe': 0x55A3A0,
    'ours': ('map', '?sub_55A3A0@CWorldMap@@QAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'ctos': 0x78A9F0,
        'ctos_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'cctor': 0x7FC98F,
        'cctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cdflt_ours': ('map', '??0CString@@QAE@XZ'),
        'cdtor': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'mid': 0x7FA93D, 'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        'atoi': 0x7E7B8E, 'atoi_ours': ('import', 'atoi'),
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def _mid_reaches(cmd):
    """sub_55A450's gate: real CopyToString yields first-NUL strlen, and
    bytes 0..2 must be non-NUL (exe 0x55a479-85)."""
    cmd8 = (cmd + '\x00' * 8)[:8]
    n = cmd8.index('\x00')
    return n > 3 and all(c != '\x00' for c in cmd8[:3])


def w32(uc, a, *dw):
    uc.mem_write(a, struct.pack('<%dI' % len(dw), *dw))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1D00)
    game = blk_alloc(0x4000)
    areas = [blk_alloc(0x200) for _ in range(2)]
    # temp's CStringData buffer + Mid's substring, identical per-side
    # blk addresses (12-byte header written below each pointer)
    cbuf = blk_alloc(0x20)
    reach = _mid_reaches(inp['cmd'])
    midp = blk_alloc(0x20) if reach else None
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    def plant(ptr, data):
        b = data.encode('latin-1')
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(b.rstrip(
            b'\x00')), 0x40))
        m.uc.mem_write(ptr, b)

    cmd8 = (inp['cmd'] + '\x00' * 8)[:8]
    plant(cbuf, cmd8)
    if midp is not None:
        plant(midp, inp['cmd'][2:])

    # -- plants: the chitin chain, both sides ------------------------------
    idx = inp.get('idx', 0)
    area = areas[idx]
    if side == 'orig':
        w32(m.uc, EXE_GBC, chitin)
        w32(m.uc, chitin + EXE_OBJG_REL, game)
        m.uc.mem_write(game + EXE_VIS_REL, bytes([idx]))
        w32(m.uc, game + EXE_GA_REL + 4 * idx, area)
        offs = {'obj': EXE_OBJG_REL, 'res': EXE_RES_REL}
    else:
        import layout
        offs = {'obj': layout.our_offsets(pdb, 'CBaldurChitin')
                ['m_pObjectGame'][0],
                'vis': layout.our_offsets(pdb, 'CInfGame')['m_visibleArea'][0],
                'ga': layout.our_offsets(pdb, 'CInfGame')['m_gameAreas'][0],
                'res': layout.our_offsets(pdb, 'CGameArea')['m_resRef'][0]}
        w32(m.uc, a('gbc'), chitin)
        w32(m.uc, chitin + offs['obj'], game)
        m.uc.mem_write(game + offs['vis'], bytes([idx]))
        w32(m.uc, game + offs['ga'] + 4 * idx, area)
    # only the selected area carries the resref (the other blk stays
    # zero-filled; its m_gameAreas slot is NULL either way)
    m.uc.mem_write(area + offs['res'], cmd8.encode('latin-1'))

    # -- stubs --------------------------------------------------------------
    # CopyToString: no-op inline_ok both sides -- exe's real body hits
    # unresolved IAT slots (c559b40 precedent).  The chain->sResArea
    # content link is the trusted boundary of this case.
    m.add_stub({'name': 'CResRef::CopyToString(CString&)', 'kind': 'code',
                'addr': a('ctos'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'inline_ok': True, 'default': {'ret': 0}})
    # CString copy ctor RECORDED with init_cstr: both sides' forwarders
    # call it out of line for the by-value temp; the action stores cbuf
    # (the planted CStringData) through ECX as the temp's m_pchData, so
    # native sub_55A450 reads real bytes.
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('cctor'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': 'init_cstr', 'val': cbuf,
                'rets': [0], 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': a('cdflt'), 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
    # dtor inline_ok intercepts every call site, including the by-value
    # param dtor INSIDE native sub_55A450 (whose free arm would hit an
    # unresolved IAT slot on exe).
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('cdtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 0}})
    # Mid(int): sret mechanism stub, c55a450 verbatim -- substring
    # planted at an identical per-side blk address, so the m_pchData the
    # caller hands to atoi compares natively.
    mid_spec = {'name': 'mid', 'kind': 'code', 'addr': a('mid'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'ret': 'arg0', 'arg_masks': [None, 0], 'inline_ok': True}
    if midp is not None:
        mid_spec['rets_writes'] = [[(0, [midp])]]
    else:
        mid_spec['default'] = {'ret': 0}
    m.add_stub(mid_spec)
    # CRT atoi: recorded, rets scripted from the parsed integer.
    m.add_stub({'name': 'atoi', 'addr': a('atoi'),
                'kind': 'code' if side == 'orig' else 'iat',
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'rets': [int(inp['cmd'][2:])], 'default': {'ret': 0}})
    return m


W = dict(cmd='AR4500')

SETS = {
    # ar2000: native gate passes, atoi 2000 < 4000 -> native verdict 0
    'ar2000': dict(W, cmd='AR2000'),
    # ar4500: 4000 <= 4500 < 6000 -> native verdict 1 (W)
    'ar4500': dict(W),
    # ar6100: >= 6000 -> native verdict 2
    'ar6100': dict(W, cmd='AR6100'),
    # short3: len<=3 gate fires before Mid/atoi are ever reached -> 0
    'short3': dict(W, cmd='AR1'),
    # idx1: visible-index stride [game+0x37e2+idx*4] picks the second
    # area blk (stride fault-freedom pin, not decoy discrimination)
    'idx1': dict(W, idx=1),
}
