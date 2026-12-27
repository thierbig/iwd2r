"""0x4ED500 CtrlAltDelete_AddItem(CString sItem, WORD w1, w2, w3) -- ret 0x10.

exe 0x4ED500 (docs/evidence/4ED500.md): cdecl, callee destructs the
16 bytes of params.  Same front half as CreateItem 0x4EC870: g_pBaldurChitin
(0x8CF6DC) -> CInfGame via chitin+0x1C54, real CResRef ctor 0x78A970, then
CDimmKeyTable::FindKey 0x78B410 (chitin+0x78E, res type 0x3ED = 1005).
Miss arm: "Error File " + sItem + " does not exist\\n" (op+ thunks
0x7FCED7/0x7FCE63, literals 0x8abd2c/0x8abd18), then -- unlike
0x4EC870/0x4EC250, which call the 0x4EC1C0 wrapper -- the wrapper's body
is INLINED: CString_Construct 0x7FCC88 builds the empty-string name temp
(0x8C5CF8 literal, 0x4ed5a4) and the engine CScreenWorld::DisplayText
0x692460 is called directly (0x4ed5cc; thiscall, callee pops 16, receiver
[chitin+0x1C88] = GetScreenWorld; args = (&name, &msg, lMarker, flag) with
lMarker = [0x84C960] -- initialized -1 -- and flag = ebp = 0, xor'd at
0x4ed52c).  Ours called the wrapper; fixed to inline the same call.

Hit arm is identical in shape to 0x4EC870: nCharacters = WORD game+0x3846,
ids = WORD game+0x382E (12 portraits), array receiver lea ebx,[game+0x372C]
(m_cObjectArray embedded in CInfGame); per member CGameObjectArray::GetDeny
0x599C70 (pushes the portrait id, flag byte dl = [0x851873] THREAD_ASYNCH,
&object stack local, timeout -1; retries while AL == SHARED byte[0x851870]
= 4, DENIED is not retried, non-SUCCESS skips the member); scans the denied
sprite for the first NULL personal-inventory slot at sprite+0x4B20
(m_equipment.m_items[18+n], 24 = WORD[0x855128]); free slot -> operator
new(0xEE) 0x7FC95B guarded by test ebp,ebp / je 0x4ed6a9 (a NULL
allocation skips the ctor but the store still runs, storing 0 -- dead
here: the new stub returns the planted item), temp CResRef 0x78A970,
CItem ctor 0x4E7E90 (CResRef by value = 8 bytes = 2 slots + 3 WORDs +
BYTE + UINT = 28 stack bytes) stored at sprite+0x4B20+nSlot*4 (0x4ed6e8),
ReleaseDeny 0x59A010.  No free slot -> ReleaseDeny only.  One item is
placed per call.  The listing's INVALID_INDEX arm 0x4ED60C is unreachable
and omitted.  Epilogue: param CString dtor 0x7FCC1A + ret 0x10.

The row's claims, COMPARED stubs: branch selection (FindKey ret flips
the hit/miss arm -- the miss sets call DisplayText 1x and GetDeny 0x,
the hit sets call DisplayText 0x and GetDeny 1x or 2x); FindKey's
resref arg_cstr proves both sides' real CResRef ctors uppercase the
lowercase set (texts are 7 chars: arg_cstr reads until NUL and the
8-char DAGGER01 exactly fills the 8-byte CResRef with no internal NUL,
so it would compare per-side stack garbage past the temp); the
do/while SHARED retry (denyRets [4, 0]); the scan honours a busy slot0
and stops at the first NULL (store lands in slot 1); the no-slot arm
runs 24 iterations then ReleaseDeny without a store; and the store
itself -- a real CPU write compared at absolute heap offsets -- lands
at sprite+0x4B20+nSlot*4 with the CItem ctor ret on both sides (exe
literal 0x4B20 = m_equipment.m_items+18*4; ours resolved live from the
PDB via layout.nested_offset ('m_equipment','m_items'), which lands on
the same 0x4B20 in this worktree -- a layout drift diverges the store
address and the case goes DIFF).  The DisplayText receiver token
(planted world screen) and the lMarker/flag pair (-1, 0) are compared;
the two CString& argument addresses are masked (single-deref pointers,
c4ec1c0 precedent).  m_nCharacters/m_characterPortraits/chitin-game/
key-table/game-load/world-screen offsets are planted exe-literal vs
ours-PDB-live the same way.

Fixture-neutral, stubbed both sides: GetDeny/ReleaseDeny (the deny
lane was pinned by c502570; the array receiver is masked 0 there),
the CItem ctor (Bart lane; receiver + the 3 use-count WORDs compared
at 0xFFFF width, the CResRef stack slots compared full so the ctor
input is checked), operator new (size arg masked: exe 0xEE vs ours
sizeof(CItem), visible in --verbose), and the CString
ctor/dtor/op= thunks + exe-only op+ teardown.  Waived, not this row's
claim: CItem ctor internals (Bart lane), GetDeny/ReleaseDeny internals,
the DENIED-not-retried arm (status 0 covers the SUCCESS path; SHARED=4
exercised), the INVALID_INDEX arm (unreachable: m_nCharacters <= 12),
DisplayText internals (CScreenWorld is Bart lane; pinned by c4ec1c0),
and CString temp contents.  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_AddItem',
    'short': 'AddItem',
    'exe': 0x4ED500,
    'ours': '?CtrlAltDelete_AddItem@@YAXVCString@@GGG@Z',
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
        # engine CScreenWorld::DisplayText, called DIRECTLY by the miss
        # arm (0x4ed5cc) -- the 0x4EC1C0 wrapper's body inlined (c4ec1c0
        # pinned the receiver/marker/flag pair).
        'dt2_orig': 0x692460,
        'dt2_ours': ('map',
                     '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                     'ABVCString@@0HE@Z'),
        # exe-only: 0x7FCC88 is a body-less MFC import thunk (c4ec250);
        # ours' CString(const char*) ctor must run REAL on the miss arm --
        # ours' compat operator+(const char*, const CString&) is
        # `CString r(a); r += b;`, so a stubbed ctor leaves r.m_pData
        # uninitialized and the real CString::Append faults (seen at
        # 0x9029d0 in the first run).  The real ctor feeds from the
        # malloc/free/memcpy kit below, like c4ec250's.
        'cstrctor_orig': 0x7FCC88,
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'on_orig': 0x7FC95B,
        'on_ours': ('map', '??2@YAPAXI@Z'),
        'ctori_orig': 0x4E7E90,
        'ctori_ours': ('map', '??0CItem@@QAE@VCResRef@@GGGHI@Z'),
        'gdeny_orig': 0x599C70,
        'gdeny_ours': ('map',
                       '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                       'I@Z'),
        'rdeny_orig': 0x59A010,
        'rdeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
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
    # BLK holds only scratch (this/arg cells, alloc rets): BLK writes are
    # 'other' and invisible to final_state.  chitin/game/sprite go to the
    # scratch HEAP (compared at absolute offsets) via side-independent
    # preseed order so shared addresses match.
    this = blk_alloc(4)
    screen = blk_alloc(0x200)    # planted world screen (receiver token)
    text = inp['text']
    cell = blk_alloc(4)
    wc1 = blk_alloc(4)
    wc2 = blk_alloc(4)
    wc3 = blk_alloc(4)
    sbuf = blk_alloc(12 + len(text) + 1)
    pch = sbuf + 12
    malloc_rets = [blk_alloc(0x100) for _ in range(12)]
    alloc = blk_alloc(0x1000)    # exe HeapAlloc rets (CResRef temp lane)
    alloc2 = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('sItem', cell, 4, 'val'), ('w1', wc1, 4, 'val'),
                 ('w2', wc2, 4, 'val'), ('w3', wc3, 4, 'val')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, len(text),
                                     max(len(text), 4)))
    m.uc.mem_write(pch, text + b'\x00')
    m.set_arg('sItem', 0, struct.pack('<I', pch))
    m.set_arg('w1', 0, struct.pack('<I', 0x11))
    m.set_arg('w2', 0, struct.pack('<I', 0x22))
    m.set_arg('w3', 0, struct.pack('<I', 0x33))

    chitin = m.preseed_heap(0x2000, b'', 0)
    game = m.preseed_heap(0x3900, b'', 0)
    sprite = m.preseed_heap(0x4C00, b'', 0)
    item = m.preseed_heap(0x100, b'', 0)
    fkey = m.preseed_heap(0x20, b'', 0)

    if side == 'orig':
        game_load = 0x1C54       # chitin -> CInfGame*
        keytab = 0x78E           # embedded cDimm +0x542 + m_cKeyTable 0x24C
        screen_load = 0x1C88     # chitin -> world screen (GetScreenWorld)
        nchars = 0x3846          # CInfGame m_nCharacters (WORD)
        portraits = 0x382E       # CInfGame m_characterPortraits (WORD[12])
        equip = 0x4B20           # sprite + m_equipment.m_items + 18*4
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        game_load = ch['m_pObjectGame'][0]
        keytab = layout.nested_offset(
            pdb, 'CBaldurChitin', ('cDimm', 'm_cKeyTable'))
        screen_load = ch['m_pEngineWorld'][0]
        og = layout.our_offsets(pdb, 'CInfGame')
        nchars = og['m_nCharacters'][0]
        portraits = og['m_characterPortraits'][0]
        equip = (layout.nested_offset(
            pdb, 'CGameSprite', ('m_equipment', 'm_items')) + 18 * 4)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_load, struct.pack('<I', game))
    m.uc.mem_write(chitin + keytab, struct.pack('<I', fkey))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    m.uc.mem_write(game + nchars, struct.pack('<H', 1))
    m.uc.mem_write(game + portraits, struct.pack('<H', 0x4A))
    if inp.get('full'):
        # all 24 personal-inventory slots busy -> scan finds no free slot
        slots = [0xDEAD1100 + i for i in range(24)]
    else:
        # slot0 busy -> scan skips it and must stop at slot1 (store site)
        slots = [0xC0FFEE] + [0] * 23
    m.uc.mem_write(sprite + equip,
                   struct.pack('<24I', *slots))

    fk_ret = fkey if inp.get('hit') else 0

    for stub in (
        # --- the row's claims ---
        {'name': 'CDimmKeyTable::FindKey', 'kind': 'code',
         'addr': addrs['fk_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 12,
         'arg_masks': [0, None, None, None],
         'arg_cstr': [None, True, None, None],
         'default': {'ret': fk_ret}},
        {'name': 'CScreenWorld::DisplayText(4)', 'kind': 'code',
         'addr': addrs['dt2_' + side], 'conv': 'thiscall',
         # receiver compares via the planted screen; the two const
         # CString& addresses are masked (single-deref pointers);
         # lMarker ([0x84C960] = -1 initialized vs ours' constant -1)
         # and the flag (ebp = 0 vs FALSE) compare.
         'nargs': 4, 'pop': 16, 'arg_masks': [None, 0, 0, None, None],
         'default': {'ret': 0}},
        {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
         'addr': addrs['gdeny_' + side], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16,
         # array `this` masked to 0 (c502570: embedded-array receivers
         # are fixture-shaped); the BYTE flag compares at its width
         # because ours' codegen pushes ecx with a dead high word.
         'arg_masks': [0, None, 0xFF, None, None],
         # 'rets' is a TOP-LEVEL spec key (machine.py reads spec.get('rets')
         # -- the 'default' dict only supplies 'ret'/'writes'), so the
         # s3 [SHARED=4, SUCCESS=0] sequence really drives the exe's
         # `cmp al, byte [0x851870] / je` retry loop.
         'rets': list(inp['denyRets']),
         'default': {'writes': [(2, [sprite])]}},
        {'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
         'addr': addrs['rdeny_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 12,
         'arg_masks': [0, None, None], 'default': {'ret': 0}},
        # --- fixture-neutral chain, compared for presence/order ---
        {'name': 'operator new', 'kind': 'code',
         'addr': addrs['on_' + side], 'conv': 'cdecl',
         # 0x7FC95B is real cdecl operator new (malloc wrapper); the exe
         # call site does `add esp,4` itself (caller cleans).
         'nargs': 1, 'pop': 0, 'arg_masks': [0],
         'default': {'ret': item}},
        {'name': 'CItem::CItem', 'kind': 'code',
         'addr': addrs['ctori_' + side], 'conv': 'thiscall',
         # receiver + 2 CResRef slots (full compare: the ctor input) +
         # 3 WORD use-counts (0xFFFF: VC6 pushes sub-dwords with dead
         # high words) + BYTE + UINT.
         'nargs': 7, 'pop': 28,
         'arg_masks': [None, None, None, 0xFFFF, 0xFFFF, 0xFFFF,
                       None, None],
         'default': {'ret': item}},
        # --- CString teardown + exe-only op+ teardown ---
        {'name': 'CString::~CString', 'kind': 'code',
         # ours' dtor MUST be stubbed -- a real Release would free the
         # LOCKED planted buffer (c4ec250 precedent).
         'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'CString::operator=(const CString&)', 'kind': 'code',
         'addr': 0x7FC98F, 'side': 'orig', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'operator+(LPCTSTR, const CString&)', 'kind': 'code',
         'addr': 0x7FCED7, 'side': 'orig', 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
         'inline_ok': True, 'default': {'ret': 0}},
        {'name': 'operator+(const CString&, LPCTSTR)', 'kind': 'code',
         'addr': 0x7FCE63, 'side': 'orig', 'conv': 'stdcall', 'nargs': 3, 'pop': 12,
         'inline_ok': True, 'default': {'ret': 0}},
    ):
        m.add_stub(stub)
    if side == 'orig':
        # exe-only: see the cstrctor_orig note -- ours' ctor runs real
        # (the malloc kit feeds its AllocateExact).
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cstrctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'HeapAlloc', 'kind': 'iat', 'addr': 0x8471E8,
                    'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                    'inline_ok': True, 'rets': [alloc, alloc2]})
    else:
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
    's1-miss': dict(text=b'DAGGER0', hit=False, denyRets=[0], full=False),
    's2-lower-miss': dict(text=b'dagger0', hit=False, denyRets=[0],
                          full=False),
    's3-hit': dict(text=b'DAGGER0', hit=True, denyRets=[4, 0], full=False),
    's4-full': dict(text=b'DAGGER0', hit=True, denyRets=[0], full=True),
}
