"""0x4F59D0 CMessageInsertResponse::CMessageInsertResponse (out-of-line ctor).

Vanilla 0x4F59D0-0x4F5A55 (annotate): SEH frame (tib/stack scratch
dropped); `mov [esi],0x847b40` 0x4f59f6 (base CMessage vtable, the
base ctor INLINED) with `mov [esi+8],arg4` 0x4f59fc (caller) and
`mov [esi+4],arg5` 0x4f59ff (target); `lea edi,[esi+0xC]` then
`call 0x40dab0` 0x4f5a0f (CAIResponse::CAIResponse, no stack args);
`mov [esi],0x848bb0` 0x4f5a20 (derived vtable, stored BETWEEN the two
calls); `push arg1; call 0x40dba0` 0x4f5a26 (CAIResponse::Set on the
embedded response); then arg3 -> +0x34 0x4f5a37, arg2 -> +0x30
0x4f5a3e, arg6 -> +0x38 0x4f5a41; EAX=this; `ret 0x18`.
Ours (??0CMessageInsertResponse@@QAE@ABVCAIResponse@@HHHHH@Z at
0x6707F0): the base ctor runs OUT-OF-LINE -- `push arg5; push arg6;
call ??0CMessage@@QAE@HH@Z` (thunk 0x40c784 -> 0x66f510) -- then the
base vtable, then the CAIResponse member ctor (thunk -> 0x475f00),
Set (thunk -> 0x476b80), and the three BOOL stores.

Two documented divergences are declared, not stepped around:
  ABI arg order -- the exe's stack order is (response, check, clear,
      caller, target, instant) but ours is the declared source order
      (response, check, clear, instant, caller, target): the WSO note
      in docs/evidence/4F59D0.md records that each tree maps its own
      args to the same fields.  The case feeds each side its own ABI
      carrying the SAME semantic tuple: build() sets stack slots
      s1..s6 per side (orig: caller/target/instant in slots 4/5/6;
      ours: instant/caller/target in slots 4/5/6) so final state is
      comparable field-by-field.
  CAIResponse interior -- the embedded m_response (exe +0xC..+0x2F,
      36 bytes; ours +0xC..+0x23, 24 bytes: compat CTypedPtrList is
      16 vs VC6's 28) makes interior equality unreachable, so the
      CAIResponse ctor and Set are stubbed under one compared name
      on BOTH sides (respctor/respset; no default writes): the real
      bodies are not runnable here (VC6 CPtrList node machinery vs
      compat list) and their contract on this path -- "the embedded
      response is constructed/Set from the source object; nothing
      observable outside m_response" -- is identical (c44ba90
      precedent).  The measured surface is which member functions
      run, in what order, with which this/arg values, plus the
      scalar stores.  The offset drift this implies (our BOOLs at
      +0x24/+0x28/+0x2c vs exe +0x30/+0x34/+0x38) is reconciled by
      field_mapped: True -> EQUAL(layout) expected.

The ours-only base-ctor call is add_watch'd (inline_ok): the exe
inlines those stores at 0x4f59f6..ff, so ours' real ??0CMessage@@QAE@HH
runs un-intercepted (its genuine stores + caller/target + base vtable
are measured) while the call itself is excluded as one-sided --
c4670c0 precedent.  vptr_norm zeroes the per-image vtable stores
(exe 0x847b40 + 0x848bb0; ours 0xc5e3bc and the watched base store).

Returns 'ptr' -- both hand back `this` in EAX.  this_size is the
exe's 0x3C; ours' 0x30-object lives inside the same block.  Sets vary
every scalar so a slot swap would DIFF, plus all-zero and all-ones.
"""

import struct

CASE = {
    'name': 'CMessageInsertResponse::CMessageInsertResponse',
    'short': 'InsertResponse::ctor',
    'exe': 0x4F59D0,
    'ours': 'CMessageInsertResponse::CMessageInsertResponse',
    'convention': 'thiscall',
    'this_class': 'CMessageInsertResponse',
    'this_size': 0x3C,
    'members': ('m_response', 'm_checkCurrentResponse',
                'm_clearActions', 'm_bInstantActions'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'respctor_orig': 0x40DAB0,
        'respctor_ours': ('map', '??0CAIResponse@@QAE@XZ'),
        'respset_orig': 0x40DBA0,
        'respset_ours': ('map', '?Set@CAIResponse@@QAEXABV1@@Z'),
        'base_ours': ('map', '??0CMessage@@QAE@HH@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    resp_src = blk_alloc(4)         # const CAIResponse& source; Set is stubbed
    a = [blk_alloc(4) for _ in range(6)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(f's{i + 1}', blk, 4, 'val') for i, blk in enumerate(a)])
    m.set_arg('s1', 0, struct.pack('<I', resp_src))
    if side == 'orig':              # exe stack order: resp,chk,clr,caller,tgt,inst
        m.set_arg('s4', 0, struct.pack('<i', inp['caller']))
        m.set_arg('s5', 0, struct.pack('<i', inp['target']))
        m.set_arg('s6', 0, struct.pack('<I', inp['instant']))
    else:                           # ours: resp,chk,clr,inst,caller,tgt
        m.set_arg('s4', 0, struct.pack('<I', inp['instant']))
        m.set_arg('s5', 0, struct.pack('<i', inp['caller']))
        m.set_arg('s6', 0, struct.pack('<i', inp['target']))
    m.set_arg('s2', 0, struct.pack('<I', inp['check']))
    m.set_arg('s3', 0, struct.pack('<I', inp['clear']))
    m.add_stub({'name': 'CAIResponse::ctor', 'kind': 'code',
                'addr': addrs['respctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIResponse::Set', 'kind': 'code',
                'addr': addrs['respset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # record ours' real base-ctor call; do NOT intercept -- its
        # genuine stores (+caller/+target/base vtable) must run
        m.add_watch({'name': 'CMessage::ctor', 'conv': 'thiscall',
                     'addr': addrs['base_ours'], 'nargs': 2, 'pop': 8,
                     'inline_ok': True})
    return m


SETS = {
    # ordinary: check+clear set, instant off, distinct caller/target ids
    'set1-normal': dict(check=1, clear=1, caller=1001, target=1002,
                        instant=0),
    # all zero
    'set2-all-zero': dict(check=0, clear=0, caller=0, target=0, instant=0),
    # all ones
    'set3-all-ones': dict(check=1, clear=1, caller=1, target=1, instant=1),
    # distinct per slot: a slot swap (the ABI divergence) would DIFF
    'set4-distinct': dict(check=0, clear=1, caller=7, target=9, instant=1),
    # caller LONG_MAX / target LONG_MIN
    'set5-extremes': dict(check=1, clear=0, caller=0x7FFFFFFF,
                          target=-0x80000000, instant=1),
}
