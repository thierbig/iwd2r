"""0x4D4060 CUIManager::ClearTooltip() -> void.

Exe: field_1C and field_76 = 0; the control whose tooltip the cursor shows
(cursor +0xa02) gets ResetToolTip (vtable +0x40) and is forgotten; the game's
m_tempCursor 101 (the tooltip cursor) goes back to 4 (0x4D409E).
"""
import struct

CASE = {
    'name': 'CUIManager::ClearTooltip',
    'short': 'CUIManager::ClearTooltip',
    'exe': 0x4D4060,
    'ours': ('map', '?ClearTooltip@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('field_1C', 'field_76'),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    orig = side == 'orig'
    off = ctx['off'][side]
    game_off, cursor_off, temp, tip = 0x1C54, 0x1C50, 0x1BA1, 0xA02
    if not orig:
        import layout
        o, pdb = layout.our_offsets, ctx['pdb']
        game_off, cursor_off = (o(pdb, 'CBaldurChitin')[k][0]
                                for k in ('m_pObjectGame', 'm_pObjectCursor'))
        temp = o(pdb, 'CInfGame')['m_tempCursor'][0]
        tip = o(pdb, 'CInfCursor')['field_A02'][0]
    this, chitin = blk_alloc(0xCA), blk_alloc(0x2000)
    game, cursor = blk_alloc(temp + 4), blk_alloc(tip + 4)
    shown, vt = blk_alloc(0x60), blk_alloc(0x80)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xCA, [])
    uc = m.uc
    reset, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    uc.mem_write(vt, struct.pack('<I', trip) * 0x20)
    uc.mem_write(vt + 0x40, struct.pack('<I', reset))
    uc.mem_write(shown, struct.pack('<I', vt))
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    uc.mem_write(chitin + game_off, struct.pack('<I', game))
    uc.mem_write(chitin + cursor_off, struct.pack('<I', cursor))
    uc.mem_write(cursor + tip, struct.pack('<I', shown if inp['tip'] else 0))
    uc.mem_write(game + temp, bytes([inp['cursor']]))
    m.set_this(off['field_1C'], struct.pack('<i', 33))
    m.set_this(off['field_76'], struct.pack('<i', 1))
    m.add_stub({'name': 'ResetToolTip', 'kind': 'code', 'addr': reset, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': lambda mach, a: (0, [a[0] - shown])})
    m.add_stub({'name': 'another vtable slot', 'kind': 'code', 'addr': trip,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'noreturn': True})
    m.at_end.append(lambda: ['tip', struct.unpack('<I', uc.mem_read(cursor + tip, 4))[0] != 0])
    m.at_end.append(lambda: ['m_tempCursor', uc.mem_read(game + temp, 1)[0]])
    return m


SETS = {
    'none': {'tip': 0, 'cursor': 4},
    'shown': {'tip': 1, 'cursor': 101},
    'shown-other-cursor': {'tip': 1, 'cursor': 8},
    'cursor-only': {'tip': 0, 'cursor': 101},
    'cursor-100': {'tip': 0, 'cursor': 100},
}
