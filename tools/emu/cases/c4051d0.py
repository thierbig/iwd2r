"""0x4051D0 CMessage::Run -- the base-message assert stub.

exe 0x4051D0 (annotate): `mov dword [esp+8], 0x3cc` (its CMessage.h
line 972), pushes the file and "FALSE" literals, NULL, and calls
0x780C00 CUtil::UtilAssert (4-arg cdecl static).  Ours is
src/CMessage.cpp:10401 -- the same UTIL_ASSERT(FALSE) macro, pushing
__LINE__ 10401 = 0x28a1, its own __FILE__/literal pointers, and NULL,
then calling ?UtilAssert@CUtil@@SAXHPBD00@Z.  Line and string pointers
are each side's own source-position artifacts -- masked 0; the 4th arg
compares (NULL on both sides).

Fixture: UtilAssert is a real compared call on both sides, registered
noreturn: ours' UtilAssert is __declspec(noreturn) (src/CUtil.h:12,
src/CUtil.cpp ends in abort()), so ours' assert arm has no ret -- it
merges into the int3 tail at 0x68f506; the exe's UtilAssert returns
but its post-assert ret is dead (the real dialog/abort never
returns).  The stub stops emulation at the call and run_case's
terminated-compare (same callee + masked args) gives EQUAL.  `this`
is never touched (virtual dispatch passes it, the body ignores it);
this_size is CMessage's 0xC extent.  Single arm -- the assert fires
unconditionally on both sides.
"""

CASE = {
    'name': 'CMessage::Run',
    'short': 'CMessage::Run',
    'exe': 0x4051D0,
    'ours': ('map', '?Run@CMessage@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessage',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC, [])
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, None],
                'default': {'ret': 0}, 'noreturn': True})
    return m


SETS = {
    # single arm -- the assert call is unconditional
    'set1-assert': dict(),
}
