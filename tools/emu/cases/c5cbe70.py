"""0x5CBE70 CVRamPool::AttachSurfaces(CVidMode*) -> BOOL (thiscall).

Driven: the GetType virtual gate (0x5CBE7D `call [eax+0xe0]` -- CVidMode
vtable slot 0xE0 in BOTH images, stubbed with a controlled return through
a fake vtable planted at [vm], exe-side hook at the 0x467718 dead pocket,
ours-side hook at ours' real CVidMode::GetType); the m_nVRamSurfaces <= 0
gate (0x5CBE9D `cmp [edi+0x67C],ebx / jg`); the 3d-accelerated walk
(0x5CBEAD reads g_pChitin, 0x5CBE8B3 `cmp [ecx+0x91C],ebx` -- CChitin::cVideo
0x7EA + CVideo::m_bIs3dAccelerated 0x132 = 0x91C in BOTH images, one plant
serves both sides since ours' inline Is3dAccelerated() reads the same
address, c5ce280 rule); the not-3d-AND-null-surfaces FALSE arm
(0x5CBE8BB `cmp [edi+0x678],ebx`); and the success path: m_pSurfaces
(0x5CBED1), m_nVTiles (0x5CBEDA), malloc(12*n) (0x5CBEE3 `call 0x7e9772`,
cdecl) and the stride-0xC init loop 0x5CBEF8-0x5CBF18 (+0 nTile = -1,
+8 pTileSet = NULL, +4 nRefCount = 0 -- the exe write order matches ours'
src/CInfinity.cpp:868-872 loop and the TileDefinition layout
src/CInfinity.h:104-108 nTile/nRefCount/pTileSet).

The malloc stub returns one shared pre-allocated block per side so the
init-loop writes land at identical addresses in both write lanes; the
malloc size argument (12*n) is compared across sides. exe offsets
0x678/0x67C are the exe CVidInf members; ours' come LIVE from the build
PDB via layout.our_offsets('CVidInf'). The pVidMode == NULL arm
(0x5CBE91) is dead in BOTH images -- the vptr deref at 0x5CBE77 happens
first -- and is not driven.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
VM = 0x1E000000

CASE = {
    'name': 'CVRamPool::AttachSurfaces',
    'short': 'CVRamPool AttachSurfaces: GetType gate, VRam surfaces walk, '
             'tiledef malloc + init loop',
    'exe': 0x5CBE70,
    'ours': ('map', '?AttachSurfaces@CVRamPool@@QAEHPAVCVidMode@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gvte_orig': 0x467718,      # exe dead-code nop pocket (c467550)
        'gvte_ours': ('map', '?GetType@CVidMode@@UAEHXZ'),
        'malloc_orig': 0x7E9772,    # exe _malloc import thunk
        'malloc_ours': ('import', 'malloc'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

# Ours locks the pool of video memory tiles (VRamPoolGuard); the exe does not.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    vm = blk_alloc(0x700)
    vt = blk_alloc(0x100)
    surf = blk_alloc(0x40)
    heap = blk_alloc(0x200)
    argcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pVidMode', argcell, 4, 'val')])
    m.set_arg('pVidMode', 0, struct.pack('<I', vm))
    # CVRamPool m_nVTiles/m_pSurfaces/m_pTileDefs: exe 0x0/0x4/0x8
    # (src/CInfinity.h:123-125), ours LIVE from the build PDB
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
        rp = layout.our_offsets(pdb, 'CVRamPool')
        off_vt, off_ps, off_td = (rp['m_nVTiles'][0], rp['m_pSurfaces'][0],
                                  rp['m_pTileDefs'][0])
    else:
        off_vt, off_ps, off_td = 0x0, 0x4, 0x8
    m.uc.mem_map(CHITIN, 0x3000)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    # CChitin::cVideo (0x7EA) + CVideo::m_bIs3dAccelerated (0x132) = 0x91C
    m.uc.mem_write(CHITIN + 0x91C, struct.pack('<I', inp['acc']))
    # fake CVidMode: vptr -> fake vtable, GetType slot 0xE0 both images
    m.uc.mem_write(vm, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0xE0, struct.pack('<I', addrs['gvte_' + side]))
    # CVidInf m_pVRamSurfaces / m_nVRamSurfaces: exe 0x678/0x67C, ours LIVE
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
        vi = layout.our_offsets(pdb, 'CVidInf')
        off_surf = vi['m_pVRamSurfaces'][0]
        off_n = vi['m_nVRamSurfaces'][0]
    else:
        off_surf = 0x678
        off_n = 0x67C
    m.uc.mem_write(vm + off_surf,
                   struct.pack('<I', surf if inp['surf'] else 0))
    m.uc.mem_write(vm + off_n, struct.pack('<i', inp['n']))
    m.add_stub({'name': 'CVidMode::GetType', 'kind': 'code',
                'addr': addrs['gvte_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['type']}})
    m.add_stub({'name': 'malloc',
                'kind': 'iat' if side == 'ours' else 'code',
                'addr': addrs['malloc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': heap}, 'inline_ok': True})
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


SETS = {
    'A-type1-false': dict(type=1, n=3, acc=0, surf=1),
    'B-nvram-neg': dict(type=0, n=-3, acc=1, surf=1),
    'C-nvram-zero': dict(type=0, n=0, acc=1, surf=1),
    'D-acc0-nullsurf-false': dict(type=0, n=3, acc=0, surf=0),
    'E-acc1-nullsurf-proceed': dict(type=0, n=3, acc=1, surf=0),
    'F-basic5': dict(type=0, n=5, acc=0, surf=1),
    'G-n1': dict(type=0, n=1, acc=1, surf=0),
}
