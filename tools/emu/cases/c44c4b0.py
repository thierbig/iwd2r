"""Emulation case for exe CGameAIBase::CGameAIBase (ctor) 0x44C4B0.

Runs the full object ctor on a zeroed 0x598 block (tmp/t201/44c4b0.txt):

- CGameObject base ctor 0x4C7B30 (vtable plant; vptr_norm drops it).
- 16 CAIObjectType default ctors 0x40AE80 + .Set(NOONE) 0x40B6E0 over
  +0x6E..+0x3BA (0x3C stride) -- real code both sides.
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

Undriven: none -- every branch is straight-line; the only conditional
shape is the idiv remainder itself, driven by the rand rets.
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
    newblk = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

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
}
