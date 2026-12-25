"""0x433D30 CBaldurMessage::OnProgressBarStatus(nMsgFrom, pMessage, dwSize)
-> BOOLEAN.

Payload behind the 3-byte header (image global 0x85E670): progress LONG,
target LONG, waiting byte, reason LONG, timeout-visible byte, and the seconds
to the timeout.  The sender (0x433BE0) writes those seconds as a dword at +0xE;
the receiver reads ONE byte of them (0x433D5A mov al,[eax+ecx+1]) and widens it
(0x433DDA and edx,0xff).  The 'seconds-wide' set carries 0x01020304: 4.

The four CProgressBar setters are stubbed on both sides with their receiver
(chitin+0x196A) and arguments compared; nPlayerNum is a SHORT and bWaiting a
BYTE, compared at that width.  The host's own message also stores the visible
flag (+0x1B) and the seconds (+0); those writes land in the emu heap and are
compared exactly.  dwSize is never read.
"""
import struct
from pathlib import Path

HDRLEN = 0x85E670
HOST = 0x952 + 0x78E     # CChitin::cNetwork + CNetwork::m_nHostPlayer
BAR = 0x196A             # CChitin::cProgressBar

_SETTERS = (
    ('SetRemoteActionProgress', 0x78BCE0, '?SetRemoteActionProgress@CProgressBar@@QAEXFJ@Z', None),
    ('SetRemoteActionTarget', 0x78BD80, '?SetRemoteActionTarget@CProgressBar@@QAEXFJ@Z', None),
    ('SetRemoteWaiting', 0x78BE20, '?SetRemoteWaiting@CProgressBar@@QAEXFE@Z', 0xFF),
    ('SetRemoteWaitingReason', 0x78BEC0, '?SetRemoteWaitingReason@CProgressBar@@QAEXFJ@Z', None),
)

CASE = {
    'name': 'CBaldurMessage::OnProgressBarStatus',
    'short': 'OnProgressBarStatus',
    'exe': 0x433D30,
    'ours': ('map', '?OnProgressBarStatus@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        **{n + '_orig': exe for n, exe, _, _ in _SETTERS},
        **{n + '_ours': ('map', sym) for n, _, sym, _ in _SETTERS},
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        net = layout.our_offsets(pdb, 'CNetwork')
        bar = layout.our_offsets(pdb, 'CProgressBar')
        assert ch['cNetwork'][0] + net['m_nHostPlayer'][0] == HOST
        assert ch['cProgressBar'][0] == BAR
        assert bar['m_nSecondsToTimeout'][0] == 0
        assert bar['m_bTimeoutVisible'][0] == 0x1B

    BLK_PTR[0] = BLK_LO
    body = blk_alloc(0x20)
    msgblk, idblk, dszblk = blk_alloc(4), blk_alloc(4), blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('nMsgFrom', idblk, 4, 'val'),
                 ('pMessage', msgblk, 4, 'val'),
                 ('dwSize', dszblk, 4, 'val')])
    chitin = m.preseed_heap(0x1A00, b'\0' * 0x10, 0)

    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['frm']))
    m.set_arg('pMessage', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', 0x15))
    m.uc.mem_write(body, b'\xEE' * 0x20)
    m.uc.mem_write(body + 3, struct.pack('<iiBiBI', inp['progress'], inp['target'],
                                         inp['waiting'], inp['reason'],
                                         inp['visible'], inp['seconds']))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + HOST, struct.pack('<i', inp['host']))
    m.uc.mem_write(chitin + BAR, struct.pack('<I', 0x5A5A5A5A))
    m.uc.mem_write(chitin + BAR + 0x1B, b'\x5A')
    if side == 'orig':
        assert m.uc.mem_read(HDRLEN, 4) == struct.pack('<I', 3)

    for name, _, _, mask in _SETTERS:
        m.add_stub({'name': 'CProgressBar::' + name, 'kind': 'code',
                    'addr': addrs[name + '_' + side], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFFFF, mask],
                    'default': {'ret': 0}})
    return m


W = dict(frm=2, host=2, progress=10, target=100, waiting=1, reason=-7,
         visible=1, seconds=60)

SETS = {
    'host': dict(W),
    'other-player': dict(W, host=0),
    'player-0': dict(W, frm=0, host=0, waiting=0, visible=0),
    'signs': dict(W, progress=-1, target=-0x80000000, reason=0x7FFFFFFF),
    'seconds-255': dict(W, seconds=255),
    'seconds-256': dict(W, seconds=256),
    'seconds-wide': dict(W, seconds=0x01020304),
}
