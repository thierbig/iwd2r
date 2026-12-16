"""0x43B780 CBaldurMessage::CancelDeleteAreaPoll() -- abort a delete poll.

exe (0x43B780): loads g_pChitin (0x8CF6D8), gates twice on the session
state bytes read INLINE at [chitin+0x1032] (session open) and
[chitin+0x1033] (hosting) -- je FALSE (`xor al,al; ret`) with no writes.
On the live-host path: operator=(LPCTSTR) 0x7FCD57 on
this+0x74 with the "" literal 0x8C5CF8, [this+0x73]=0, [this+0x78]=0,
then a 6-iteration loop storing DWORD 0 at 0x82+i*4 (m_pnDeleteAreaVoters,
PLAYER_ID[6]) and BYTE [0x84CF76] (= DELETEAREA_EMPTY_VOTE 101) at
0x7C+i (m_pnDeleteAreaVotes, BYTE[6]); returns TRUE in al.
ours (?CancelDeleteAreaPoll@CBaldurMessage@@QAEEXZ) is the same shape
except the two session reads are OUT-OF-LINE calls
(?GetSessionOpen@CNetwork@@QAEEXZ 0x6af600 = `mov al,[ecx+0x6e0]; ret`,
?GetSessionHosting@CNetwork@@QAEEXZ 0x6af5b0 = `mov al,[ecx+0x6e1]`)
made at ecx = chitin+0x952 (cNetwork member) -- identical absolute
addresses -- and the empty-vote constant is folded to the immediate
0x65 instead of loaded from static storage.

Callees:
  CString::operator=(LPCTSTR) -- STUBBED both sides (exe 0x7FCD57 /
    ours ??4CString@@QAEAAV0@PBD@Z) with 'assign_ecx', deref=False:
    stores the pushed literal pointer (exe 0x8C5CF8 / ours 0xC444EB,
    vptr_norm normalizes per side) through ecx into the member and
    returns ecx.  The real bodies diverge on CString internals by
    compat design (c42adf0/c43b4c0 precedent), so the stub pins the
    shared contract: member 0x74 reassigned to the empty literal.
  CNetwork::GetSessionOpen / GetSessionHosting -- ours' real frames
    watched one-sided (inline_ok) because the exe inlines these byte
    reads; the c4026b0 inlining-asymmetry pattern.

Layout: this_size 0x9A covers m_pnDeleteAreaVoters[6] (PLAYER_ID[6]
annotated at 0x0082, ends 0x009A).  Every set seeds sentinels (poll
flag 1, timeout 0xDEADBEEF, votes 0x7B, voters 0x11223344, non-empty
m_sDeleteAreaString) so the FALSE sets prove no writes and the TRUE
set shows each reset store.  The session bytes are planted at
chitin+0x1032/+0x1033 on both sides.
"""

import struct

CASE = {
    'name': 'CBaldurMessage::CancelDeleteAreaPoll',
    'short': 'CancelDeleteAreaPoll',
    'exe': 0x43B780,
    'ours': ('map', '?CancelDeleteAreaPoll@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9A,           # m_pnDeleteAreaVoters[6] ends at 0x009A
    'members': ('m_bDeleteAreaPolling', 'm_sDeleteAreaString',
                'm_dwDeleteAreaTimeout', 'm_pnDeleteAreaVotes',
                'm_pnDeleteAreaVoters'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'op_eq_orig': 0x7FCD57,
        'op_eq_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    },
    'returns': 'u8',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Sentinels across the whole reset region (see module docstring).
    m.set_this(off['m_bDeleteAreaPolling'], b'\x01')
    m.set_this(off['m_dwDeleteAreaTimeout'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_pnDeleteAreaVotes'], bytes([0x7B] * 6))
    m.set_this(off['m_pnDeleteAreaVoters'],
               struct.pack('<6I', *([0x11223344] * 6)))

    # Non-empty poll string the operator=("") stub overwrites.
    text = b'Cancel me?\x00'
    hdr = struct.pack('<iii', len(text), 2, len(text) - 1)
    blob = m.preseed_heap(12 + len(text), hdr + text, 0)
    m.set_this(off['m_sDeleteAreaString'], struct.pack('<I', blob))

    # CChitin session bytes; identical absolute offsets both sides.
    chitin = blk_alloc(0x1100)
    m.uc.mem_write(chitin + 0x1032, bytes([inp['open']]))
    m.uc.mem_write(chitin + 0x1033, bytes([inp['hosting']]))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CString::operator=(LPCTSTR)',
                'kind': 'code', 'addr': addrs['op_eq_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                # this and the per-side "" literal (image addresses,
                # vptr_norm-zapped in the write lane) compare as 0
                'arg_masks': [0, 0],
                'default': {'action': 'assign_ecx', 'deref': False}})
    if side == 'ours':
        m.add_watch({'name': 'CNetwork::GetSessionOpen',
                     'addr': addrs['gso_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})
        m.add_watch({'name': 'CNetwork::GetSessionHosting',
                     'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})
    return m


SETS = {
    # Session closed: FALSE at the first gate, no writes (sentinels stay).
    'closed': dict(open=0, hosting=0),
    # Open but not hosting: FALSE at the second gate, no writes.
    'not-hosting': dict(open=1, hosting=0),
    # Hosting but not open: FALSE at the first gate, no writes.
    'not-open': dict(open=0, hosting=1),
    # Live host: full reset -- poll flag 0, timeout 0, string assigned "",
    # voters zeroed, votes = DELETEAREA_EMPTY_VOTE (exe loads [0x84CF76],
    # ours folds the immediate 0x65).
    'both': dict(open=1, hosting=1),
}
