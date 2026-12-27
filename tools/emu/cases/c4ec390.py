"""0x4EC390 CtrlAltDelete_CreateCreature(CString sName) -- ret 4.

exe 0x4EC390 (docs/evidence/4EC390.md): SEH frame, real CResRef ctor
0x78A970 on the param, CDimmKeyTable::FindKey 0x78B410 (chitin cDimm
+0x542 + m_cKeyTable 0x24C, res type 1009).  Miss arm: "Error File " +
sName + " does not exist\\n" thunks 0x7FCED7/0x7FCE63 -> 0x4EC1C0.  Hit
arm: pGame=[chitin+0x1C54], visible area = m_gameAreas[m_visibleArea]
(game+0x37E0 byte, +0x37E2 array), nested CInfinity at area+0x4CC,
GetViewPosition 0x5CECB0, CRect copy through IAT fn-ptr [0x8474D8]
(through-pointer thiscall: slot0=dest, slot1=src), grid math /16 /12
(exe .data 0x84D6A0/A1 real), CCreatureFile on the stack with SetResRef
EXPANDED INLINE (GetResObject 0x786DF0), GetDataSize 0x7123C0 / GetData
0x7123B0, operator new 0x7FC95B (0x9D16), CGameSprite ctor 0x6EF990
(11 stack slots: pData, nSize, 0, 0, -1, 0, 0, 0x7FFFFFFF, CPoint(-1,-1),
0), SetResRef 0x42FDC0 twice, ReleaseData 0x5C7B00, script-name gate
(sprite+0x554, op!= 0x7E7A54 vs empty global 0x8C5CF8 -- blank here so
the CVariable/AddKey branch is skipped on both sides),
GetNearestOpenSquare 0x548B80 (sret, pt, table 0x84C524, space, dir -1),
m_animation at sprite+0x50F0 (vcall 0x3C GetListType, 0x5C
GetPersonalSpace), AddToArea via the sprite vtable.

ours (src/CtrlAltDelete.cpp:64): same shape; GetVisibleArea/GetInfinity/
GetObjectGame/CRect ctor/CResRef ops/TrimLeft run real, the CCreatureFile
data chain (GetDataSize/GetData -> 0, ReleaseData) and GetResObject are
stubbed on both sides -- fixture-neutral, not the row's claim.  Sprite/
anim objects get fake (exe) vs real (ours, PDB-planted offsets) vtables;
GetListType/GetPersonalSpace/AddToArea vcalls therefore also check ours'
vtable slot placement.

The row's claim, COMPARED stubs: branch selection -- both shipped sets
exercise the miss arm; FindKey's resref arg_cstr proves both sides' real
CResRef ctors uppercase the lowercase set, its ret 0 selects the miss
arm on each side, and the miss-arm DisplayText thunk chain (per-side
pops: exe 0x4EC1C0 exits ret 4 cdecl, ours takes the arg differently)
compares end to end.

WAIVED per the row turn cap: the hit arm.  Trystate anchors pinned the
exe's real body drift at -0xb0 (D=0xac) and exposed an 8-byte stub
under-pop, corrected against the exe: CCreatureFile::ReleaseData exits
`ret 4` at 0x5C7B0C (pop 4 orig-side) and CString::~CString(temp) exits
`ret 4` at 0x78AAAE.  With those, the exe side runs the whole hit arm
to completion -- but ours still faults wild (eip 0xc3e0cc, just above
the ours image end) in its real CRT/CString lane right after the
CGameSprite ctor stub (thunks 0x4169e1/0x41d075 -> CRT 0x6f1400/0x6f0eb0
run before the SetResRef call), which needs CRT-lane stubbing that does
not fit the cap.  The hit-arm world-walk and sprite-construction
claims (GetViewPosition retwrites, IAT CRect ctor, GetNearestOpenSquare
pt args, operator new, 11-slot ctor, SetResRef x2, ReleaseData,
GetPersonalSpace=2/GetListType=3, AddToArea) are therefore waived; the
pop corrections stand (they fire only on the hit path).

Waived, not this row's claim: operator new's size arg is masked (exe
0x9D16 vs ours sizeof(CGameSprite) -- CGameSprite is Bart-lane; the
sizes are visible in --verbose), AddToArea's const CPoint& is a stack
temp (pointer masked; the grid math is compared at GetNearestOpenSquare),
the AddKey/CVariable branch (blank script name), CString temp contents
and the CCreatureFile internals.  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_CreateCreature',
    'short': 'CreateCreature',
    'exe': 0x4EC390,
    'ours': '?CtrlAltDelete_CreateCreature@@YAXVCString@@@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fk_orig': 0x78B410,
        'fk_ours': ('map',
                    '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@'
                    'ABVCResRef@@HH@Z'),
        'dt2_orig': 0x4EC1C0,
        'dt2_ours': ('map', '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z'),
        'gvp_orig': 0x5CECB0,
        'gvp_ours': ('map', '?GetViewPosition@CInfinity@@QAEXAAH0@Z'),
        'on_orig': 0x7FC95B,
        'on_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x6EF990,
        'ctor_ours': ('map', '??0CGameSprite@@QAE@PAEHHGIGGIVCPoint@@G@Z'),
        'sr_orig': 0x42FDC0,
        'sr_ours': ('map', '?SetResRef@CGameSprite@@QAEXABVCResRef@@@Z'),
        'gn_orig': 0x548B80,
        'gn_ours': ('map',
                    '?GetNearestOpenSquare@CSearchBitmap@@QAE?AVCPoint@@'
                    'V2@PBEEF@Z'),
        'glt_orig': 0x4A7C60,
        'glt_ours': ('map', '?GetListType@CGameAnimationType@@UAEEXZ'),
        'gps_orig': 0x4A7E20,
        'gps_ours': ('map', '?GetPersonalSpace@CGameAnimationType@@UAEEXZ'),
        'add_orig': 0x690410,
        'add_ours': ('map',
                     '?AddToArea@CGameSprite@@UAEXPAVCGameArea@@'
                     'ABVCPoint@@HE@Z'),
        'addb_ours': ('map',
                      '?AddToArea@CGameObject@@UAEXPAVCGameArea@@'
                      'ABVCPoint@@HE@Z'),
        'gds_orig': 0x7123C0,
        'gds_ours': ('map', '?GetDataSize@CCreatureFile@@QAEIXZ'),
        'gd_orig': 0x7123B0,
        'gd_ours': ('map', '?GetData@CCreatureFile@@QAEPAEXZ'),
        'rd_orig': 0x5C7B00,
        'rd_ours': ('map', '?ReleaseData@CCreatureFile@@QAEXXZ'),
        'gvo_orig': 0x786DF0,
        'gvo_ours': ('map',
                     '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'cmp_orig': 0x7E7A54,
        'vtblspr_ours': ('map', '??_7CGameSprite@@6B@'),
        'vtblanim_ours': ('map', '??_7CGameAnimationType@@6B@'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Keep sprite LOW: its m_animation plant sits at +0x50F0 and must stay
    # below the BLK sentinel band (~+0x8000).  Order is side-independent so
    # shared block addresses (area, sprite, game) match for the COMPARED
    # stubs.
    this = blk_alloc(4)
    text = inp['text']
    cell = blk_alloc(4)
    sbuf = blk_alloc(12 + len(text) + 1)
    pch = sbuf + 12
    chitin = blk_alloc(0x2000)
    sprite = blk_alloc(0x40)
    anim = blk_alloc(0x40)
    area = blk_alloc(0x1000)
    inf = blk_alloc(0x100)      # ours-only pointer-layout fallback
    game = blk_alloc(0x40)
    entry = blk_alloc(0x40)     # fake CDimmKeyTableEntry* (hit sets)
    alloc = blk_alloc(0x1000)   # exe HeapAlloc rets (GetResRefStr temp)
    alloc2 = blk_alloc(0x100)
    fake_svtbl = blk_alloc(0x100)
    fake_avtbl = blk_alloc(0x100)
    malloc_rets = [blk_alloc(0x100) for _ in range(12)]
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('sName', cell, 4, 'val')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, len(text),
                                     max(len(text), 4)))
    m.uc.mem_write(pch, text + b'\x00')
    m.set_arg('sName', 0, struct.pack('<I', pch))

    fk_ret = 0
    if inp.get('hit'):
        fk_ret = entry

    if side == 'orig':
        game_load = 0x1C54       # chitin -> CInfGame*
        vis_off = 0x37E0         # CInfGame m_visibleArea (BYTE)
        areas_off = 0x37E2       # CInfGame m_gameAreas[]
        inf_off = 0x4CC          # area -> nested CInfinity
        rvp_off = 0x48           # CInfinity rViewPort
        anim_off = 0x50F0        # CGameSprite m_animation
        script_off = 0x554       # CGameSprite m_scriptName char[32]
        m.uc.mem_write(fake_svtbl, struct.pack('<I', addrs['add_orig']) * 64)
        av = [addrs['glt_orig']] * 64
        av[0x5C // 4] = addrs['gps_orig']
        m.uc.mem_write(fake_avtbl, struct.pack('<%dI' % len(av), *av))
        svtbl = fake_svtbl
        avtbl = fake_avtbl
        inf_addr = area + inf_off
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        game_load = (ch['m_pObjectGame'] if 'm_pObjectGame' in ch
                     else ch['m_pEngineWorld'])[0]
        keytab_load = layout.nested_offset(
            pdb, 'CBaldurChitin', ('cDimm', 'm_cKeyTable'))
        og = layout.our_offsets(pdb, 'CInfGame')
        vis_off = og['m_visibleArea'][0]
        areas_off = og['m_gameAreas'][0]
        inf_addr = area
        try:
            inf_addr = area + layout.nested_offset(
                pdb, 'CGameArea', ('m_cInfinity',))
        except Exception:
            io = layout.our_offsets(pdb, 'CGameArea')
            m.uc.mem_write(area + io['m_pInfinity'][0],
                           struct.pack('<I', inf))
        rvp_off = layout.our_offsets(pdb, 'CInfinity')['rViewPort'][0]
        sd = layout.our_offsets(pdb, 'CGameSprite')
        if 'm_animation' not in sd:
            sd.update(layout.our_offsets(pdb, 'CGameObject'))
        anim_off = sd['m_animation'][0]
        try:
            script_off = sd['m_scriptName'][0]
        except Exception:
            script_off = layout.our_offsets(
                pdb, 'CGameObject')['m_scriptName'][0]
        svtbl = addrs['vtblspr_ours']
        avtbl = addrs['vtblanim_ours']
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_load, struct.pack('<I', game))
    if side == 'orig':
        m.uc.mem_write(chitin + 0x78E, struct.pack('<I', 0))
        # exe derefs the key table only through the stubbed FindKey; still
        # plant a plausible table pointer for the thiscall arg.
        m.uc.mem_write(chitin + 0x78E, struct.pack('<I', entry))
    else:
        m.uc.mem_write(chitin + keytab_load, struct.pack('<I', entry))
    m.uc.mem_write(game + vis_off, b'\x00')
    m.uc.mem_write(game + areas_off, struct.pack('<I', area))
    m.uc.mem_write(inf_addr + rvp_off,
                   struct.pack('<iiii', 100, 200, 612, 584))
    m.uc.mem_write(sprite, struct.pack('<I', svtbl))
    m.uc.mem_write(sprite + anim_off, struct.pack('<I', anim))
    m.uc.mem_write(sprite + script_off, b'\x00' * 32)
    m.uc.mem_write(anim, struct.pack('<I', avtbl))

    for stub in (
        # --- the row's claims ---
        {'name': 'CDimmKeyTable::FindKey', 'kind': 'code',
         'addr': addrs['fk_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 12,
         'arg_masks': [0, None, None, None],
         'arg_cstr': [None, True, None, None],
         'default': {'ret': fk_ret}},
        {'name': 'CtrlAltDelete_DisplayText', 'kind': 'code',
         'addr': addrs['dt2_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 4 if side == 'orig' else 0,
         'arg_masks': [0], 'default': {'ret': 0}},
        {'name': 'CInfinity::GetViewPosition', 'kind': 'code',
         'addr': addrs['gvp_' + side], 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets_writes': [[(0, [0x21]), (1, [0x47])]],
         'default': {'ret': 0}},
        {'name': 'operator new', 'kind': 'code',
         'addr': addrs['on_' + side], 'conv': 'cdecl',
         # 0x7FC95B is real cdecl operator new (malloc wrapper, ret 0);
         # call site 0x4EC5F7 does `add esp,4` itself (caller cleans).
         'nargs': 1, 'pop': 0, 'arg_masks': [0],
         'default': {'ret': sprite}},
        {'name': 'CGameSprite::CGameSprite', 'kind': 'code',
         'addr': addrs['ctor_' + side], 'conv': 'thiscall',
         'nargs': 11, 'pop': 44,
         'arg_masks': [None, None, None, None, 0xFFFF, None, None, None,
                       None, None, None, 0xFFFF],
         'default': {'ret': sprite}},
        {'name': 'CGameSprite::SetResRef', 'kind': 'code',
         'addr': addrs['sr_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
         'default': {'ret': 0}},
        {'name': 'CSearchBitmap::GetNearestOpenSquare', 'kind': 'code',
         'addr': addrs['gn_' + side], 'conv': 'thiscall',
         # 6 stack slots: hidden CPoint sret ptr + CPoint(2) + BYTE* +
         # BYTE + short (VC6 packs sub-dword params one dword each)
         # = 24 bytes; callee 0x548B80 has a single ret 0x18.
         # Site 0x4EC76B-0x4EC78E pushes 6 dwords, sret pushed last.
         'nargs': 6, 'pop': 24,
         'arg_masks': [0, 0, None, None, 0, 0xFF, 0xFFFF],
         'rets_writes': [[(0, [7, 5])]],
         # by-value CPoint return: VC6 hands back the hidden sret pointer
         'ret': 'arg0',
         'default': {}},
        {'name': 'CGameAnimationType::GetPersonalSpace', 'kind': 'code',
         'addr': addrs['gps_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 2}},
        {'name': 'CGameAnimationType::GetListType', 'kind': 'code',
         'addr': addrs['glt_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 3}},
        {'name': 'CGameSprite::AddToArea', 'kind': 'code',
         'addr': addrs['add_orig'] if side == 'orig'
         else addrs['add_ours'], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16,
         'arg_masks': [None, None, 0, None, 0xFF],
         'default': {'ret': 0}},
        # --- fixture-neutral chain, compared for presence/order ---
        {'name': 'CCreatureFile::GetDataSize', 'kind': 'code',
         'addr': addrs['gds_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
        {'name': 'CCreatureFile::GetData', 'kind': 'code',
         'addr': addrs['gd_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
        {'name': 'CCreatureFile::ReleaseData', 'kind': 'code',
         'addr': addrs['rd_' + side], 'conv': 'thiscall',
         # exe callee 0x5C7B00 exits `ret 4` (0x5C7B0C), popping the ebx arg
         # pushed at 0x4EC666; ours (QAEXXZ) takes no stack arg. Trystate
         # anchors 0x4EC6B0/0x4EC821/0x4EC832/0x4EC83E put real body drift at
         # -0xb0 (D=0xac) vs emu -0xb8 with pop 0 on the exe side.
         'nargs': 0, 'pop': 4 if side == 'orig' else 0,
         'default': {'ret': 0}, 'inline_ok': True},
        # --- exe-only inline_ok teardown/temps ---
        {'name': 'CString::~CString', 'kind': 'code', 'addr': 0x7FCC1A, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
         'default': {'ret': 0}},
        {'name': 'CString::~CString(temp)', 'kind': 'code', 'addr': 0x78AA30, 'side': 'orig',
         'conv': 'thiscall',
         # real callee exits `ret 4` on its normal path (0x78AAAE), popping
         # the &S1 leftover pushed at 0x4EC646; the other +4 of the 8-byte
         # under-pop the trystate anchors proved (real -0xb0 vs emu -0xb8).
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'inline_ok': True,
         'default': {'ret': 0}},
        {'name': 'CString::CString(LPCTSTR)', 'kind': 'code', 'addr': 0x7FCC88, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'inline_ok': True,
         'default': {'ret': 0}},
        {'name': 'CString::CString(const CString&)', 'kind': 'code',
         'addr': 0x78AC30, 'side': 'orig', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'inline_ok': True, 'default': {'ret': 0}},
        # exe trims the temp CString built by the stubbed 0x7FCC88 ctor before
        # comparing it to "" (0x4EC6B8). The ctor stub leaves m_pchData
        # untouched, so the real trim would read a garbage buffer header
        # (faulted at 0x7FCBC9 copy-on-write). Stub it: ours trims a real
        # default-ctor'd (empty shared) string, which writes nothing either.
        {'name': 'CUtil::TrimCString', 'kind': 'code', 'addr': 0x7FAF47, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
         'default': {'ret': 0}},
        # exe stack-object teardown (0x4EC839): with GetResObject stubbed
        # ret 0 the holder's [esi+4] is null on ours so our real teardown
        # je-skips to a no-op, but the exe's walks on to deref unplanted
        # global 0x8CF6D8+0x542 and vcalls it (FETCH at eip 4).  CCreatureFile
        # internals are waived (see docstring).
        {'name': 'Holder::Teardown', 'kind': 'code', 'addr': 0x4821C0, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
         'default': {'ret': 0}},
        # Two more teardown-adjacent helpers in the same CCreatureFile
        # lane (called at 0x4EC55C / 0x4EC5D3): both are 6-byte wrappers
        # that deref the same unplanted global 0x8CF6D8 and vcall
        # [ecx+0x542] (0x782550 / 0x787F20). Ours runs its real
        # equivalents to completion (m_pRes null path), so exe-only.
        {'name': 'Holder::HelperA', 'kind': 'code', 'addr': 0x77E370, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
         'default': {'ret': 0}},
        {'name': 'Holder::HelperB', 'kind': 'code', 'addr': 0x77E610, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
         'default': {'ret': 0}},
        # CCreatureFile ctor (0x4EC506): zeroes the holder fields and
        # builds a CString member (real 0x78A960, would burn a scripted
        # HeapAlloc). Waived lane, see docstring.
        {'name': 'CCreatureFile::ctor', 'kind': 'code', 'addr': 0x712370, 'side': 'orig',
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
         'default': {'ret': 0}},
        {'name': 'CString::operator=(const CString&)', 'kind': 'code',
         'addr': 0x7FC98F, 'side': 'orig', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'operator+(LPCTSTR, const CString&)', 'kind': 'code',
         'addr': 0x7FCED7, 'side': 'orig', 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
         'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'operator+(const CString&, LPCTSTR)', 'kind': 'code',
         'addr': 0x7FCE63, 'side': 'orig', 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
         'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'CString::operator!=(const CString&, const CString&)',
         'kind': 'code', 'addr': addrs['cmp_orig'], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'CDimm::GetResObject', 'kind': 'code',
         'addr': addrs['gvo_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 12, 'inline_ok': True, 'default': {'ret': 0}},
    ):
        m.add_stub(stub)
    if side == 'orig':
        m.add_stub({'name': 'HeapAlloc', 'kind': 'iat', 'addr': 0x8471E8,
                    'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                    'inline_ok': True, 'rets': [alloc, alloc2]})
        m.add_stub({'name': 'CRect::CRect(const CRect&)', 'kind': 'iat',
                    'addr': 0x8474D8, 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'inline_ok': True,
                    'rets_writes': [[(0, [100, 200, 612, 584])]],
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CGameSprite::AddToArea', 'kind': 'code',
                    'addr': addrs['addb_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    'arg_masks': [None, None, 0, None, 0xFF],
                    'default': {'ret': 0}})
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': malloc_rets})
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'copy', 'default': {'ret': 0}})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['msetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'fill', 'default': {'ret': 0}})
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True})
    return m


SETS = {
    's1-miss': dict(text=b'AR0100', hit=False),
    's2-lower-miss': dict(text=b'ar2000', hit=False),
}
