"""CBaldurMessage::OnMovieEndCredits (exe 0x43DF40) - BOOLEAN thiscall(INT,
BYTE*, DWORD), ret 0xC.

Sets the byte global 0x8E7528 (CInfGame::byte_8E7528) and calls
CScreenWorld::ReadyEndCredits (0x68E950) of the world screen
(g_pBaldurChitin+0x1C88) with FALSE: the credits were not forced by the server.
Returns TRUE in AL.  The three arguments are never read.  The callee is
stubbed and compared: receiver and the BOOLEAN argument at its byte.
"""
import struct

CASE = {
    'name': 'CBaldurMessage::OnMovieEndCredits',
    'short': 'CBaldurMessage OnMovieEndCredits',
    'exe': 0x43DF40,
    'ours': ('map', '?OnMovieEndCredits@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ready_orig': 0x68E950, 'ready_ours': ('map', '?ReadyEndCredits@CScreenWorld@@QAEEE@Z'),
        'flag_orig': 0x8E7528, 'flag_ours': ('map', '?byte_8E7528@CInfGame@@2EA'),
    },
    'image': [{'name': 'byte_8E7528', 'orig': 0x8E7528,
               'ours': '?byte_8E7528@CInfGame@@2EA', 'size': 1}],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    world = 0x1C88
    if side == 'ours':
        import layout
        world = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_pEngineWorld'][0]
    this, chitin, screen = blk_alloc(0xF8), blk_alloc(0x2000), blk_alloc(0x10)
    args = [blk_alloc(4) for _ in range(3)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8,
                [(n, a, 4, 'val') for n, a in zip(('nMsgFrom', 'pByteMessage', 'dwSize'), args)])
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + world, struct.pack('<I', screen))
    m.uc.mem_write(addrs['flag_' + side], bytes([inp['flag']]))
    m.add_stub({'name': 'ReadyEndCredits', 'kind': 'code', 'addr': addrs['ready_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': inp['ready']}})
    return m


SETS = {
    'first': dict(flag=0, ready=1),
    'again': dict(flag=1, ready=1),
    'refused': dict(flag=0, ready=0),
}
