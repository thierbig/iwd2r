"""Emulation case for exe CGameAIBase::CGameAIBase (ctor) 0x44C4B0.

Runs the full object ctor on a zeroed 0x598 block (tmp/t201/44c4b0.txt):

- CGameObject base ctor 0x4C7B30 (vtable plant; vptr_norm drops it),
  m_typeAI.Set(NOT_SPRITE) included.
- CAIObjectType default ctor 0x40AE80 x15 (0x6E, then 0xAE + i*0x3C up to
  +0x3BA) + .Set(NOONE) 0x40B6E0 x14 (none for +0x306) -- real code both
  sides; three more of each inside m_curAction (+2/+0x3E/+0x7A, from
  NULL_ACTION).
- 3 CPtrList_Construct 0x7FB239 + vtable plants at +0x412, +0x42E
  (m_pendingTriggers), +0x44E -- the vtable stores are image constants
  (vptr_norm); the node machinery behind AddTail is seam #3.
- m_curAction (+0x476, 0xD6 CAIAction) built in place: CStrings land at
  this+0x538/0x53C (CAIAction+0xC2/+0xC6); ours assigns the static
  CAIAction::NULL_ACTION -- same bytes through a different path, so the
  state compare rides on the resulting bytes, not the path.
- rand #1 at 0x44C9B0: `cdq; mov ecx,0x78; idiv ecx` = %120 into the
  word at +0x550 (field_550).  Seam #2 feeds both calls per set.
- CAITrigger temp (ONCREATION from `mov dx,[0x847E04]`, id 0) via real
  CAITrigger::CAITrigger 0x420DC0 on the stack, `push 0x56` + operator
  new 0x7FC95B (seam #1 -> shared planted block), inlined copy into the
  new block (CString nil plant [0x8C1758] is an image constant, again
  vptr_norm), CPtrList::AddTail 0x7FBE4E on m_pendingTriggers (seam #3).
- m_firstCall=TRUE (+0x578), rand #2 at 0x44CA94: `cdq; mov
  ecx,0x7fff; idiv ecx` = %32767 into +0x584 (m_randValue) -- NOT
  `rand() & 0x7FFF`; the rand-max set pins the difference (rand()==0x7FFF
  gives exe 0, ours 0x7FFF).  Byte tail: m_reactionRoll=10 (+0x590),
  +0x594=0, +0x595=1, +0x596=0.

Conventions:
1.  Layout: ours' live PDB offsets asserted equal to the exe literals
    (m_pendingTriggers 0x42E, m_curAction 0x476, field_550 0x550,
    m_firstCall 0x578, m_randValue 0x584, m_reactionRoll 0x590;
    src/CGameAIBase.h pins).
2.  operator new seam: both sides' operator news return one shared
    planted block, so the exe's `push 0x56` (CAITrigger copy) and ours'
    sizeof(CAITrigger) land as the compared size arg; the block content
    is fully written by the real ctor/copy code on both sides.
3.  AddTail seam: stubbed at each side's own address (exe 0x7FBE4E,
    ours' map ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z), compared
    receiver = this+0x42E and arg = the new CAITrigger block; node
    allocation/linkage lives inside the seam on both sides (the block
    would be freed out from under the state compare otherwise).
4.  rand seam: exe `_rand` 0x7E8160 / ours' compat ?iwd2r_rand@@YAHXZ
    (mfc.h #define, c40e670 recipe); scripted rets [first, second] --
    exactly two calls on both sides.
5.  CString primitives, c41cd60 doctrine -- stubbed at each side's own
    address with the SAME stub names so the call stream compares while
    the string pool internals stay out of the case by construction:
    op=(const CString&) (exe 0x7FCD07 / ours ??4CString@@QAEAAV0@ABV0@@Z,
    action assign_ecx deref=True), op=(const char*) (exe 0x7FCD57 /
    ours ??4CString@@QAEAAV0@PBD@Z, action assign_ecx deref=False --
    the exe's real body tails into a static-CRT function-pointer slot
    and faults, row-0x44D160 mechanism, first seen at 0x8607E0 via
    CAIObjectType's ctor), the CString copy ctor (exe 0x7FC98F /
    ours ??0CString@@QAE@ABV0@@Z, action assign_ecx deref=True --
    same fault shape via the 0x4A37xx CRT slot, PCs 0x7fc9a4->0x4a37d2
    ->0x466480 in the first trace), and ~CString (exe 0x7FCC1A /
    ours ??1CString@@QAE@XZ, plain ret -- the temp dies at return,
    nRefs machinery never runs).  All three bodies reduce to the one
    4-byte store through ECX; the stored own-image string pointers
    (exe literal / ours Empty() singleton) are per-side in-image
    constants that vptr_norm normalizes, as are the inline empty-string
    plants (exe 0x8C1758) the real ctors make.

Why the a5 sets: the three zeroed-block sets read EQUAL(state) -- the write
streams differ (exe 1488 writes, ours 1849: other inlining, ours' CPoint and
CRect ctors) and only the state replayed from an all-zero block compares, so
a store of 0 that ours drops, or that one side makes and the other does not,
was invisible.  Scratch flips of ours alone (field_54C = 0 at 0x4F51F4 nop'ed,
+0x596 = 0 at 0x4F52DD nop'ed, the copy's m_flags store 0x4BFA30 nop'ed):
all three sets still EQUAL(state).  The a5 sets fill the object and the
copied CAITrigger's block with 0xA5 after Machine() took its snapshots and
take the snapshots again (this_init, heap_init), so every store shows in the
final state: those flips DIFF 2/2 there, at +0x54C, +0x596 and block+0x42;
m_reactionRoll 11 instead of 10 DIFFs 5/5.  The new block is bump'ed from
the heap region on every set now, so its bytes are replayed there too (a
blk_alloc block is 'other': in the write stream, never in the final state).

One deliberate difference the a5 fill is shaped around: ours' compat
CPoint() and CRect() default ctors zero (compat/mfc_geometry.h:10,97) and
every CAIObjectType construction runs them, where the exe's are empty
(0x40AE80 stores nothing at +0x20..+0x3B): m_ptCenter (+0x20, 8 bytes) and
m_rect (+0x2C, 16) of m_typeAI, of the 15 members, of m_curAction's three
and of the copy's m_triggerCause.  The fill is 0 in those bytes, so the
exe's unwritten bytes and ours' zeros compare equal.  From the write logs
of the a5 sets: the exe writes no byte of the object or the block that ours
does not write too; those 24 bytes per CAIObjectType are the only ones ours
writes alone (m_nRadius +0x28 is written by neither side).

Undriven: the exe's failed-new arm only -- 0x44C9F9 `je 0x44CA6C`: operator
new answered 0, so no copy and AddTail(0); ours' new throws.  Every other
branch is straight-line; the idiv remainders are driven by the rand rets.
"""

