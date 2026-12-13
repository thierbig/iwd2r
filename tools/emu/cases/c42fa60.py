"""CASE 0x42FA60 CBaldurMessage::OnDemandCharacterSlotReply(INT, BYTE*, DWORD)
-> BOOLEAN (multiplayer 'the host answered my slot demand' handler, G8-TEXT).

Fixture: chitin blob (0x2000) and baldur blob (0x2000) planted as g_pChitin /
g_pBaldurChitin in each side's global (exe literals 0x8CF6D8 / 0x8CF6DC; ours
('map', ...) lookups), game blob at [baldur+0x1C54] (exe literal; ours live
CBaldurChitin::m_pObjectGame asserted equal).  The message is a 0x600 'ref'
arg block laid out like CNetwork's spec-message payload: SHORT slot at +3,
BOOLEAN hasChar at +5, CSavedGamePartyCreature at +6 (creatureOffset dword
+0xA -- MUTATED +=3 by the function itself, compared; creatureSize dword
+0xE; resref "CHARA" at +0x12), then the custom biography length dword at
6+creatureSize+0x340 and its text.  sizeof(CSavedGamePartyCreature) is 0x340
on BOTH sides (exe's inline literal; ours verified from the build PDB and
asserted), so both compute the same dwBioOffset.  Network gates: session-open
byte at chitin+0x952+0x6E0, hosting byte at +0x6E1, host player byte/dword at
chitin+0x10E0 == netbase+0x78E (exe reads BYTE inline, ours DWORD then casts;
planted as one dword + the same byte, c4337d0 pattern) -- ours' live
CNetwork offsets asserted equal to the exe literals so drift fails loudly.
The sprite is a manually-mapped fixed page (0x13000000, c43a5c0 precedent)
because operator_new is stubbed to return it: bump_new would zero-fill.  The
only sprite fields either body reads are m_id (exe +0x5C, ours +0x64) and
m_baseStats->m_biography (exe +0x5FC+0x148=0x744, ours +0x5FC+0x1A0=0x79C,
live nested_offset asserted); the SAME VALUES are planted at each side's own
offset so every stub-arg compare sees equal numbers, and the fixed page
address normalizes to the same literal on both sides.

Waivers (each verified against the listings, exe 0x42fa60..0x42fdb8 vs ours
0x681300..; static bytes pefile-verified on both images):
 1. Session gate: exe inlines the [g_pChitin]+0x1032 byte test (0x42fa9f);
    ours calls real CNetwork::GetSessionOpen (ILT 0x40f06a) over the same
    planted byte.  No stub event either side.
 2. Message constants: exe reads image dwords -- [0x85e670]=3
    (SPEC_MSG_HEADER_LENGTH, added to +0xA and to the payload base) and
    [0x84d5a3]=1 (CHARSTATUS_CHARACTER), [0x84d5a8]=11
    (CHARSTATUS_SIGNAL_IMPORTED), [0x84d5a9]=12
    (CHARSTATUS_SIGNAL_DELETED), all pefile-verified; ours compiles the same
    literals / reads its own zeroed statics for the CHARSTATUS bytes
    (pefile-verified 01/0b/0c on both images).  Same values flow into the
    stub args.
 3. Flag byte at this+0: the exe stores the message's bSendCharInfo byte
    (always driven as 1) to this+0 before new (0x42fb0d) and clears it after
    Unmarshal (0x42fbf6); ours stores its OWN m_bInOnObjectAdd re-entrancy
    flag which happens to live at the SAME offset 0 in CBaldurMessage
    (layout asserted) and is written TRUE/FALSE at the same two points.
    Same (offset, value, order) writes both sides -- the semantic divergence
    (received flag vs in-flight flag) is invisible to the diff because the
    driven byte is 1; every m_bInOnObjectAdd read elsewhere in ours is
    behind stubbed callees and never observes the exe's meaning.
 4. CString temp: exe inlines construction from the empty-string static
    [0x8c1758] -> m_pchData 0x8c176c (image byte 0x00, pefile-verified;
    0x42fb78..0x42fb91); ours calls the real default ctor (ILT 0x4163bf).
    Ours-only ctor stub, inline_ok=True.  The operator=(LPCTSTR) assign is a
    COMPARED call both sides with the source pointer unmasked: exe pushes
    msg+0x12, ours passes &m_creatureResRef == msg+0x12 (CSavedGamePartyCreature
    layouts agree through +0x14), so the arg normalizes to the same
    'arg:pMessage+0x12' on both sides.  The receiver is the stack temp,
    masked; nothing reads the temp afterwards (SetResRef / CResRef ctor are
    stubbed), so a plain stub suffices.
 5. Sprite identity: the exe's CGameSprite ctor / Unmarshal / SetResRef /
    m_id / base-stats reads run against real exe code we cannot plant
    wholesale; all five are stubbed compared calls.  Receiver of the ctor is
    the operator_new stub return -- the SAME literal 0x13000000 both sides.
    SetResRef's arg is the stack CResRef temp (masked; exe's callee takes
    const CString&, ours wraps CResRef(sResRef) -- the wrapper ctor is an
    ours-only inline_ok stub).
 6. m_id / biography reads: exe derefs [sprite+0x5C] and [sprite+0x744]
    inline; ours derefs m_id (+0x64) directly and runs its real pure
    GetBaseStats (ILT 0x41c44f, lea +0x5FC) before reading m_biography at
    +0x1A0 inside the stats block.  Same planted values, no events.
 7. CMultiplayerSettings receiver: exe inlines game+0x1BB2, ours calls real
    GetMultiplayerSettings (lea +0x1BB4, layout-asserted) -> receivers
    differ by 2, masked on both Signal/GetStatus stubs; the slot/status/
    flag args are compared (mask 0xFF) including the image-byte statuses.
 8. Tlk override receiver: exe inlines baldur+0x1D06, ours runs real
    GetTlkTable (lea +0x1CA8) then +0x84 (m_override) -> baldur+0x1D2C.
    Receiver masked on Fetch/Remove/AddUserEntry; the strref argument is
    COMPARED (same planted value off each side's own sprite offset).
 9. BioCopy: exe calls operator=(const CString&) 0x7fcd07 stack-to-stack
    (0x42fca4); ours assigns strRes.szText = sBio through compat
    0x8fadc0 (ILT 0x40ada3) the same way -- both stack receivers/args,
    fully masked, inline_ok=True (presence compared, contents not: the
    biography text bytes reach the diff only through the CString(LPCTSTR,int)
    length+pointer args).
10. Dtor asymmetry: ours dtors its sResRef temp per C++ scope on the bail
    paths AND at the common exit while the exe dtors its inlined temp on the
    same set of exits -- counts can drift by compiler choice; both CString
    dtors stubbed inline_ok=True.  CSound ctor/dtor are NOT inline_ok: the
    exe constructs one CSound before the gate (0x42fa8f) and destructs it on
    every exit; ours' compiled body does the same pair, so the call stream
    is compared for real.
11. operator_new: cdecl, arg (the size) masked -- exe asks 0x9d16, ours
    0x9448 (CGameSprite sizeof, exe 0xEE packing divergence, known finding);
    'rets' scripts the per-set return (0x13000000 or 0 for alloc-fail).

Undriven arm: the exe's SEALED exception frame (0x42fa60 prologue /
0x42fda0 epilogue) never fires -- no faulting access exists on any driven
path.  Sets: session closed; full host path with biography + override hit;
client (not hosting, no Signal); alloc-fail (new returns NULL, still
SetResRef(0) then FALSE); zero-length biography (bio block skipped);
override miss (no Remove, AddUserEntry still fires); no-char while hosting
(Clear + DELETED signal); no-char as client with matching status (Clear +
GetStatus + Demand); no-char as client with foreign status (Clear +
GetStatus only); slot 5 variant of the full path.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnDemandCharacterSlotReply',
    'short': 'OnDemandCharacterSlotReply',
    'exe': 0x42FA60,
    'ours': ('map', '?OnDemandCharacterSlotReply@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'new': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'gsp': 0x6EF990,
        'gsp_ours': ('map', '??0CGameSprite@@QAE@PAEHHGIGGIVCPoint@@G@Z'),
        'gsrr': 0x42FDC0,
        'gsrr_ours': ('map', '?SetResRef@CGameSprite@@QAEXABVCResRef@@@Z'),
        'ep': 0x5AFD90,
        'ep_ours': ('map', '?EnablePortrait@CInfGame@@QAEXEH@Z'),
        'um': 0x70C600,
        'um_ours': ('map', '?Unmarshal@CGameSprite@@QAEXPAVCSavedGamePartyCreature@@EE@Z'),
        'scs': 0x5BD4E0,
        'scs_ours': ('map', '?SetCharacterSlot@CInfGame@@QAEHHH@Z'),
        'scs2': 0x5BD530,
        'scs2_ours': ('map', '?ClearCharacterSlot@CInfGame@@QAEHH@Z'),
        'sgn': 0x518BA0,
        'sgn_ours': ('map', '?SignalCharacterStatus@CMultiplayerSettings@@QAEXHEEE@Z'),
        'gcs': 0x518B60,
        'gcs_ours': ('map', '?GetCharacterStatus@CMultiplayerSettings@@QAEEH@Z'),
        'dcs': 0x42F100,
        'dcs_ours': ('map', '?DemandCharacterSlot@CBaldurMessage@@QAEEFEF@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctli': 0x7FA7F5,
        'ctli_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'fetch': 0x7B5690,
        'fetch_ours': ('map', '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
        'rm': 0x7B5A00,
        'rm_ours': ('map', '?Remove@CTlkFileOverride@@QAEXI@Z'),
        'aue': 0x7B58D0,
        'aue_ours': ('map', '?AddUserEntry@CTlkFileOverride@@QAEXIAAUSTR_RES@@@Z'),
        'snd': 0x7A8BB0,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': 0x7A8E20,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'ctc': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
    },
}

SPRITE_PAGE = 0x13000000


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # blob sizes cover only what real code derefs: chitin through
    # chitin+0x10E4, baldur through +0x1D2C, game through +0x1BB4, msg
    # through the bio text (6+csize+0x340+8) -- keeps blk_alloc under the
    # 0x8000 block-area sentinel.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    baldur = blk_alloc(0x1D40)
    game = blk_alloc(0x1C00)
    msg = blk_alloc(0x460)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', blk_alloc(4), 4, 'val'),
                 ('pMessage', msg, 0x600, 'ref'),
                 ('dwSize', blk_alloc(4), 4, 'val')])
    m.uc.mem_map(SPRITE_PAGE, 0x10000)
    m.uc.mem_write(a('chitin') if side == 'ours' else 0x8CF6D8,
                   pack('<I', chitin))
    m.uc.mem_write(a('baldur') if side == 'ours' else 0x8CF6DC,
                   pack('<I', baldur))
    m.uc.mem_write(baldur + 0x1C54, pack('<I', game))

    # ours live layout asserts -- drift must fail loudly, never silently
    # miss a plant (exe literals on the right, c43ba50 pattern).
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == 0x6E0
        assert net['m_bIsHost'][0] == 0x6E1
        assert net['m_nHostPlayer'][0] == 0x78E
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952
        assert layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0] == 0x1C54
        gs = layout.our_offsets(pdb, 'CGameSprite')
        assert gs['m_id'][0] == 0x60
        assert gs['m_baseStats'][0] == 0x5B0
        assert layout.nested_offset(pdb, 'CGameSprite',
                                    ('m_baseStats', 'm_biography')) == 0x750
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        assert bm['m_bInOnObjectAdd'][0] == 0   # shares the exe's flag byte
        tbl = layout.load_pdb_types(pdb)
        ti = layout._pick_full_record(tbl, 'CSavedGamePartyCreature', None,
                                      lambda _m: None)
        assert tbl['types'][str(ti)]['sizeof'] == 0x340  # exe's inline 0x340
    netbase = chitin + 0x952
    m.uc.mem_write(netbase + 0x6E0, pack('<B', inp['open']))
    m.uc.mem_write(netbase + 0x6E1, pack('<B', inp['hosting']))
    m.uc.mem_write(chitin + 0x10E0, pack('<I', inp['host']))
    m.uc.mem_write(netbase + 0x78E, pack('<B', inp['host'] & 0xFF))

    # message payload (exe layout; ours reads the same bytes)
    m.uc.mem_write(msg + 3, pack('<h', inp['slot']))
    m.uc.mem_write(msg + 5, pack('<B', inp['hasChar']))
    m.uc.mem_write(msg + 0xA, pack('<I', inp['coff']))    # mutated +=3 in-run
    m.uc.mem_write(msg + 0xE, pack('<I', inp['csize']))
    m.uc.mem_write(msg + 0x12, b'CHARA\0')
    bio = 6 + inp['csize'] + 0x340
    m.uc.mem_write(msg + bio, pack('<I', inp['biolen']))
    m.uc.mem_write(msg + bio + 4, b'BIO!')

    # sprite identity fields at each side's own offsets, same values
    sid_off, bio_off = ((0x5C, 0x744) if side == 'orig' else
                        (gs['m_id'][0],
                         layout.nested_offset(pdb, 'CGameSprite',
                                              ('m_baseStats', 'm_biography'))))
    m.uc.mem_write(SPRITE_PAGE + sid_off, pack('<I', inp['m_id']))
    m.uc.mem_write(SPRITE_PAGE + bio_off, pack('<I', inp['strref']))

    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('new'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'rets': [inp['new_ret']]})
    m.add_stub({'name': 'CGameSprite::CGameSprite', 'kind': 'code',
                'addr': a('gsp'), 'conv': 'thiscall', 'nargs': 11, 'pop': 44,
                'default': {'ret': SPRITE_PAGE}})
    m.add_stub({'name': 'CGameSprite::SetResRef', 'kind': 'code',
                'addr': a('gsrr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CInfGame::EnablePortrait', 'kind': 'code',
                'addr': a('ep'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFF, 0xFF]})
    m.add_stub({'name': 'CGameSprite::Unmarshal', 'kind': 'code',
                'addr': a('um'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12})
    m.add_stub({'name': 'CInfGame::SetCharacterSlot', 'kind': 'code',
                'addr': a('scs'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::ClearCharacterSlot', 'kind': 'code',
                'addr': a('scs2'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'CMultiplayerSettings::SignalCharacterStatus',
                'kind': 'code', 'addr': a('sgn'), 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, 0xFF, 0xFF, 0xFF, 0xFF]})
    m.add_stub({'name': 'CMultiplayerSettings::GetCharacterStatus',
                'kind': 'code', 'addr': a('gcs'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0xFF],
                'default': {'ret': inp['charstatus']}})
    m.add_stub({'name': 'CBaldurMessage::DemandCharacterSlot', 'kind': 'code',
                'addr': a('dcs'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFF, 0xFF, 0xFF]})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CString::CString(LPCTSTR,int)', 'kind': 'code',
                'addr': a('ctli'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, None]})
    m.add_stub({'name': 'CTlkFileOverride::Fetch', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, 0], 'default': {'ret': inp['fetch']}})
    m.add_stub({'name': 'CTlkFileOverride::Remove', 'kind': 'code',
                'addr': a('rm'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CTlkFileOverride::AddUserEntry', 'kind': 'code',
                'addr': a('aue'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, 0]})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': 'CResRef::CResRef(const CString&)', 'kind': 'code',
                    'addr': a('crr'), 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [0, 0], 'inline_ok': True})
    return m


# slot at msg+3, hasChar at +5, host = planted host player id
W = dict(slot=2, hasChar=1, coff=0x40, csize=0x100, biolen=4, open=1,
         hosting=1, host=3, fetch=1, charstatus=1, new_ret=SPRITE_PAGE,
         m_id=7, strref=0x1234)
SETS = {
    'closed': dict(W, open=0),
    'full': dict(W),
    'full-client': dict(W, hosting=0),
    'alloc-fail': dict(W, new_ret=0),
    'no-bio': dict(W, biolen=0),
    'fetch-miss': dict(W, fetch=0),
    'nochar-host': dict(W, hasChar=0),
    'nochar-client-demands': dict(W, hasChar=0, hosting=0),
    'nochar-client-wrongstatus': dict(W, hasChar=0, hosting=0, charstatus=2),
    'slot5-full': dict(W, slot=5),
}
