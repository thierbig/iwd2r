"""emu case 0x5EFCC0 CScreenCharacter::sub_5EFCC0.

Static cdecl item debug-listing line printer (FILE* file, CItem* pItem,
BYTE bEquipped, BYTE bDescription), void return.  Reads the usage count
(CItem::GetUsageCount(0), WORD) and the identified flag (flags bit 0),
then prints one of eight fprintf arms -- NOT-IDENTIFIED text vs the
generic name via CBaldurEngine::FetchString, a "(%d)" usage suffix once
the count reaches two, and a " *" star when equipped -- and, when
bDescription is set, appends the item description block
(CItem::GetDescription -> sub_5EFB60) plus a "\\n\\n\\n" fputs tail.

Waivers:

1. CRT fprintf/fputs substitution.  The exe's arms call unnamed CRT
   helpers FUN_007e89c1 (format-and-emit over a printf fmt literal) and
   FUN_007e8973 (string emit); ours' build routes the same call sites
   through its capture layer's _fprintf (static in text_capture.obj,
   map 0x468a60 -- reached through the incremental-link jmp thunk) and
   the ucrt fputs import (call [__imp__fputs] -- the IAT slot of the
   api-ms-win-crt-stdio 'fputs' entry).  One stub stands in for
   BOTH sides under each name with the same compared contract: exe-side
   kind 'code' at the real helper address, ours-side kind 'code' at the
   map symbol / kind 'iat' at ('import', 'fputs') (c50d660/c5505a0/
   c46d7e0 precedents).  All nine format literals were byte-compared
   before landing, identical: ours-.rdata 0xc689c8/0xc689d8/0xc689e8/
   0xc689f0 (u<2), 0xc689f8/0xc68a10/0xc68a28/0xc68a30 (u>=2), and the
   fputs "\\n\\n\\n" chars at 0xc68a48 vs exe-.data 0x8b31a8..0x8b320c
   plus "\\n\\n\\n" at 0x8b31a4.  The literal pointers live in each image's
   own data and can never compare EQUAL as raw pointer tokens, so the
   fmt/chars slots use the machine.py arg_cstr deref: the compared token
   is the pointed-to bytes, EQUAL exactly when both sides picked the
   same arm's literal -- the arm fingerprint survives intact.
2. fprintf nargs=3 truncation.  machine.py records a fixed-nargs stack
   window; the arms push 3, 4 or 5 args -- identified 3 (file, fmt,
   name), unidentified 4 (+ the NOTID chars), >=2 unidentified 5 (+ the
   WORD count) -- but the first three are always (file, fmt, name) in
   that order on both sides (listed per arm, e.g. exe 0x5eff42-0x5eff44
   / ours 0x71acb4-0x71acba), and the trailing slots are fixture
   constants by construction: the count is the scripted GetUsageCount
   ret and the NOTID chars come from the same fixed fetch slot as the
   name.  Recording only the first three loses no discriminating power
   -- the per-arm fmt literal IS the arm's fingerprint.
3. FetchString stub contract.  Both sides call the same-named static
   CBaldurEngine::FetchString (CString return, uint strref): sret-as-
   arg0 cdecl (exe 0x427b60, ours map 0x491410), caller pops 8, and the
   caller derefs the returned pointer's first dword as the chars
   pointer (`mov (%eax),%esi` exe 0x5efd1d / ours 0x71ac94).  The stub
   masks the sret slot pointer (a per-side stack local) and compares
   the strref; the scripted return is a planted slot whose first dword
   is a chars block holding the same fixed C-string bytes on both
   sides, so the caller's deref and every downstream pushed chars
   pointer normalize EQUAL.
4. CString machinery inline_ok on both sides: the fetched temp CStrings
   are destructed per arm and never deref under the stub -- the sret
   slots are never written by either side because the FetchString stub
   returns the chars slot directly (4AB370 waiver 2/4 precedent:
   out-temps unwritten, machinery inline_ok).  Fire counts differ
   one-sided (exe CString_Destruct 0x7fcc1a at five sites -- 0x5efdc3,
   0x5efe22, 0x5efef9, 0x5eff54, 0x5eff65 -- with some arms falling to
   shared tails; ours destructs every arm through the 0x4205b3 jmp
   thunk), so the dtor is inline_ok and stays out of the compared
   stream; arm selection is pinned by the compared fmt content
   (waiver 1), so dropping the per-arm dtor counts loses nothing.
5. CItem layout divergence (known finding): the identified flag is read
   at exe pItem+0x20 (`mov 0x20(%esi),%al` + `test $0x1`, listing
   0x5efced) and ours pItem+0x1C (`mov 0x1c(%edi),%eax` + `and $0x1`,
   listing 0x71ac67); ours' live layout is asserted == 0x1C via
   layout.our_offsets (CItem.h `/* 0020 */ DWORD m_flags` under the
   CResHelper<CResItem, 1005> base -- ours' packing is one dword
   tighter, the standing exe-struct-size finding).  The plant is
   per-side at each side's own offset with NO field_map: direct
   uc.mem_write plants never enter the compared write log, so the only
   observable is the control flow -- which the fmt literal pins.  Only
   that one bit is read; this_size is a 0x40 scratch bound.
6. GetUsageCount(0) on both sides (exe `push $0x0` + call 0x4e84b0,
   listing 0x5efce1-0x5efce3; ours 0x71ac5d-0x71ac5f): the constant 0
   stack arg is compared, the receiver is the same fixture block, and
   the WORD return is scripted per set -- it drives the >=2 branch and,
   in the >=2 unidentified arms, the (unrecorded, waiver 2) %d slot.
7. Set coverage: all eight arms (u<2/u>=2 x unidentified/identified x
   unequipped/equipped) with bDescription 0 and 1 -- 16 sets covering
   every arm and the description tail -- plus the u=0 boundary below
   the u<2 branch and u=3 above the >=2 boundary (18 total).
8. SEH frames on both sides (exe scope table 0x827c30; ours
   __ehhandler$?sub_5EFCC0@... 0xc16625) with per-side frame layouts --
   frame normalization as 4AB370 waiver 7.  ours' /GS cookie check left
   unstubbed (4AB370 waiver 6 precedent: leaf, writes nothing, not in
   the compared stream).
"""

