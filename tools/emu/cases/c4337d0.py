"""CASE 0x4337D0 CBaldurMessage::KickOutWaitingForSignal(BYTE, BYTE) -> BYTE
(multiplayer 'kick players still waiting on a signal' helper, G5-NET group).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin in each side's global (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')),
session-open byte at chitin+0x952+net_open, host player dword at chitin+0x10E0
(both listings read that same inline constant: exe 0x43380f BYTE, ours 0x678bf3
DWORD -- low byte agrees for every driven host value), signal queue bytes at
this+0x28/0x29/0x2A/0x2B[24]/0x43[24]/0x5B[24] (exe literals; ours live
CBaldurMessage offsets are the same constants today and are read live so any
drift fails loudly).  GetPlayerID/GetPlayerName/KickPlayerRequest are stubbed
compared calls; the session gate is NOT stubbed -- ours runs its real
GetSessionOpen accessor (ILT 0x40f06a) over the planted byte while the exe
reads the same byte inline (no stub event on either side).

Waivers (each verified against the listings, exe 0x4337d0..0x43393e vs ours
0x678b70..0x678ce1):
 1. Session gate: exe inlines the [g_pChitin]+0x1032 byte test (0x4337eb..0x4337f9);
    ours calls real CNetwork::GetSessionOpen (0x678bb7).  Same planted byte, no
    stub event either side, so the calls lists stay symmetric.
 2. Host read: exe BYTE [chitin+0x10E0] (0x43380f), ours DWORD at the same
    address (0x678bf3, the documented src NOTE deviation -1 -> 0).  Identical
    for driven hosts 0..5; both plant as one dword.
 3. The exe's host==-1 rewrite (0x43381f..0x43382f, and eax,0xff / cmp ecx,-1)
    is DEAD (a byte never equals 0xFFFFFFFF; the store at 0x43382a is
    unreachable).  Ours' cmp eax,-1 / cmovne (0x678bf9) is LIVE.  Same
    observable: -1 -> 0 on ours, dead on exe; host=-1 itself is UNDRIVEN (the
    exe would write flags[0xFF] into its caller's stack -- UB, never copied;
    ours maps it to 0).
 4. Ours-only host bounds check cmp edx,8 / jae 0x678cdc -> fastfail int3
    (0x678c1e): the exe writes flags[host] out of bounds into its own stack for
    host >= 8.  UNDRIVEN (UB on the exe side); driven hosts are 0..5.
 5. CString temp: the exe inlines construction from the empty-string static
    [0x8c1758] -> [esp+0x10] (0x43386e..0x433876); ours calls the real default
    ctor (ILT 0x4163bf) BEFORE the gate.  Ours-only ctor stub, inline_ok=True
    (exe has no ctor call site to stub).
 6. Dtor asymmetry: ours dtors the temp on the session-closed bail path too
    (0x678bc3) since it constructs before the gate; the exe's bail (0x4337fb)
    has no dtor -- the temp does not exist yet.  Both dtors stubbed
    inline_ok=True so the closed-set call lists stay symmetric.
 7. 'S' compare: exe cmp dl,[0x84cfbc] against the real image byte ('S' =
    0x53, pefile-verified); ours cmp byte [ebp+8],0x53 immediate.  Same value.
 8. Flag array lives on each side's own stack (exe [esp+8..], ours [ebp-0x18..]);
    stack writes are excluded from the diff by default; semantics compared via
    the kick behaviour (which gpn/kpr calls fire).
 9. Queue cursor modulo: exe idiv (signed, 0x4338bd), ours div (unsigned,
    0x678c69) -- identical for driven sizes 1..24 (both operands non-negative).

Undriven UB arms (documented, not emulated): host >= 8 non-S (exe OOB stack
write vs ours fastfail abort) and host == -1 (exe dead-test/0xFF-index vs ours
-1 -> 0 rewrite).  Ours' abort path never runs in any set.

Sets: session-closed bail; S-arm and non-S-arm first kick; the host itself
kicked; queue match suppressing a kick; type/data mismatch kicking; all
present players signalled; wrapped queue (start 22/end 1, size 24); the
bl first-kick-only gate; size-guard stopping the walk before a would-match
entry.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::KickOutWaitingForSignal',
    'short': 'KickOutWaitingForSignal',
    'exe': 0x4337D0,
    'ours': ('map', '?KickOutWaitingForSignal@CBaldurMessage@@QAEEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'pid': 0x7A7220,
        'pid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'gpn': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'kpr': 0x42D070,
        'kpr_ours': ('map', '?KickPlayerRequest@CBaldurMessage@@QAEEABVCString@@@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('signalType', blk_alloc(4), 4, 'val'),
                 ('signalToWaitFor', blk_alloc(4), 4, 'val')])
    m.uc.mem_write(a('chitin') if side == 'ours' else 0x8CF6D8, pack('<I', chitin))

    # CNetwork lives at chitin+0x952 on both sides (inline constant in both
    # listings); m_bConnectionEstablished 0x6E0 / m_nHostPlayer 0x78E are exe
    # literals, read live for ours.
    net_open, net_host = (0x6E0, 0x78E)
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        net_open = net['m_bConnectionEstablished'][0]
        net_host = net['m_nHostPlayer'][0]
    netbase = chitin + 0x952
    m.uc.mem_write(netbase + net_open, pack('<B', inp['open']))
    # host: exe reads BYTE [chitin+0x10E0] (= netbase+0x78E), ours DWORD at the
    # same address; plant the dword AND the live-offset byte (same value, and
    # netbase+0x78E == chitin+0x10E0 so the two writes agree).
    m.uc.mem_write(chitin + 0x10E0, pack('<I', inp['host']))
    m.uc.mem_write(netbase + net_host, pack('<B', inp['host']))

    # signal queue: exe literals 0x28/0x29/0x2A/0x2B/0x43/0x5B; ours live.
    qoff = dict(size=0x28, start=0x29, end=0x2A, frm=0x2B, typ=0x43, dat=0x5B)
    if side == 'ours':
        import layout
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        qoff = dict(size=bm['m_nSignalQueueSize'][0],
                    start=bm['m_nSignalQueueStart'][0],
                    end=bm['m_nSignalQueueEnd'][0],
                    frm=bm['m_pnSignalFrom'][0],
                    typ=bm['m_pnSignalType'][0],
                    dat=bm['m_pnSignalData'][0])
    m.uc.mem_write(this + qoff['size'], pack('<B', inp['qsize']))
    m.uc.mem_write(this + qoff['start'], pack('<B', inp['qstart']))
    m.uc.mem_write(this + qoff['end'], pack('<B', inp['qend']))
    for idx, frm, typ, dat in inp['q']:
        m.uc.mem_write(this + qoff['frm'] + idx, pack('<B', frm))
        m.uc.mem_write(this + qoff['typ'] + idx, pack('<B', typ))
        m.uc.mem_write(this + qoff['dat'] + idx, pack('<B', dat))

    b1, b2 = m.arg_blocks[0][1], m.arg_blocks[1][1]
    m.uc.mem_write(b1, pack('<I', inp['sig']))
    m.uc.mem_write(b2, pack('<I', inp['wait']))

    m.add_stub({'name': 'GetPlayerID', 'kind': 'code', 'addr': a('pid'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}, 'rets': list(inp['pid'])})
    m.add_stub({'name': 'GetPlayerName', 'kind': 'code', 'addr': a('gpn'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'KickPlayerRequest', 'kind': 'code', 'addr': a('kpr'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code', 'addr': a('cto'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    return m


# q entries: (index, m_pnSignalFrom, m_pnSignalType, m_pnSignalData)
W = dict(open=1, host=0, sig=0x50, wait=7, q=(), qsize=0, qstart=0, qend=0,
         pid=[0] * 6)
SETS = {
    'closed': dict(W, open=0),
    's-kick-first': dict(W, sig=0x53, host=0, pid=[5, 5, 0, 0, 0, 0]),
    'nons-kick-first': dict(W, sig=0x4D, host=1, pid=[0, 5, 0, 0, 0, 0]),
    'nons-host-kicked': dict(W, sig=0x4D, host=0, pid=[5, 0, 0, 0, 0, 0]),
    'queue-match-skip': dict(W, sig=0x50, host=0,
                             q=((0, 1, 0x50, 7), (1, 2, 0x50, 7)), qsize=2,
                             qend=2, pid=[0, 5, 5, 0, 0, 0]),
    'type-mismatch-kicks': dict(W, sig=0x50, host=0,
                                q=((0, 1, 0x50, 7), (1, 2, 0x4D, 7)), qsize=2,
                                qend=2, pid=[0, 5, 5, 0, 0, 0]),
    'data-mismatch-kicks': dict(W, sig=0x50, wait=8, host=0,
                                q=((0, 1, 0x50, 7), (1, 2, 0x50, 9)), qsize=2,
                                qend=2, pid=[0, 5, 5, 0, 0, 0]),
    'all-signalled': dict(W, sig=0x53, host=0,
                          q=((0, 1, 0x50, 7), (1, 2, 0x50, 7), (2, 3, 0x50, 7)),
                          qsize=3, qend=3, pid=[5, 5, 5, 5, 0, 0]),
    'wrap-queue': dict(W, sig=0x50, host=0,
                       q=((22, 4, 0x50, 7), (23, 5, 0x50, 7)), qsize=24,
                       qstart=22, qend=1, pid=[0, 5, 0, 0, 5, 5]),
    'first-kick-only': dict(W, sig=0x53, host=5, pid=[0, 5, 5, 0, 0, 0]),
    'size-guard-stops': dict(W, sig=0x53, host=5,
                             q=((0, 2, 0x50, 7), (1, 1, 0x50, 7)), qsize=1,
                             qstart=0, qend=2, pid=[0, 5, 5, 0, 0, 0]),
}
