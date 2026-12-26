"""CASE 0x47DFC0 CMessageContainerAddItem::~CMessageContainerAddItem() -> void

(ours ??1CMessageContainerAddItem@@UAE@XZ, thiscall, no args, plain ret; body
is compiler-generated member teardown.)

EXE TRACE (parity annotate.py 0x47dfc0..0x47e010):
  mov dword ptr [esi],0x847b40   vptr reset to the CMessage base vtable
  lea ecx,[esi+0xc]        @0x47dfdd   receiver = m_container (CItem@0xC)
  call 0x4e8180            @0x47dfe8   CItem::~CItem
  ret                      @0x47e002

OURS: implicit dtor runs ~CItem on m_container (CItem at 0xC; m_slotNum/
m_bCompressContainer POD tail at 0xFA.. has no dtor; static_assert
sizeof(CMessageContainerAddItem) == 0xFE). Same single teardown, same
receiver.

FIXTURE: the leaf CItem dtor is stubbed on BOTH sides under the same name
(exe 0x4e8180 / ours ('map','??1CItem@@UAE@XZ')), plain ret, nargs 0, pop 0,
inline_ok -- the teardown compares as one 1-vs-1 call stream with matching
receivers; everything else runs real. The vptr reset is normalized
(vptr_norm). The this block is zeroed by blk_alloc, so a spurious store on
either side still DIFFs.

CHECK REACH: exactly one stub call per side, receiver this+0xC on both.
"""
CASE = {
    'name': 'CMessageContainerAddItem::~CMessageContainerAddItem',
    'short': 'dtor: CItem teardown on m_container at this+0xC, vptr reset',
    'exe': 0x47DFC0,
    'ours': ('map', '??1CMessageContainerAddItem@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageContainerAddItem',
    'this_size': 0xFE,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'item_dtor_orig': 0x4E8180,                  # exe CItem::~CItem
        'item_dtor_ours': ('map', '??1CItem@@UAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'CItem::dtor', 'addr': addrs['item_dtor_' + which],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})
    return m


SETS = {'plain': dict()}
