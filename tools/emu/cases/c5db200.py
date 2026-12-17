"""0x5DB200 CScreenCharacter::sub_5DB200(CGameSprite* pSprite) -- fill the
statistics popup (4): party kill totals via GetPartyInformation, sprite
time-with-party, strongest kill, name (GetName when m_baseStats.m_name == -1
else FetchString(name)), class string, time string, favourite spell/weapon
(empty resref path), 4 kill counters, 4 percentage labels (0 when the party
divisor is 0), and the Done button enabled from IsDoneButtonClickable.

The non-empty favourite spell/weapon resource arms (CSpell/CItem demand and
item-type prefixes) are left undriven: the fixture's GetFavouriteSpell and
GetFavouriteWeapon write an empty 8-byte CResRef, which exercises the whole
label pipeline without the G4 resource-manager machinery.  UpdateLabel's
exe call site pushes the receiver as an extra leading stack arg; the stub
records 4 masked slots (call count pinned), while FetchString (strref),
GetClassStringLower (class/spec/flags), GetCurrentTimeString (time/strref),
GetControl(24), IsDoneButtonClickable and SetEnabled/SetModal args compare.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
GAME = 0x1A000000
SPRITE = 0x1B000000

CASE = {
    'name': 'CScreenCharacter::sub_5DB200',
    'short': 'ScreenChar::UpdateStatsPanel',
    'exe': 0x5DB200,
    'ours': ('map', '?sub_5DB200@CScreenCharacter@@QAEXPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x2200,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpi_orig': 0x5DB950,
        'gpi_ours': ('map', '?GetPartyInformation@CScreenCharacter@@QAEXAAI000@Z'),
        'gtp_orig': 0x4CB060,
        'gtp_ours': ('map', '?GetTimeWithParty@CGameStatsSprite@@QAEXAAI@Z'),
        'gsk_orig': 0x4CAFF0,
        'gsk_ours': ('map', '?GetStrongestKill@CGameStatsSprite@@QAEXAAI@Z'),
        'gfs_orig': 0x4CB1F0,
        'gfs_ours': ('map', '?GetFavouriteSpell@CGameStatsSprite@@QAEXAAVCResRef@@@Z'),
        'gfw_orig': 0x4CB250,
        'gfw_ours': ('map', '?GetFavouriteWeapon@CGameStatsSprite@@QAEXAAVCResRef@@@Z'),
        'getpanel_orig': 0x4D4000,
        'getpanel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
        'getcontrol_orig': 0x4D2CA0,
        'getcontrol_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'seten_orig': 0x4D57C0,
        'seten_ours': ('map', '?SetEnabled@CUIControlButton@@QAEXH@Z'),
        'isclick_orig': 0x5E1F50,
        'isclick_ours': ('map', '?IsDoneButtonClickable@CScreenCharacter@@QAEHPAVCGameSprite@@@Z'),
        'getname_orig': 0x71F760,
        'getname_ours': ('map', '?GetName@CGameSprite@@QAEABVCString@@XZ'),
        'fetch_orig': 0x427B60,
        'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'ulabel_orig': 0x427FE0,
        'ulabel_ours': ('map', '?UpdateLabel@CBaldurEngine@@SAXPAVCUIPanel@@IPBDZZ'),
        'gcs_orig': 0x543EB0,
        'gcs_ours': ('map', '?GetClassStringLower@CRuleTables@@QBEXEIIAAVCString@@H@Z'),
        'tcs_orig': 0x54F1D0,
        'tcs_ours': ('map', '?GetCurrentTimeString@CTimerWorld@@SAXIIAAVCString@@@Z'),
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x2200)
    pblk = blk_alloc(4)
    panel = blk_alloc(0x100)
    ctrl = blk_alloc(0x40)
    fslot = blk_alloc(8)
    chars = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2200,
                [('pSprite', pblk, 4, 'val')])
    m.set_arg('pSprite', 0, struct.pack('<I', SPRITE))
    for base, size in ((CHITIN, 0x3000), (GAME, 0x6000), (SPRITE, 0x8000)):
        m.uc.mem_map(base, size)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        import layout
        off_game = 0x1C54
        off_stats = 0x4BB6
        off_class = 0x3E3E
        off_base = 0x5A4
        off_spec, off_flags, off_name = 0x5A4 + 0x268, 0x5A4 + 8, 0x5A4
        ks = layout.exe_offsets_dir('CGameStatsSprite', 'src')
    else:
        import layout
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_stats = layout.our_offsets(pdb, 'CGameSprite')['m_cGameStats'][0]
        off_class = layout.nested_offset(pdb, 'CGameSprite',
                                         ('m_startTypeAI', 'm_nClass'))
        off_base = layout.our_offsets(pdb, 'CGameSprite')['m_baseStats'][0]
        cf = layout.our_offsets(pdb, 'CCreatureFileHeader')
        off_spec, off_flags, off_name = (off_base + cf['m_specialization'][0],
                                         off_base + cf['m_flags'][0],
                                         off_base + cf['m_name'][0])
        ks = layout.our_offsets(pdb, 'CGameStatsSprite')

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_game, struct.pack('<I', GAME))
    m.uc.mem_write(SPRITE + off_name, struct.pack('<i', inp['name_strref']))
    m.uc.mem_write(SPRITE + off_spec, struct.pack('<I', inp['spec'] & 0xFFFFFFFF))
    m.uc.mem_write(SPRITE + off_flags, struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.uc.mem_write(SPRITE + off_class, struct.pack('<B', inp['class']))
    for k, v in (('m_nChapterKillsXPValue', inp['ch_xp']),
                 ('m_nChapterKillsNumber', inp['ch_n']),
                 ('m_nGameKillsXPValue', inp['g_xp']),
                 ('m_nGameKillsNumber', inp['g_n'])):
        kv = ks[k][0] if isinstance(ks[k], tuple) else ks[k]
        m.uc.mem_write(SPRITE + off_stats + kv, struct.pack('<I', v & 0xFFFFFFFF))

    m.uc.mem_write(chars, b'Label\0')
    m.uc.mem_write(fslot, struct.pack('<I', chars))

    m.add_stub({'name': 'CScreenCharacter::GetPartyInformation',
                'kind': 'code', 'addr': addrs['gpi_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0, 0, 0, 0],
                'default': {'ret': 0, 'writes': [
                    (0, [inp['party_ch_xp']]), (1, [inp['party_ch_n']]),
                    (2, [inp['party_g_xp']]), (3, [inp['party_g_n']])]}})
    m.add_stub({'name': 'CGameStatsSprite::GetTimeWithParty', 'kind': 'code',
                'addr': addrs['gtp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0, 'writes': [(0, [inp['with_party']])]}})
    m.add_stub({'name': 'CGameStatsSprite::GetStrongestKill', 'kind': 'code',
                'addr': addrs['gsk_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0, 'writes': [(0, [inp['strongest']])]}})
    m.add_stub({'name': 'CGameStatsSprite::GetFavouriteSpell', 'kind': 'code',
                'addr': addrs['gfs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0, 'writes': [(0, [0, 0])]}})
    m.add_stub({'name': 'CGameStatsSprite::GetFavouriteWeapon', 'kind': 'code',
                'addr': addrs['gfw_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0, 'writes': [(0, [0, 0])]}})
    m.add_stub({'name': 'CUIManager::GetPanel', 'kind': 'code',
                'addr': addrs['getpanel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': panel}})
    m.add_stub({'name': 'CUIPanel::GetControl', 'kind': 'code',
                'addr': addrs['getcontrol_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': ctrl}})
    m.add_stub({'name': 'CUIControlButton::SetEnabled', 'kind': 'code',
                'addr': addrs['seten_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::IsDoneButtonClickable',
                'kind': 'code', 'addr': addrs['isclick_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': inp['done']}})
    m.add_stub({'name': 'CGameSprite::GetName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': fslot}})
    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, None],
                'default': {'ret': fslot}})
    m.add_stub({'name': 'CBaldurEngine::UpdateLabel', 'kind': 'code',
                'addr': addrs['ulabel_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CRuleTables::GetClassStringLower', 'kind': 'code',
                'addr': addrs['gcs_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                'arg_masks': [0, 0xFF, None, None, 0, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CTimerWorld::GetCurrentTimeString', 'kind': 'code',
                'addr': addrs['tcs_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [None, None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'orig':
        for spec in (
            {'name': 'ii', 'addr': 0x847138, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'interlocked_inc'},
            {'name': 'id', 'addr': 0x847140, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'interlocked_dec'},
            {'name': 'ls', 'addr': 0x84713C, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'strlen'},
            {'name': 'cs1', 'addr': 0x8472CC, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True},
            {'name': 'cs2', 'addr': 0x8472C8, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True},
        ):
            m.add_stub(spec)
    return m


W = dict(name_strref=0x1234, spec=0x77, flags=0x3, **{'class': 5},
         ch_xp=120, ch_n=3, g_xp=900, g_n=12,
         party_ch_xp=1000, party_ch_n=20, party_g_xp=3000,
         party_g_n=100, with_party=3600, strongest=0x2222,
         done=1)

SETS = {
    'normal': dict(W),
    'name-minus-one': dict(W, name_strref=-1, done=0),
    'zero-party-divisors': dict(W, party_ch_xp=0, party_ch_n=0,
                                party_g_xp=0, party_g_n=0, done=1),
    'zero-kills': dict(W, ch_xp=0, ch_n=0, g_xp=0, g_n=0),
    'edges': dict(W, ch_xp=-1, party_ch_xp=1, g_xp=0x7fffffff,
                  party_g_xp=0x7fffffff, done=0),
}
