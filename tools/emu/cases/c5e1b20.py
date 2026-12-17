"""0x5E1B20 CScreenCharacter::SummonPreviousPopup(DWORD dwPopupId,
CGameSprite* pSprite) -- step the popup chain back (6->54->2, 7->6, 8->56,
55->7, 16->8) and summon the first popup CheckSummonPopup allows.

Case 6 restores the creature from m_pTempBaseStats / m_pTempDerivedStats
(CDerivedStats::operator=) and field_866, runs ProcessEffectList with the HP
fields saved/restored, and ORs STATE_DEAD back when the pre-copy derived
state had it.  CheckSummonPopup is scripted per set to drive chain depth and
both outcomes; the dwPopupId==2 stop path dismisses any stacked popups (the
fixture leaves the stack empty), then: client (non-host + provider != NULL)
posts CMessage120 (undriven: memory/Marshal arm), host calls
CMultiplayerSettings::sub_518660(idLocal, FALSE), else returns FALSE.
Utility asserts the unknown id (noreturn stub).

Game/sprite/chitin blobs live in mapped 'other' pages so per-side struct
field offsets (CGameSprite/CScreenCharacter drift) never enter final_state;
this has no writes.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
GAME = 0x1A000000
SPRITE = 0x1B000000
TMPBASE = 0x1D000000
TMPDER = 0x1E000000

CASE = {
    'name': 'CScreenCharacter::SummonPreviousPopup',
    'short': 'ScreenChar::SummonPreviousPopup',
    'exe': 0x5E1B20,
    'ours': ('map', '?SummonPreviousPopup@CScreenCharacter@@QAEHIPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': 0x8CF6DC,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'check_orig': 0x5E0FD0,
        'check_ours': ('map', '?CheckSummonPopup@CScreenCharacter@@QAEHIPAVCGameSprite@@@Z'),
        'summon_orig': 0x5E0E70,
        'summon_ours': ('map', '?SummonPopup@CScreenCharacter@@QAEXIPAVCGameSprite@@H@Z'),
        'dismiss_orig': 0x5E1DF0,
        'dismiss_ours': ('map', '?DismissPopup@CScreenCharacter@@QAEXPAVCGameSprite@@@Z'),
        'pe_orig': 0x72DE60,
        'pe_ours': ('map', '?ProcessEffectList@CGameSprite@@QAEHXZ'),
        'op_orig': 0x445330,
        'op_ours': ('map', '??4CDerivedStats@@QAEAAV0@ABV0@@Z'),
        'mps_orig': 0x518660,
        'mps_ours': ('map', '?sub_518660@CMultiplayerSettings@@QAEXIE@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x2000)
    arg1 = blk_alloc(4)
    arg2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2000,
                [('dwPopupId', arg1, 4, 'val'),
                 ('pSprite', arg2, 4, 'val')])
    m.set_arg('dwPopupId', 0, struct.pack('<I', inp['popup']))
    m.set_arg('pSprite', 0, struct.pack('<I', SPRITE))
    for base, size in ((CHITIN, 0x3000), (GAME, 0x6000), (SPRITE, 0x8000),
                       (TMPBASE, 0x1000), (TMPDER, 0x2000)):
        m.uc.mem_map(base, size)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_game = 0x1C54
        off_tb, off_td, off_f866 = 0x85A, 0x85E, 0x866
        off_base = 0x5A4
        off_der = 0x920
        off_bs_gen, off_bs_hp, off_bs_max = 0x5BC, 0x5C0, 0x5C2
        off_ds_gen, off_ds_max = 0x920, 0x924
        off_old = 0x7234
        off_562c = 0x562C
    else:
        import layout
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        so = layout.our_offsets(pdb, 'CScreenCharacter')
        off_tb = so['m_pTempBaseStats'][0]
        off_td = so['m_pTempDerivedStats'][0]
        off_f866 = so['field_866'][0]
        off_base = layout.our_offsets(pdb, 'CGameSprite')['m_baseStats'][0]
        off_der = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
        off_bs_gen = layout.nested_offset(pdb, 'CGameSprite',
                                          ('m_baseStats', 'm_generalState'))
        off_bs_hp = layout.nested_offset(pdb, 'CGameSprite',
                                         ('m_baseStats', 'm_hitPoints'))
        off_bs_max = layout.nested_offset(
            pdb, 'CGameSprite', ('m_baseStats', 'm_maxHitPointsBase'))
        off_ds_gen = layout.nested_offset(pdb, 'CGameSprite',
                                          ('m_derivedStats', 'm_generalState'))
        off_ds_max = layout.nested_offset(
            pdb, 'CGameSprite', ('m_derivedStats', 'm_nMaxHitPoints'))
        off_old = layout.our_offsets(pdb, 'CGameSprite')['m_nHPCONBonusTotalOld'][0]
        off_562c = layout.our_offsets(pdb, 'CGameSprite')['field_562C'][0]

    # globals + network/game pointers (offsets 0x1033/0x104c/0x96e/0x1C54
    # are identical in both images)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_game, struct.pack('<I', GAME))
    m.uc.mem_write(CHITIN + 0x1033, struct.pack('<B', inp.get('host', 0)))
    m.uc.mem_write(CHITIN + 0x104C, struct.pack('<I', inp.get('idlocal', 7)))
    m.uc.mem_write(CHITIN + 0x96E, struct.pack('<I', inp.get('provider', 0)))

    # this fields
    m.uc.mem_write(this + off_tb, struct.pack('<I', TMPBASE))
    m.uc.mem_write(this + off_td, struct.pack('<I', TMPDER))
    m.uc.mem_write(this + off_f866, struct.pack('<i', inp.get('f866', 9)))
    # temp base/derived blobs (plant recognizable bytes)
    for i in range(0, 0x37C, 4):
        m.uc.mem_write(TMPBASE + i, struct.pack('<I', 0x11000000 + i))
    for i in range(0, 0x180, 4):
        m.uc.mem_write(TMPDER + i, struct.pack('<I', 0x22000000 + i))

    # sprite fields read before/after the copy and saved/restored
    ds = inp.get('derived_state', 0)
    m.uc.mem_write(SPRITE + off_ds_gen, struct.pack('<I', ds))
    m.uc.mem_write(SPRITE + off_bs_gen, struct.pack('<I', inp.get('base_state', 0)))
    m.uc.mem_write(SPRITE + off_ds_max, struct.pack('<h', inp.get('ds_max', 0x1234)))
    m.uc.mem_write(SPRITE + off_bs_hp, struct.pack('<h', inp.get('bs_hp', 0x2345)))
    m.uc.mem_write(SPRITE + off_bs_max, struct.pack('<H', inp.get('bs_max', 0x3456)))
    m.uc.mem_write(SPRITE + off_562c, struct.pack('<i', 0))
    m.uc.mem_write(SPRITE + off_old, struct.pack('<i', 0))

    rets = inp.get('checks', [])
    m.add_stub({'name': 'CScreenCharacter::CheckSummonPopup', 'kind': 'code',
                'addr': addrs['check_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                'rets': list(rets), 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::SummonPopup', 'kind': 'code',
                'addr': addrs['summon_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::DismissPopup', 'kind': 'code',
                'addr': addrs['dismiss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::ProcessEffectList', 'kind': 'code',
                'addr': addrs['pe_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CDerivedStats::operator=', 'kind': 'code',
                'addr': addrs['op_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CMultiplayerSettings::sub_518660', 'kind': 'code',
                'addr': addrs['mps_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    # popup 6: restore, then Check(54) fails, Check(2) fails -> FALSE
    'popup6-fail-all': dict(popup=6, checks=[0, 0], host=0, provider=0),
    # popup 6 -> Check(54)=1 -> SummonPopup(54)
    'popup6-stop54': dict(popup=6, checks=[1]),
    # popup 6 -> 54 -> Check(2)=1 -> SummonPopup(2) + host unlock FALSE
    'popup6-stop2-host': dict(popup=6, checks=[0, 1], host=1, idlocal=3),
    # dead bit restored after ProcessEffectList
    'popup6-dead-state': dict(popup=6, checks=[0, 0], derived_state=0x800,
                              base_state=0x800),
    # popup 7 -> 6 -> 54 -> 2; stop at 2 with host service
    'popup7-chain': dict(popup=7, checks=[0, 0, 1], host=1, idlocal=9),
    # popup 8 -> 56 -> 55 -> 7 -> 6 -> 54 -> 2; stop at 55
    'popup8-stop55': dict(popup=8, checks=[0, 0, 1]),
    # popup 16 -> 8 -> 56 -> 55 -> 7 -> 6 -> 54 -> 2; all fail, non-host null
    'popup16-all-fail': dict(popup=16, checks=[0, 0, 0, 0, 0, 0],
                             host=0, provider=0),
    # popup 55 -> 7 -> 6 -> 54 -> 2; stop at 6
    'popup55-stop6': dict(popup=55, checks=[0, 0, 1]),
    # unknown popup id: UtilAssert terminates both sides
    'popup-unknown': dict(popup=99, checks=[]),
}
