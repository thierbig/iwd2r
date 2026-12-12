"""0x43D3D0 CBaldurMessage::SendSettingsNightmareMode(const CString&
sPlayerName) -> BOOL.

The host's nightmare-mode setting broadcast (port src/CMessage.cpp,
sibling of 0x4370B0/0x437240).  Listings raw-verified: exe
0x43D3D0..0x43D513 (three `ret 4` exits; BARE frame -- payload slot
[R-0x10], SEH handler 0x809b28), ours 0x69e3e0..0x69e505 (`ret 4`;
/GS cookie 0xead600; payload slot [ebp-0x10] = R-0x14; handler
0xc08a0d).  TRUE (al=1) on every send arm, FALSE (al=0) on the gates.

    `this` never touched either side.  Signature artifact: arg0 IS a
    caller-supplied const CString& -- the exe derefs [esp+0x18]
    @0x43D419 for the name compare, NO GetHostPlayerName (unlike
    0x437240 which inlines it); ours identical ([ebp+8]).  Standard
    ABI: sPlayerName @arg0.
    Gates: `if (!GetSessionOpen() || !GetSessionHosting()) return
    FALSE` -- open AND hosting.  Exe inlines the byte reads
    [chitin+0x1032]/[+0x1033] @0x43D3EB/0x43D3F9; ours calls its
    out-of-line one-liners through ILT 0x40f079->0x6ae8d0 and
    0x418de0->0x6ae880 -- both REAL and pure, no stubs (c43ba50
    rule).  Bail exits have NO dtor: the temp is never built.
    Payload: bNightmareMode = g_pBaldurChitin->GetObjectGame()->
    GetOptions()->m_nNightmareMode.  The exe FOLDS the chain --
    eax=[0x8cf6dc] @0x43D407, eax=[eax+0x1c54] (m_pObjectGame)
    @0x43D40D, ecx=[eax+0x44ac] @0x43D425 (m_pOptions embedded at
    CInfGame+0x43C4, m_nNightmareMode at COptions+0xC4); ours walks
    the REAL accessors: [0xec61a4], GetObjectGame ILT
    0x40ca2c->0x48D750 (`mov eax,[ecx+0x1c54]`), GetOptions ILT
    0x401316->0x6398F0 (`lea eax,[ecx+0x43c4]`), then [eax+0xc4]
    @0x69e447.  0x43C4+0xC4 = 0x44AC -- the fold lands on the
    IDENTICAL final byte position, so the same plants drive both
    sides ([gchitin]=chitin, [gbchitin]=bblk, [bblk+0x1C54]=oblk,
    [oblk+0x44AC]=nm).  All four reads REAL and pure, no stubs.  The
    dword is stored BEFORE the name compare on both sides (exe
    [esp+0xc] @0x43D423, ours [ebp-0x10] @0x69e449).  Honest note:
    the payload VALUE is not independently observable -- buf is
    masked in SSM (below) and the slot store is a stack write
    (normalized); the value feeds only the stubbed send.
    Compare `sPlayerName != ""`: exe CRT strcmp 0x7e7a54 @0x43D429
    over [arg0]->m_pchData vs the "" literal 0x8c5cf8 runs REAL
    (c430dc0 precedent); ours' compat equality 0x8fc120 (ILT
    0x417445 @0x69e45c) also runs REAL -- pure unrolled byte loop,
    no imports (disasm-verified).  The branch is INVERTED in source
    (exe jne -> named arm, ours je -> broadcast arm) but the arms
    match by content: the planted bytes decide -- "PLAYER1" sends
    named, "" broadcasts.
    Broadcast (empty-name) arm: temp CString("") constructed IN
    PLACE over the ARG0 STACK SLOT on both sides (exe `push
    0x8c5cf8; lea ecx,[esp+0x1c]` @0x43D439-43f = entry+4; ours
    `push 0xc444cb; lea ecx,[ebp+8]` @0x69e4a8-ae = entry+4).  The
    "" literals are per-image, masked.  The ctor runs stubbed under
    ONE name both sides (exe helper 0x7FCC88 takes its recipient
    from ECX, c4369e0 rule; ours ILT 0x40c95f->0x8FBAD0) with
    ret 'ecx': the ctor returns its recipient, which matters because
    OURS then does `push eax` (the ctor return) as SSM's name&
    while the exe lea's the same address (exact 0x4370B0 shape) --
    name& compares UNMASKED as the identical entry+4 stack slot.
    SendSpecificMessage(name&, SEND_JOINING_PLAYERS|
    SEND_GUARANTEED|SEND_ALL_PLAYERS = 0xB00, 77, 78, &payload, 4):
    flags -- exe or's the image dwords [0x85e66c]/[0x85e664]/
    [0x85e660] (asserted 0x800/0x200/0x100 live), ours or's its
    named SEND_JOINING_PLAYERS/SEND_GUARANTEED/SEND_ALL_PLAYERS
    globals (asserted live) -- compared UNMASKED.  type 77 /
    subtype 78: exe reads the .data bytes [0x84cf7a]/[0x84cf89]
    (asserted live; DIFFERENT addresses from the 0x4370B0/0x437240
    family's 0x84CFCB/..), ours compiles immediates 0x4d/0x4e --
    compared UNMASKED.  dwSize 4 compared UNMASKED.  buf masked
    (per-side normalized stack offsets: exe [R-0x10] = entry-0x10,
    ours [ebp-0x10] = entry-0x14).  this = chitin+0x952 both sides.
    ~CString over the arg0 slot @exe 0x43D4E3/ours ILT 0x4205b3 --
    1v1 comparable, this = the shared entry+4 slot (unmasked).
    Named arm @exe 0x43D4B9/ours 0x69e468: SSM(arg0 itself,
    SEND_GUARANTEED = [0x85e664]/[0xc5e06c] = 0x200, 77, 78,
    &payload, 4) -- NO temp, NO dtor, both sides; name& = the pblk
    block untransformed, compared UNMASKED.

Masks (width/frame only): ctor arg0 = the "" literal (per-image);
SSM buf (per-side normalized payload-slot offset).  Every other
stream field -- ctor ret ('STACK*' via ret 'ecx'), SSM
this/name&/flags/type/subtype/dwSize, dtor this -- compares for
real.

Layout (asserted against ours' PDB per side, drift loud): CChitin
embeds cNetwork +0x952; m_bConnectionEstablished/m_bIsHost ->
guards chitin+0x1032/+0x1033 match the exe.  The payload-chain
offsets (CBaldurChitin::m_pObjectGame +0x1C54, CInfGame::m_pOptions
+0x43C4, m_nNightmareMode +0xC4 -> 0x44AC) are disasm-verified
literals on both sides -- the case plants [oblk+0x44AC] for both,
so a recompile drift breaks loudly through the verdict rather than
through an assert.

No image watch: the payload is a stack slot, not STATICBUFFER.

Expected verdicts: ALL sets (`closed`/`not-host`/`named`/
`broadcast`) plain EQUAL -- the stub streams match field-for-field,
returns match, and every divergent write is a stack write
(normalized) or a masked stub arg; no image writes anywhere, so no
EQUAL(state) expected.  No DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
NET_OPEN = 0x6E0         # + CNetwork::m_bConnectionEstablished
NET_HOSTING = 0x6E1      # + CNetwork::m_bIsHost
GUARD_OPEN = 0x1032      # chitin + NET_REL + NET_OPEN
GUARD_HOST = 0x1033      # chitin + NET_REL + NET_HOSTING

CASE = {
    'name': 'CBaldurMessage::SendSettingsNightmareMode',
    'short': 'SendSettingsNightmareMode',
    'exe': 0x43D3D0,
    'ours': ('map',
             '?SendSettingsNightmareMode@CBaldurMessage@@'
             'QAEHABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ctorlp': 0x7FCC88,
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@'
                     'QAEEABVCString@@IEEPAXI@Z'),
        # image constants (asserted, never planted)
        'allp': 0x85E660,
        'allp_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'join': 0x85E66C,
        'join_ours': ('map', '?SEND_JOINING_PLAYERS@CNetwork@@2HB'),
        # exe-only: the packet type/subtype bytes
        'msgtype': 0x84CF7A,
        'msgsub': 0x84CF89,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # net embed / guards agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        net = layout.our_offsets(pdb, 'CNetwork')
        assert ch['cNetwork'][0] == NET_REL
        assert NET_REL + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert NET_REL + net['m_bIsHost'][0] == GUARD_HOST

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1040)   # covers the guards 0x1032/0x1033
    bblk = blk_alloc(0x1C58)     # CBaldurChitin: m_pObjectGame +0x1C54
    oblk = blk_alloc(0x44B0)     # CInfGame: nightmare mode at +0x44AC
    pblk = blk_alloc(4)          # the caller's CString& arg
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('pname', pblk, 4, 'ref')])

    # -- image constants (asserted, never planted) --------------------------
    if side == 'orig':
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 77
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 78
    assert struct.unpack('<I', m.uc.mem_read(a('allp'), 4))[0] == 0x100
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200
    assert struct.unpack('<I', m.uc.mem_read(a('join'), 4))[0] == 0x800

    # -- plants -------------------------------------------------------------
    nameblk = blk_alloc(8)
    m.uc.mem_write(nameblk, inp['name'].encode() + b'\0')
    m.set_arg('pname', 0, pack('<I', nameblk))
    m.uc.mem_write(a('gchitin'), pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), pack('<I', bblk))
    m.uc.mem_write(bblk + 0x1C54, pack('<I', oblk))
    m.uc.mem_write(oblk + 0x44AC, pack('<I', inp['nm']))
    netbase = chitin + NET_REL
    m.uc.mem_write(netbase + NET_OPEN, pack('<B', inp['open']))
    m.uc.mem_write(netbase + NET_HOSTING, pack('<B', inp['host']))

    # -- stubs --------------------------------------------------------------
    # CString(""): ONE name both sides; ret 'ecx' = ctor-returns-this
    # so ours' `push eax` name& is the real entry+4 slot (see docstring)
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('ctorlp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0], 'ret': 'ecx',
                'default': {}})
    # SSM: buf masked (per-side normalized payload slot); this/name&/
    # flags/type/subtype/dwSize compare for real
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6,
                'pop': 24,
                'arg_masks': [None, None, None, None, None, 0, None],
                'default': {'ret': 0}})
    # teardown shape: fires on the broadcast arm only, this = the shared
    # entry+4 slot both sides
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    return m


W = dict(open=1, host=1, name='PLAYER1', nm=7)

SETS = {
    # session closed -> FALSE, no packet, no temps
    'closed': dict(W, open=0),
    # not hosting -> FALSE (host-only send)
    'not-host': dict(W, host=0),
    # the named send: SSM("PLAYER1"&, 0x200, 77, 78, &payload, 4), TRUE
    'named': dict(W),
    # empty name -> broadcast: temp over the arg slot, SSM(entry+4&,
    # 0xB00, 77, 78, &payload, 4), one dtor, TRUE
    'broadcast': dict(W, name=''),
}
