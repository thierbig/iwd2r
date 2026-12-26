"""0x55A560 CWorldMapFile::GetDataSize() -> DWORD (evidence
docs/evidence/55a560.md; listing /tmp/task204/a55a560.txt).

exe shape (thiscall ret 0, this in ecx; CResHelper layout: bLoading@0,
pRes@4, cResRef@8 -- sizeof 0x10):
  pRes = [this+4]; if 0 -> eax=0 (0x55a56a)
  call CResWorldMap::Demand (0x402800) -- if NULL -> eax=0
  edi = [pRes+0x1c] (CRes::m_nResSizeActual); call pRes->Release
  (0x4022b0); eax = edi; ret.

Ours (src/CWorldMap.cpp:686) is the same three-step shape (pRes has no
Release override, so both sides call CRes::Release).  Demand and
Release are stubbed under shared names on both sides (their internals
touch CRes bookkeeping out of scope here); the stubbed ret drives the
NULL arms and the Release record proves the happy path released the
resource.  m_nResSizeActual is read at the per-side live CRes offset
(exe 0x1c, asserted).

Fixture is class-less (this_class None): pRes lives in the
CResHelper<T,1015> template base, which class_layout does not join
(members missing from layout), so the pRes cell is planted at the exe
offset 0x4 with ours' live PDB offset asserted equal -- layout probe
confirms CWorldMapFile {bLoading 0x0, pRes 0x4, cResRef 0x8}.

SETS cover: pRes NULL (no calls at all), Demand NULL (0, Release NOT
called), happy path (size returned after Release), zero-sized resource
on the happy path (0 via the size read, not the Demand arm).
"""

import struct
from pathlib import Path

EXE_DEMAND = 0x402800        # CResWorldMap::Demand (thiscall, ret ptr)
EXE_RELEASE = 0x4022B0       # pRes->Release (thiscall, ret int)
EXE_PRES = 0x4               # mov eax,[ecx+4] (pRes)
EXE_RES_SIZE = 0x1C          # CRes::m_nResSizeActual
THIS_SIZE = 0x10             # sizeof(CWorldMapFile)

CASE = {
    'name': 'CWorldMapFile::GetDataSize',
    'short': 'CWorldMapFile::GetDataSize',
    'exe': 0x55A560,
    'ours': ('map', '?GetDataSize@CWorldMapFile@@QAEIXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'extra': {
        'demand_orig': EXE_DEMAND,
        'demand_ours': ('map', '?Demand@CResWorldMap@@QAEPAXXZ'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?Release@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'orig':
        pres = EXE_PRES
        szoff = EXE_RES_SIZE
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pres = layout.our_offsets(pdb, 'CWorldMapFile')['pRes'][0]
        assert pres == EXE_PRES, pres
        szoff = layout.our_offsets(pdb, 'CRes')['m_nResSizeActual'][0]
        assert szoff == EXE_RES_SIZE, szoff

    res = None
    if inp['have_res']:
        res = blk_alloc(0x40)
        m.uc.mem_write(res + szoff, struct.pack('<I', inp['res_size']))

    demand_ret = res if inp['demand_ok'] else 0
    m.add_stub({'name': 'Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': demand_ret}})
    m.add_stub({'name': 'Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 1}})
    if inp['have_res']:
        m.set_this(pres, struct.pack('<I', res))
    return m


SETS = {
    # pRes NULL: straight 0, no Demand/Release calls at all
    'res-null': dict(have_res=False, demand_ok=False, res_size=0),
    # Demand returns NULL: 0, and Release must NOT be called
    'demand-null': dict(have_res=True, demand_ok=False, res_size=0),
    # happy path: size read then resource released
    'happy': dict(have_res=True, demand_ok=True, res_size=0x1234),
    # zero-sized resource: 0 via the size read (Release still called --
    # distinguishes from the Demand-null arm)
    'size-zero': dict(have_res=True, demand_ok=True, res_size=0),
}
