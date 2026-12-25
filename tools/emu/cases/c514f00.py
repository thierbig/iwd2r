"""CMessage120::Run (exe 0x514F00) - void thiscall().

Only the host (CChitin+0x1033, `cmp 1`) does anything: it asserts that there is
a game and hands the message's player id (+0xC) and byte (+0x10) to
CMultiplayerSettings::sub_518660 of the game's settings (CInfGame+0x1BB2).

The hosting byte, the game pointer and the settings are planted and read for
real.  sub_518660 is stubbed and compared: receiver, id, the BOOLEAN at its
byte.  Without a game both sides stop at CUtil::UtilAssert (0x780C00), whose
line and file differ by build; the asserted expression is compared.
"""
import struct

CASE = {
    'name': 'CMessage120::Run',
    'short': 'CMessage120 Run',
    'exe': 0x514F00,
    'ours': ('map', '?Run@CMessage120@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessage120',
    'this_size': 0x14,
    'members': ('m_idPlayer', 'field_10'),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ready_orig': 0x518660,
        'ready_ours': ('map', '?sub_518660@CMultiplayerSettings@@QAEXIE@Z'),
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    hosting, game_at, settings = 0x1033, 0x1C54, 0x1BB2
    if side == 'ours':
        import layout
        hosting = (layout.our_offsets(ctx['pdb'], 'CChitin')['cNetwork'][0]
                   + layout.our_offsets(ctx['pdb'], 'CNetwork')['m_bIsHost'][0])
        game_at = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_pObjectGame'][0]
        settings = layout.our_offsets(ctx['pdb'], 'CInfGame')['m_multiplayerSettings'][0]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this, chitin, game = blk_alloc(size), blk_alloc(0x2000), blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.set_this(0, b'\xEE' * size)
    m.set_this(off['m_idPlayer'], struct.pack('<I', inp.get('id', 0x1234)))
    m.set_this(off['field_10'], bytes([inp.get('ready', 1)]))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + hosting, bytes([inp['host']]))
    m.uc.mem_write(chitin + game_at, struct.pack('<I', game if inp.get('game', 1) else 0))
    m.add_stub({'name': 'sub_518660', 'kind': 'code', 'addr': addrs['ready_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': lambda _m, a: (0, [a[0] == game + settings, hex(a[1]), a[2] & 0xFF])})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None], 'arg_cstr': [False, False, True, False]})
    return m


SETS = {
    'client': dict(host=0),
    'host': dict(host=1),
    'host-not-ready': dict(host=1, ready=0, id=0xFFFFFFFF),
    'host-other-byte': dict(host=2),
    'host-high-ready': dict(host=1, ready=0xFF),
    'no-game': dict(host=1, game=0),
    'client-no-game': dict(host=0, game=0),
}