import struct
from pathlib import Path

# exe-side literals, frozen listing values (tmp/t201/44c4b0.txt)
EXE_PENDING = 0x42E
EXE_CURACTION = 0x476
EXE_F550 = 0x550
EXE_FIRSTCALL = 0x578
EXE_RANDVAL = 0x584
EXE_REACTION = 0x590

CASE = {
    'name': 'CGameAIBase::CGameAIBase',
    'short': 'CtorAIBase',
    'exe': 0x44C4B0,
    'ours': ('map', '??0CGameAIBase@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'cassign_orig': 0x7FCD07,
        'cassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'csassign_orig': 0x7FCD57,
        'csassign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ccopy_orig': 0x7FC98F,
        'ccopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    # the one operator-new product (the copied CAITrigger) comes from here
    # on both sides, so the AddTail arg and the stored head point at the
    # same address on both sides and the block bytes compare
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    # from the compared heap region: the copied CAITrigger's final bytes take
    # part in the state compare (a blk_alloc block is 'other' -- kept in the
    # write stream, never replayed into the final state)
    newblk = m._bump(0x100)
    if inp.get('a5'):
        # the object comes from operator new in the game: a byte no ctor
        # writes keeps what the heap held.  Filled after Machine() took its
        # snapshots, so the snapshots are taken again -- else a store of 0
        # over the fill, or a store the case seeds, reads as EQUAL(state)
        # except what ours' compat CPoint()/CRect() default ctors zero at
        # every CAIObjectType construction (compat/mfc_geometry.h:10,97);
        # the exe's are empty (0x40AE80 stores nothing at +0x20..+0x3B), so
        # the exe keeps the fill where ours stores 0 -- a deliberate member
        # init, kept: the fill is 0 in those 24 bytes, the case does not
        # count them (m_nRadius +0x28 stays fill on both sides).  Bases:
        # m_typeAI, the 15 members (0x6E, then 0xAE + i*0x3C past
        # m_lAttackStyle 0xAA), m_curAction's three, the copy's m_triggerCause
        aiot = [0x20, 0x6E] + [0xAE + i * 0x3C for i in range(14)] + [0x478, 0x4B4, 0x4F0]
        for a, n, bases in ((this, CASE['this_size'], aiot), (newblk, 0x100, [6])):
            m.uc.mem_write(a, b'\xa5' * n)
            for b0 in bases:
                m.uc.mem_write(a + b0 + 0x20, b'\0' * 8)
                m.uc.mem_write(a + b0 + 0x2C, b'\0' * 16)
        m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
        from machine import HEAP_LO, HEAP_SZ
        m.heap_init = bytes(m.uc.mem_read(HEAP_LO, HEAP_SZ))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameAIBase')
        got = (oo['m_pendingTriggers'][0], oo['m_curAction'][0],
               oo['field_550'][0], oo['m_firstCall'][0],
               oo['m_randValue'][0], oo['m_reactionRoll'][0])
        assert got == (EXE_PENDING, EXE_CURACTION, EXE_F550, EXE_FIRSTCALL,
                       EXE_RANDVAL, EXE_REACTION), got

    # exactly two rand() calls per ctor: %120 then %32767 (scripted rets
    # exhaust to 0 -- two entries, both consumed)
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'rets': [inp['rand1'], inp['rand2']]})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': newblk}})
    # receiver this+0x42E and the new-block arg are compared unmasked
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['addtail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    # CString primitives, same stub names both sides (docstring conv 5)
    m.add_stub({'name': 'CString::op= obj', 'kind': 'code',
                'addr': addrs['cassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': 'assign_ecx', 'deref': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::op= str', 'kind': 'code',
                'addr': addrs['csassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': 'assign_ecx', 'deref': False,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::copy ctor', 'kind': 'code',
                'addr': addrs['ccopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': 'assign_ecx', 'deref': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::dtor', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


SETS = {
    # plain run: rand 77 -> 77 %120 = 77; 1234 %32767 = 1234
    'plain': dict(rand1=77, rand2=1234),
    # %120 wrap and the idiv remainder path at its boundary in-range value
    'rand-wrap': dict(rand1=119, rand2=32766),
    # FINDING pin: rand()==0x7FFF -> exe idiv gives 0, ours & 0x7FFF gives
    # 0x7FFF (expected DIFF at +0x584 pre-fix, see docstring)
    'rand-max': dict(rand1=0x7FFF, rand2=0x7FFF),
    # the object as operator new left it (0xA5 in every byte but the ones
    # ours' compat CPoint/CRect ctors zero, the copied CAITrigger's block
    # too): every store has to land -- a store of 0 over a byte that no
    # zeroed block can tell from an unwritten one
    'a5-plain': dict(rand1=77, rand2=1234, a5=1),
    # both rand remainders 0: the two computed stores store 0
    'a5-zero': dict(rand1=0, rand2=0, a5=1),
}
