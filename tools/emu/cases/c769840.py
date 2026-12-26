"""CASE 0x769840 CSpawn::Zark() -> void

(ours ?Zark@CSpawn@@QAEXXZ, src/CSpawn.cpp:711; the CSpawn reset used by
~CSpawn and every Parse/Read failure path.  Body decode,
ghidra-exports/decompile/769840.c + ours source:

  - 14 scalar clears, proven by state with NEIGHBOR cells planted: exe
    writes a dword 0 at this+0x10 (DataIsValid, 769840.c:9), nine BYTE
    zeros at this+0x90..0x98 (mAlignment..mEA, 769840.c:10-18) and four
    dword zeros at this+0xCA/0xCE/0xD2/0xD6 (the death modifiers,
    769840.c:19-22).  All 14 cells plus every adjacent released pointer
    field (0x9A sits two bytes past BYTE 0x98) are planted nonzero, so
    an over-wide ours store would corrupt a neighbor and DIFF.
  - mSpawnPointArray.Zark() (769840.c:24-34): loops m_nSize (this+0xE6)
    elements of m_pData (this+0xE2), dispatching `call [vtable+0]` with
    flag 1 on each non-NULL element, then the CPtrArray clear tail.
    Driven in the 'loop' set with one element whose vtable points at a
    SYNTHETIC dispatch target on BOTH sides (STUB_PAGE 0x61000800 --
    not a real function on either image; the exe CSpawnPoint deleting
    dtor address is unverified).  What is compared is the dispatch
    itself: the vtable slot deref, the this pointer, flag 1, the
    thiscall pop and the returned 0 -- one 'del-point' record per side.
  - the clear tail runs REAL on both sides: exe 2x CPtrArray::SetSize
    (0x7FBC5F) + 2x CStringArray clear (0x7FBA21) on empty/null arrays,
    ours ?Zark@CSpawnPointArray + the two compat CStringArray::RemoveAll
    inline tails.  Both sides' frees go through stubbed delete helpers
    (exe 0x7FC984 / ours ??3@YAXPAX@Z) marked inline_ok so nothing is
    really freed and the planted element blocks survive symmetrically;
    both sides zero the same cells (m_pData/m_nSize/+0xC).
  - 20 pointer releases.  ours calls the three out-of-line
    _SpawnReleasePointer<CSpawnVar/CString/CSpawnPointVar> templates;
    exe inlines 15 of them (769840.c:37-96: null check OUTSIDE the
    call, field nulled inline after the call, callee = the deleting
    dtor 0x769A80 / 0x76C1E0 / 0x76C200) and keeps 5 out-of-line
    (769840.c:97-101: 0x76C180 x4 + 0x76C1B0 x1, which null the field
    THEMSELVES).  Call SHAPE therefore diverges (arg counts differ,
    release ORDER differs: exe does A6/AA/AE/B2 before 9E/A2), so every
    release stub is marked inline_ok and the releases are proven
    through the state lane instead: all 20 fields are planted non-NULL
    in every set, the stubs null them (writes-through-arg0), and the
    final state must show all 20 zeroed with the pointee blobs intact.

Fixture: zero-filled sizeof(CSpawn) receiver, every ours field offset
asserted against the exe literal via layout.nested_offset (the header
/* 00xx */ comments are claims, this case checks them).  Twenty 16-byte
pointee blobs with per-field fill; three sets: clear-fields,
clear-fields (different seed, BYTE/DWORD width proof), loop (adds the
one-element mSpawnPointArray dispatch on top of the full field clears).
"""

import struct

