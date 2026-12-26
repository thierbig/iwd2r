"""0x78BB60 CProgressBar::Initialize(this).

Field-clear shape: the exe zeroes every scalar (0x78bb63-0x78bb7e:
+0x4 +0x8 +0x15(b) +0x16 +0x10 +0x1c(b) +0x14(b) +0xc +0x1a(b)
+0x1b(b)) and sets m_nSecondsToTimeout = 0xff (0x78bb81
`mov dword [ecx],0xff`), then loops i=0..5 clearing the four remote
arrays (0x78bb8c-0x78bb95: dword [ecx+0x24+4*i], dword [ecx+0x3c+4*i],
byte [ecx+0x1d+i], dword [ecx+0x54+4*i]).  ours (src/CProgressBar.cpp)
matches field for field, m_nSecondsToTimeout = 255 included.

The fixture pre-fills the whole 0x6c object with NON-zero bytes, so a
missed or wrong-offset clear shows as a final-state DIFF; the store
sequence is also compared write-for-write.  `fill-aa` and
`fill-55` give two distinct junk pre-images.
"""

CASE = {
    'name': 'CProgressBar::Initialize',
    'short': 'ProgressBar::Initialize',
    'exe': 0x78BB60,
    'ours': 'CProgressBar::Initialize',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_nSecondsToTimeout', 'm_nRemoteActionProgress',
                'm_bRemoteWaiting', 'm_nRemoteActionTarget',
                'm_nRemoteWaitingReason'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x6C)
    fill = inp['fill']
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C, [])
    # Non-zero junk everywhere: Initialize must zero every field except
    # m_nSecondsToTimeout (0xff), so any missed clear DIFFs.
    m.uc.mem_write(this, bytes([fill]) * 0x6C)
    # Array members must sit where the exe's loop writes them; the
    # exe-side numbers are pinned, ours read live.
    assert off['m_nRemoteActionProgress'] == 0x24, off
    assert off['m_nRemoteActionTarget'] == 0x3C, off
    assert off['m_bRemoteWaiting'] == 0x1D, off
    assert off['m_nRemoteWaitingReason'] == 0x54, off
    return m


SETS = {
    'fill-aa': dict(fill=0xAA),
    'fill-55': dict(fill=0x55),
}
