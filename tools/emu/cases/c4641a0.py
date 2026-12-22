"""CASE 0x4641A0 CMessageAddItem::~CMessageAddItem() -> void

NAMING CORRECTION: the task row (and the stale source comment before
~CMessageAnimationChange in src/CMessage.cpp) call this
"CMessageAnimationChange::~CMessageAnimationChange". That is a recovery-time
misattribution. Evidence:
  * exe 0x464180 -- the deleting dtor ours' source marks // 0x464180 on
    CMessageAddItem::~CMessageAddItem -- calls 0x4641A0 at 0x464183. A VC6
    deleting->scalar dtor pair belongs to one class.
  * the cluster 0x464170/0x464180/0x4641A0/0x4641F0 belongs to the class
    whose GetMsgSubType is 0x464170 = CMessageAddItem::GetMsgSubType
    (verified EQUAL by case c464170; CMessageAnimationChange::GetMsgSubType
    is 0x4B4FF0 and returns a different constant).
  * exe 0x4641A0 destroys a CItem at this+0xC -- matching ours'
    CMessageAddItem (m_item CItem@0xC, static_assert sizeof == 0xFA), while
    ours' CMessageAnimationChange holds a WORD at 0xC and destructs nothing.
Ours resolves the scalar ??1CMessageAddItem@@UAE@XZ by map.

EXE TRACE (parity annotate.py 0x4641a0..0x4641f0):
  mov dword ptr [esi],0x847b40   vptr reset to the CMessage base vtable
  lea ecx,[esi+0xc]        @0x4641bd   receiver = m_item (CItem@0xC)
  call 0x4e8180            @0x4641c8   CItem::~CItem
  ret                      @0x4641e2

FIXTURE: the leaf CItem dtor is stubbed on BOTH sides under the same name
(exe 0x4e8180 / ours ('map','??1CItem@@UAE@XZ')), plain ret, nargs 0, pop 0,
inline_ok -- the teardown compares as one 1-vs-1 call stream with matching
receivers; everything else runs real. The vptr reset is normalized
(vptr_norm). The this block is zeroed by blk_alloc, so a spurious store on
either side still DIFFs.

CHECK REACH: exactly one stub call per side, receiver this+0xC on both.
"""
CASE = {
    'name': 'CMessageAddItem::~CMessageAddItem',
    'short': 'dtor: CItem teardown on m_item at this+0xC, vptr reset',
    'exe': 0x4641A0,
    'ours': ('map', '??1CMessageAddItem@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageAddItem',
    'this_size': 0xFA,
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