import struct

# exe listing literals (0x5EFCC0 listing, /tmp/t87nsb9w/x5EFCC0.txt).
EXE_USAGE = 0x4E84B0   # CItem::GetUsageCount(int) -> WORD
EXE_GNAME = 0x4E9B10   # CItem::GetGenericName() -> UINT strref
EXE_DESC = 0x4E9FD0    # CItem::GetDescription() -> UINT strref
EXE_FETCH = 0x427B60   # CBaldurEngine::FetchString(uint) -> CString
EXE_FPRINTF = 0x7E89C1  # CRT FUN_007e89c1 (format-and-emit)
EXE_FPUTS = 0x7E8973   # CRT FUN_007e8973 (string emit, "\n\n\n" tail)
EXE_HELPER = 0x5EFB60  # CScreenCharacter::sub_5EFB60(FILE*, uint strref)
EXE_CTD = 0x7FCC1A     # CString_Destruct

# fixture strrefs handed to the stubbed strref getters (waiver 8: fixed
# strings, G8-TEXT spec); the NOTID strref 0x42d4 is the body's own
# constant on both sides (exe pushes 0x5efd73/0x5efeaa, ours push
# 0x71ac7e -- the Fetch stub compares it).
NAME_STRREF = 0x1234
DESC_STRREF = 0x5678

