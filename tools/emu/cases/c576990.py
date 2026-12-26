"""0x576990 CProjectileDBFireball::CProjectileDBFireball(this) -- the
delayed-blast fireball ctor (vtable 0x85099C; evidence
docs/evidence/576990.md; src/CProjectile.cpp:4648).

Exe 0x576990 (thiscall, plain ret; eax = this): base CProjectileArea(256)
(0x56EDD0); vtable 0x85099C; m_bBlasted=0 (@0x65E), m_scanTimer=0
(@0x660); the non-empty "FirebaT" branch: field_1DE=1, CResRef("FirebaT")
by value into SetTravelAnimation (0x572080), m_bTravels=1; m_fireSoundRef
= "TRA_06" (CResRef::operator= 0x78AD40); m_visualEffect.sub_586A90(1)
(0x586A90); explosion1 m_animation "FirebaX" / m_sound "RNG_M03"
(StringContainer_Set 0x537220) and sub_586A90(1); explosion2 m_animation
"FirebaR", sub_586A90(1), field_2C=1, field_2E=20; explosion3 m_animation
"FirebaA" (inlined assign via UnknownContainer_Grow 0x44BC20 +
UnknownContainer_SetStrLen 0x44BC00), sub_586A90(1);
m_nTriggerCountdown=0; m_speed <<= 1; explosion3 field_34/35/36=1;
m_nTriggerInterval=10000; m_nHitModulus=10; m_nDuration=45; field_1D8=16;
m_nRadius=300.

Ours (src/CProjectile.cpp:4648) is the same source body; the m_speed
doubler is seeded per set (the base ctor stub leaves it at the fixture
value, so <<= 1 is observable).  Clone of c571e80 (the 0x571E80 Fireball
ctor -- the docstring's "0x571E80 shape" carrier): stubs base ctor both
sides (arg 0x100 compares), SetTravelAnimation both sides (CResRef by
value, two content dwords compare), the exe/ours allocation chains
(exe operator new[]/delete[] 0x7FC95B/0x7FC984; ours scalar ??2/??3 +
memcpy IAT) inline_ok with bump_new/free/copy; sub_586A90 and
CResRef/StringContainer_Set run REAL on both sides (the observable
stores).  field_map through CProjectileDBFireball; vptr_norm.  The four
assigned explosion TStrings use the string lane with live PDB offsets
(layout.nested_offset + 4 -- the entry names the TString m_pData slot,
ours_shape 'tstring' since a18e52419): "FirebaX" m_explosion1.m_animation
(+0x4E6), "RNG_M03" m_explosion1.m_sound (+0x4F6), "FirebaR"
m_explosion2.m_animation (+0x512), "FirebaA" m_explosion3.m_animation
(+0x544).  returns 'ptr'.
"""

CASE = {
    'name': 'CProjectileDBFireball::CProjectileDBFireball',
    'short': 'CProjectileDBFireball::ctor',
    'exe': 0x576990,
    'ours': ('map', '??0CProjectileDBFireball@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileDBFireball',
    'this_size': 0x700,          # exe extent 0x663; our_end enlarges live
    'members': ('m_nRadius', 'm_bBlasted', 'm_scanTimer', 'm_speed'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [{'orig': 0x4E6, 'ours': 0x4F4},
                {'orig': 0x4F6, 'ours': 0x50C},
                {'orig': 0x512, 'ours': 0x530},
                {'orig': 0x544, 'ours': 0x574}],
    'extra': {
        'base_orig': 0x56EDD0,
        'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
        'sta_orig': 0x572080,
        'sta_ours': ('map', '?SetTravelAnimation@CProjectileArea@@QAEXVCResRef@@@Z'),
        'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
        'newscalar_ours': ('map', '??2@YAPAXI@Z'),
        'deletescalar_ours': ('map', '??3@YAXPAX@Z'),
        'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'ptr',
}

_EXE_STRING_PATHS = {
    0x4E6: ('m_explosion1', 'm_animation'),
    0x4F6: ('m_explosion1', 'm_sound'),
    0x512: ('m_explosion2', 'm_animation'),
    0x544: ('m_explosion3', 'm_animation'),
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.uc.mem_write(this + off['m_speed'],
                   struct.pack('<h', inp['speed0']))
    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        for entry in CASE['strings']:
            # the member IS a 16-byte TString now (a18e52419); the entry
            # names the m_pData slot = member base + 4, like the exe
            entry['ours'] = layout.nested_offset(
                pdb, CASE['this_class'], _EXE_STRING_PATHS[entry['orig']]) + 4
            entry['ours_shape'] = 'tstring'
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    m.add_stub({'name': 'CProjectileArea::SetTravelAnimation',
                'kind': 'code', 'addr': addrs['sta_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 0})
    if side == 'orig':
        m.add_stub({'name': 'operator new[]', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delete_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newscalar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['deletescalar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-speed0': dict(speed0=0),
    'set2-speed-2a': dict(speed0=0x2A),
    'set3-speed-wrap': dict(speed0=0x7FFF),
}
