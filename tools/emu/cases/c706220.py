"""0x706220 CGameSprite::SetCursor(LONG tooltip) -> void, the pointer over a
creature (exe end 0x706605, ret 4).

By CInfGame::m_nState: 1 shows the state's own icon (20 when it is 255); 2, the
targeting state, picks by m_iconIndex and greys the picture; 3 shows 6.  Every
arm of state 2 returns by itself (0x706464, 0x706539, 0x706578, 0x706594), and
the pick-pocket arm releases the share of the selected character whether he has
the skill or not (0x70650D jumps over SetGreyScale only).  Until 2026-12-25 ours
fell from state 2 into state 3's SetCursor(6), kept the share of a character
with the skill, and compared the BYTE icon with -1 in state 1, which is never
equal: the 'state-1-none' set and every 'target-*' set DIFF on that build.

State 0 is covered for the tooltip arm and the empty selection only; its other
arms ask the party lists.  The game object is planted at each side's own member
offsets; the getters of ours run for real.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::SetCursor',
    'short': 'SetCursor',
    'exe': 0x706220,
    'ours': 'CGameSprite::SetCursor',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x5100,
    'members': ('m_canBeSeen', 'm_bSelected', 'm_id'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'base_orig': 0x4C7FB0,
        'base_ours': ('map', '?SetCursor@CGameObject@@UAEXH@Z'),
        'tip_orig': 0x706720,
        'tip_ours': ('map', '?SetCharacterToolTip@CGameSprite@@QAEXPAVCUIControlBase@@@Z'),
        'cursor_orig': 0x5972E0,
        'cursor_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
        'grey_orig': 0x597610,
        'grey_ours': ('map', '?SetGreyScale@CInfCursor@@QAEXE@Z'),
        'leader_orig': 0x406250,
        'leader_ours': ('map', '?IsPartyLeader@CAIGroup@@QAEHXZ'),
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

PICK_POCKET = 0x7BF - 0x5A4     # m_baseStats.m_skills, a file layout


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    tip = blk_alloc(4)
    thief = blk_alloc(0x1000)
    world, vt, cursor = blk_alloc(0x10), blk_alloc(0x100), blk_alloc(0x10)
    game, chitin = BLK_LO + 0x9000, BLK_LO + 0xE000    # past the sentinels
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('tooltip', tip, 4, 'val')])
    off = ctx['off'][side]
    g = dict(game=0x1C54, world=0x1C88, cursor=0x1C50, state=0x1B96,
             icon=0x1B98, count=0x3884 + 0x12, ids=0x382E, n=0x3846,
             tips=0x442A, stats=0x5A4)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        inf = layout.our_offsets(pdb, 'CInfGame')
        g = dict(game=ch['m_pObjectGame'][0], world=ch['m_pEngineWorld'][0],
                 cursor=ch['m_pObjectCursor'][0], state=inf['m_nState'][0],
                 icon=inf['m_iconIndex'][0],
                 count=(inf['m_group'][0]
                        + layout.our_offsets(pdb, 'CAIGroup')['m_memberList'][0]
                        + 0xC),
                 ids=inf['m_characterPortraits'][0], n=inf['m_nCharacters'][0],
                 tips=(inf['m_cOptions'][0]
                       + layout.our_offsets(pdb, 'CGameOptions')['m_nTooltips'][0]),
                 stats=layout.our_offsets(pdb, 'CGameSprite')['m_baseStats'][0])

    def w32(at, v):
        m.uc.mem_write(at, struct.pack('<I', v & 0xFFFFFFFF))

    w32(addrs['chitin_' + side], chitin)
    w32(chitin + g['game'], game)
    w32(chitin + g['world'], world)
    w32(chitin + g['cursor'], cursor)
    w32(world, vt)
    sel = STUB_PAGE + 0xE00
    w32(vt + 0xD0, sel)
    m.uc.mem_write(game + g['state'], struct.pack('<H', inp['state']))
    m.uc.mem_write(game + g['icon'], bytes([inp.get('icon', 0)]))
    w32(game + g['count'], inp.get('group', 1))
    w32(game + g['tips'], 10)
    for i in range(6):
        w32(game + g['ids'] + 4 * i, 0x100 + i)
    m.uc.mem_write(game + g['n'], struct.pack('<h', inp.get('party', 3)))
    m.set_arg('tooltip', 0, struct.pack('<I', inp.get('tip', 0)))
    m.set_this(off['m_canBeSeen'], struct.pack('<h', inp.get('seen', 1)))
    m.set_this(off['m_bSelected'], struct.pack('<I', inp.get('selected', 0)))
    m.uc.mem_write(thief + g['stats'] + PICK_POCKET, bytes([inp.get('skill', 0)]))
    answers = list(inp.get('share', [0]))

    def share(_m, raw):
        rc = answers.pop(0)
        if rc == 0:
            w32(raw[3], thief)
        return rc, [struct.unpack('<i', struct.pack('<I', raw[1]))[0], raw[2] & 0xFF, raw[4]]

    def code(name, addr, nargs, **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                    'default': {'ret': 0}, **kw})

    code('CGameObject::SetCursor', addrs['base_' + side], 1)
    code('SetCharacterToolTip', addrs['tip_' + side], 1)
    code('CInfCursor::SetCursor', addrs['cursor_' + side], 2,
         arg_masks=[None, None, 0xFF])
    code('CInfCursor::SetGreyScale', addrs['grey_' + side], 1,
         arg_masks=[None, 0xFF])
    code('IsPartyLeader', addrs['leader_' + side], 0, arg_masks=[0],
         default={'ret': inp.get('leader', 1)})
    code('GetSelectedCharacter', sel, 0,
         default={'ret': inp.get('portrait', 1)})
    code('GetShare', addrs['share_' + side], 4, action=share)
    code('ReleaseShare', addrs['release_' + side], 3,
         arg_masks=[0, None, 0xFF, None])
    return m


SETS = {
    'unseen': dict(state=2, icon=12, seen=0),
    'state-0-tooltip': dict(state=0, tip=10),
    'state-0-no-group': dict(state=0, tip=9, group=0),
    'state-1-icon': dict(state=1, icon=44),
    'state-1-none': dict(state=1, icon=255),
    'state-3': dict(state=3, icon=12),
    'target-attack': dict(state=2, icon=12),
    'target-attack-self': dict(state=2, icon=12, selected=1),
    'target-attack-self-in-group': dict(state=2, icon=12, selected=1, group=2),
    'target-talk': dict(state=2, icon=18),
    'target-talk-not-leader': dict(state=2, icon=18, leader=0),
    'target-pick-no-skill': dict(state=2, icon=36, skill=0),
    'target-pick-skill': dict(state=2, icon=40, skill=7),
    'target-pick-self': dict(state=2, icon=40, skill=7, selected=1),
    'target-pick-retry': dict(state=2, icon=36, skill=7, share=[4, 5, 0]),
    'target-pick-refused': dict(state=2, icon=36, share=[2]),
    'target-pick-no-portrait': dict(state=2, icon=40, portrait=5, share=[1]),
    'target-none': dict(state=2, icon=255),
    'target-cast': dict(state=2, icon=30),
}
