"""0x4370B0 CBaldurMessage::TimeSynchBroadcast(UINT nGameTime,
BYTE bCompressTime) -> void.

The periodic time-synch notify (port src/CMessage.cpp; sibling of
0x43A910/0x432C50).  The exe's prototype is BOOLEAN (sets al=1/0) but
ours declares it void (mangled ...QAEXIE@Z, args K/E ABI-identical) --
'returns': 'void', the exe's al is the documented import artifact.
Listings raw-verified: exe 0x4370b0..0x43715x (call sites re-verified:
payload stores 0x437113/0x437115 BEFORE the ctor call 0x437121), ours
0x69ef30..0x69efe4 (`ret 8`, int3 pad to 0x69f020):

    `this` never touched either side.  Standard ABI after push ebp:
    nGameTime @entry+4, bCompressTime @entry+8.
    if (!GetSessionOpen() [byte chitin+0x1032] || !GetSessionHosting()
        [byte chitin+0x1033]): return -- sender gate, both reads REAL
        both sides and pure (exe inlines the byte reads off
        g_pChitin->cNetwork; ours calls its out-of-line one-liners
        through ILT 0x40f079/0x418de0 -- no stubs, c43a910 rule).
    buf = STATICBUFFER (the ONLY arm on both sides): exe
        `cmp dword [0x8abe0c],5; jb` with STATICBUFFERSIZE asserted
        0x4000 -- the new/delete arms are unreachable; ours FOLDED the
        static/heap split away entirely (no cmp, no operator new/
        delete -- the compiler proved 5 < STATICBUFFERSIZE at compile
        time), so there is nothing to pair and no stubs.
    payload: buf[0..3] = nGameTime dword, buf[4] = bCompressTime byte
        -- dword-then-byte store order on BOTH sides (exe 0x437113/
        0x437115, ours 0x69ef92/0x69ef9e) into each side's own
        STATICBUFFER (watched 8 bytes, deterministic zero baseline).
    CString("") temp constructed IN PLACE over the bCompressTime arg
        slot (entry+8) on both sides: exe `push 0x8c5cf8;
        lea ecx,[esp+0x1c]` @0x437118-11d (esp = entry-0x14 there) ->
        entry+8; ours `push 0xc444cb; lea ecx,[ebp+0xc]` -> entry+8.
        The "" literals are per-image (exe global 0x8c5cf8, ours single
        0x00 byte 0xc444cb -- c43a910 rule), masked.  The ctor runs
        stubbed under ONE name both sides (exe helper 0x7FCC88 takes
        its recipient from ECX -- `mov esi,ecx` @0x7fcc93 -- registered
        thiscall-shaped, c4369e0 rule) with ret 'ecx': the ctor returns
        its recipient, which matters because OURS then does
        `push eax` (the ctor return) as SendSpecificMessage's name&
        while the exe lea's the same address -- so name& compares
        UNMASKED as the identical entry+8 stack slot.
    SendSpecificMessage(&temp, SEND_ALL_PLAYERS|SEND_GUARANTEED, 84,
        116, buf, 5) (0x7a84f0 / ours 0x6b0ba0 through ILT 0x401041;
        this = chitin+0x952 both sides).  Return ignored.
        flags 0x300: exe or's the image dwords [0x85e660]/[0x85e664]
        (asserted 0x100/0x200), ours or's its named globals
        SEND_ALL_PLAYERS/SEND_GUARANTEED (asserted 0x100/0x200 live) --
        compared UNMASKED.  type 84 / subtype 116: exe reads the .data
        bytes [0x84cfcb]/[0x84cfcc] (asserted live), ours compiled
        immediates -- compared UNMASKED.  dwSize 5 compared UNMASKED.
        buf masked (per-image STATICBUFFER address).
    ~CString on the temp -- 1v1 comparable, this = the same entry+8
        slot both sides (unmasked).  NO second dtor: no other temps.

Masks (width/frame only): ctor arg0 = the "" literal (per-image) and
arg0-this masked defensively (stack slot, but the pair stays
presence-only like c4369e0); SSM buf (per-image STATICBUFFER).  Every
other stream field -- ctor ret ('STACK*' via ret 'ecx'), SSM
this/name&/flags/type/subtype/dwSize, dtor this -- compares for real.

Layout: chitin embed cNetwork +0x952, guards +0x1032/+0x1033 asserted
against ours' PDB per side (match the exe).  ours passes chitin+0x952
to SSM from g_pChitin too (0xec61a0), so only g_pChitin is planted.

Expected verdicts: bail sets (`closed`/`not-host`) EQUAL (empty
stream); send sets (`open`/`compress-0`) EQUAL(state) -- the payload
write lanes are image-region writes into each side's own STATICBUFFER
(exe RVA 0x4D8FE4 vs ours RVA 0xADD428), so the write SEQUENCES
legitimately differ by address while final_state replays this/arg/heap
and the image watch proves the bytes equal (the c43a910 send-set
shape).  No DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost

CASE = {
    'name': 'CBaldurMessage::TimeSynchBroadcast',
    'short': 'TimeSynchBroadcast',
    'exe': 0x4370B0,
    'ours': ('map', '?TimeSynchBroadcast@CBaldurMessage@@QAEXIE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    # the 5-byte packet body in each side's own STATICBUFFER
    'image': [{'name': 'static', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 8}],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'static': 0x8D8FE4,
        'static_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'ctorlp': 0x7FCC88,
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@'
                     'QAEEABVCString@@IEEPAXI@Z'),
        # image constants (asserted, never planted)
        'staticsize': 0x8ABE0C,
        'allp': 0x85E660,
        'allp_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        # exe-only: the packet type/subtype bytes
        'msgtype': 0x84CFCB,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # net embed / guards agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1040)   # covers the guards 0x1032/0x1033
    gtblk = blk_alloc(4)
    cblk = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nGameTime', gtblk, 4, 'val'),
                 ('bCompress', cblk, 4, 'val')])

    # -- image constants (asserted, never planted) --------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 84
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype') + 1, 1))[0] \
            == 116
    assert struct.unpack('<I', m.uc.mem_read(a('allp'), 4))[0] == 0x100
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants -------------------------------------------------------------
    m.set_arg('nGameTime', 0, struct.pack('<I', inp['gtime']))
    m.set_arg('bCompress', 0, struct.pack('<I', inp['compress']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    # deterministic watch baseline both sides (the raw images' .data
    # bytes for STATICBUFFER need not be zero)
    m.uc.mem_write(a('static'), b'\x00' * 8)

    # -- stubs --------------------------------------------------------------
    # CString(""): ONE name both sides; ret 'ecx' = ctor-returns-this
    # so ours' `push eax` name& is the real entry+8 slot (see docstring)
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('ctorlp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0], 'ret': 'ecx',
                'default': {}})
    # SSM: this/name&/flags/type/subtype/dwSize compare UNMASKED (the
    # per-set content proof together with the image watch); buf masked
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6,
                'pop': 24,
                'arg_masks': [None, None, None, None, None, 0, None],
                'default': {'ret': 0}})
    # teardown shape: 1v1 every send set, this = the shared entry+8 slot
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    return m


W = dict(open=1, host=1, gtime=0x12345678, compress=1)

SETS = {
    # session closed -> return, no packet, no temps
    'closed': dict(W, open=0),
    # not hosting -> return (clients only)
    'not-host': dict(W, host=0),
    # the send: STATICBUFFER = {dword 0x12345678, byte 1}, SSM
    # (name&=entry+8, 0x300, 84, 116, buf, 5), one dtor
    'open': dict(W),
    # compress byte 0 in the payload
    'compress-0': dict(W, compress=0),
}
