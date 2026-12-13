"""CASE 0x430980 CBaldurMessage::ObjectControlRequest(DWORD) -> BOOLEAN
(multiplayer 'take object control from its remote owner' helper, G5-NET
group).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A'))
and a second blob as g_pBaldurChitin (exe literal 0x8CF6DC; ours
('map','?g_pBaldurChitin@@3PAVCBaldurChitin@@A')) with [gbc+0x1c54] =
pGame (exe literal; ours' CBaldurChitin::m_pObjectGame asserted == 0x1c54,
live PDB read).  CNetwork sits at chitin+0x952 on both sides (ours'
CChitin::cNetwork asserted == 0x952); m_bConnectionEstablished +0x6E0,
m_bIsHost +0x6E1, m_idLocalPlayer +0x6FA, m_psPlayerName +0x736 and
m_nHostPlayer +0x78E are planted through the exe literals on orig and the
live CNetwork offsets on ours (asserted equal, drift fails loudly).  The
driven host name is a planted NUL-terminated buffer ("HOSTX" or "").  The
planted CGameObject (pobj, 0x100) carries the remote IDs at the exe
literals +0x62/+0x66 on orig and ours' COMPILED offsets +0x6c/+0x70 on
ours (asserted, see waiver 1).  The GetShare stub writes pobj through the
&ppObject out-param (rets_writes) so the post-loop read-back sees it on
both sides.

Waivers (each verified against the listings, exe 0x430980..0x430bd4 vs
ours 0x686050..0x686234):
 1. CGameObject layout: exe reads the remote IDs at +0x66/+0x62
    (0x430a4c/0x430a4f); ours' COMPILED layout puts them at +0x6c/+0x70
    (0x6860dd/0x6860e0, PDB-asserted) -- src/CGameObject.h's 0x62/0x66
    comments are stale vs the compiled binary.  Planted per-side; no src
    change (known divergence family, layouts must not be edited).
 2. CInfGame array rels: exe addresses the arrays at pGame+0x372c /
    +0x375a (0x4309f2/0x430ab4); ours at +0x36f8/+0x3728 (GetObjectArray
    0x409340->0x6398e0 lea [ecx+0x36f8]; ChangeControl this lea
    [esi+0x3728], 0x686122; both PDB-asserted).  The array BASES are the
    stubs' `this` and masked to 0; the planted pGame blob is never
    dereferenced.
 3. Buffer: ours' CreateBuffer is compile-time folded
    (src/CMessage.cpp:49-57 -- static const STATICBUFFERSIZE 0x4000 +
    static BYTE STATICBUFFER[0x4000]), so ours has no threshold read, no
    NULL check and no heap arm; the exe threshold [0x8abe0c] == 0x4000 is
    image-asserted, making its heap arm (0x430b2e) and operator-delete
    (0x7fc984, guarded by cmp esi,0x8d8fe4 je at 0x430b9b) dead on every
    driven set.  Both sides take the static arm (exe 0x8d8fe4 at
    0x430b27, ours literal 0xede428 at 0x6861e2), watched as 'wxbuf'.
 4. Compare: exe calls CRT strcmp 0x7e7a54 (real, unstubbed) over
    (temp.m_pchData, "" literal 0x8c5cf8) at 0x430af0..0x430b02; ours
    inlines a byte-pair compare loop (0x686185..0x6861b2, sbb/or eax,1
    tail) over (sHostName.m_pchData, its own "" literal).  Same planted
    bytes, same verdict: "" == "" bails, "HOSTX" != "" sends.
 5. sHostName storage: the exe's temp CString lives at [S-16] -- m_pchData
    prefilled from [0x8c1758] BEFORE the gate (0x43099f), operator=
    receiver lea [esp+0x14] re-lands on [S-16] after the push
    (0x430ad4/0x430ae7), SSM arg1 lea [esp+0x1c] hits the same slot
    (0x430b83); ours constructs it IN the dead arg slot [ebp+0x8] (ctor
    0x686149; ret 4 pops the slot).  ctol/ctc are stubbed action
    'assign_ecx' (the refcount dance vs alloc-copy both reduce to the one
    observable store temp.m_pchData = source), the writes land on the
    stack on both sides and are dropped by keep(); the SSM &CString slot
    (slot 1) is masked.
 6. Ours reaches pGame through real, pure, unstubbed accessors
    (GetObjectGame 0x40ca2c->0x48d750, GetObjectArray 0x409340->0x6398e0,
    ILT-resolved) over the planted g_pBaldurChitin/pGame; the exe inlines
    the reads ([gbc+0x1c54] at 0x4309dd, lea pGame+0x372c at 0x4309f2).
    No stub events either side.
 7. m_nHostPlayer is read as a DWORD on BOTH sides (exe 0x430ac4, ours
    0x68615a) -- no BYTE-read divergence here (that was WaitForSignal
    0x433950); the -1 arm pushes the "" literal on both sides
    (0x430acf/0x686165), the named arm indexes m_psPlayerName[nhost]
    (lea [esi+eax*4+0x1088] 0x430adf / lea [eax+ecx*4]+add 0x1088
    0x686174..0x686177).
 8. Retry: the exe re-enters at 0x4309d7, skipping the arg1 re-read at
    0x4309d3 (ebx keeps localObjectID); ours re-enters at 0x6860a0
    re-calling GetObjectArray first.  Same stubbed GetShare args every
    iteration; the per-set rets list drives SHARED (4) and DENIED (5)
    retries before SUCCESS (0).
 9. &pObject storage: the exe reuses its dead arg slot [S+4] (lea
    [esp+0x28] at 0x4309ed, read back at 0x430a42); ours uses frame local
    [ebp-0x14] (0x6860ad, read back 0x6860d8).  GetShare is stubbed with
    rets_writes [[(2, [pobj])] ...] -- the write goes through each side's
    own pointer, lands in region 'stack' on both sides (dropped by
    keep()), and the downstream read-backs see the planted pobj.
10. GetShare flags arg: ours pushes ecx with garbage in the upper bits
    (0x6860a7 `mov cl` into a dirty ecx) vs the exe's clean
    xor edx,edx/mov dl (0x4309e3..0x4309e5) -- arg_masks 0xFF compares
    the BYTE (documented ABI rule).  ReleaseShare's flags are clean on
    both sides (movzx 0x6860eb / xor+mov cl 0x430a58..0x430a5a) and also
    compared at 0xFF.
11. Message constants: exe reads image bytes [0x84cf98]=0x4f (type) and
    [0x84cf9b]=0x63 (subtype) (0x430b79/0x430b72) and dword
    [0x85e664]=0x200 (SEND_GUARANTEED); ours folds 0x4f/0x63 literals
    (0x6861ee/0x6861e7) and really loads its own SEND_GUARANTEED
    (0x6861f0).  All statics asserted equal on both sides -- ours via map
    symbol value-pins, exe via image asserts.
12. Dtor/ctor asymmetry: the exe dtors its prefilled temp on EVERY exit
    (0x4309bb closed / 0x430a2a rc-fail / 0x430a7f local-fail /
    0x430b06 strcmp-empty / 0x430bb8 send); ours only on the strcmp-empty
    (0x6861b9) and send (0x68621c) exits -- ctd stubbed inline_ok=True.
    The exe's ctor is an inlined prefill before the gate; ours calls the
    real default ctor AFTER the gates (0x686149) -- ours-only cto stub,
    inline_ok=True.
13. Packet build: exe writes the 4 dwords sequentially through esi
    (0x430b53..0x430b67); ours folds the stores interleaved with the SSM
    pushes (0x6861e9/0x6861f6/0x686208/0x686211) -- same bytes into the
    watched wxbuf, and no memcpy on either side.

Undriven arms (documented, not emulated): nhost values other than -1
would index m_psPlayerName[nhost] past the planted blob (exe would
OOB-read the chitin blob; UB) -- driven -1 and 2 only.  GetShare return
values other than 0/4/5 bail (rc 1 driven).  An endless SHARED/DENIED
retry stream is not driven (rets exhausts to the default ret 0).  The exe
null-buffer arm (0x430b3e) is dead under the asserted 0x4000 threshold.

Sets: session closed (no calls, FALSE); rc-retry SHARED -> DENIED ->
SUCCESS (host arm, ChangeControl, TRUE); bail-rc unknown rc 1 (FALSE, no
ReleaseShare); local remotePlayerID == m_idLocalPlayer (ReleaseShare then
FALSE); host (single SUCCESS, ChangeControl, TRUE); client-empty
host == -1 ("" literal arm, strcmp bail, FALSE); client-named host 2
"HOSTX" (copy arm, packet + SendSpecificMessage, TRUE); client-name0
host 2 "" (copy arm, empty-name bail, FALSE).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::ObjectControlRequest',
    'short': 'ObjectControlRequest',
    'exe': 0x430980,
    'ours': ('map', '?ObjectControlRequest@CBaldurMessage@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov eax,1 / xor eax,eax both sides
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gsh': 0x599A50,
        'gsh_ours': ('map',
                     '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject'
                     '@@I@Z'),
        'rsh': 0x599E70,
        'rsh_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'cc': 0x59B350,
        'cc_ours': ('map',
                    '?ChangeControl@CGameRemoteObjectArray@@QAEHIHIHE@Z'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString'
                     '@@IEEPAXI@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # image constants: exe-only asserts (ours folds the literals),
        # except guar which ours really loads; the ours-side pins of the
        # same statics live in build()'s ours guard
        'staticsize': 0x8ABE0C,
        'msgtype': 0x84CF98,
        'msgsub': 0x84CF9B,
        'shared': 0x851870,
        'denied': 0x851871,
        'success': 0x85186C,
        'threada': 0x851873,
        'emptystr': 0x8C5CF8,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'msgtype_ours': ('map', '?MSG_TYPE_OBJECT@CBaldurMessage@@2EB'),
        'msgsub_ours': ('map',
                        '?MSG_SUBTYPE_OBJECT_CONTROL_REQUEST@CBaldurMessage'
                        '@@2EB'),
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'threada_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)                 # never dereferenced by this body
    chitin = blk_alloc(0x2000)
    gbc = blk_alloc(0x2000)
    pgame = blk_alloc(0x40)                # array bases masked; no derefs
    pobj = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('localObjectID', blk_alloc(4), 4, 'val')])
    m.set_arg('localObjectID', 0, pack('<I', inp['loid']))

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 0x4f
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 0x63
        assert struct.unpack('<B', m.uc.mem_read(a('shared'), 1))[0] == 4
        assert struct.unpack('<B', m.uc.mem_read(a('denied'), 1))[0] == 5
        assert struct.unpack('<B', m.uc.mem_read(a('success'), 1))[0] == 0
        assert struct.unpack('<B', m.uc.mem_read(a('threada'), 1))[0] == 0
        assert struct.unpack('<B', m.uc.mem_read(a('emptystr'), 1))[0] == 0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        # ours-side value-pins of the same statics (map symbols); these keys
        # are ours-only, so they are read from addrs directly (a() would
        # double-suffix them)
        assert struct.unpack('<B', m.uc.mem_read(addrs['msgtype_ours'], 1))[0] \
            == 0x4f
        assert struct.unpack('<B', m.uc.mem_read(addrs['msgsub_ours'], 1))[0] \
            == 0x63
        assert struct.unpack('<B', m.uc.mem_read(addrs['shared_ours'], 1))[0] \
            == 4
        assert struct.unpack('<B', m.uc.mem_read(addrs['denied_ours'], 1))[0] \
            == 5
        assert struct.unpack('<B', m.uc.mem_read(addrs['success_ours'], 1))[0] \
            == 0
        assert struct.unpack('<B', m.uc.mem_read(addrs['threada_ours'], 1))[0] \
            == 0
        # layout drift pins (exe literals per waiver 1/2, ours compiled)
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == 0x6E0
        assert net['m_bIsHost'][0] == 0x6E1
        assert net['m_idLocalPlayer'][0] == 0x6FA
        assert net['m_psPlayerName'][0] == 0x736
        assert net['m_nHostPlayer'][0] == 0x78E
        assert layout.our_offsets(pdb, 'CBaldurChitin')[
            'm_pObjectGame'][0] == 0x1c54
        gi = layout.our_offsets(pdb, 'CInfGame')
        assert gi['m_cObjectArray'][0] == 0x36f8
        assert gi['m_cRemoteObjectArray'][0] == 0x3728
        go = layout.our_offsets(pdb, 'CGameObject')
        goff_p = go['m_remotePlayerID'][0]
        goff_o = go['m_remoteObjectID'][0]
        assert goff_p == 0x68
        assert goff_o == 0x6c
    if side == 'orig':
        goff_p, goff_o = 0x62, 0x66
    # SEND_GUARANTEED: real out-of-line load on BOTH sides (send arm)
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants -------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gbc_' + side], pack('<I', gbc))
    netbase = chitin + 0x952
    m.uc.mem_write(netbase + 0x6E0, bytes([inp['open']]))
    m.uc.mem_write(netbase + 0x6E1, bytes([inp['hostbyte']]))
    m.uc.mem_write(netbase + 0x6FA, pack('<I', inp['local']))
    m.uc.mem_write(netbase + 0x78E, pack('<I', inp['nhost'] & 0xFFFFFFFF))
    if inp['name'] is not None:
        nameblk = blk_alloc(8)
        m.uc.mem_write(nameblk, inp['name'].encode() + b'\0')
        m.uc.mem_write(netbase + 0x736 + 4 * inp['nhost'],
                       pack('<I', nameblk))
    m.uc.mem_write(gbc + 0x1c54, pack('<I', pgame))
    m.uc.mem_write(pobj + goff_p, pack('<I', inp['pid']))
    m.uc.mem_write(pobj + goff_o, pack('<I', inp['objid']))

    # -- stubs ---------------------------------------------------------------
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': a('gsh'), 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': list(inp['rets']),
                'rets_writes': [[(2, [pobj])] for _ in inp['rets']],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': a('rsh'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameRemoteObjectArray::ChangeControl',
                'kind': 'code', 'addr': a('cc'), 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                'arg_masks': [0, None, None, None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    return m


W = dict(open=1, pid=4, objid=0x1234, local=0, hostbyte=1, nhost=-1,
         name=None, loid=0x2a)
SETS = {
    'closed':       dict(W, open=0, rets=[]),   # first guard -> FALSE
    'rc-retry':     dict(W, rets=[4, 5, 0]),    # SHARED, DENIED -> SUCCESS
    'bail-rc':      dict(W, rets=[1]),          # unknown rc -> FALSE
    'local':        dict(W, rets=[0], pid=3, local=3),  # own control
    'host':         dict(W, rets=[0]),          # ChangeControl -> TRUE
    'client-empty': dict(W, rets=[0], hostbyte=0, nhost=-1),  # "" arm
    'client-named': dict(W, rets=[0], hostbyte=0, nhost=2,
                         name='HOSTX'),         # packet + SSM -> TRUE
    'client-name0': dict(W, rets=[0], hostbyte=0, nhost=2,
                         name=''),              # copy arm, empty bail
}
