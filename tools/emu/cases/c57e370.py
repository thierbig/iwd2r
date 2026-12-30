"""0x57E370 CProjectile8511AC::CProjectile8511AC(this, const char* szResRef)
-- the spell-school travel projectile ctor (vtable 0x8511AC; evidence
docs/evidence/57E370.md).

Exe 0x57E370 (thiscall, ret 4): constructs a CString temp from szResRef
(CString_Construct 0x7FCC88, dest on the stack, char* arg), converts it
into a CResRef (0x78A970 chain) and pushes the two content dwords by value
to the CProjectileSingleTarget base ctor (0x578110, ret 8), destroys the
CString temp, stamps vtable 0x8511AC, m_visualEffect.sub_586A90(TRUE)
(this+0x2A2), m_animation->SequenceSet(0) ([this+0x192]), zeroes
+0x1BE/+0x1C2/+0x1D4, doubles m_speed (WORD +0x70 << 1), then
m_fireSoundRef = "" (dead), m_callBackProjectile = -1, m_sVisualEffect = "",
field_182 = -1, m_bHasHeight = 1, m_fireSoundRef = "TRA_02",
m_arrivalSoundRef = "".

Ours (src/CProjectile.cpp:5944): the same chain with the ++C temp in
compat CString; the exe CString_Construct and ours
??0CString@@QAE@PBD@Z are both stubbed to the single representation-
neutral store (temp.m_pchData = the seeded data pointer whose CStringData
header is at data-8: len/data/alloc are read for real by both CResRef
conversions), both CString dtors are inline_ok no-ops, ours' memcpy IAT
slot is action=copy inline_ok. The base ctor is stubbed both sides
(ret 8, the by-value CResRef content dwords compare). sub_586A90 and
SequenceSet are stubbed both sides (member this masked for the drifted
m_visualEffect offset, the BOOL/sequence args compare); CResRef
operator= runs real on both sides and writes the same 8-byte resrefs.
m_sVisualEffect's 4-byte MFC CString pointer store carries each image's
own empty singleton, so the string lane names its narrow span -- at the
same offset on both sides post-task-107 (0x17E, ours_span narrowed the
same way; guarded live against the build PDB in build()).
field_mapped through CProjectileSingleTarget/CProjectile.

Second read (listing 0x57E370-0x57E484 against src/CProjectile.cpp:5944):
same.  The CString temp, the CResRef made from it and passed to the base by
value, the temp destroyed, the vptr 0x8511AC, sub_586A90(TRUE),
SequenceSet(0), the three zeroed members, the speed doubled as a WORD, the
"" into m_fireSoundRef, INVALID_INDEX read twice from 0x851878 into
m_callBackProjectile and field_182, "" into m_sVisualEffect, the byte 1,
"TRA_02", "" into m_arrivalSoundRef.  New sets: an empty name, one of 2, 6
and 7 letters, speeds 0x8001, 0xFFFF, 0x4000 and 1.  7 sets EQUAL, 11 of 11
blocks.  Not tested: the bodies of the base ctor, 0x586A90, SequenceSet and
the CString ones (the name length is the fixture's, the ctor that counts it
is a stub).
"""

import struct

CASE = {
    'name': 'CProjectile8511AC::CProjectile8511AC',
    'short': 'Proj8511AC::ctor',
    'exe': 0x57E370,
    'ours': ('map', '??0CProjectile8511AC@@QAE@PBD@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile8511AC',
    'this_size': 0x2D0,
    'members': ('m_speed', 'm_fireSoundRef', 'm_arrivalSoundRef',
                'm_bHasHeight', 'm_callBackProjectile', 'field_182',
                'field_1BE', 'field_1C2', 'field_1D4', 'm_animation',
                'm_visualEffect', 'm_sVisualEffect'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [{'orig': 0x17E, 'ours': 0x17E,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0x17E, 0x182)}],
    'extra': {
        'base_orig': 0x578110,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'cstr_ctor_orig': 0x7FCC88,
        'cstr_ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cstr_dtor_orig': 0x7FCC1A,
        'cstr_dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'vfx_orig': 0x586A90,
        'vfx_ours': ('map', '?sub_586A90@IcewindCVisualEffect@@QAEXE@Z'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'memcpy_ours': ('import', 'memcpy'),
        'ls_orig': 0x84713C,
        'opass_orig': 0x7FCD57,
        'opass_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sr = blk_alloc(0x20)
    vidcell = blk_alloc(0x40)
    s = inp['s']
    srdata = sr + 0x10
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('szResRef', sr, 0x20, 'val')])
    # val pushes the first dword = the char-data pointer D; header at
    # {nRefs,len,alloc} = X+4/X+8/X+0xC so len sits at D-8 and chars at D.
    m.set_arg('szResRef', 0, struct.pack('<Iiii', srdata, 1, len(s), len(s))
              + bytes(s) + b'\0')
    off = ctx['off'][side]
    if side == 'ours':
        from pathlib import Path as _P
        import layout
        # post-task-107 ours == exe: the MFC CString member sits at 0x17E
        # on both sides (the lane's narrow span names exactly that dword)
        assert layout.our_offsets(_P(pe.path).with_suffix('.pdb'),
                                  CASE['this_class'])['m_sVisualEffect'][0] == 0x17E
    m.set_this(off['m_animation'], struct.pack('<I', vidcell))
    m.set_this(off['m_speed'], struct.pack('<H', inp.get('speed', 0x2A)))
    m.set_this(off['m_fireSoundRef'], struct.pack('<8B', *([0xEE] * 8)))
    m.set_this(off['m_arrivalSoundRef'], struct.pack('<8B', *([0xDD] * 8)))

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::CString(const char*)', 'kind': 'code',
                'addr': addrs['cstr_ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'IcewindCVisualEffect::sub_586A90', 'kind': 'code',
                'addr': addrs['vfx_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': addrs['ls_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-abjurt': dict(s=b'AbjurT', speed=0x2A),
    'set2-trapt': dict(s=b'TrapT', speed=0x7FFF),
    'set3-long': dict(s=b'abcdefghijkl', speed=0),
    # second read: the ends of the name and of the speed
    'set4-empty': dict(s=b'', speed=0x8001),
    'set5-short': dict(s=b'Ab', speed=0xFFFF),
    'set6-six': dict(s=b'ABCDEF', speed=0x4000),
    'set7-seven': dict(s=b'ABCDEFG', speed=1),
}
