"""0x75A3F0 CGameSprite::Turn() -> SHORT, the script action (exe end 0x75A4AF).

A cleric or a paladin may do it: IsClassValid is asked for the first class, and for
the second only when the first says no (0x75A408 jne); both no gives
ACTION_ERROR.  Then SetModalState(4, TRUE), the virtual ClearActions(FALSE)
and, when the creature is the one selected on the world screen, the button bar:
m_nSelectedButton = 100, state 0, UpdateButtons.  Ours failed unless BOTH
classes were there until 2026-12-25 ('cleric-only' and 'paladin-only' DIFF on that
build).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::Turn',
    'short': 'Turn',
    'exe': 0x75A3F0,
    'ours': 'CGameSprite::Turn',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x1000,
    'members': ('m_id', 'm_typeAI'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'valid_orig': 0x40D7E0,
        'valid_ours': ('map', '?IsClassValid@CAIObjectType@@QBEHE@Z'),
        'modal_orig': 0x71FC00,
        'modal_ours': ('map', '?SetModalState@CGameSprite@@QAEXEH@Z'),
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'buttons_orig': 0x58A340,
        'buttons_ours': ('map', '?UpdateButtons@CInfButtonArray@@QAEHXZ'),
        'state_ours': ('map', '?SetState@CInfGame@@QAEXF@Z'),
        'array_ours': ('map', '?GetButtonArray@CInfGame@@QAEPAVCInfButtonArray@@XZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u16',
}

CLASSES = {'cleric': 3, 'paladin': 7}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    game, chitin = BLK_LO + 0x9000, BLK_LO + 0xE000    # past the sentinels
    world, vt = blk_alloc(0x10), blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    game_off, world_off = 0x1C54, 0x1C88
    selected, state, array = 0x35F6, 0x1B96, 0x1C78
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        inf = layout.our_offsets(pdb, 'CInfGame')
        game_off, world_off = ch['m_pObjectGame'][0], ch['m_pEngineWorld'][0]
        array = inf['m_cButtonArray'][0]
        selected = array + layout.our_offsets(
            pdb, 'CInfButtonArray')['m_nSelectedButton'][0]
        state = inf['m_nState'][0]
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_off, struct.pack('<I', game))
    m.uc.mem_write(chitin + world_off, struct.pack('<I', world))
    clear, sel = STUB_PAGE + 0xE00, STUB_PAGE + 0xE10
    m.uc.mem_write(vt + 0x6C, struct.pack('<I', clear))
    m.uc.mem_write(vt + 0xD0, struct.pack('<I', sel))
    m.uc.mem_write(world, struct.pack('<I', vt))
    m.set_this(0, struct.pack('<I', vt))
    m.set_this(off['m_id'], struct.pack('<I', 0x1234))
    m.uc.mem_write(game + state, struct.pack('<H', 0x55))

    def valid(_m, raw):
        cls = raw[1] & 0xFF
        assert raw[0] == this + off['m_typeAI']
        return int(any(CLASSES[c] == cls for c in inp['has'])), [cls]

    def bar(_m, raw):
        u32 = struct.unpack('<I', _m.uc.mem_read(game + selected, 4))[0]
        s16 = struct.unpack('<H', _m.uc.mem_read(game + state, 2))[0]
        return 0, ['the bar' if raw[0] == game + array else raw[0], u32, s16]

    def code(name, addr, nargs, **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                    'default': {'ret': 0}, **kw})

    code('IsClassValid', addrs['valid_' + side], 1, action=valid)
    code('SetModalState', addrs['modal_' + side], 2)
    code('ClearActions', clear, 1)
    code('GetCharacterPortraitNum', addrs['portrait_' + side], 1,
         default={'ret': inp.get('portrait', 0) & 0xFFFF})
    # the exe asks for the portrait first, ours for the selection: two plain
    # reads, so only the comparison made with them counts
    code('GetSelectedCharacter', sel, 0, inline_ok=True,
         default={'ret': inp.get('selected', 3) & 0xFFFFFFFF})
    code('UpdateButtons', addrs['buttons_' + side], 0, action=bar)
    return m


SETS = {
    'neither': dict(has=()),
    'cleric-only': dict(has=('cleric',)),
    'paladin-only': dict(has=('paladin',)),
    'both': dict(has=('cleric', 'paladin')),
    'cleric-selected': dict(has=('cleric',), portrait=2, selected=2),
    'both-selected': dict(has=('cleric', 'paladin'), portrait=5, selected=5),
    'nobody-selected': dict(has=('cleric', 'paladin'), portrait=-1, selected=-1),
}
