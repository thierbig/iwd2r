"""0x42DF50 CBaldurMessage::DemandCharacterSlotUpdate(SHORT
nCharacterSlot, SHORT nPlayerSlot), emulated against our port of the
same method (src/CMessage.cpp CBaldurMessage::DemandCharacterSlotUpdate).

Shape (exe 0x42DF50..0x42E0BE, docs/evidence/42DF50.md; ours
?DemandCharacterSlotUpdate@CBaldurMessage@@QAEEFF@Z 0x673300): the
host-authority demand half of the player-character info flow.  Bail 0
unless the CNetwork session is open (frozen byte chitin+0x1032 in BOTH
listings); GetPlayerName(nPlayerSlot, sPlayerName) into a local CString;
bail 0 when the name compares equal to the empty string; stash the
SHORT character slot at +0 of the control static buffer; SendSpecific-
Message(sPlayerName, SEND_GUARANTEED, MSG_TYPE_PLAYERCHAR,
MSG_SUBTYPE_PLAYERCHAR_UPDATE_DEMAND, buffer, 2); GetBuffer(0x80) the
name; destruct; return 1 regardless of the send answer.

Waivers, all listing-verified (docs/evidence/42DF50.md / 0x673300
disassembly):
1.  Control static buffer + folded buffer primitives: the exe inlines
    CreateBuffer against its STATICBUFFERSIZE global 0x8ABE0C (real
    image value 0x4000 >= 2, so the operator-new arm is dead) and hands
    out its STATICBUFFER 0x8D8FE4, then inlines DestroyBuffer's heap
    check (static -> no delete); ours compiler-folds both primitives
    (direct ?STATICBUFFER@@3PAEA addressing in the 0x673300 listing --
    no CreateBuffer/DestroyBuffer calls, the NULL check folds away).
    Neither side produces call events for either primitive; the payload
    bytes are compared through the CASE['image'] ctrlbuf watch (the
    SHORT slot lands at +0 on both sides; the run-time store addresses
    differ per side, which is the documented image-write verdict
    ceiling -- those writes drop from the state lanes and only the
    image lane compares the bytes).
2.  Session-open guard: both listings bake the byte as the frozen
    literal chitin+0x952+0x6E0 = chitin+0x1032 (exe reads [g_pChitin+
    0x1032], ours cmp BYTE PTR [ecx+0x1032] at 0x6733xx) -- planted
    from the shared inp['open'] into the shared chitin blob; ours'
    composition (CChitin::cNetwork == 0x952, CNetwork::
    m_bConnectionEstablished == 0x6E0) is drift-asserted live from the
    PDB.
3.  Name delivery: GetPlayerName is stubbed whole on both sides (exe
    0x7A7240, ours map -- QAEXHAAVCString@@Z, void return); the &sName
    stack slot is masked 0 (per-side frame address) and the stub
    delivers the shared name-block pointer INTO that slot via the
    default 'writes' action (c430dc0 GetShare form).  The empty-vs-
    non-empty arm is driven by the planted bytes: the exe calls CRT
    strcmp 0x7E7A54 for real (no stub -- non-stub real calls produce no
    compare events, c431140 waiver-2 precedent) and ours intrinsic-
    inlines the byte compare against its own empty literal (0x6733xx,
    no call).  Both sides compute the branch over the same shared bytes
    for real; the outcome is compared through the events that follow.
4.  CString arity: ours default-constructs the local (stubbed
    inline_ok no-op; the exe assigns the CString in place with no ctor
    in its listing -- c430dc0 waiver-7 class), the dtor runs on every
    exit on BOTH sides -- including both bails -- and is compared for
    real (no inline_ok).  GetBuffer(0x80) is stubbed whole on both
    sides (exe 0x7FCFFE, ours map): its this (per-side stack slot) is
    masked, nMinBufLength compares, and the (statement-discarded)
    return is the shared name block on both sides.
5.  Message constants: the exe loads the flags from its static 0x85E664
    (real value 0x200) and type/subtype from rdata bytes 0x84CF9F /
    0x84CFA0 (real image values 0x50 / 0x55); ours reads its own
    CNetwork::SEND_GUARANTEED static and compiles 0x50 / 0x55 as
    immediates.  The SendSpecificMessage event compares the composed
    values (flags 0x200, type 0x50, subtype 0x55, len 2) for real;
    only the CString-pointer arg (per-frame stack slot) and the buffer
    arg (per-side image address, waiver 1) are masked; the receiver
    (the shared chitin+0x952 CNetwork blob) and dwSize compare for
    real.

Undriven: nothing reachable is left out -- the session-closed bail, the
empty-name bail and the full send path are driven, and a second send
set with a different slot value proves the payload SHORT tracks the
argument.  The only excluded scenario is the CreateBuffer NULL arm:
dead on both sides (exe: static buffer handed out, new arm never taken;
ours: compiler-folded to the static constant, NULL check folded).

Fixture note: ours-side offsets (CChitin::cNetwork, CNetwork::
m_bConnectionEstablished) are read live from the PDB via layout and
drift-asserted against the frozen listing literals; the exe-side
addresses are frozen listing literals.  this is never read by either
side (this_size 0x10, c430dc0 class).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/42DF50.md)
EXE_CHITIN = 0x8CF6D8      # g_pChitin
EXE_NET = 0x952            # CBaldurChitin -> embedded CNetwork
EXE_NET_OPEN = 0x6E0       # CNetwork m_bConnectionEstablished (byte)
EXE_STATIC_BUF = 0x8D8FE4  # exe STATICBUFFER

CASE = {
    'name': 'CBaldurMessage::DemandCharacterSlotUpdate',
    'short': "demand a character-slot info resend: gate on the open "
             "session, bail on the empty player name, stash the SHORT "
             "slot in the control static buffer, SendSpecificMessage "
             "it guaranteed to the name's owner",
    'exe': 0x42DF50,
    'ours': ('map', '?DemandCharacterSlotUpdate@CBaldurMessage@@QAEEFF@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',       # BOOLEAN: 1 sent / 0 bail
    'image': [{'name': 'ctrlbuf', 'orig': EXE_STATIC_BUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 4}],
    'extra': {
        'gpn_orig': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'gb_orig': 0x7FCFFE,
        'gb_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        # ours-only default ctor: exe-side sentinel 0 (int extras are
        # resolved as-is; the stub is only added on the ours side)
        'cdo_orig': 0,
        'cdo_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sb_orig': EXE_STATIC_BUF,
        'sb_ours': ('map', '?STATICBUFFER@@3PAEA'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)  # spans the embedded CNetwork flag byte
    nameblk = blk_alloc(8)      # per-set player name bytes
    b_cs = blk_alloc(4)         # nCharacterSlot (val)
    b_slot = blk_alloc(4)       # nPlayerSlot (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('cs', b_cs, 4, 'val'), ('slot', b_slot, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        # drift asserts: the open byte is baked as chitin+0x1032 in
        # ours' own listing (0x952 embedded CNetwork + 0x6E0 flag) --
        # verify the PDB agrees
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        open_rel = layout.our_offsets(
            pdb, 'CNetwork')['m_bConnectionEstablished'][0]
        assert net_rel == EXE_NET and open_rel == EXE_NET_OPEN, \
            (hex(net_rel), hex(open_rel))
    # frozen literal in BOTH listings (waiver 2)
    open_addr = EXE_NET + EXE_NET_OPEN

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + open_addr, bytes([inp['open']]))
    m.uc.mem_write(nameblk, inp['name'])
    m.uc.mem_write(b_cs, pack('<I', inp['cs'] & 0xFFFF))
    m.uc.mem_write(b_slot, pack('<I', inp['slot'] & 0xFFFF))

    # control static buffer: zeroed so the bail sets compare equal; the
    # send sets overwrite +0 with the SHORT slot and the image watch is
    # the semantic compare of exactly those bytes (waiver 1)
    m.uc.mem_write(addrs['sb_' + side], bytes(4))

    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['gpn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # &sName: per-side frame slot -- the stub delivers the
                # shared name block into it (waiver 3)
                'arg_masks': [None, None, 0],
                'default': {'writes': [(1, [nameblk])], 'ret': 0}})

    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # &CString: stack slot differs per frame; buffer: per-side
                # image address (waivers 1/5); receiver/flags/type/
                # subtype/len compare for real
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['gb_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # this: per-side stack slot; nMinBufLength compares
                'arg_masks': [0, None],
                'default': {'ret': nameblk}})

    # ours-only default ctor: the exe assigns the local CString in
    # place (no ctor in its listing); inline_ok so ours' extra ctor
    # event never reaches the compare (waiver 4)
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cdo_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})

    # dtor on every exit on both sides -- compared for real (waiver 4)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    return m


W = dict(open=1, slot=2, cs=4, name=b'HOST\x00')

SETS = {
    # session-closed bail: no GetPlayerName, return 0
    'session-closed': dict(W, open=0),
    # empty player name: strcmp == 0 -> bail 0 before the payload store
    'empty-name': dict(W, name=b'\x00'),
    # full path: GetPlayerName, SSM(flags 0x200, type 0x50, subtype
    # 0x55, payload 0x0004, len 2), GetBuffer(0x80), dtor, return 1
    'demand-send': dict(W),
    # second send set: the payload SHORT tracks the argument
    'demand-send-slot2': dict(W, cs=0x1234),
}
