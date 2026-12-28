"""0x4EC870 CtrlAltDelete_CreateItem(CString sItem, WORD w1, w2, w3) -- ret 0x10.

exe 0x4EC870 (docs/evidence/4EC870.md): cdecl, callee destructs the
16 bytes of params.  Reads g_pBaldurChitin (0x8CF6DC) -> CInfGame via
chitin+0x1C54, builds a real CResRef from sItem (ctor 0x78A970), then
CDimmKeyTable::FindKey 0x78B410 (embedded cDimm, key table at
chitin+0x78E, res type 0x3ED = 1005).  Miss arm: "Error File " + sItem
+ " does not exist\\n" (op+ thunks 0x7FCED7/0x7FCE63, literals
0x8abd2c/0x8abd18) -> CtrlAltDelete_DisplayText 0x4EC1C0.  Hit arm:
nCharacters = SHORT game+0x3846, ids = LONG game+0x382E
(m_characterPortraits, read with scale 4 at 0x4EC95F; the count is
compared signed at 0x4EC93A/0x4EC9D5),
array receiver lea ebx,[game+0x372C] (m_cObjectArray embedded in
CInfGame); per member CGameObjectArray::GetDeny 0x599C70 (pushes the
portrait id, flag byte dl = [0x851873] THREAD_ASYNCH, &object stack
local, timeout -1; retries while AL == SHARED byte[0x851870] = 4,
DENIED is not retried, non-SUCCESS skips the member); scans the denied
sprite for the first NULL personal-inventory slot at sprite+0x4B20
(m_equipment.m_items[18+n], 24 = WORD[0x855128]); free slot -> operator
new(0xEE) 0x7FC95B, temp CResRef 0x78A970, CItem ctor 0x4E7E90
(CResRef by value = 8 bytes = 2 slots + 3 WORDs + BYTE + UINT = 28
stack bytes) stored at sprite+0x4B20+nSlot*4, ReleaseDeny 0x59A010.
No free slot -> ReleaseDeny only.  Epilogue: param CString dtor
0x7FCC1A + ret 0x10 (CResRef is POD).

The row's claims, COMPARED stubs: branch selection (FindKey ret flips
the hit/miss arm -- the miss sets call DisplayText 1x and GetDeny 0x,
the hit sets call DisplayText 0x and GetDeny 1x or 2x); FindKey's
resref arg_cstr proves both sides' real CResRef ctors uppercase the
lowercase set (texts are 7 chars: arg_cstr reads until NUL and the
8-char DAGGER01 exactly fills the 8-byte CResRef with no internal NUL,
so it would compare per-side stack garbage past the temp); the
do/while SHARED retry (denyRets [4, 0]); the scan
honours a busy slot0 and stops at the first NULL (store lands in slot
1); the no-slot arm runs 24 iterations then ReleaseDeny without a
store; and the store itself -- a real CPU write compared at absolute
heap offsets -- lands at sprite+0x4B20+nSlot*4 with the CItem ctor ret
on both sides (exe literal 0x4B20 = m_equipment.m_items+18*4; ours
resolved live from the PDB via layout.nested_offset
('m_equipment','m_items'), which lands on the same 0x4B20 in this
worktree -- a layout drift diverges the store address and the case
goes DIFF).  m_nCharacters/m_characterPortraits/chitin-game/
key-table/game-load offsets are planted exe-literal vs ours-PDB-live
the same way.

Fixture-neutral, stubbed both sides: GetDeny/ReleaseDeny (the deny
lane was pinned by c502570; the array receiver is masked 0 there),
the CItem ctor (Bart lane; receiver + the 3 use-count WORDs compared
at 0xFFFF width, the CResRef stack slots compared full so the ctor
input is checked), operator new (size arg masked: exe 0xEE vs ours
sizeof(CItem), visible in --verbose), and the exe-only CString
thunks/teardown.  Waived, not this row's claim: CItem ctor internals
(Bart lane), GetDeny/ReleaseDeny internals, the INVALID_INDEX id
(0x4EC954: a portrait read past the count, which the loop test at
0x4EC93A rules out), the failed-new arm (0x4ECA2A stores NULL and
skips the ctor; ours keeps its NULL guard, a NOTE), DisplayText
internals, and CString temp contents.  Returns 'void'.

Second read (Task 259), 4 -> 19 sets, all EQUAL: the whole listing
against src/CtrlAltDelete.cpp:186-247, one store and one branch apart,
no difference found.  The first read waived the non-SUCCESS skips;
they are now sets: DENIED 5 and DELETED 2 and BAD_INDEX 3 end the
member with ONE GetDeny and no ReleaseDeny (0x4EC98C jumps to the
loop bottom 0x4EC9C6), SHARED three times then SUCCESS asks four
times, a full inventory on both of two members releases both, the
middle of three members gets the item and the third is never asked,
the count 0 and -1 ask nobody, the second sprite stores at its slot 5
and a single sprite at slot 23 (and with every slot free at slot 0),
a negative portrait id travels whole (0xFFFFFFFE) to GetDeny and
ReleaseDeny, and the three WORDs reach the ctor at their own width.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_CreateItem',
    'short': 'CreateItem',
    'exe': 0x4EC870,
    'ours': '?CtrlAltDelete_CreateItem@@YAXVCString@@GGG@Z',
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
                [('sName', cell, 4, 'val'), ('w1', wc1, 4, 'val'),
                 ('w2', wc2, 4, 'val'), ('w3', wc3, 4, 'val')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, len(text),
                                     max(len(text), 4)))
    m.uc.mem_write(pch, text + b'\x00')
    m.set_arg('sName', 0, struct.pack('<I', pch))
    words = inp.get('w', (0x11, 0x22, 0x33))
    m.set_arg('w1', 0, struct.pack('<I', words[0]))
    m.set_arg('w2', 0, struct.pack('<I', words[1]))
    m.set_arg('w3', 0, struct.pack('<I', words[2]))

    chitin = m.preseed_heap(0x2000, b'', 0)
    game = m.preseed_heap(0x3900, b'', 0)
    sprite = m.preseed_heap(0x4C00, b'', 0)
    sprite2 = m.preseed_heap(0x4C00, b'', 0) if inp.get('two') else None
    item = m.preseed_heap(0x100, b'', 0)
    fkey = m.preseed_heap(0x20, b'', 0)

    if side == 'orig':
        game_load = 0x1C54       # chitin -> CInfGame*
        keytab = 0x78E           # embedded cDimm +0x542 + m_cKeyTable 0x24C
        nchars = 0x3846          # CInfGame m_nCharacters (WORD)
        portraits = 0x382E       # CInfGame m_characterPortraits (WORD[12])
        equip = 0x4B20           # sprite + m_equipment.m_items + 18*4
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        game_load = ch['m_pObjectGame'][0]
        keytab = layout.nested_offset(
            pdb, 'CBaldurChitin', ('cDimm', 'm_cKeyTable'))
        og = layout.our_offsets(pdb, 'CInfGame')
        nchars = og['m_nCharacters'][0]
        portraits = og['m_characterPortraits'][0]
        equip = (layout.nested_offset(
            pdb, 'CGameSprite', ('m_equipment', 'm_items')) + 18 * 4)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_load, struct.pack('<I', game))
    m.uc.mem_write(chitin + keytab, struct.pack('<I', fkey))
    ids = list(inp.get('ids', [0x4A]))
    m.uc.mem_write(game + nchars,
                   struct.pack('<H', inp.get('count', 1) & 0xFFFF))
    m.uc.mem_write(game + portraits,
                   struct.pack('<%di' % len(ids), *ids))
    if inp.get('full'):
        # all 24 personal-inventory slots busy -> scan finds no free slot
        slots = [0xDEAD1100 + i for i in range(24)]
    else:
        # slot0 busy -> scan skips it and must stop at slot1 (store site)
        slots = [0xC0FFEE] + [0] * 23
    slots = inp.get('slots', slots)
    m.uc.mem_write(sprite + equip,
                   struct.pack('<24I', *slots))
    if sprite2:
        # the second sprite denies to: slot 5 free
        m.uc.mem_write(sprite2 + equip,
                       struct.pack('<24I', *([0xD00D0000 + i for i in range(5)]
                                             + [0] * 19)))

    fk_ret = fkey if inp.get('hit') else 0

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
         # `cmp al, byte [0x851870] / je` retry loop (0x4EC97E-84).
         'rets': list(inp['denyRets']),
         'rets_writes': ([[(2, [sprite])], [(2, [sprite2])]]
                         if sprite2 else None),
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
        # --- exe-only inline_ok teardown/temps ---
        {'name': 'CString::~CString', 'kind': 'code', 'addr': 0x7FCC1A, 'side': 'orig',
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
    ):
        m.add_stub(stub)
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
    # a status that is neither SUCCESS nor SHARED ends the retry and
    # skips the member: no scan, no ReleaseDeny
    's5-denied-skip': dict(text=b'DAGGER0', hit=True, denyRets=[5]),
    's6-shared-then-denied': dict(text=b'DAGGER0', hit=True, denyRets=[4, 5]),
    's7-deleted-skip': dict(text=b'DAGGER0', hit=True, denyRets=[2]),
    's8-bad-index-skip': dict(text=b'DAGGER0', hit=True, denyRets=[3]),
    's9-shared-thrice-then-success': dict(text=b'DAGGER0', hit=True,
                                          denyRets=[4, 4, 4, 0]),
    # the member count is a SHORT compared signed: 0 and -1 ask nobody
    's10-count-zero': dict(text=b'DAGGER0', hit=True, denyRets=[0], count=0),
    's11-count-minus-one': dict(text=b'DAGGER0', hit=True, denyRets=[0],
                                count=0xFFFF),
    # the second round: the first member is skipped, the second gets it
    's12-second-member-after-denied': dict(text=b'DAGGER0', hit=True,
                                           count=2, ids=[0x4A, 0x7B],
                                           denyRets=[5, 0]),
    's13-second-member-after-full': dict(text=b'DAGGER0', hit=True,
                                         count=2, ids=[0x4A, 0x7B],
                                         denyRets=[0, 0], full=True),
    's14-middle-of-three-gets-it': dict(text=b'DAGGER0', hit=True,
                                        count=3, ids=[1, 2, 3],
                                        denyRets=[5, 0]),
    # two sprites: the first is full, the second has slot 5 free
    's15-second-sprite-slot-5': dict(text=b'DAGGER0', hit=True, two=True,
                                     count=2, ids=[0x4A, 0x7B],
                                     denyRets=[0, 0], full=True),
    's16-slot-23': dict(text=b'DAGGER0', hit=True, denyRets=[0],
                        slots=[0xD000 + i for i in range(23)] + [0]),
    's17-all-free': dict(text=b'DAGGER0', hit=True, denyRets=[0],
                         slots=[0] * 24),
    's18-words-wide': dict(text=b'DAGGER0', hit=True, denyRets=[0],
                           w=(0xBEEF, 0, 0xFFFF)),
    's19-id-negative': dict(text=b'DAGGER0', hit=True, denyRets=[0],
                            ids=[-2]),
}
