"""0x5ECE70 CUIControlTextDisplayCharacterScriptScripts::OnItemSelected(
LONG lMarker) -- script list item click (thiscall, void).

Asserts pCharacter (g_pBaldurChitin+0x1C60) and pGame (+0x1C54) non-null;
takes a CSingleLock on pCharacter->GetManager()->field_36 (exe calls
CSingleLock ctor/Lock/Unlock; ours inlines the ctor and dispatches the crit
vtable Lock/Unlock, c77ff50 pattern).  Gets the selected character index via
the pCharacter vtable slot +0xD0, maps it through the game's character table
(GetCharacterId), GetDeny loop (SHARED/DENIED retried); on SUCCESS calls
pCharacter->OnScriptItemSelect(lMarker),
pCharacter->UpdatePopupPanel(m_pPanel->m_nID, pSprite), ReleaseDeny.
Unlock runs in all cases.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
GAME = 0x1A000000
PCHAR = 0x1B000000
PANEL = 0x1D000000
MANAGER = 0x1E000000
SPRITE = 0x1F000000
VTAB = 0x20000000
CVT = 0x20001000

CASE = {
    'name': 'CUIControlTextDisplayCharacterScriptScripts::OnItemSelected',
    'short': 'ScriptsList::OnItemSelected',
    'exe': 0x5ECE70,
    'ours': ('map',
             '?OnItemSelected@CUIControlTextDisplayCharacterScriptScripts@@UAEXH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gm_ours': ('map', '?GetManager@CBaldurEngine@@UAEPAVCUIManager@@XZ'),
        'gsc_ours': ('map', '?GetSelectedCharacter@CBaldurEngine@@UAEHXZ'),
        'lock_orig': 0x7E6CE2,
        'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'unlock_orig': 0x7E6CF7,
        'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'cslock_orig': 0x7E6CBB,
        'gcid_ours': ('map', '?GetCharacterId@CInfGame@@QAEHF@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'osis_orig': 0x5E7C50,
        'osis_ours': ('map', '?OnScriptItemSelect@CScreenCharacter@@QAEXH@Z'),
        'upp_orig': 0x5E0B20,
        'upp_ours': ('map', '?UpdatePopupPanel@CScreenCharacter@@QAEXIPAVCGameSprite@@@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('lMarker', arg, 4, 'val')])
    m.set_arg('lMarker', 0, struct.pack('<i', inp.get('marker', 42)))
    for base, size in ((CHITIN, 0x3000), (GAME, 0x6000), (PCHAR, 0x1000),
                       (PANEL, 0x1000), (MANAGER, 0x1000),
                       (SPRITE, 0x1000), (VTAB, 0x1000), (CVT, 0x1000)):
        m.uc.mem_map(base, size)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_game = 0x1C54
        off_pchar = 0x1C60
        off_count, off_chars = 0x3846, 0x382E
    else:
        import layout
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        off_game = cb['m_pObjectGame'][0]
        off_pchar = cb['m_pEngineCharacter'][0]
        off_count = layout.our_offsets(pdb, 'CInfGame')['m_nCharacters'][0]
        off_chars = layout.our_offsets(pdb, 'CInfGame')['m_characters'][0]

    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_game, struct.pack('<I', GAME))
    m.uc.mem_write(CHITIN + off_pchar, struct.pack('<I', PCHAR))

    # game character table
    count = inp.get('count', 6)
    sel = inp.get('selected', 1)
    cid = inp.get('char_id', 0x55)
    m.uc.mem_write(GAME + off_count, struct.pack('<H', count))
    if 0 <= sel < count:
        m.uc.mem_write(GAME + off_chars + 4 * sel, struct.pack('<i', cid))

    # control's panel pointer (m_pPanel at +6 both sides; panel m_nID at +0x20)
    m.uc.mem_write(this + 6, struct.pack('<I', PANEL))
    m.uc.mem_write(PANEL + 0x20, struct.pack('<I', inp.get('panel_id', 57)))

    # pCharacter vtable: +0xCC GetManager, +0xD0 GetSelectedCharacter
    gm_addr = STUB_PAGE + 0x300 if side == 'orig' else addrs['gm_ours']
    gsc_addr = STUB_PAGE + 0x310 if side == 'orig' else addrs['gsc_ours']
    m.uc.mem_write(PCHAR, struct.pack('<I', VTAB))
    m.uc.mem_write(VTAB + 0xCC, struct.pack('<I', gm_addr))
    m.uc.mem_write(VTAB + 0xD0, struct.pack('<I', gsc_addr))
    m.add_stub({'name': 'CBaldurEngine::GetManager', 'kind': 'code',
                'addr': gm_addr, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': MANAGER}})
    m.add_stub({'name': 'CBaldurEngine::GetSelectedCharacter', 'kind': 'code',
                'addr': gsc_addr, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': sel}})

    # fake crit vtable: ours dispatches Lock +4 / Unlock +8 through it
    m.uc.mem_write(MANAGER + 0x36, struct.pack('<I', CVT))
    m.uc.mem_write(CVT + 4, struct.pack('<I', addrs['lock_' + side]))
    m.uc.mem_write(CVT + 8, struct.pack('<I', addrs['unlock_' + side]))

    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': addrs['lock_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 1], 'rets': [1]})
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': addrs['unlock_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['cslock_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True})
    else:
        # ours calls GetCharacterId out of line; exe inlines the table lookup
        npc_id = cid if 0 <= sel < count else -1
        m.add_stub({'name': 'CInfGame::GetCharacterId', 'kind': 'code',
                    'addr': addrs['gcid_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                    'default': {'ret': npc_id}, 'inline_ok': True})

    rcs = inp.get('rcs') or [inp.get('rc', 0)]
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, 0, None],
          'rets': rcs,
          'rets_writes': [[(2, [SPRITE])] for _ in rcs]}
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::OnScriptItemSelect', 'kind': 'code',
                'addr': addrs['osis_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::UpdatePopupPanel', 'kind': 'code',
                'addr': addrs['upp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'hit-marker-42': dict(selected=1, count=6, char_id=0x55, marker=42,
                          panel_id=57),
    'hit-marker-neg': dict(selected=0, count=6, char_id=7, marker=-1,
                           panel_id=4),
    'invalid-slot-count': dict(selected=6, count=6, char_id=7, marker=9,
                               panel_id=17),
    'invalid-slot-zero-count': dict(selected=0, count=0, char_id=7,
                                    marker=9, panel_id=2),
    'deny-fail': dict(selected=2, count=6, char_id=0x66, rc=1, marker=3,
                      panel_id=57),
    'retry-shared': dict(selected=2, count=6, char_id=0x66, rcs=[4, 0],
                         marker=4, panel_id=57),
    'retry-denied': dict(selected=2, count=6, char_id=0x66, rcs=[4, 5, 0],
                         marker=5, panel_id=57),
}
