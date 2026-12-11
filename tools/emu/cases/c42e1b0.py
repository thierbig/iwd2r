"""CASE 0x42E1B0 CBaldurMessage::sub_42E1B0(CString& sSendTo, WORD nSlot,
BYTE bChar) -> BOOLEAN (multiplayer 'serialize my character for transfer',
G8-TEXT; ours ?sub_42E1B0@CBaldurMessage@@QAEEAAVCString@@FE@Z @0x68B090).

Fixture: chitin (0x1100) / baldur (0x1D40) / game (0x1C00) blobs planted as
g_pChitin / g_pBaldurChitin (exe literals 0x8CF6D8 / 0x8CF6DC, ours ('map',
...) lookups) with [baldur+0x1C54]=game; session-open byte at chitin+0x952+0x6E0
= chitin+0x1032 (exe inlines the byte test 0x42e13a, ours calls real
CNetwork::GetSessionOpen over the same byte -- no stub either side, c42fa60
waiver 1).  sSendTo is a 4-byte 'ref' CString block whose m_pchData points at
SCRATCH+0x100 (name bytes); the biography CString out-param of Fetch is seeded
by the stub to SCRATCH+0x200 with the MFC length dword at -8 (both sides read
[bio-8] for the length: exe 0x42e3e5, ours 0x68b2c4).  The sprite is the
manually-mapped fixed page 0x13000000; each side plants the SAME VALUES at its
OWN offsets -- anim ptr exe +0x50F0 (exe reads WORD [anim+4] inline 0x42e25c,
ours calls GetAnimationId, ours-only inline_ok stub) -- icon list head exe
+0x7134 (exe derives the count by walking the chain, ours reads cached WORD
+0x6850), biography strref exe +0x744 / ours nested m_baseStats+0x1A0 = +0x79C
-- so every stub-arg compare sees equal numbers (c42fa60 pattern).  Nodes are
two 12-byte list entries (next at +0, icon dword at +8) on NODE_PAGE; the icon
values 0x111/0x222 flow into the payload both sides.  CDerivedStats::Marshal is
stubbed to hand back STATS_PAGE + statssize (0x3CC0), CGameSprite::Marshal to
hand back struct {0, CREATURE_PAGE, csize(0x200)} via one rets_writes triple
(exe 0x42e3aa call 0x70bee0 args (&struct,1); ours 0x68b26d call 0x410816 --
arg0=&CSavedGamePartyCreature, arg1=bChar, proven identical push order);
operator_new returns PAYLOAD_PAGE so the payload every memcpy builds is at the
SAME literal address on both sides and SendSpecificMessage's payload arg
compares.  OurDelete 0x68b308 gates the heap path at literal 0x4000; the exe
gates at config static 0x8ABE0C (file default 0x400000, read at 0x42e427) --
planted to 0x4000 on the exe side so both sides take the heap branch for the
driven totals (~0x4217).

Waivers (each verified against the listings, exe 0x42e1b0..0x42e607 vs ours
0x68b090..0x68b65f; static bytes pefile-verified on both images):
 1. Small-total arm (<= 0x4000) and the bChar!=1 header-only arm land on each
    image's OWN static buffer (exe 0x8d8fe4 fallthrough of the 0x42e427 gate,
    ours 0xedc3d8 at 0x68b394/0x68b3a4) -- different addresses, so no set can
    drive them EQUAL; all driven sets keep statssize=0x3CC0 (total ~0x4217) to
    take the heap branch.  Undriven, same-buffer-content semantics.
    The SAME static is also the composed message's backing store when the
    heap branch was NOT taken on a side: it flows into SendSpecificMessage
    arg 5 and the 2+1-byte CStringData header store lands there (write-seq
    shows it at base-relative 0x4d8fe4 / 0xadc3d8).  SendSpecificMessage
    arg 5 is masked (c431140 waiver 1/8 pattern) and the CASE['image']
    watch compares the first 8 STATICBUFFER bytes for real on every set.
 2. gs-fail / retry-exhaust arm (ours 0x68b392, exe 0x42e3bd): GetShare keeps
    returning the retry bytes 4/5 (planted image bytes, pefile-verified 04/05
    on both) then 0 == the gs-flag byte (0x851873 / 0xc528ef, both 0x00) --
    the failed arm only fires for a foreign status byte, undriven.
 3. Assert arms: ours asserts WORD [sprite+0x6850] >= 0x80 (0x68b232 ->
    util_assert ILT 0x406aa5, noreturn); exe asserts inside its icon walk
    (0x42e36a util_assert 0x780c00, 0xf80 line) and on a null anim ptr
    (0x42e315, 0x843 line).  Driving them needs a 0x80-node planted chain /
    null anim -- undriven; both compile to noreturn util_assert calls over
    differing literal tables, masked entirely.
 4. ours-only pure-lea getters run REAL code on planted bytes and produce no
    stub events either side: GetObjectGame (ILT 0x40ca1d, [baldur+0x1C54]),
    GetObjectArray (0x40933b, lea game+0x36F8 vs exe's inline game+0x372C --
    receivers masked on the GetShare/ReleaseShare stubs), GetBaseStats
    (0x41c44f, lea +0x5FC), GetTlkTable (0x41b270, lea +0x1CA8, +0x84 ->
    baldur+0x1D2C vs exe's inline baldur+0x1D06 -- receiver masked on Fetch).
 5. CString temp: exe inlines the biography CString's construction from its
    empty-string static (0x42e1f5 region); ours calls the real default ctor
    (ILT 0x4163bf).  Ours-only ctor stub, inline_ok=True.  Dtor counts can
    drift by compiler choice (c42fa60 waiver 10): both CString dtors stubbed
    inline_ok=True.  CSound ctor/dtor are NOT inline_ok -- one pair on every
    exit path both sides, compared for real.
 6. operator_new size arg is COMPARED (the total-arithmetic crux): exe asks
    [total] at 0x42e437, ours [ebp-0x5c8] at 0x68b315.  operator delete:
    exe 1-arg (0x7fc984, pop=4 sites), ours 2-arg ??3@YAXPAXI@Z (push 1
    sites) -- per-side stub shapes, pointer arg compared on all three deletes
    (statbuf, UnmarshalPtr result, payload).
 7. strcmp source arg: exe pushes its empty-string static 0x8c5cf8, ours
    0xc434cb (pefile-verified, different literals) -- arg1 masked; the NAME
    pointer arg0 (sSendTo's m_pchData, same planted value) and the scripted
    result are compared.  The empty-name set drives the flags path: exe
    ORs ds:0x85e660, ours ds:0xc5d198 (both 0x00010000 image bytes) into the
    SendSpecificMessage flags arg, witnessed by the compared flags value
    (0x30000 vs 0x20000).
 8. Message constants: msg type/sub exe reads image bytes ds:0x84cf9f=0x50 /
    ds:0x84cfa1=0x75, ours compiles the same literals; flags read ds:0x85e664
    (exe) / ds:0xc5d19c (ours), both 0x00020000.  Same values reach the
    compared SendSpecificMessage args.  util_assert is never called on a
    driven path, so its ours-only ILT 0x406aa5 is left unhooked.
 9. Payload content bytes (stats/icon/cdata/bio copies) are built by real
    memcpy / inline rep movsd on both sides from the same planted pages into
    the same PAYLOAD_PAGE; the diff witnesses them through the compared
    new-size total and the compared payload/base pointers (c42fa60 waiver 9
    standard), not byte-for-byte.

Sets: session closed; full path; GetShare retry (4,5 then 0); alloc-fail
(new returns NULL, both sides dtor and return FALSE); Fetch miss (zero-length
biography); no icons; one icon; slot 7 variant; empty player name (flags_b
ORed into the message flags).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::sub_42E1B0',
    'short': 'sub_42E1B0',
    'exe': 0x42E1B0,
    'ours': ('map', '?sub_42E1B0@CBaldurMessage@@QAEEAAVCString@@FE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'ctrlbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 8}],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'snd': 0x7A8BB0,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': 0x7A8E20,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'gcs': 0x5BD650,
        'gcs_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
        'gsh': 0x599A50,
        'gsh_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'stm': 0x447430,
        'stm_ours': ('map', '?Marshal@CDerivedStats@@QAEXPAPAEPAH@Z'),
        'ga_ours': ('map', '?GetAnimationId@CGameAnimation@@QAEGXZ'),
        'gsm': 0x70BEE0,
        'gsm_ours': ('map', '?Marshal@CGameSprite@@QAEXAAVCSavedGamePartyCreature@@E@Z'),
        'unp_ours': ('map', '?UnmarshalPtr@iwd2r@@YAPAXI@Z'),
        'ft': 0x7B5690,
        'ft_ours': ('map', '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
        'rel': 0x599E70,
        'rel_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'sc': 0x7E7A54,
        'sc_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'gb': 0x7FCFFE,
        'gb_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        # ours routes CRT memset/memcpy through import thunks (0xbc34a9 jmp
        # [0x102fa28] / 0xbc34b5 jmp [0x102f9fc]); the emu must patch the IAT
        # slots with stub magics or the jump lands in unrelocated garbage
        'msetiat_ours': ('import', 'memset'),
        'mcpyiat_ours': ('import', 'memcpy'),
        # ours' allocation site calls array new (ILT 0x40c68a), not ??2
        'anw_ours': ('map', '??_U@YAPAXI@Z'),
    },
}

SPRITE_PAGE = 0x13000000
SCRATCH = 0x14000000
NAME_PTR = SCRATCH + 0x100
BIO_PTR = SCRATCH + 0x200
ANIM_PTR = SCRATCH + 0x400
NODE_PAGE = 0x16000000
CREATURE_PAGE = 0x17000000
STATS_PAGE = 0x18000000
PAYLOAD_PAGE = 0x19000000


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sendto = blk_alloc(4)
    slotb = blk_alloc(4)
    bcharb = blk_alloc(4)
    chitin = blk_alloc(0x1100)
    baldur = blk_alloc(0x1D40)
    game = blk_alloc(0x1C00)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('sSendTo', sendto, 4, 'ref'),
                 ('nSlot', slotb, 4, 'val'),
                 ('bChar', bcharb, 4, 'val')])
    for base, n in [(SPRITE_PAGE, 0x10000), (SCRATCH, 0x10000),
                    (NODE_PAGE, 0x1000), (CREATURE_PAGE, 0x2000),
                    (STATS_PAGE, 0x4000), (PAYLOAD_PAGE, 0x10000)]:
        m.uc.mem_map(base, n)

    # singletons + session gate (exe literals; ours ('map', ...) addresses)
    m.uc.mem_write(0x8CF6D8 if side == 'orig' else a('chitin'),
                   pack('<I', chitin))
    m.uc.mem_write(0x8CF6DC if side == 'orig' else a('baldur'),
                   pack('<I', baldur))
    m.uc.mem_write(baldur + 0x1C54, pack('<I', game))
    m.uc.mem_write(chitin + 0x1032, pack('<B', inp['open']))
    # exe's alloc-gate config static (0x42e427); ours compiles literal 0x4000
    if side == 'orig':
        m.uc.mem_write(0x8ABE0C, pack('<I', 0x4000))

    # ours live layout asserts -- drift must fail loudly, never silently
    # miss a plant (c42fa60 pattern).
    if side == 'ours':
        import layout
        gs = layout.our_offsets(pdb, 'CGameSprite')
        assert gs['m_id'][0] == 0x64
        assert gs['m_baseStats'][0] == 0x5FC
        assert layout.nested_offset(pdb, 'CGameSprite',
                                    ('m_baseStats', 'm_biography')) == 0x79C
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == 0x6E0
        assert layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0] == 0x1C54
        tbl = layout.load_pdb_types(pdb)
        ti = layout._pick_full_record(tbl, 'CSavedGamePartyCreature', None,
                                      lambda _m: None)
        assert tbl['types'][str(ti)]['sizeof'] == 0x340  # exe's inline 0x340

    # sSendTo CString -> name bytes on SCRATCH
    m.uc.mem_write(sendto, pack('<I', NAME_PTR))
    m.uc.mem_write(NAME_PTR, inp['name'] + b'\0')
    # biography CString out-param of Fetch: MFC length dword at -8 (read by
    # BOTH sides for the length: exe 0x42e3e5, ours 0x68b2c4)
    m.uc.mem_write(BIO_PTR - 8, pack('<I', 4))
    m.uc.mem_write(BIO_PTR, b'BIO!\0')
    # anim cache: exe derefs [sprite+0x50F0] then reads WORD [+4] (0x42e25c)
    m.uc.mem_write(ANIM_PTR + 4, pack('<H', inp['anim']))

    # sprite fields at each side's own offsets, same values
    if side == 'orig':
        m.uc.mem_write(SPRITE_PAGE + 0x50F0, pack('<I', ANIM_PTR))
        m.uc.mem_write(SPRITE_PAGE + 0x7134, pack('<I',
                       NODE_PAGE if inp['nicons'] else 0))
        m.uc.mem_write(SPRITE_PAGE + 0x744, pack('<I', 0x2A))
    else:
        m.uc.mem_write(SPRITE_PAGE + 0x6848, pack('<I',
                       NODE_PAGE if inp['nicons'] else 0))
        m.uc.mem_write(SPRITE_PAGE + 0x6850, pack('<H', inp['nicons']))
        m.uc.mem_write(SPRITE_PAGE + 0x79C, pack('<I', 0x2A))

    # icon chain of nicons nodes at NODE_PAGE+0x40*i: next at +0, icon dword
    # at +8.  The exe DERIVES the count by walking this chain (0x42e2xx),
    # ours reads the cached WORD [sprite+0x6850] -- so the chain length must
    # match nicons exactly or the derived counts (and totals) diverge.
    for i in range(inp['nicons']):
        nxt = NODE_PAGE + 0x40 * (i + 1) if i + 1 < inp['nicons'] else 0
        m.uc.mem_write(NODE_PAGE + 0x40 * i + 0, pack('<I', nxt))
        m.uc.mem_write(NODE_PAGE + 0x40 * i + 8, pack('<I', 0x111 + i))
    # bulk copy sources
    m.uc.mem_write(CREATURE_PAGE, (bytes(range(256)) * 2)[:0x200])
    m.uc.mem_write(STATS_PAGE, (bytes(range(256)) * 61)[:0x3CC0])

    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    m.add_stub({'name': 'CInfGame::GetCharacterSlot', 'kind': 'code',
                'addr': a('gcs'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'rets': [inp['share']]})
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': a('gsh'), 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, 0, None],
                'rets': list(inp['gs_rets']),
                'rets_writes': [[(2, [SPRITE_PAGE])]] * len(inp['gs_rets'])})
    m.add_stub({'name': 'CDerivedStats::Marshal', 'kind': 'code',
                'addr': a('stm'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'rets': [0],
                'rets_writes': [[(0, [(STATS_PAGE, 4)]),
                                 (1, [(inp['statssize'], 4)])]]})
    m.add_stub({'name': 'CGameSprite::Marshal', 'kind': 'code',
                'addr': a('gsm'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, None], 'rets': [0],
                'rets_writes': [[(0, [(0, 4), (CREATURE_PAGE, 4),
                                      (inp['csize'], 4)])]]})
    m.add_stub({'name': 'CTlkFileOverride::Fetch', 'kind': 'code',
                'addr': a('ft'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, 0], 'rets': [inp['fetch']],
                'rets_writes': [[(1, [BIO_PTR])]]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': a('rel'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['new_ret']]})
    if side == 'orig':
        m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None]})
    else:
        m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'arg_masks': [None, 0]})
    m.add_stub({'name': 'SendSpecificMessage', 'kind': 'code', 'addr': a('ssm'),
                'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                # the payload-buffer pointer is each module's own
                # CBaldurMessage STATICBUFFER (exe 0x8D8FE4, ours
                # ?STATICBUFFER@@3PAEA) -- the CASE['image'] watch compares
                # the bytes for real; flags/type/subtype/len compare raw
                'arg_masks': [None, None, None, None, None, 0, None]})
    m.add_stub({'name': 'strcmp', 'kind': 'code', 'addr': a('sc'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, 0], 'rets': [inp['cmp']]})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code', 'addr': a('gb'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'rets': [NAME_PTR]})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': 'CGameAnimation::GetAnimationId', 'kind': 'code',
                    'addr': a('ga'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'rets': [inp['anim']],
                    'inline_ok': True})
        m.add_stub({'name': 'iwd2r::UnmarshalPtr', 'kind': 'code',
                    'addr': a('unp'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'rets': [CREATURE_PAGE],
                    'inline_ok': True})
        m.add_stub({'name': 'operator_new[]', 'kind': 'code', 'addr': a('anw'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'rets': [inp['new_ret']]})
        # ours calls CRT memset/memcpy via import thunks; the exe has them
        # inlined (rep stos/movs recorded by the write hook).  'fill'/'copy'
        # replay the same bytes so final_state compares equal; inline_ok
        # hides the ours-only call (the exe's inline never enters the call
        # lane either).
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': a('mcpyiat'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': a('msetiat'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(slot=2, bchar=1, open=1, share=0x11, gs_rets=[0], fetch=1,
         statssize=0x3CC0, csize=0x200, nicons=2, anim=0x2A, name=b'HERO',
         cmp=1, new_ret=PAYLOAD_PAGE)
SETS = {
    'closed': dict(W, open=0),
    'full': dict(W),
    'getshare-retry': dict(W, gs_rets=[4, 5, 0]),
    'alloc-fail': dict(W, new_ret=0),
    'bio-miss': dict(W, fetch=0),
    'no-icons': dict(W, nicons=0),
    'one-icon': dict(W, nicons=1),
    'slot7': dict(W, slot=7),
    'empty-name': dict(W, name=b'', cmp=0),
}
