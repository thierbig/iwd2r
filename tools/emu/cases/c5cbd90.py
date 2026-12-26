"""0x5CBD90 CResInfTile::~CResInfTile -- differential emu case.

exe: thiscall, no stack args, returns VOID (bare `ret` at 0x5CBDE7).
Listing /tmp/task113/5CBD90.asm; ours src/CInfinity.cpp:818-823
`// 0x5CBD90`.  Shape: MSVC EH frame (push -1, push 0x824fe8,
fs:[0] swap -- stack/TIB lanes, dropped non-strict); vptr store
`mov [esi], 0x85198c` (0x5CBDA7, zapped by vptr_norm); then
ecx = [esi+0x6C] m_pDualTileRes (0x5CBDB3): non-NULL ->
`mov eax,[ecx]; push 1; call [eax+4]` (0x5CBDC2-0x5CBDC6) -- the
MSVC scalar-deleting-dtor VIRTUAL call on the dual-tile CRes-derived
object; then tail `call 0x7806D0 CResTile::~CResTile` (0x5CBDD3,
direct thiscall) and SEH teardown.

Ours: `if (m_pDualTileRes != NULL) { delete m_pDualTileRes; }` --
MSVC emits the same push 1 / call [eax+4] deleting-dtor shape, then
the direct base-dtor call.  matches arm-for-arm.

Stub plan (c405e00 planted-vtable rule; identical stub NAMES per
side so the call streams compare):
  deleting dtor virtual: STUB_PAGE+0x100 hook addr planted into the
    fake dual-object vtable slot +4 on BOTH sides ('plain', thiscall
    nargs 1 pop 4) -- the real callee body is not under test, only
    the hit with arg 1.
  CResTile::~CResTile (base, direct): stubbed both sides -- exe
    0x7806D0, ours by name form ('plain', thiscall nargs 0).

vptr_norm zaps the per-image derived-vtable store (exe 0x85198c,
ours its own).  Stack/TIB writes (EH bookkeeping) drop non-strict.

Sets: s01 dual non-NULL (virtual hit + base dtor), s02 dual NULL
(base dtor only -- 0x5CBDC0 je arm).
"""

import struct

CASE = {
    'name': 'CResInfTile::~CResInfTile',
    'short': 'dtor: dual-tile deleting-dtor virtual + base dtor',
    'exe': 0x5CBD90,
    'ours': 'CResInfTile::~CResInfTile',
    'convention': 'thiscall',
    'this_class': 'CResInfTile',
    'this_size': 0x74,
    'members': ('m_pDualTileRes',),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'dvb_orig': 0x7806D0,          # CResTile::~CResTile
              'dvb_ours': 'CResTile::~CResTile'},
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'orig':
        off_dual = 0x6C
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_dual = layout.our_offsets(pdb, 'CResInfTile')['m_pDualTileRes'][0]

    DV = STUB_PAGE + 0x100        # fake deleting-dtor slot (both images)
    if not inp.get('dualnull'):
        vt = blk_alloc(0x10)
        dual = blk_alloc(0x10)
        m.uc.mem_write(vt + 4, struct.pack('<I', DV))
        m.uc.mem_write(dual, struct.pack('<I', vt))
        m.uc.mem_write(this + off_dual, struct.pack('<I', dual))

    # scalar deleting dtor on the dual object: virtual slot +4, push 1,
    # callee pops (thiscall ret 4).  Same STUB_PAGE addr and NAME both
    # sides so the call streams compare (c405e00 pattern).
    m.add_stub({'name': 'CResTile::~CResTile deleting', 'kind': 'code',
                'addr': DV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'plain', 'ret': 0})
    # base dtor: direct thiscall both sides
    m.add_stub({'name': 'CResTile::~CResTile', 'kind': 'code',
                'addr': addrs['dvb_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    's01-dual-hot': dict(dualnull=False),
    's02-dual-null': dict(dualnull=True),
}