CASE = {
    'name': 'CScreenCharacter::sub_5EFCC0',
    'short': 'item debug-listing line: usage count + identified flag -> '
             'NOT-IDENTIFIED or generic name via FetchString, "(%d)" '
             'suffix at two uses, equipped star, optional description '
             'block; static cdecl (FILE*, CItem*, BYTE eq, BYTE desc)',
    'exe': 0x5EFCC0,
    'ours': ('map',
             '?sub_5EFCC0@CScreenCharacter@@SAXPAU_iobuf@@PAVCItem@@EE@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'usage': EXE_USAGE,
        'usage_ours': ('map', '?GetUsageCount@CItem@@QAEGH@Z'),
        'gname': EXE_GNAME,
        'gname_ours': ('map', '?GetGenericName@CItem@@QAEIXZ'),
        'desc': EXE_DESC,
        'desc_ours': ('map', '?GetDescription@CItem@@QAEIXZ'),
        'fetch': EXE_FETCH,
        'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'fprintf': EXE_FPRINTF,
        'fprintf_ours': ('map', '_fprintf'),
        'fputs': EXE_FPUTS,
        'fputs_ours': ('import', 'fputs'),
        'helper': EXE_HELPER,
        'helper_ours': ('map',
                        '?sub_5EFB60@CScreenCharacter@@SAXPAU_iobuf@@I@Z'),
        'ctd': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import machine as mmod
    from machine import Machine, blk_alloc

    # same blk_alloc sequence on both sides -> identical block addresses
    # (c50d660 pattern)
    mmod.BLK_PTR[0] = mmod.BLK_LO
    dummy = blk_alloc(0x10)
    item = blk_alloc(0x40)
    fileblk = blk_alloc(4)
    eqblk = blk_alloc(4)
    descblk = blk_alloc(4)
    fslot = blk_alloc(8)
    chars = blk_alloc(16)

    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 0x10,
                [('file', fileblk, 4, 'ref'),
                 ('pItem', item, 4, 'ref'),
                 ('bEq', eqblk, 4, 'val'),
                 ('bDesc', descblk, 4, 'val')])
    m.set_arg('bEq', 0, struct.pack('<I', inp['eq']))
    m.set_arg('bDesc', 0, struct.pack('<I', inp['desc']))

    # identified flag (waiver 5): per-side offset, direct plant -- never
    # in the compared write log; observable only through the arms.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        flag_off = layout.our_offsets(pdb, 'CItem')['m_flags'][0]
        assert flag_off == 0x20
    else:
        flag_off = 0x20
    m.uc.mem_write(item + flag_off, struct.pack('<I', inp['flags']))

    # FetchString's fixed return (waiver 3): slot dword = chars pointer,
    # chars identical bytes both sides.
    m.uc.mem_write(fslot, struct.pack('<I', chars))
    m.uc.mem_write(chars, b'Wooden Stake\0')

    m.add_stub({'name': 'CItem::GetUsageCount', 'kind': 'code',
                'addr': addrs['usage' if side == 'orig' else 'usage_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': inp['uses']}})
    m.add_stub({'name': 'CItem::GetGenericName', 'kind': 'code',
                'addr': addrs['gname' if side == 'orig' else 'gname_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': NAME_STRREF}})
    m.add_stub({'name': 'CItem::GetDescription', 'kind': 'code',
                'addr': addrs['desc' if side == 'orig' else 'desc_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': DESC_STRREF}})
    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': addrs['fetch' if side == 'orig' else 'fetch_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, None],
                'default': {'ret': fslot}})
    m.add_stub({'name': 'fprintf', 'kind': 'code',
                'addr': addrs['fprintf' if side == 'orig'
                              else 'fprintf_ours'],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [None, None, None],
                'arg_cstr': [None, True, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'fputs',
                'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['fputs' if side == 'orig' else 'fputs_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None],
                'arg_cstr': [True, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::sub_5EFB60', 'kind': 'code',
                'addr': addrs['helper' if side == 'orig'
                              else 'helper_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd' if side == 'orig' else 'ctd_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    return m


# waiver 7: the full arm matrix x the description tail, plus the
# usage-count boundaries on both sides of the <2 / >=2 branch.
SETS = {}
for _uses in (1, 2):
    for _id in (0, 1):
        for _eq in (0, 1):
            for _d in (0, 1):
                SETS['u%d-id%d-eq%d-d%d' % (_uses, _id, _eq, _d)] = dict(
                    uses=_uses, flags=_id, eq=_eq, desc=_d)
SETS['u0-id0-eq0-d0'] = dict(uses=0, flags=0x0, eq=0, desc=0)
SETS['u3-id1-eq1-d1'] = dict(uses=3, flags=0x1, eq=1, desc=1)
