"""0x55A2C0 CWorldMap::SetExplorable(DWORD nMap, const CResRef& cResArea,
BOOL bExplorable) -- flag update on a world-map area (evidence
docs/evidence/55A2C0.md; scratch listings /tmp/t129/, addresses
listing-verified).

Shape (exe, this in ecx, args nMap [&esp+0xc after 2 pushes], &cResArea
[&esp+0x10], bExplorable [&esp+0x14]):
  1. GetAreaIndex 0x5596A0(this, nMap, &cResArea, &nArea) at 0x55a2d5;
     test eax -> 0 jumps to the bare epilogue 0x55a316 (pop/pop/ret 0xc,
     NO flag write).  VC6 arg-slot reuse: the caller passes the ADDRESS
     OF ITS OWN &cResArea ARG SLOT as &nArea (lea eax,[esp+0x10]
     0x55a2cc) -- nArea overwrites the slot bytes.
  2. Hit: &m_ppAreas[nMap][nArea].m_dwFlags = [esi+0x14][nMap] +
     nArea*0xF0 + 0x30 (lea x2 + shl 4 = *240, 0x55a2eb-f9; flags at
     +0x30).
     bExplorable != 0: single `or [flags],5` 0x55a2ff.  bExplorable == 0:
     je 0x55a309 -> single `and [flags],0xfffffffb` 0x55a313.  Void
     return, caller cleans ret 0xc.  UNLIKE EnableArea (two-step or 2
     then or 1) the exe does this row in ONE step -- ours' single or/and
     matches the exe store-for-store here.

Ours (0x852a60, ebp frame): identical single arms -- `or
[eax+ecx+0x30],5` 0x852a8f, `and ...,0xfffffffb` 0x852a9c, stride as one
`imul ecx,[ebp-4],0xf0` 0x852a7f, flags +0x30, m_ppAreas +0x14 (PDB).
NOT-found arm bare epilogue 0x852aa1.  Ours passes &nArea as a proper
STACK LOCAL [ebp-4] (lea eax,[ebp-4] 0x852a69) instead of the exe's
arg-slot reuse -- both are stack addresses, so the scripted out-write
lands in dropped-stack region on BOTH sides and the compared state
stays symmetric; the differing slot-2 VALUE is masked from the recorded
lane (arg_masks index 3 = 0).

Fixture: cResArea is an inert 8-byte ref cell (never dereferenced --
GetAreaIndex is stubbed and SetExplorable only pushes its address);
GetAreaIndex stubbed PAIRED (exe 0x5596A0 / ours map-resolved
?GetAreaIndex@CWorldMap@@QAEHIABVCResRef@@AAI@Z via ours' ILT 0x408896)
scripting found + the nArea out-write through stack slot 2.  Two area
pools of 2 x 0xF0 behind m_ppAreas, flags preset per inp; everything is
inp-independent in size so both sides land at identical addresses.

SETS cover: explorable area 0 (or-arm, flags 4 -> 7), explorable area 1
(stride 0xF0 landing), unexplore area 0 (and-mask clears only bit 0,
6 -> 2), unexplore area 1 (3 -> 2), explorable with all bits set (or
keeps 0xffffffff), unexplore with all bits set (and width, ->
0xfffffffb), area-not-found (ret 0: zero flag writes, both pools keep
their presets), and map 1 (the [m_ppAreas + nMap*4] indexing -- pool 1
changes, pool 0 untouched).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch listing /tmp/t129/)
EXE_REC_STRIDE = 0xF0         # lea x2 + shl 4 = *240 0x55a2eb-f9
EXE_FLAGS_OFF = 0x30          # lea eax,[ecx+eax+0x30] 0x55a2f9
EXE_GAI = 0x5596A0            # call 0x5596a0 0x55a2d5

CASE = {
    'name': 'CWorldMap::SetExplorable',
    'short': 'CWorldMap::SetExplorable',
    'exe': 0x55A2C0,
    'ours': ('map', '?SetExplorable@CWorldMap@@QAEXIABVCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': ('m_ppAreas',),
    'field_mapped': False,
    'extra': {
        'gai_orig': EXE_GAI,
        'gai_ours': ('map', '?GetAreaIndex@CWorldMap@@QAEHIABVCResRef@@AAI@Z'),
    },
    'returns': 'void',
}


def w32(uc, a, *dw):
    uc.mem_write(a, struct.pack('<' + 'I' * len(dw), *dw))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nmap_b = blk_alloc(4)
    res_b = blk_alloc(8)
    ben_b = blk_alloc(4)
    pp = blk_alloc(2 * 4)
    pool0 = blk_alloc(2 * EXE_REC_STRIDE)
    pool1 = blk_alloc(2 * EXE_REC_STRIDE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMap', nmap_b, 4, 'val'),
                 ('cResArea', res_b, 8, 'ref'),
                 ('bExplorable', ben_b, 4, 'val')])
    uc = m.uc
    w32(uc, nmap_b, inp['nMap'] & 0xFFFFFFFF)
    w32(uc, ben_b, inp['bExplorable'] & 0xFFFFFFFF)
    uc.mem_write(res_b, b'AR1000\0\0')

    # this: m_ppAreas at the live offset (exe listing 0x55a342 literal
    # 0x14, ours PDB -- both asserted below)
    off = ctx['off'][side]
    assert off['m_ppAreas'] == 0x14, off
    m.set_this(off['m_ppAreas'], struct.pack('<I', pp))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        fl = layout.our_offsets(pdb, 'CWorldMapArea')['m_dwFlags'][0]
        assert fl == EXE_FLAGS_OFF, hex(fl)
    w32(uc, pp, pool0, pool1)
    for pool in (pool0, pool1):
        w32(uc, pool + EXE_FLAGS_OFF, inp['fa'])
        w32(uc, pool + EXE_REC_STRIDE + EXE_FLAGS_OFF, inp['fb'])

    # GetAreaIndex: scripted found + nArea out-write through stack slot
    # 2 (exe: SetExplorable's own &cResArea arg slot 0x55a32c; ours: the
    # [ebp-4] local 0x851439 -- stack on both sides, dropped from the
    # state compare); slot-2 value masked from the recorded lane
    m.add_stub({'name': 'gai', 'kind': 'code',
                'addr': addrs['gai_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0],
                'default': {'writes': [(2, [inp['nArea'] & 0xFFFFFFFF])],
                            'ret': inp['found']}})
    return m


W = dict(nMap=0, nArea=0, found=1, bExplorable=1, fa=0x4, fb=0x4)

SETS = {
    # explorable arm, area 0: flags 0x4 -> 0x7 (exe or 5 0x55a2ff, ours
    # or 5 0x852a8f -- store-for-store)
    'explorable0': dict(W),
    # explorable arm, area 1: stride 0xF0 landing (pool0 + 0x120 + 0x30)
    'explorable1': dict(W, nArea=1, fb=0x10),
    # unexplore arm, area 0: and-mask clears only bit 0 (6 -> 2)
    'unexplore0': dict(W, bExplorable=0, fa=0x6),
    # unexplore arm, area 1: 3 -> 2
    'unexplore1': dict(W, nArea=1, bExplorable=0, fb=0x3),
    # explorable with all bits set: or keeps 0xffffffff
    'explore-allbits': dict(W, fa=0xFFFFFFFF),
    # unexplore with all bits set: and width -> 0xfffffffb
    'unexplore-allbits': dict(W, bExplorable=0, fa=0xFFFFFFFF),
    # GetAreaIndex ret 0: bare epilogue, zero flag writes on both pools
    'not-found': dict(W, found=0),
    # map 1: pool 1 changes, pool 0 keeps its presets (nMap indexing)
    'map1': dict(W, nMap=1, nArea=0, fa=0x4),
}
