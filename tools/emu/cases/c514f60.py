"""0x514F60 CMessageProjectileImmumityUpdate::CMessageProjectileImmumityUpdate
(this, sprite, caller, target) -- the sender-side projectile-immunity
update ctor (evidence docs/evidence/514F60.md; ported src/CMessage.cpp
`CMessageProjectileImmumityUpdate::CMessageProjectileImmumityUpdate`).

exe shape, from the listing: SEH prologue; inlined CMessage(caller,
target) base stores ([esi+8] = arg2 caller, [esi+4] = arg3 target --
identical slots/order ours' out-of-line CMessage ctor 0x40c784
compiles to); the member list ctor runs as a REAL call to
CPtrList_Construct 0x7fb239 with blockSize 10 (`push 0xa` at
0x514f95) writing member vtable 0x84852c + head/tail/count/free/blocks
+ **blockSize 10 at this+0x24**; derived vtable 0x84d548; then if arg1
(the sprite) is non-NULL the CImmunitiesProjectile at pSprite+0xAA8
(m_derivedStats +0x920, m_cImmunitiesProjectile +0x188) is copied via
CImmunitiesProjectile::operator= 0x4e7650; `ret 0xC`.  Ours walks the
SAME field chain at its own offsets: GetDerivedStats (+0x954) then
`add eax,0x188` = +0xADC (the whole drift is m_derivedStats +0x34 --
c516cd0's per-side convention), and the member ctor is INLINED as
member vtable + three zero stores ending at this+0x18: ours' compat
CList (compat/mfc_list.h) has NO pool fields and NO blockSize -- the
exe's CPtrList tail (free +0x1c, blocks +0x20, blockSize +0x24) does
not exist in ours' layout, so ours never writes past this+0x18.

Measured result (run 1, oracle.py emu 0x514F60 --build): DIFF in every
set, final state differing exactly at this+0x24 = 10 (exe) vs 0
(ours) -- the CPtrList_Construct blockSize store.  Nothing else
differs: ids, guards, walks, walk order, and the empty-source
operator= round trips are all EQUAL.

NEEDS-STATE (one real try made): the fix is storing blockSize in
compat CList (compat/mfc_list.h discards the CPtrList ctor arg), which
grows CList -> CTypedPtrList -> CGameEffectList and shifts every
containing object -- CGameEffectList sits inside CGameSprite, Bart's
forbidden lane for this batch (CRuleTables/CDerivedStats/CGameSprite/
CInfGame/CAIObjectType/CItem/CStore/CTimerWorld).  Same root cause as
the measured c529490 CProjectile base-ctor m_nBlockSize byte (orig 10
vs ours 0); recorded, not copied.  this_size = exe's 0x28 both sides
(ours' 0x1c object lives inside the same block, c4f59d0 convention);
sizing `this` down to hide the +0x24 field is explicitly forbidden.

Stub contract: list construct runs REAL on both sides (pure field
init, no allocation -- that is what surfaces the blockSize byte);
operator= runs REAL whenever the source list is empty (zero
iterations, no allocation on either side) and is stubbed under one
compared name only for the non-empty-source set (AddTail allocates a
node per element on both sides -- exe CPtrList_AddTail 0x7fbe4e, ours
inline operator new 0x408733 -- and the emu has no allocator hook),
arg_masks [None, 0] for the per-side source pointer (raw index 1 --
index 0 is `this`), 'ret': 'ecx' (returns
*this).  The stubbed set still measures the guard, the per-side
source chain (masked), and the real construct divergence; it does not
step around any KNOWN difference -- the known difference is the
construct tail, which is compared in EVERY set.
"""

import struct

CASE = {
    'name': 'CMessageProjectileImmumityUpdate::CMessageProjectileImmumityUpdate',
    'short': 'CMessageProjectileImmumityUpdate::ctor',
    'exe': 0x514F60,
    'ours': 'CMessageProjectileImmumityUpdate::CMessageProjectileImmumityUpdate',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'op_orig': 0x4E7650,
        'op_ours': ('map', '??4CImmunitiesProjectile@@QAEAAV0@ABV0@@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    caller = blk_alloc(4)
    target = blk_alloc(4)
    zero4 = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    sprite = m.preseed_heap(0x2000, b'\x00' * 0x1FFF, 0)
    pobj = sprite if side == 'orig' else sprite + 0xD14

    # Source list = CImmunitiesProjectile, per side's own layout:
    # exe pobj+0xAA8, ours pobj+0x954+0x188 = +0xADC (c516cd0
    # per-side convention).  Member list (both sides): vptr +0,
    # head +4, tail +8, count +0xc.  Nodes: next +0, prev +4,
    # data +8.
    src = pobj + (0xAA8 if side == 'orig' else 0xADC)
    nodes = [blk_alloc(12) for _ in inp['values']]
    if nodes:
        for i, node in enumerate(nodes):
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            m.uc.mem_write(node, struct.pack('<III', nxt, 0,
                                             inp['values'][i] & 0xFFFFFFFF))
        m.uc.mem_write(src + 4, struct.pack('<I', nodes[0]))
        m.uc.mem_write(src + 8, struct.pack('<I', nodes[-1]))
        m.uc.mem_write(src + 0xC, struct.pack('<I', len(nodes)))

    m.uc.mem_write(caller, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.uc.mem_write(target, struct.pack('<I', inp['target'] & 0xFFFFFFFF))

    if inp['null_sprite']:
        m.arg_blocks = [('pSprite', zero4, 4, 'val'),
                        ('caller', caller, 4, 'val'),
                        ('target', target, 4, 'val')]
        return m

    m.arg_blocks = [('pSprite', pobj, 4, 'ref'),
                    ('caller', caller, 4, 'val'),
                    ('target', target, 4, 'val')]

    if inp['values'] and inp['stub_op']:
        # Non-empty source: AddTail allocates on both sides, so the
        # copy is stubbed under one compared name (per-side addr).
        m.add_stub({'name': 'CImmunitiesProjectile::operator=',
                    'kind': 'code',
                    'addr': addrs['op_' + side],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    # raw[0] = this (same block both sides), raw[1] =
                    # the source list pointer -- per-side offset
                    # (exe +0xAA8 / ours +0xADC), masked to 0.
                    'arg_masks': [None, 0], 'ret': 'ecx'})
    return m


W = dict(caller=7, target=0x1234, null_sprite=False, values=[], stub_op=True)

SETS = {
    # NULL sprite: guard skips the copy entirely (zero operator=
    # calls); base stores + real construct both sides.
    'null-sprite': dict(W, null_sprite=True),
    # Non-NULL sprite, EMPTY source list: operator= runs REAL on both
    # sides -- zero iterations, no allocation, returns *this.
    'copy-empty-source': dict(W),
    # Non-NULL sprite, two planted source nodes: operator= stubbed
    # both sides (allocation not emulatable), source arg masked.
    'copy-nonempty': dict(W, values=[0x3E, 0x51]),
    # Id extremes with the real empty walk: caller -1, target
    # 0x7fffffff.
    'ids-extremes': dict(W, caller=-1, target=0x7FFFFFFF),
}
