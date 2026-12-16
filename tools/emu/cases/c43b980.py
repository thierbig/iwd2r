"""0x43B980 CBaldurMessage::DeleteAreaBallotResult() -- did the poll pass?

exe (0x43B980): gates twice on the session bytes read INLINE at
[chitin+0x1032]/[chitin+0x1033] (g_pChitin 0x8CF6D8) -- either 0 →
`xor al,al; ret` FALSE with no writes.  Live path: loop 1 walks slots
bl = 0..count-1 (count = BYTE static [0x84D59C]) skipping bl ==
[chitin+0x10dc] and requiring this->voters[bl] (dword at 0x82+i*4) ==
CNetwork::GetPlayerID(bl) (0x7A7220 at ecx = chitin+0x952) -- any
mismatch → FALSE.  Loop 2 then walks the same slots (excluded slot and
voters==0 skipped): result starts TRUE and clears to FALSE the moment a
non-empty slot's vote byte (BYTE at 0x7C+i) != [0x84CF78]
(DELETEAREA_YES_VOTE 121); returns the flag in al.  count == 0 skips
both loops and returns TRUE.
ours (?DeleteAreaBallotResult@CBaldurMessage@@QAEEXZ) is the same
shape with the usual asymmetries: the session reads go through
?GetSessionOpen@CNetwork@@QAEEXZ / ?GetSessionHosting@CNetwork@@QAEEXZ
(ecx = chitin+0x952, bodies read [ecx+0x6e0]/[ecx+0x6e1] -- identical
absolute offsets), the count comes from the BYTE static
?MAX_PLAYERS@CMultiplayerSettings@@2EB (0xC5DD83) instead of exe's
0x84D59C, the YES constant is the immediate 0x79 instead of the
[0x84CF78] load, the excluded-slot and vote compares run at dword
width (value-equal for planted bytes), and the result clear is a
cmovne.

Callees:
  CNetwork::GetPlayerID(int) -- STUBBED both sides (exe 0x7A7220 /
    ours ?GetPlayerID@CNetwork@@QAEIH@Z) returning the set's scripted
    id: the real bodies walk live CNetwork player tables we do not
    plant; the stub pins the one contract the ballot walk consumes
    (slot in, id out) and its one call per live set is compared.
  CNetwork::GetSessionOpen / GetSessionHosting -- ours' real frames
    watched one-sided (inline_ok); exe inlines the byte reads
    (c4026b0/c43b780 pattern).

Layout: this_size 0x9A (m_pnDeleteAreaVoters[6] ends 0x009A).  The
count static is planted per side (exe 0x84D59C / ours 0xC5DD83 via
map), the excluded slot as a dword at chitin+0x10dc inside the planted
chitin blob, votes/voters seeded on this.  Every set uses count 2 with
excluded slot 0, so slot 1 is the only compared slot: one GetPlayerID
call per live set on both sides.
"""

import struct

CASE = {
    'name': 'CBaldurMessage::DeleteAreaBallotResult',
    'short': 'DeleteAreaBallotResult',
    'exe': 0x43B980,
    'ours': ('map', '?DeleteAreaBallotResult@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9A,           # m_pnDeleteAreaVoters[6] ends at 0x009A
    'members': ('m_pnDeleteAreaVotes', 'm_pnDeleteAreaVoters'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'pcount_orig': 0x84D59C,
        'pcount_ours': ('map', '?MAX_PLAYERS@CMultiplayerSettings@@2EB'),
        'gpid_orig': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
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

    m.set_this(off['m_pnDeleteAreaVotes'], bytes(inp['votes']))
    m.set_this(off['m_pnDeleteAreaVoters'],
               struct.pack('<6I', *inp['voters']))

    # Chitin blob: session gates at +0x1032/+0x1033 (identical absolute
    # offsets both sides) and the excluded-slot dword at +0x10dc (exe
    # compares the byte, ours the dword -- planted with zero upper bytes).
    chitin = blk_alloc(0x1100)
    m.uc.mem_write(chitin + 0x1032, bytes([inp['open']]))
    m.uc.mem_write(chitin + 0x1033, bytes([inp['hosting']]))
    m.uc.mem_write(chitin + 0x10dc, struct.pack('<I', inp['excl']))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # Player-count static, per side.
    m.uc.mem_write(addrs['pcount_' + side], bytes([inp['count']]))

    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['gpid_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['pid']}})
    if side == 'ours':
        m.add_watch({'name': 'CNetwork::GetSessionOpen',
                     'addr': addrs['gso_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})
        m.add_watch({'name': 'CNetwork::GetSessionHosting',
                     'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})
    return m


SETS = {
    # Session closed: FALSE at the first gate, no calls, no writes.
    'closed': dict(open=0, hosting=0, count=2, excl=0,
                   pid=0x5A, votes=[0x7B] * 6, voters=[0x5A] * 6),
    # Open but not hosting: FALSE at the second gate.
    'not-hosting': dict(open=1, hosting=0, count=2, excl=0,
                        pid=0x5A, votes=[0x7B] * 6, voters=[0x5A] * 6),
    # Live session but voters[1] != GetPlayerID(1): loop-1 mismatch FALSE.
    'voter-mismatch': dict(open=1, hosting=1, count=2, excl=0,
                           pid=0x5A, votes=[0x7B] * 6,
                           voters=[0x5A, 0x33, 0x5A, 0x5A, 0x5A, 0x5A]),
    # Voter matches but slot 1 voted 0x42 != YES(121): result clears FALSE.
    'not-yes': dict(open=1, hosting=1, count=2, excl=0,
                    pid=0x5A, votes=[0x7B, 0x42, 0x7B, 0x7B, 0x7B, 0x7B],
                    voters=[0x5A] * 6),
    # Every non-empty compared slot voted YES(121): TRUE.
    'all-yes': dict(open=1, hosting=1, count=2, excl=0,
                    pid=0x5A, votes=[0x7B, 0x79, 0x7B, 0x7B, 0x7B, 0x7B],
                    voters=[0x5A] * 6),
    # GetPlayerID(1) == 0 with voters[1] == 0: loop-1 passes on the match,
    # loop-2 skips the empty slot -- TRUE.
    'empty-voter': dict(open=1, hosting=1, count=2, excl=0,
                        pid=0, votes=[0x7B, 0x79, 0x7B, 0x7B, 0x7B, 0x7B],
                        voters=[0] * 6),
}
