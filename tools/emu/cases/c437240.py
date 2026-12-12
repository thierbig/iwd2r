"""0x437240 CBaldurMessage::TimeChangeToServer(DWORD deltaTime) -> void.

The client's time-change notify to the host (port src/CMessage.cpp;
sibling of 0x4370B0/0x43BA50).  The exe's prototype is BOOLEAN (sets
al=1/0) but ours declares it void (mangled ...QAEXI@Z, arg I
ABI-identical) -- 'returns': 'void', the exe's al is the documented
import artifact.  Listings raw-verified: exe 0x437240..0x437382 (ret 4
both exits; BARE frame, no push ebp -- temp CString slot m_pchData at
R-0x10, the SEH state var doubles as the `push -1` slot R-0x4), ours
0x69ee30..0x69eef9 (`ret 4`, int3 pad to 0x69ef00; /GS cookie; temp
[ebp-0x10] = R-0x14):

    `this` never touched either side.  Standard ABI after the prologue:
    deltaTime @arg0 (exe [esp+0x18] @0x4372f0 = R+4, ours [ebp+8]).
    if (!GetSessionOpen() [byte chitin+0x1032] || GetSessionHosting()
        == 1 [byte chitin+0x1033]): return -- the CLIENT gate (inverse
        of 0x4370B0's host gate).  Both reads REAL both sides and pure
        (exe inlines the byte reads, 0x437265/0x43727b; ours calls its
        out-of-line one-liners through ILT 0x40f079->0x6ae8d0 and
        0x418de0->0x6ae880 -- no stubs, c43ba50 rule).
    sHostName temp: exe INLINES construction from the empty-CString
        global [0x8c1758] @0x437256-5c; ours calls the real default
        ctor (ILT 0x4163dd->0x8fbb40) BEFORE the gate -- ours-only
        ctor stub, inline_ok (c43ba50 waiver 3).
    GetHostPlayerName: exe inlines it -- m_nHostPlayer [chitin+0x10e0]
        @0x43728a, -1 -> operator=(LPCTSTR) from the "" literal
        0x8c5cf8 (0x7fcd57 @0x43729e), else operator=(const CString&)
        from names[n] (chitin+0x1088+4*n, 0x7fcd07 @0x4372b1); ours
        calls its REAL GetHostPlayerName (ILT 0x41f1fe->0x6ae630,
        unstubbed, pure) which makes the same -1-vs-array choice and
        calls compat operator= 0x8fae10/0x8fadc0 -- all four op= sites
        stubbed under the SAME two names, action 'assign_ecx': the
        exe's refcount dance and ours' alloc-copy both reduce to the
        one observable store temp.m_pchData = source (c43ba50
        waiver 4).
    if (sHostName == ""): return -- exe CRT strcmp 0x7e7a54 @0x4372c0
        over temp.m_pchData runs REAL (c430dc0 precedent); ours' compat
        equality 0x8fc120 (ILT 0x417445 @0x69eea9) also runs REAL --
        pure unrolled byte loop, no imports (disasm-verified).  The
        branch comes off the planted bytes: "REMOTE" sends, "" bails.
    buf = STATICBUFFER (the ONLY arm on both sides): exe
        `cmp dword [0x8abe0c],4; jb` @0x4372d0 with STATICBUFFERSIZE
        asserted 0x4000 -- the operator new/delete arms (@0x4372e2/
        0x437330, 0x7fc95b/0x7fc984) are unreachable; ours FOLDED the
        static/heap split away entirely (no cmp, no new/delete), so
        there is nothing to pair and no stubs.
    payload: buf[0..3] = deltaTime dword -- dword store BEFORE the SSM
        pushes on both sides (exe 0x4372f4, ours 0x69eecf between the
        flag/type/subtype pushes and the name& push -- scheduling
        order differs, content at call time is equal, watched) into
        each side's own STATICBUFFER (watched 8 bytes, deterministic
        zero baseline).
    SendSpecificMessage(sHostName, SEND_GUARANTEED, 84, 99, buf, 4)
        (0x7a84f0 / ours 0x6b0ba0 through ILT 0x401041; this =
        chitin+0x952 both sides).  Return ignored.  flags: exe reads
        dword [0x85e664], ours its named SEND_GUARANTEED global --
        both asserted 0x200 live.  type 84 / subtype 99: exe reads the
        .data bytes [0x84cfcb]/[0x84cfcd] (asserted live), ours
        compiles immediates 0x54/0x63 -- compared UNMASKED through the
        send event.  dwSize 4 compared UNMASKED.  name& and buf
        masked (temp slot differs per side: exe R-0x10, ours R-0x14;
        per-image STATICBUFFER).
    ~CString on the temp on EVERY exit (exe 0x7fcc1a @0x437344/0x437369,
    ours ILT 0x4205b3->0x8fbb70 @0x69eee6) -- 1v1 comparable.

Masks (c43ba50 config verbatim): ctor/dtor this (per-side temp slot);
op= arg0 = the source pointer (per-image "" literal / per-side
refcount shapes); SSM name& (temp slot) and buf (per-image
STATICBUFFER).  Every other stream field -- SSM
this/flags/type/subtype/dwSize, op= this -- compares for real.

Layout (asserted against ours' PDB per side, drift loud): CChitin
embeds cNetwork +0x952; CNetwork m_bConnectionEstablished +0x6e0 /
m_bIsHost +0x6e1 / m_nHostPlayer +0x78e / m_psPlayerName +0x736 -- exe
literals, ours asserted equal (guards chitin+0x1032/+0x1033 match the
exe too).  Image constants asserted live, never planted.

Expected verdicts: bail sets (`closed`/`hosting`/`host-empty`/
`empty-name`) EQUAL (no image writes); send set (`send`) EQUAL(state)
-- the payload write lane is an image-region write into each side's
own STATICBUFFER (exe RVA 0x4D8FE4 vs ours RVA 0xADD428), so the write
SEQUENCES legitimately differ by address while final_state replays
this/arg/heap and the image watch proves the bytes equal (the
c43a910/c4370B0 send-set shape).  No DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
NET_OPEN = 0x6E0         # + CNetwork::m_bConnectionEstablished
NET_HOSTING = 0x6E1      # + CNetwork::m_bIsHost
NET_HOST = 0x78E         # + CNetwork::m_nHostPlayer
NET_NAMES = 0x736        # + CNetwork::m_psPlayerName
GUARD_OPEN = 0x1032      # chitin + NET_REL + NET_OPEN
GUARD_HOST = 0x1033      # chitin + NET_REL + NET_HOSTING

CASE = {
    'name': 'CBaldurMessage::TimeChangeToServer',
    'short': 'TimeChangeToServer',
    'exe': 0x437240,
    'ours': ('map', '?TimeChangeToServer@CBaldurMessage@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    # the 4-byte packet body in each side's own STATICBUFFER
    'image': [{'name': 'static', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 8}],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'static': 0x8D8FE4,
        'static_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@'
                     'QAEEABVCString@@IEEPAXI@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # image constants (asserted, never planted)
        'staticsize': 0x8ABE0C,
        'msgtype': 0x84CFCB,
        'msgsub': 0x84CFCD,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # CNetwork embed + member offsets agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        net = layout.our_offsets(pdb, 'CNetwork')
        assert ch['cNetwork'][0] == NET_REL
        assert NET_REL + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert NET_REL + net['m_bIsHost'][0] == GUARD_HOST
        assert net['m_nHostPlayer'][0] == NET_HOST
        assert net['m_psPlayerName'][0] == NET_NAMES

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)   # covers the guards +0x1032/0x1033 and
    dblk = blk_alloc(4)          # names +0x1088+4*21
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('dtime', dblk, 4, 'val')])

    # -- image constants (asserted, never planted) --------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 84
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 99
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants -------------------------------------------------------------
    m.set_arg('dtime', 0, pack('<I', inp['dtime']))
    m.uc.mem_write(a('chitin') if side == 'ours' else 0x8CF6D8,
                   pack('<I', chitin))
    netbase = chitin + NET_REL
    m.uc.mem_write(netbase + NET_OPEN, pack('<B', inp['open']))
    m.uc.mem_write(netbase + NET_HOSTING, pack('<B', inp['hosting']))
    m.uc.mem_write(netbase + NET_HOST, pack('<I', inp['host'] & 0xFFFFFFFF))
    if inp['host'] >= 0:
        nameblk = blk_alloc(8)
        m.uc.mem_write(nameblk, inp['name'].encode() + b'\0')
        m.uc.mem_write(netbase + NET_NAMES + 4 * inp['host'],
                       pack('<I', nameblk))
    # deterministic watch baseline both sides (the raw images' .data
    # bytes for STATICBUFFER need not be zero)
    m.uc.mem_write(a('static'), b'\x00' * 8)

    # -- stubs --------------------------------------------------------------
    # SSM: name& (per-side temp slot) and buf (per-image STATICBUFFER)
    # masked; flags/type/subtype/dwSize compare for real
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6,
                'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    # the four op= sites under TWO names; assign_ecx = the one observable
    # store temp.m_pchData = source (refcount dance vs alloc-copy)
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    # ours-only: exe inlines the default ctor (empty-CString global seed)
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, hosting=0, host=2, name='REMOTE', dtime=0x12345678)

SETS = {
    # session closed -> return, no packet, no temps
    'closed': dict(W, open=0),
    # hosting -> return (client-only send)
    'hosting': dict(W, hosting=1),
    # host == -1 -> "" literal arm, empty name bail
    'host-empty': dict(W, host=-1, name=''),
    # the send: STATICBUFFER = {dword 0x12345678}, SSM to "REMOTE"
    'send': dict(W),
    # names[1] = "" -> copy arm, bail
    'empty-name': dict(W, host=1, name=''),
}
