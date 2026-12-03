"""0x587960 CInfButtonSettings::CInfButtonSettings() [thiscall ctor].

Vanilla (evidence docs/evidence/587960.md): two CVidCell::CVidCell() calls
(the icon members at +0x14 and +0xEE, base ctor 0x7ACD70) then ten dword
stores in order -- 0 to +0x1C8 +0x1CC +0x1D8 +0x0 +0x4 +0x8 +0x1D0 +0x1DC,
-1 to +0xC +0x10; +0x1D4 is NEVER written (the exe has a hole there).
Ours (src/CInfButtonArray.cpp:52) stores the same ten in the same order
plus field_1D4 = 0, the documented added member -- one extra write, same
final bytes, so EQUAL(state) is this row's ceiling and the case pins it.

Both sides' CVidCell member-ctor calls are stubbed as identical no-op
thiscalls returning ECX (member bytes stay zero on both zeroed blocks);
the stub calls themselves stay in the comparison, pinning WHERE the two
icons live (+0x14 / +0xEE).  sizeof 0x1E0 both sides (exe stride, ours
CInfButtonArray.cpp:117).  No virtuals anywhere in the chain (non-virtual
dtor ??1CInfButtonSettings@@QAE@XZ both sides), so no vptr dance.

Returns 'ptr' -- MSVC ctors hand `this` back in EAX.
"""

CASE = {
    'name': 'CInfButtonSettings::CInfButtonSettings',
    'short': 'InfButtonSettings::ctor',
    'exe': 0x587960,
    'ours': ('map', '??0CInfButtonSettings@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1E0,
    'members': (),
    'field_mapped': False,
    'extra': {'cvv_orig': 0x7ACD70,
              'cvv_ours': ('map', '??0CVidCell@@QAE@XZ')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1E0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1E0, [])
    # the two CVidCell icon members are constructed by generated code on
    # both sides -- stub the base ctor as a no-op, ECX passthrough.
    m.add_stub({'name': 'CVidCell::CVidCell', 'kind': 'code',
                'addr': addrs['cvv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 'ecx'})
    return m


SETS = {
    # no inputs, no arms: two member ctor calls + ten (eleven) stores
    'set1-ctor': dict(),
}
