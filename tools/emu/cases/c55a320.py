"""0x55A320 CWorldMap::EnableArea(DWORD nMap, const CResRef& cResArea,
BOOL bEnable) -- flag update on a world-map area (evidence
docs/evidence/55A320.md; scratch listings /tmp/t129/, addresses
listing-verified).

Shape (exe, this in ecx, args nMap [&esp+0xc after 2 pushes], &cResArea
[&esp+0x10], bEnable [&esp+0x14]):
  1. GetAreaIndex 0x5596A0(this, nMap, &cResArea, &nArea) at 0x55a335;
     test eax -> 0 jumps to the bare epilogue 0x55a390 (pop/pop/ret 0xc,
     NO flag write).  VC6 arg-slot reuse: the caller passes the ADDRESS
     OF ITS OWN &cResArea ARG SLOT as &nArea (lea eax,[esp+0x10]
     0x55a32c) -- nArea overwrites the slot bytes.
  2. Hit: &m_ppAreas[nMap][nArea].m_dwFlags = [esi+0x14][nMap] +
     nArea*0xF0 + 0x30 (lea x2 + shl 4 = *240, 0x55a34b-56; flags at
     +0x30).
     bEnable != 0: `or [flags],2` 0x55a35d, then the exe RELOADS nArea
     and recomputes the same address and `or ecx,1` -> store (two-step
     |= 0x2|0x1, 0x55a360-7d).  bEnable == 0: jump 0x55a383 ->
     `and [flags],0xfffffffd` 0x55a38d.  Void return, caller cleans
     ret 0xc.

Ours (0x851430, ebp frame): identical semantics, one combined
`or [eax+ecx+0x30],3` for the enable arm (0x85145f -- final value
identical to the exe's two-step or; the state compare sees final
values, not store order), `and ...,0xfffffffd` 0x85146c, stride as one
`imul ecx,[ebp-4],0xf0` 0x85144f, flags +0x30, m_ppAreas +0x14 (PDB).
NOT-found arm bare epilogue 0x851471.  Ours passes &nArea as a proper
STACK LOCAL [ebp-4] (lea eax,[ebp-4] 0x851439) instead of the exe's
arg-slot reuse -- both are stack addresses, so the scripted out-write
lands in dropped-stack region on BOTH sides and the compared state
stays symmetric; the differing slot-2 VALUE is masked from the recorded
lane (arg_masks index 3 = 0).

Fixture: cResArea is an inert 8-byte ref cell (never dereferenced --
GetAreaIndex is stubbed and EnableArea only pushes its address);
GetAreaIndex stubbed PAIRED (exe 0x5596A0 / ours map-resolved
?GetAreaIndex@CWorldMap@@QAEHIABVCResRef@@AAI@Z via ours' ILT 0x408896)
scripting found + the nArea out-write through stack slot 2.  Two area
pools of 2 x 0xF0 behind m_ppAreas, flags preset per inp; everything is
inp-independent in size so both sides land at identical addresses.

SETS cover: enable area 0 (or-arm, flags 4 -> 7), enable area 1
(stride 0xF0 landing), disable area 0 (and-mask clears only bit 1,
6 -> 4), disable area 1 (3 -> 1), enable with all bits set (or keeps
0xffffffff), disable with all bits set (and width, -> 0xfffffffd),
area-not-found (ret 0: zero flag writes, both pools keep their
presets), and map 1 (the [m_ppAreas + nMap*4] indexing -- pool 1
changes, pool 0 untouched).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch listing /tmp/t129/)
EXE_REC_STRIDE = 0xF0         # lea x2 + shl 4 = *240 0x55a34b-56
EXE_FLAGS_OFF = 0x30          # lea eax,[ecx+eax+0x30] 0x55a359
EXE_GAI = 0x5596A0            # call 0x5596a0 0x55a335

CASE = {
    'name': 'CWorldMap::EnableArea',
    'short': 'CWorldMap::EnableArea',
    'exe': 0x55A320,
    'ours': ('map', '?EnableArea@CWorldMap@@QAEXIABVCResRef@@H@Z'),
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
                 ('bEnable', ben_b, 4, 'val')])
    uc = m.uc
    w32(uc, nmap_b, inp['nMap'] & 0xFFFFFFFF)
    w32(uc, ben_b, inp['bEnable'] & 0xFFFFFFFF)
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
    # 2 (exe: EnableArea's own &cResArea arg slot 0x55a32c; ours: the
    # [ebp-4] local 0x851439 -- stack on both sides, dropped from the
    # state compare); slot-2 value masked from the recorded lane
    m.add_stub({'name': 'gai', 'kind': 'code',
                'addr': addrs['gai_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0],
                'default': {'writes': [(2, [inp['nArea'] & 0xFFFFFFFF])],
                            'ret': inp['found']}})
    return m


W = dict(nMap=0, nArea=0, found=1, bEnable=1, fa=0x4, fb=0x4)

SETS = {
    # enable arm, area 0: flags 0x4 -> 0x7 (exe or2+or1 two-step, ours
    # single or3 -- same final value)
    'enable0': dict(W),
    # enable arm, area 1: stride 0xF0 landing (pool0 + 0x120 + 0x30)
    'enable1': dict(W, nArea=1, fb=0x10),
    # disable arm, area 0: and-mask clears only bit 1 (6 -> 4)
    'disable0': dict(W, bEnable=0, fa=0x6),
    # disable arm, area 1: 3 -> 1
    'disable1': dict(W, nArea=1, bEnable=0, fb=0x3),
    # enable with all bits set: or keeps 0xffffffff
    'enable-allbits': dict(W, fa=0xFFFFFFFF),
    # disable with all bits set: and width -> 0xfffffffd
    'disable-allbits': dict(W, bEnable=0, fa=0xFFFFFFFF),
    # GetAreaIndex ret 0: bare epilogue, zero flag writes on both pools
    'not-found': dict(W, found=0),
    # map 1: pool 1 changes, pool 0 keeps its presets (nMap indexing)
    'map1': dict(W, nMap=1, nArea=0, fa=0x4),
}
