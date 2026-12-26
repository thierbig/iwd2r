"""0x71DFB0 CGameSprite::AutoPause(DWORD type) -> void (exe end 0x71E178, ret 4).

Arms CScreenWorld's automatic pause for one of the party (or an ally or
familiar): the option of the type must be on (256 is the script's, 128 has its
own switch), and either a session is open or the world screen is the active
engine (0x71E071 cmp / 0x71E077 jne to the exit).  Ours armed the pause with
"Unknown Reason" in the last case until 2026-12-25: 'other-screen*' DIFF on that
build.

CScreenWorld's four fields are compared by value at the end of the call; they
start as 0x5A5A5A5A, so a call that arms nothing shows that.  The ally lists are
planted empty and walked for real.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::AutoPause',
    'short': 'AutoPause',
    'exe': 0x71DFB0,
    'ours': 'CGameSprite::AutoPause',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x1000,
    'members': ('m_id', 'm_baseStats'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'slot_orig': 0x5BD690,
        'slot_ours': ('map', '?GetCharacterSlotFromId@CInfGame@@QAEHH@Z'),
        'session_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'base_orig': 0x8CF6D8,
        'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

COLOR = 0x5CA - 0x5A4       # m_baseStats.m_colors[main cloth], a file layout


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    typ = blk_alloc(4)
    world, other = blk_alloc(0x1800), blk_alloc(0x10)
    game, chitin = BLK_LO + 0x9000, BLK_LO + 0xE000    # past the sentinels
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('type', typ, 4, 'val')])
    off = ctx['off'][side]
    g = dict(game=0x1C54, world=0x1C88, engine=0x3C4, state=0x444E, trap=0x448E)
    out = dict(color=0x1100, id=0x10F8, ref=0x10FC, name=0x1104)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        opts = (layout.our_offsets(pdb, 'CInfGame')['m_cOptions'][0],
                layout.our_offsets(pdb, 'CGameOptions'))
        g = dict(game=ch['m_pObjectGame'][0], world=ch['m_pEngineWorld'][0],
                 engine=layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0],
                 state=opts[0] + opts[1]['m_nAutoPauseState'][0],
                 trap=opts[0] + opts[1]['m_bAutoPauseOnTrap'][0])
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        out = dict(color=sw['m_autoPauseColor'][0], id=sw['m_autoPauseId'][0],
                   ref=sw['m_autoPauseRef'][0], name=sw['m_autoPauseName'][0])

    def w32(at, v):
        m.uc.mem_write(at, struct.pack('<I', v & 0xFFFFFFFF))

    w32(addrs['chitin_' + side], chitin)
    w32(addrs['base_' + side], chitin)
    w32(chitin + g['game'], game)
    w32(chitin + g['world'], world)
    w32(chitin + g['engine'], other if inp.get('elsewhere') else world)
    if side == 'orig':
        m.uc.mem_write(chitin + 0x1032, bytes([inp.get('session', 0)]))
    w32(game + g['state'], inp.get('options', 0))
    w32(game + g['trap'], inp.get('trap', 0))
    for at in out.values():
        w32(world + at, 0x5A5A5A5A)
    m.set_arg('type', 0, struct.pack('<I', inp['type']))
    m.set_this(off['m_id'], struct.pack('<I', 0x1234))
    m.set_this(off['m_baseStats'], struct.pack('<i', inp.get('name', 4321)))
    m.set_this(off['m_baseStats'] + COLOR, bytes([inp.get('color', 41)]))
    m.at_end.append(lambda: ['the pause', [
        '%s=%#x' % (k, struct.unpack('<I', m.uc.mem_read(world + out[k], 4))[0])
        for k in sorted(out)]])
    m.add_stub({'name': 'GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['portrait_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('portrait', 2) & 0xFFFF}})
    m.add_stub({'name': 'GetCharacterSlotFromId', 'kind': 'code',
                'addr': addrs['slot_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('slot', 3) & 0xFFFFFFFF}})
    if side == 'ours':
        m.add_stub({'name': 'GetSessionOpen', 'kind': 'code',
                    'addr': addrs['session_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp.get('session', 0)}})
    return m


SETS = {'type-%x' % (1 << _b): dict(type=1 << _b, options=0xFFFF, trap=1)
        for _b in range(12)}
SETS.update({
    'option-off': dict(type=2, options=0xFFFD),
    'trap-off': dict(type=128, options=0xFF7F, trap=0),
    'trap-on': dict(type=128, options=0, trap=1),
    'script-needs-no-option': dict(type=256),
    'nobody': dict(type=256, portrait=-1),
    'other-screen': dict(type=256, elsewhere=1),
    'other-screen-attacked': dict(type=2, options=2, elsewhere=1),
    'other-screen-session': dict(type=2, options=2, elsewhere=1, session=1),
    'world-session': dict(type=2, options=2, session=1),
    'custom-name': dict(type=256, name=-1, slot=3),
    'custom-name-no-slot': dict(type=256, name=-1, slot=-1),
    'color-0': dict(type=256, color=0),
})
