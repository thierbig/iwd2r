"""0x5DBC80 CScreenCharacter::GetRangerHatedRaceStrref(nRace) [thiscall].

The ranger hated-race panel's strref lookup: a switch over BYTE nRace
mapping 16 race ids to their hated-race strref (0x71->0x3e67,
0x76->0x92f1, 0x99->0xccf, 0x9b->0xcd0, 0x9d->0xcd1, 0xa0->0xcd2,
0xa1->0xcda, 0xa5->0xcd8, 0xa6->0xcd9, 0xa7->0xcd5, 0xa8->0x7882,
0xae->0x92f0, 0xb4->0x6ecf, 0xb5->0x92e6, 0xb6->0x92e7, 0xbf->0x92e5)
and every other id through the UtilAssert default arm, then -1
(0xffffffff).  Caller UpdateHatedRacePanel 0x5DA490 at 0x5DA550.  Neither
side reads `this` (the original's Ghidra view shows it static; ours keeps
the header's non-static member), so ECX is parked and unused.

The UtilAssert stub is noreturn (fix 3): a default-arm set ends AT the
assert on both sides and the terminated-vs-terminated comparison asks
same callee + equal args.  Our build declares UtilAssert __declspec
(noreturn) (src/CUtil.h:12), so MSVC emits no continuation after the
call and a returning stub would walk into unmapped memory -- the
default arm's -1 tail is therefore not measured on those sets; every
mapped id is.  arg_masks zero the three per-image arguments (line
number: vanilla fixed IDs like 0x1157, ours __LINE__; file and expr are
per-image .rdata strings); the 4th argument (pText, NULL on both sides)
is compared for real.

Returns 'u32' -- STRREF in EAX (default-arm sets terminate instead).
"""

CASE = {
    'name': 'CScreenCharacter::GetRangerHatedRaceStrref',
    'short': 'ScreenCharacter::GetRangerHatedRaceStrref',
    'exe': 0x5DBC80,
    'ours': 'CScreenCharacter::GetRangerHatedRaceStrref',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(8)
    race = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', anchor, 8,
                [('nRace', race, 4, 'val')])
    m.set_arg('nRace', 0, struct.pack('<B', inp['nRace']))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    return m


import struct

# every mapped id of the exe switch (evidence 5DBC80.md)
_MAPPED = (0x71, 0x76, 0x99, 0x9b, 0x9d, 0xa0, 0xa1, 0xa5, 0xa6, 0xa7,
           0xa8, 0xae, 0xb4, 0xb5, 0xb6, 0xbf)

SETS = {}
for _i, _rid in enumerate(_MAPPED):
    SETS['race-0x%02x' % _rid] = dict(nRace=_rid)
# default-arm edges: 0, one below/above the table's first id, gaps inside
# the table's range (0x72, 0x75, 0x9a, 0x9c, 0xb7, 0xbe), one past its
# last id, and the byte extremes
for _rid in (0x00, 0x70, 0x72, 0x75, 0x9a, 0x9c, 0xb7, 0xbe, 0xc0, 0xff):
    SETS['race-0x%02x-default' % _rid] = dict(nRace=_rid)
