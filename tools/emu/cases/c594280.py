"""0x594280 CInfButtonArray::sub_594280(INT nButtonType, CGameSprite*) --
action-bar click handler.

Switch arms:
  3  spells: clears game state, scans up to 7 caster classes for a non-empty
     spell list (m_spells.Get(class) / GetSpellsAtLevel / field_10), then the
     domain spell list; >1 class -> SetState(118,1); 1 -> store class and
     SetState(103,1).
  5  modal list: modal != 0 -> SetModalState(0,0) (+ stealth grey-out when
     modal == 3), selected button 100, UpdateButtons; else game state 0,
     UpdateButtons, SetState(115,1).
  10 game state 0, UpdateButtons, SetState(106,1).
  14 game state 0, selected button 14, SetModalState(0,0), UpdateButtons,
     SetState(105,1).
  80/81/82 quick items: GetItemUsages(n-65, 3, -1); NULL or count < 2 ->
     game state 0; selected==button ? selected=100 + UpdateButtons :
     selected=button, SetModalState(0,0), sub_588570(n-80, 3), and if game
     state == 0 selected=100; else selected=button, field_1976=n-80,
     SetState(104,1).  Non-NULL list cleanup (NULL here by fixture).

Our port uses field_map for the drifted CInfButtonArray layout; the game and
sprite blobs live in separately mapped 'other' pages because their writes
(exe game+0x1B96 vs ours m_nState, sprite stealth-grey-out) sit at known
per-build offsets outside the state compare.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
GAME = 0x1A000000
SPRITE = 0x1B000000

CASE = {
    'name': 'CInfButtonArray::sub_594280',
    'short': 'BtnArray::sub_594280',
    'exe': 0x594280,
    'ours': ('map', '?sub_594280@CInfButtonArray@@QAEXHPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfButtonArray',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ub_orig': 0x58A340,
        'ub_ours': ('map', '?UpdateButtons@CInfButtonArray@@QAEHXZ'),
        'ss_orig': 0x589110,
        'ss_ours': ('map', '?SetState@CInfButtonArray@@QAEHHE@Z'),
        'sms_orig': 0x71FC00,
        'sms_ours': ('map', '?SetModalState@CGameSprite@@QAEXEH@Z'),
        'giu_orig': 0x717850,
        'giu_ours': ('map', '?GetItemUsages@CGameSprite@@QAEPAVCGameButtonList@@FGF@Z'),
        's570_orig': 0x588570,
        's570_ours': ('map', '?sub_588570@CInfButtonArray@@SAXFH@Z'),
        'gsl_orig': 0x58FE80,
        'gsl_ours': ('map',
                     '?GetSpellsAtLevel@CGameSpriteGroupedSpellList@@QAEPAVCGameSpriteSpellList@@ABI@Z'),
        'gsp_ours': ('map',
                     '?Get@CGameSpriteSpells@@QAEPAVCGameSpriteGroupedSpellList@@ABI@Z'),
        'scc_orig': 0x5CA730,
        'scc_ours': ('map', '?GetSpellcasterClass@CInfGame@@QAEEABI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x2000)
    btnblk = blk_alloc(4)
    sprblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2000,
                [('nButtonType', btnblk, 4, 'val'),
                 ('pSprite', sprblk, 4, 'val')])
    m.set_arg('nButtonType', 0, struct.pack('<i', inp['btn']))
    m.set_arg('pSprite', 0, struct.pack('<I', SPRITE))

    for base, size in ((CHITIN, 0x3000), (GAME, 0x6000), (SPRITE, 0x8000)):
        m.uc.mem_map(base, size)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_game = 0x1C54
        off_modal = 0x4C53
        off_stealth = 0x727A
        off_spec = 0x80C
        off_spell_base = 0x4284
        off_spell_stride = 0x100
        off_grouped_hi = 0xFC
        off_domain_base = 0x4984
        off_domain_stride = 0x1C
        off_domain_f10 = 0x10
        off_domain_hi = 0x4A80
        off_f10 = 0x10
        off_state = 0x1B96
    else:
        import layout
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_modal = layout.our_offsets(pdb, 'CGameSprite')['m_nModalState'][0]
        off_stealth = layout.our_offsets(pdb, 'CGameSprite')['m_nStealthGreyOut'][0]
        off_spec = layout.nested_offset(pdb, 'CGameSprite',
                                        ('m_baseStats', 'm_specialization'))
        off_spell_base = layout.our_offsets(pdb, 'CGameSprite')['m_spells'][0]
        off_spell_stride = 0  # unused: Get is stubbed ours-side
        off_grouped_hi = layout.our_offsets(
            pdb, 'CGameSpriteGroupedSpellList')['m_nHighestLevel'][0]
        off_domain_base = layout.our_offsets(pdb, 'CGameSprite')['m_domainSpells'][0]
        off_domain_stride = 0x18
        off_domain_f10 = layout.our_offsets(pdb, 'CGameSpriteSpellList')['field_10'][0]
        off_domain_hi = (off_domain_base + off_grouped_hi
                         if False else
                         layout.our_offsets(pdb, 'CGameSpriteGroupedSpellList')
                         ['m_nHighestLevel'][0] + layout.our_offsets(
                             pdb, 'CGameSprite')['m_domainSpells'][0])
        off_f10 = layout.our_offsets(pdb, 'CGameSpriteSpellList')['field_10'][0]
        off_state = layout.our_offsets(pdb, 'CInfGame')['m_nState'][0]

    # g_pBaldurChitin -> chitin -> game
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_game, struct.pack('<I', GAME))
    # sprite fields read by the arms
    m.uc.mem_write(SPRITE + off_modal, struct.pack('<B', inp.get('modal', 0)))
    m.uc.mem_write(SPRITE + off_stealth, struct.pack('<i', 0))
    m.uc.mem_write(SPRITE + off_spec, struct.pack('<I', inp.get('spec', 0x55)))
    # spells / domain lists
    if side == 'orig':
        for ci in range(7):
            m.uc.mem_write(SPRITE + off_spell_base + ci * off_spell_stride + off_grouped_hi,
                           struct.pack('<I', inp.get('spell_highest', 0)))
    # domain list plant (both sides)
    m.uc.mem_write(SPRITE + off_domain_hi,
                   struct.pack('<I', inp.get('domain_highest', 0)))
    for lv in range(min(inp.get('domain_highest', 0), 9)):
        m.uc.mem_write(SPRITE + off_domain_base + lv * off_domain_stride
                       + off_domain_f10,
                       struct.pack('<I', inp.get('domain_f10', 0)))

    # stubs
    m.add_stub({'name': 'CInfButtonArray::UpdateButtons', 'kind': 'code',
                'addr': addrs['ub_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfButtonArray::SetState', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0xFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CGameSprite::SetModalState', 'kind': 'code',
                'addr': addrs['sms_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFF, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetItemUsages', 'kind': 'code',
                'addr': addrs['giu_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFFFF, 0xFFFF, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfButtonArray::sub_588570', 'kind': 'code',
                'addr': addrs['s570_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0xFFFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSpriteGroupedSpellList::GetSpellsAtLevel',
                'kind': 'code', 'addr': addrs['gsl_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],
                'default': {'ret': SPELLLIST}})
    m.uc.mem_map(SPELLLIST, 0x1000)
    f10 = inp.get('spells_f10', 0)
    m.uc.mem_write(SPELLLIST + off_f10, struct.pack('<I', f10))
    if side != 'orig':
        # also plant the exe-offset slot so both sides read the same value
        m.uc.mem_write(SPELLLIST + 0x10, struct.pack('<I', f10))
        m.add_stub({'name': 'CGameSpriteSpells::Get', 'kind': 'code',
                    'addr': addrs['gsp_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': GROUPED}, 'inline_ok': True})
        m.uc.mem_map(GROUPED, 0x1000)
        m.uc.mem_write(GROUPED + off_grouped_hi,
                       struct.pack('<I', inp.get('spell_highest', 0)))
    m.add_stub({'name': 'CInfGame::GetSpellcasterClass', 'kind': 'code',
                'addr': addrs['scc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': inp.get('caster', 3)}})
    return m


SPELLLIST = 0x1D000000
GROUPED = 0x1E000000

SETS = {
    'type5-modal0': dict(btn=5, modal=0),
    'type5-modal2': dict(btn=5, modal=2),
    'type5-modal3': dict(btn=5, modal=3),
    'type10': dict(btn=10),
    'type14': dict(btn=14),
    'type80-null-list-same': dict(btn=80, selected=80),
    'type80-null-list-other': dict(btn=80, selected=3, modal=2),
    'type81-null-list-other': dict(btn=81, selected=5, modal=1),
    'type82-null-list-same': dict(btn=82, selected=82),
    'type3-no-spells': dict(btn=3, spell_highest=0, domain_highest=0),
    'type3-one-class': dict(btn=3, spell_highest=1, spells_f10=1,
                            domain_highest=0, caster=3),
    'type3-two-classes': dict(btn=3, spell_highest=1, spells_f10=1,
                              domain_highest=1, domain_f10=1),
    'type3-domain-only': dict(btn=3, spell_highest=0, domain_highest=1,
                              domain_f10=1, spec=0x77),
    'type3-domain-empty': dict(btn=3, spell_highest=1, spells_f10=0,
                               domain_highest=1, domain_f10=0),
    'type0-nothing': dict(btn=0),
    'type99-nothing': dict(btn=99),
}
