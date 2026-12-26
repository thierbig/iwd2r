"""0x433D30 CBaldurMessage::OnProgressBarStatus(INT, BYTE*, DWORD) -> BOOLEAN.

Client-side PROGRESSBAR_STATUS handler (ours src/CMessage.cpp:5760).
Parses the 15-byte body after SPEC_MSG_HEADER_LENGTH(=3): progress
[3..6], target [7..10], waiting [11] (byte), reason [12..15], visible
[16] (byte), seconds [17] (BYTE).  Feeds all five to the four
CProgressBar setters for nSender, then -- only when nMsgFrom equals
CNetwork::m_nHostPlayer -- stores m_bTimeoutVisible and
m_nSecondsToTimeout directly.  Returns TRUE.  Listing 0x433d30..0x433ded
(exe, verified):

    eax = [0x85e670] SPEC_MSG_HEADER_LENGTH
    esi=[pMsg+3] target-less LONG reads: progress, target, reason dwords;
      dl=pMsg[11] waiting; bl=pMsg[16] visible; al=pMsg[17] seconds BYTE
      (0x433d5a -- one byte, not a dword)
    this=ecx=[esp+0xc]; esi=[esp+0x1c]=nMsgFrom full dword (0x433d65)
    al/dl parked in dead slots across the calls (ecx_s / pMessage arg
      slot: 0x433d74 / 0x433d70)
    ecx=[g_pChitin+0x196a] cProgressBar this:
      SetRemoteActionProgress(progress)   0x433d78 -> 0x78bce0
      SetRemoteActionTarget(target)       0x433d8b -> 0x78bd80
      SetRemoteWaiting(parked dl)         0x433da2 -> 0x78be20
      SetRemoteWaitingReason(reason)      0x433db5 -> 0x78bec0
    cl = byte [g_pChitin+0x10e0] m_nHostPlayer LOW BYTE; cmp esi,ecx
    host arm: bl -> byte [g_pChitin+0x1985] m_bTimeoutVisible (0x433dcf);
      parked seconds slot and edx,0xff -> dword [g_pChitin+0x196a]
      m_nSecondsToTimeout (0x433dda/0x433de0)
    mov al,1; ret 0xc.  `this` unused on both sides.

FIXED row: ours read the seconds field as *reinterpret_cast<DWORD*> at
+17 -- a 3-byte read past the 18-byte message (dwSize 0x12; the sender
side was verified in row 6, c433be0).  The exe reads one byte at
0x433d5a and stores it zero-masked at 0x433dda, so ours now reads a
BYTE (zero-extends into the DWORD local).  This fixture cannot flip
that read in-emulation (the message block is planted identically per
side, so the OOB garbage would be equal too) -- the fix stands on the
listing above and the oracle_case commit reference.

Fixture: message 'ref' block of 18 bytes planted per side; g_pChitin
block planted per side with m_nHostPlayer at +0x10e0 (ours asserted =
CChitin.cNetwork 0x952 + CNetwork.m_nHostPlayer 0x78e via layout) and
0xAA preplants at cProgressBar m_nSecondsToTimeout (+0x196a) /
m_bTimeoutVisible (+0x1985) so the host arm's stores are visible lanes.
The four void setter stubs carry width masks because the exe passes raw
dwords with dead high bytes (Task 165): nPlayerNum masked at 0xFFFF
(exe pushes full nMsgFrom, ours its SHORT cast), SetRemoteWaiting's
BOOLEAN at 0xFF (exe re-reads the parked slot dword, high bytes are
stale pointer bits).  All four stub rets are ignored by both sides --
the case's control-flow proof is the data-driven host compare, not a
stub-ret flip: the basic set (nMsgFrom != host) records no member
stores while the host sets do (visible in --verbose and in the 0xAA ->
payload final-state lanes).

Sets: not-host normal, host-match mid, highbits nMsgFrom (0x10205,
width absorb), host-match byte extremes (seconds 0xFF / visible 0x80 /
waiting 0xFF / negative reason), host-match all-zero (0xAA -> 0 delta).
Expected verdicts: EQUAL(state) in host sets (member lanes change),
EQUAL or EQUAL(state) elsewhere.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnProgressBarStatus',
    'short': 'handle progressbar status: 4 setters + host-arm member stores',
    'exe': 0x433D30,
    'ours': ('map', '?OnProgressBarStatus@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x20,           # `this` unused on both sides
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'spec_orig': 0x85E670,  # CNetwork::SPEC_MSG_HEADER_LENGTH
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        # exe CProgressBar setters (src/CProgressBar.cpp comments)
        'srp_orig': 0x78BCE0,   # SetRemoteActionProgress(SHORT, LONG)
        'srp_ours': ('map', '?SetRemoteActionProgress@CProgressBar@@QAEXFH@Z'),
        'srt_orig': 0x78BD80,   # SetRemoteActionTarget(SHORT, LONG)
        'srt_ours': ('map', '?SetRemoteActionTarget@CProgressBar@@QAEXFH@Z'),
        'srw_orig': 0x78BE20,   # SetRemoteWaiting(SHORT, BOOLEAN)
        'srw_ours': ('map', '?SetRemoteWaiting@CProgressBar@@QAEXFE@Z'),
        'srwr_orig': 0x78BEC0,  # SetRemoteWaitingReason(SHORT, LONG)
        'srwr_ours': ('map', '?SetRemoteWaitingReason@CProgressBar@@QAEXFH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a1 = blk_alloc(4)    # nMsgFrom
    pm = blk_alloc(18)   # pMessage body (dwSize 0x12)
    a3 = blk_alloc(4)    # dwSize (unused by both sides)
    chit = blk_alloc(0x2000)   # covers +0x10e0 and +0x196a..+0x1985
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a1', a1, 4, 'val'), ('pm', pm, 4, 'ref'),
                 ('a3', a3, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['nfrom']))
    m.set_arg('a3', 0, struct.pack('<I', 0x12))

    # -- image constants (asserted, never planted) ------------------------
    assert struct.unpack('<i', m.uc.mem_read(a('spec'), 4))[0] == 3
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net == 0x952
        assert net + layout.our_offsets(
            pdb, 'CNetwork')['m_nHostPlayer'][0] == 0x10E0
        assert layout.our_offsets(pdb, 'CChitin')['cProgressBar'][0] == 0x196A
        pb = layout.our_offsets(pdb, 'CProgressBar')
        assert pb['m_nSecondsToTimeout'][0] == 0
        assert pb['m_bTimeoutVisible'][0] == 0x1B

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    # CNetwork::m_nHostPlayer (exe reads its low byte at 0x433dc1; planted
    # <= 0xFF so the byte read agrees with ours' dword compare)
    m.uc.mem_write(chit + 0x10E0, struct.pack('<I', inp['host']))
    # preplant the two host-arm lanes so the stores show as final-state
    # deltas (m_nSecondsToTimeout @cProgressBar+0, m_bTimeoutVisible @+0x1b)
    m.uc.mem_write(chit + 0x196A, struct.pack('<I', 0xA1A2A3A4))
    m.uc.mem_write(chit + 0x1985, struct.pack('<B', 0xAA))
    # 18-byte message: [3..6] progress, [7..10] target, [11] waiting,
    # [12..15] reason, [16] visible, [17] seconds (BYTE -- the fixed read)
    body = struct.pack('<3B', 0x11, 0x22, 0x33)
    body += struct.pack('<II', inp['progress'], inp['target'])
    body += struct.pack('<B', inp['waiting'])
    body += struct.pack('<I', inp['reason'])
    body += struct.pack('<2B', inp['visible'], inp['seconds'])
    assert len(body) == 18
    m.uc.mem_write(pm, body)

    # -- stubs -------------------------------------------------------------
    # void thiscall setters; callee (CProgressBar) receiver identical on
    # both sides (same planted chitin block + asserted 0x196a offset).
    # Width masks: nPlayerNum 0xFFFF (exe pushes full nMsgFrom dword with
    # dead high bytes / ours its SHORT cast), BOOLEAN lanes 0xFF (exe
    # re-reads parked slots as dwords -- stale pointer bits above byte 0).
    for key, nm, masks in (
            ('srp', 'CProgressBar::SetRemoteActionProgress',
             [None, 0xFFFF, None]),
            ('srt', 'CProgressBar::SetRemoteActionTarget',
             [None, 0xFFFF, None]),
            ('srw', 'CProgressBar::SetRemoteWaiting',
             [None, 0xFFFF, 0xFF]),
            ('srwr', 'CProgressBar::SetRemoteWaitingReason',
             [None, 0xFFFF, None])):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'arg_masks': masks, 'default': {'ret': 0}})
    return m


SETS = {
    # not-host: four setter calls, no member stores (lanes stay 0xAA)
    'basic': dict(nfrom=1, host=0, progress=0x12345678, target=0x76543210,
                  waiting=1, reason=0x0A0B0C0D, visible=1, seconds=30),
    # host match: both member stores run (0xAA -> payload)
    'host-match': dict(nfrom=2, host=2, progress=50, target=100, waiting=1,
                       reason=3, visible=1, seconds=30),
    # nMsgFrom above byte width (0x10205): setter lanes masked at 0xFFFF;
    # host mismatch keeps stores off
    'highbits': dict(nfrom=0x10205, host=5, progress=7, target=9, waiting=0,
                     reason=0x1234, visible=1, seconds=60),
    # host match at byte extremes: seconds 0xFF, visible 0x80, waiting
    # 0xFF, negative reason -- byte lanes land in the member stores
    'seconds-boundary': dict(nfrom=3, host=3, progress=0x7FFFFFFF,
                             target=0x80000000, waiting=0xFF,
                             reason=0x80000000, visible=0x80, seconds=0xFF),
    # host match, all-zero payload: member lanes 0xAA -> 0
    'zeros': dict(nfrom=4, host=4, progress=0, target=0, waiting=0,
                  reason=0, visible=0, seconds=0),
}
