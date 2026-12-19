"""Differential emu case for exe 0x4257B0
CBaldurChitin::BroadcastMultiplayerProgressBarInfo.

Body (exe listing 0x4257b0..0x4257fc): load g_pChitin [0x8cf6d8], gate
`cmp byte [g_pChitin+0x1032], 1` (inlined CNetwork::GetSessionOpen,
0x4257b5) -- anything but exactly 1 jumps to the bare ret.  Then six
cProgressBar member reads off g_pChitin (base 0x196A + CProgressBar
offsets): push right-to-left m_nSecondsToTimeout [0x196A],
m_bTimeoutVisible byte [0x1985], m_nWaitingReason [0x1980], m_bWaiting
byte [0x197F], m_nActionTarget [0x197A], m_nActionProgress [0x1976]
(0x4257be..0x4257f0), receiver `lea ecx,[g_pBaldurChitin+0x4888]` (the
inlined CBaldurChitin::GetBaldurMessage, 0x8cf6dc+0x4888) and thiscall
CBaldurMessage::SendProgressBarStatus 0x433BE0 (callee pops 24, bare
ret 0x4257fc).  Ours 0x48cac0: real GetSessionOpen call (ILT 0x40eeb7)
gated `cmp al,1`, same six member offsets read straight off g_pChitin,
real GetBaldurMessage (returns baldur+0x48AC -- ours' layout has
m_cBaldurMessage at 0x48AC vs exe 0x4888, pre-existing upstream drift,
so the Send receiver lane is masked on both sides), then SendProgressBarStatus
via ILT 0x41c87d.  Byte members are zero-extended into full dwords on
both sides (exe xor edx/mov dl, ours movzx) so the arg lanes compare as
plain 32-bit values.

Expected verdicts: all four sets EQUAL -- live sets share one Send call
with six live arg lanes; open=2 and closed share the empty stream
(pinning the `== TRUE` exactness and the gate).
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: cProgressBar members asserted live.
EXE_GCHITIN = 0x8CF6D8   # g_pChitin
EXE_GBALDUR = 0x8CF6DC   # g_pBaldurChitin
EXE_OPEN_REL = 0x1032    # inlined CNetwork::GetSessionOpen byte
EXE_SEND = 0x433BE0      # CBaldurMessage::SendProgressBarStatus

# (member, exe offset from g_pChitin, width)
EXE_MEMBERS = [
    ('m_nActionProgress', 0x1976, 4),
    ('m_nActionTarget', 0x197A, 4),
    ('m_bWaiting', 0x197F, 1),
    ('m_nWaitingReason', 0x1980, 4),
    ('m_bTimeoutVisible', 0x1985, 1),
    ('m_nSecondsToTimeout', 0x196A, 4),
]

CASE = {
    'name': 'CBaldurChitin::BroadcastMultiplayerProgressBarInfo',
    'short': 'CBaldurChitin-BroadcastMultiplayerProgressBarInfo',
    'exe': 0x4257B0,
    'ours': ('map', '?BroadcastMultiplayerProgressBarInfo@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin': EXE_GCHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': EXE_GBALDUR,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'send': EXE_SEND,
        'send_ours': ('map', '?SendProgressBarStatus@CBaldurMessage@@QAEEHHEHEI@Z'),
        'getopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        mem_off = {name: layout.nested_offset(pdb, 'CChitin',
                                              ('cProgressBar', name))
                   for name, _exe, _w in EXE_MEMBERS}
    else:
        mem_off = {name: off for name, off, _w in EXE_MEMBERS}

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1D00)
    # receiver is computed (lea baldur+0x48xx) but never dereferenced --
    # Send is stubbed with a masked receiver lane -- so a tiny block is enough
    baldur = blk_alloc(0x10)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', baldur))
    if side == 'orig':
        # exe inlines the session-open byte; ours calls the getter (stubbed)
        m.uc.mem_write(chitin + EXE_OPEN_REL, struct.pack('<B', inp['open']))
    for name, _exe, width in EXE_MEMBERS:
        m.uc.mem_write(chitin + mem_off[name],
                       inp[name].to_bytes(width, 'little', signed=(width == 4)))

    # -- stubs -------------------------------------------------------------
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': a('getopen'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'rets': [inp['open']],
                    'inline_ok': True})
    # receiver masked: exe inlines GetBaldurMessage (baldur+0x4888) while
    # ours calls the real getter (baldur+0x48AC) -- pre-existing drift
    m.add_stub({'name': 'CBaldurMessage::SendProgressBarStatus',
                'kind': 'code', 'addr': a('send'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [0, None, None, None, None, None, None],
                'default': {'ret': 0}})
    return m


W = dict(open=1,
         m_nActionProgress=55, m_nActionTarget=12, m_bWaiting=1,
         m_nWaitingReason=3, m_bTimeoutVisible=1, m_nSecondsToTimeout=30)

SETS = {
    # session open: Send fires with all six member lanes live
    'open': dict(W),
    # different values, byte members at their 0/255 edges
    'alt': dict(W, m_nActionProgress=-1, m_nActionTarget=0x7FFFFFFF,
                m_bWaiting=0, m_nWaitingReason=0x7FFFFFFF,
                m_bTimeoutVisible=0xFF, m_nSecondsToTimeout=0),
    # session byte 2 (not exactly TRUE): gate closes, no calls
    'open-2': dict(W, open=2),
    # session closed: gate closes, no calls
    'closed': dict(W, open=0),
}
