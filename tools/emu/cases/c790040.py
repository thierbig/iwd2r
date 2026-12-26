"""0x790040 CChitin::InitResources.

Differential checks for the two-call init stub:
  * exe 0x790040..0x790074 (ret): push esi/mov esi,ecx;
    call ReadIniFiles 0x790600 (thiscall, receiver only);
    lea ecx,[esi+0x542] (exe frozen cDimm offset, src/CChitin.h
    /* 0542 */ with a static_assert pinning ours' offsetof to 0x542);
    call CDimm::CreateKeyTable 0x783920; test eax,eax; pop esi;
    jne epilogue; else push 4 args (line 0x6ca, file 0x8b9ec8, expr
    0x8a636c, text 0x8b9fe0) and call CUtil::UtilAssert 0x780c00;
    add esp,0x10; ret.
  * ours (src/CChitin.cpp:424 `// 0x790040`) compiles to the same shape:
    ReadIniFiles via ILT thunk, cDimm at the live offsetof (== 0x542 by
    the header's static_assert), CreateKeyTable via ILT thunk, the
    UTIL_ASSERT_MSG(FALSE, "Error initializing key table, bad key file")
    expansion calling the same-named CUtil::UtilAssert (src/CUtil.cpp:69
    `// 0x780C00`).

Stub net (both bodies' real callees are separate recovery rows):
  * CChitin::ReadIniFiles / CDimm::CreateKeyTable -- void/BOOL thiscalls
    with a receiver-only arg list (nargs 0, pop 0 per the receiver-never-
    counted rule); CreateKeyTable's ret is the control-flow driver and is
    flipped between sets.
  * CUtil::UtilAssert -- both sides call the same-named static with four
    stack args, but the line number and the __FILE__/expr literals
    legitimately differ (ours compiles its own CChitin.cpp line for the
    UTIL_ASSERT_MSG expansion and its own __FILE__ spelling; the exe's
    0x6ca/0x8b9ec8/0x8a636c refer to the original Microsoft sources).
    All four args are masked (bitwise-AND width 0) so the compared lane
    is the call itself + arity; the void return is ignored per house
    rule.  This is the parity named-callee family (exe calls the named
    CUtil::UtilAssert; ours reaches it through the UTIL_ASSERT_MSG macro
    spelling), see the evidence Notes.

Sets: keytable-ok (ret 1, assert never fires) and keytable-fail (ret 0,
the assert lane fires on both sides).  Expected EQUAL on every set.
"""

CASE = {
    'name': 'CChitin::InitResources',
    'short': 'CChitin::InitResources',
    'exe': 0x790040,
    'ours': 'CChitin::InitResources',
    'convention': 'thiscall',
    'returns': 'void',
    'this_class': 'CChitin',
    'this_size': 0x580,
    'members': (),
    'field_mapped': False,
    'extra': {
        'readini_orig': 0x790600,
        'readini_ours': ('map', '?ReadIniFiles@CChitin@@QAEXXZ'),
        'keytable_orig': 0x783920,
        'keytable_ours': ('map', '?CreateKeyTable@CDimm@@QAEHXZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = CASE['this_size']
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # void thiscall, receiver-only: nargs 0 / pop 0 (receiver never
    # counted); ret diffs on void are ignored per house rule anyway.
    m.add_stub({'name': 'CChitin::ReadIniFiles', 'kind': 'code',
                'addr': addrs['readini_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    # BOOL thiscall -- the ret is the branch driver for the assert lane.
    m.add_stub({'name': 'CDimm::CreateKeyTable', 'kind': 'code',
                'addr': addrs['keytable_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['keyret']}})

    # cdecl caller-cleans: the exe's `add esp,0x10` after the call does
    # the popping, so the stub pops nothing.  Deliberate deviation, kept
    # and disclosed: ours declares UtilAssert __declspec(noreturn)
    # (src/CUtil.h:19, with the portability NOTE above it), so the
    # compiled InitResources tail IS the call -- there is no continuation
    # to return into (int3 padding follows) -- while the exe's callee
    # returns and its caller completes add esp,0x10 / ret.  The stub is
    # noreturn on BOTH sides so the run terminates at the same seam and
    # the termination lanes match; the post-return continuation lane of
    # the assert path (exe: add esp,0x10 / ret) is not compared.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    'keytable-ok': dict(keyret=1),
    'keytable-fail': dict(keyret=0),
}