CASE = {
    'name': 'CSpawn::Zark',
    'short': 'CSpawnZark',
    'exe': 0x769840,
    'ours': ('map', '?Zark@CSpawn@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CSpawn',
    'this_size': 0x142,
    'members': ('DataIsValid', 'mAlignment', 'mTeam', 'mFaction',
                'mSpecifics', 'mGender', 'mClass', 'mRace', 'mGeneral',
                'mEA', 'mDeathMurderModifier', 'mDeathLadyModifier',
                'mDeathLawModifier', 'mDeathGoodModifier',
                'mSpawnPointArray',
                'mpSearchKeyVar', 'mpSearchQtyVar', 'mpCreateQtyScope',
                'mpCreateQtyLabel', 'mpScriptName', 'mpOverrideScript',
                'mpSpecial2Script', 'mpCombatScript', 'mpSpecial3Script',
                'mpMovementScript', 'mpSpecial1Script', 'mpTeamScript',
                'pPointIndexScope', 'pPointIndexLabel',
                'mpExplicitSpawnPoint', 'pExplicitSpawnFacingScope',
                'pExplicitSpawnFacingLabel', 'mpSpawnPointStorage',
                'pSpawnFacingStorageScope', 'pSpawnFacingStorageLabel'),
    'field_mapped': True,
    'returns': 'void',
    'vptr_norm': False,
    'extra': {
        'delvar_orig': 0x769A80,
        'delvar_ours': ('map', '??$_SpawnReleasePointer@VCSpawnVar@@@@YAXAAPAVCSpawnVar@@@Z'),
        'delcstr_inline_orig': 0x76C1E0,
        'delcstr_out_orig': 0x76C180,
        'delcstr_ours': ('map', '??$_SpawnReleasePointer@VCString@@@@YAXAAPAVCString@@@Z'),
        'delpointvar_inline_orig': 0x76C200,
        'delpointvar_out_orig': 0x76C1B0,
        'delpointvar_ours': ('map', '??$_SpawnReleasePointer@VCSpawnPointVar@@@@YAXAAPAVCSpawnPointVar@@@Z'),
        'gendel_orig': 0x7FC984,
        'gendel_ours': ('map', '??3@YAXPAX@Z'),
    },
}

# exe offsets, ghidra-exports/decompile/769840.c lines 9-101
SCALARS = (          # (name, offset, width)
    ('DataIsValid', 0x10, 4),
    ('mEA', 0x90, 1), ('mGeneral', 0x91, 1), ('mRace', 0x92, 1),
    ('mClass', 0x93, 1), ('mGender', 0x94, 1), ('mSpecifics', 0x95, 1),
    ('mFaction', 0x96, 1), ('mTeam', 0x97, 1), ('mAlignment', 0x98, 1),
    ('mDeathGoodModifier', 0xCA, 4), ('mDeathLawModifier', 0xCE, 4),
    ('mDeathLadyModifier', 0xD2, 4), ('mDeathMurderModifier', 0xD6, 4),
)
FIELDS = (           # (name, offset) -- 20 released pointers
    ('mpSearchKeyVar', 0x64), ('mpSearchQtyVar', 0x68),
    ('mpCreateQtyScope', 0x84), ('mpCreateQtyLabel', 0x88),
    ('mpScriptName', 0x8C), ('mpOverrideScript', 0x9A),
    ('mpSpecial1Script', 0x9E), ('mpTeamScript', 0xA2),
    ('mpSpecial2Script', 0xA6), ('mpCombatScript', 0xAA),
    ('mpSpecial3Script', 0xAE), ('mpMovementScript', 0xB2),
    ('pPointIndexScope', 0x10A), ('pPointIndexLabel', 0x10E),
    ('mpExplicitSpawnPoint', 0x112),
    ('pExplicitSpawnFacingScope', 0x116), ('pExplicitSpawnFacingLabel', 0x11A),
    ('mpSpawnPointStorage', 0x11E),
    ('pSpawnFacingStorageScope', 0x122), ('pSpawnFacingStorageLabel', 0x126),
)
DISPATCH_STUB = 0x61000800      # synthetic vtable target, BOTH sides
DISPATCH_VTBL = 0x61000F00      # planted vtable block, outside 'heap'


SETS = {
    'clear-fields':  {'seed': 0x33, 'fill': 0x40, 'loop': 0},
    'clear-fields2': {'seed': 0x5A, 'fill': 0x80, 'loop': 0},
    'loop':          {'seed': 0x71, 'fill': 0xC0, 'loop': 1},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    blobs = [blk_alloc(0x10) for _ in FIELDS]
    if inp['loop']:
        elem = blk_alloc(4)
        obj = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    ours = side != 'orig'
    if ours:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        for name, off, _w in SCALARS:
            got = layout.nested_offset(pdb, 'CSpawn', (name,))
            assert got == off, (name, hex(got), hex(off))
        for name, off in FIELDS:
            got = layout.nested_offset(pdb, 'CSpawn', (name,))
            assert got == off, (name, hex(got), hex(off))
        arr = layout.nested_offset(pdb, 'CSpawn', ('mSpawnPointArray',))
        assert arr == 0xDE, hex(arr)

    # scalars: distinct nonzero bytes/dwords per set (width proof)
    for i, (name, off, w) in enumerate(SCALARS):
        v = (inp['seed'] + i) & 0xFF
        m.uc.mem_write(this + off, v.to_bytes(w, 'little'))
    # 20 released pointers, all non-NULL, distinct filled pointee blobs
    for i, (_name, off) in enumerate(FIELDS):
        m.uc.mem_write(this + off, struct.pack('<I', blobs[i]))
        m.uc.mem_write(blobs[i], bytes([(inp['fill'] + i) & 0xFF]) * 0x10)
    if inp['loop']:
        m.uc.mem_write(this + 0xDE + 4, struct.pack('<I', elem))
        m.uc.mem_write(this + 0xDE + 8, struct.pack('<i', 1))
        m.uc.mem_write(elem, struct.pack('<I', obj))
        m.uc.mem_write(obj, struct.pack('<I', DISPATCH_VTBL) + b'\x5A' * 12)
        m.uc.mem_write(DISPATCH_VTBL, struct.pack('<II', DISPATCH_STUB,
                                                  DISPATCH_STUB))

    # virtual-dispatch target for mSpawnPointArray element deletes:
    # synthetic on BOTH sides (DISPATCH_STUB is not a real address on
    # either image); the compared claim is the dispatch shape (this,
    # flag 1, thiscall pop, ret) -- the only stub kept in the call lane.
    m.add_stub({'name': 'del-point', 'kind': 'func', 'addr': DISPATCH_STUB,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe inline release arms: callee = deleting dtor, this = the
        # pointee, one stack flag; the FIELD is nulled by real inline
        # code after the call, so no writes here.
        m.add_stub({'name': 'del-spawnvar-in', 'kind': 'func',
                    'addr': addrs['delvar_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'del-cstr-in', 'kind': 'func',
                    'addr': addrs['delcstr_inline_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'del-pointvar-in', 'kind': 'func',
                    'addr': addrs['delpointvar_inline_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'inline_ok': True,
                    'default': {'ret': 0}})
        # exe out-of-line release helpers: this = CSpawn, stack0 = &field
        # (compared), the helper nulls the field itself -> emulate via
        # writes-through-arg0.
        m.add_stub({'name': 'del-cstr-out', 'kind': 'func',
                    'addr': addrs['delcstr_out_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0, 0xFFFFFFFF],
                    'inline_ok': True,
                    'default': {'ret': 0, 'writes': [(0, [0])]}})
        m.add_stub({'name': 'del-pointvar-out', 'kind': 'func',
                    'addr': addrs['delpointvar_out_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 0,
                    'arg_masks': [0, 0xFFFFFFFF], 'inline_ok': True,
                    'default': {'ret': 0, 'writes': [(0, [0])]}})
    else:
        # ours: all three templates are out-of-line cdecl free fns over
        # Thing*&; every release (inline-tagged or not) funnels through
        # them, and the field nulling happens INSIDE the (stubbed)
        # template -> writes-through-arg0.
        m.add_stub({'name': 'del-spawnvar-tmpl', 'kind': 'func',
                    'addr': addrs['delvar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0xFFFFFFFF],
                    'inline_ok': True,
                    'default': {'ret': 0, 'writes': [(0, [0])]}})
        m.add_stub({'name': 'del-cstr-tmpl', 'kind': 'func',
                    'addr': addrs['delcstr_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0xFFFFFFFF],
                    'inline_ok': True,
                    'default': {'ret': 0, 'writes': [(0, [0])]}})
        m.add_stub({'name': 'del-pointvar-tmpl', 'kind': 'func',
                    'addr': addrs['delpointvar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0xFFFFFFFF],
                    'inline_ok': True,
                    'default': {'ret': 0, 'writes': [(0, [0])]}})
    # shared CRT-level delete helper behind the clear tails: never
    # really frees, never recorded (the exe fires it even on NULL
    # m_pData; ours only on non-NULL).
    m.add_stub({'name': 'gen-del', 'kind': 'func',
                'addr': addrs['gendel_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'default': {'ret': 0}})
    return m
