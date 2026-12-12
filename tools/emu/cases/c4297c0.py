"""0x4297C0 CBaldurMessage::DemandResourceFromServer(const CString& sResName,
UINT nType, BOOLEAN bSend, BOOLEAN bWait, BOOLEAN bSaveToTemp) -> BOOLEAN.

The client's resource demand to the host: send a named-resource request,
then optionally pump the message loop until the reply arrives (survey 122;
sibling of 0x43B4E0/0x437FD0, port src/CMessage.cpp).  Listing
0x4297c0..0x429a7c (all boundaries verified):

    default-construct sX [E-0x1C]: exe inlines tombstone stores
        ([esp+0xc] = [0x8c1758] = ""), ours calls CString() (ILT 0x4163dd)
    if (!chitin [0x8cf6d8]->m_bConnectionEstablished [+0x1032]) bail 0
        (0x429a56; bail dtors sY [E-0x18, never filled] then sX;
        ours dtors only sX -- inline_ok)
    if (chitin->m_bIsHost [+0x1033] == 1)                        bail 0
    name = (chitin->m_nHostPlayer [+0x10E0] == -1)
        ? "" : m_psPlayerName [+0x1088 + 4*idx]
        -- exe INLINES GetHostPlayerName here (literal arm op=(LPCTSTR)
        0x7fcd57 at 0x429836-adjacent / table arm op=(const CString&)
        0x7fcd07 into sX); ours CALLS the real CNetwork::
        GetHostPlayerName 0x6ae620 -- pure over the planted chitin bytes,
        verified 0x6ae620..0x6ae655 -- which makes the same two op= calls.
        One name per role on both sides: 0v0 (literal arm sets) or 1v1.
    if (CStringCompare(sX, "") [0x7e7a54] == 0)                  bail 0
    if (bSend == 1):                        (arm 0x42986c..0x42991c)
        buf: cmp [STATICBUFFERSIZE 0x8abe0c], 0x1e; jl heap(0x42987c);
        static: ebp = 0x8d8fe4 (0x429875).  The live constant is 0x4000
        (asserted), so jl is NEVER taken: exe's operator new arm (push
        0x1e; call 0x7fc95b), its mov ebp,eax and the allocation-failed
        bail (test ebp,ebp; je 0x4299c8) are DEAD ARMS here -- no new
        stub, same as ours which constant-folds the static buffer.
        buf[0] = nType (0x42989e); sY [E-0x18] = sResName (op=
        (const CString&) 0x7fcd07; the exe pushes a dead ebx slot first,
        rebalanced by the pop ebx at DestroyBuffer -- caller-side stack
        discipline, invisible to the stub); GetBuffer(sY, la) 0x7fcffe
        runs REAL and pure over the planted CStringData header (nRefs 1,
        len == alloc == la: no realloc path, c43b4e0 rule) and rep
        movsd/movsb copies sY's chars into buf+4; ours: sString copy ctor
        (0x8fba50, constructed OVER the dead bSend arg slot [ebp+0x10]),
        GetBuffer(sString, la) real/pure, CRT memcpy into STATICBUFFER
        (0xedd428 envelope dword = nType, chars at 0xedd42c) -- same
        observable buffer content, no GetBuffer events either side.
        dwSize = sResName.GetLength() + 4 (fresh read of the ORIGINAL
        string at 0x4298d0)
        SendSpecificMessage(&sX, flags, 0x52, 0x44, buf, dwSize)
        (0x7a84f0; flags = [SEND_GUARANTEED 0x85e664] = 0x200, a real
        out-of-line load on BOTH sides; type/subtype come from the image
        table bytes [0x84cfb0]/[0x84cfb1] through zero-extending mov
        cl/dl -- XOR-CLEAN, comparable unmasked; ours folds 0x52/0x44
        literals)
        DestroyBuffer: cmp ebp, 0x8d8fe4; je skip -- static always wins,
        operator delete never runs here (the fetch arm's delete is the
        one that fires, see below)
    if (bWait != 1)                                             return 1
    PeekSpecificMessage(&sX, 0x52, 0x52) 0x7a81c0 (0x429927; xor-clean):
        hit -> skip to fetch;  miss ->
    loop 0x429959: if (!chitin->m_bConnectionEstablished) drop -> bail 0
        (UNDRIVABLE: the guard byte is static per run, so the loop never
        observes a transition)
        g_pBaldurChitin [0x8cf6dc]->HandleBlockingMessages() 0x43c4a0
            (receiver baldur+0x4888 on the exe; ours passes `this` --
            in the real flow this IS the embedded CBaldurMessage member;
            masked, 1v1 per iteration)
        [g_pChitin]->m_bDisplayStale [+0x193a] = 1 (both sides, comparable)
        SleepEx(0x3c, 0): exe calls through the IAT slot [0x84733c] via
            esi (loaded once at 0x429953), ours calls its own cdecl
            ?SleepEx@@YAIIH@Z 0x88e8b0 -- iat stub vs code stub, same
            name, args (0x3c, 0) comparable
        PeekSpecificMessage(&sX, 0x52, 0x52) (0x42998d): miss -> loop
    fetch arm 0x4299df: pData = FetchSpecificMessage(&sX, 0x52, 0x52,
        &dwSize) (0x7a8060; the stub writes dwSize = la+4 through the
        out slot and returns a dedicated payload blk -- same offset both
        sides); sub_42A3F0(this, pData, dwSize, bSaveToTemp) 0x42a3f0
        (ret DISCARDED both sides; bartschneider's function stubbed as a
        callee -- required and fine); operator delete(pData)
        (exe 1-arg 0x7fc984; ours SIZED delete ??3@YAXPAXI@Z 0xb96de3,
        push 1; push pData; add esp,8 -- arg-count asymmetry, inline_ok)
    return 1                                                    (0x429a25)

All four verified return paths agree: guard bail / name-mismatch bail /
mid-wait session drop -> 0; bWait=0 and fetch-success -> 1.  The
`mov dword [esp+0x24], edi/-1` stores on the exit paths are DEAD EH-state
writes (never observed); every exit sets al explicitly.

Comparison surface = stub stream + u8 ret + the watched static-buffer
image region (wxbuf, 0x110 bytes >= 4 + 255 max payload).  `this` is
never derefs'd before the first net lea and no other image memory is
written; chitin/baldur live in blks.  this_size 0x9C follows c43b4e0
(exe's CBaldurMessage this extent, pack(2)).

Masks (width/frame only):
* SSM &sX (slot 1): per-side frame slot (c43b4e0 precedent).  SSM buf
  (slot 5): per-side static RVA (0x8d8fe4 vs 0xedd428) -- content
  compared through the image watch instead.  this/flags/type/subtype/cnt
  compare unmasked (this = chitin+0x952 both sides).
* Peek/Fetch &sX and Fetch &dwSize: per-side frame slots -- FETCH's
  &dwSize is the rets_writes out slot (stack index 3), masked like
  c437fd0's Find &out.  type/subtype compare UNMASKED: both sides
  xor-clean the same image bytes (exe 0x429927/0x42998d/0x4299df, ours
  folds the literals).
* op=(const CString&): receiver sX/sY/sString and source (planted
  nameblob / argblk CString&) are all frame/blk objects -- comparable;
  ours registers the SAME stub name at TWO addresses (op=(const
  CString&) 0x8fbb70 inside real GetHostPlayerName for sX, copy ctor
  0x8fba50 for sString) so the exe's single 0x7fcd07 produces identical
  event-name streams, 2v2.
* op=(LPCTSTR) source (slot 1): per-side image literal (exe tombstone
  0x8c5cf8 vs ours 0xc444cb), masked; receiver comparable.
* CStringCompare: in the no-host set BOTH args are per-side image
  literals (sX was filled by op=(LPCTSTR)) -> [0,0]; in every table-arm
  set arg0 is the planted nameblob ptr (comparable) and only the
  tombstone literal arg1 is masked -> [None,0].  Scripted ret decides
  match/mismatch.
* sub_42A3F0 this (slot 0): exe passes the saved-this frame slot, ours
  passes ecx -- STACK* vs this, masked.  pData (same blk), dwSize and
  bSave compare.
* HandleBlockingMessages this: exe receiver baldur+0x4888 vs ours
  `this` (both are the embedded CBaldurMessage member in the real
  flow), masked.
* ctd inline_ok (bail paths dtor different CString counts: exe dtors
  sY+sX, ours only sX; the send arm adds one sString/sY dtor each).
  ours-only stubs (inline_ok, one-sided): CString() default ctor (exe
  inlines tombstone stores) and memcpy (exe inlines rep movsd/movsb).
  SleepEx/delete keep the SAME name both sides with per-side kind
  (iat slot vs code) and pop -- args/ret comparable.

Layout: chitin embed at chitin+0x952, guards +0x1032/+0x1033, host index
+0x10E0 and the name table +0x1088 asserted against ours' PDB layout per
side (c43b4e0/c437fd0 rule).  Plants: gchitin/gbaldur pointer blks, the
guard bytes, hostidx, a fake CStringData header (nRefs 1, len == alloc ==
la) + chars for sResName (argblk CString& points at it), an independent
host-name blob for the table arm, and the fetch payload blk.

Image constants asserted live, never planted: exe-side [0x8abe0c] =
0x4000 (STATICBUFFERSIZE -- drives the static-buffer proof above),
[0x84cfb0] = 0x52, [0x84cfb1] = 0x44, [0x84cfb2] = 0x52 (message
type/subtype table bytes; ours folds these as literals, so exe-only);
BOTH sides [SEND_GUARANTEED] = 0x200 (out-of-line const on ours, really
loaded at 0x674f54).

Expected verdicts: the three guard/name bails land EQUAL (empty streams);
every reaching set lands EQUAL -- same call sequence, same scalar args,
same buffer bytes, same u8 ret.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
HOSTIDX_REL = 0x10E0     # + CNetwork::m_nHostPlayer
NAMETAB_REL = 0x1088     # + CNetwork::m_psPlayerName
HBM_REL = 0x4888         # CBaldurChitin embedded CBaldurMessage (exe recv)
STALE_REL = 0x193A       # CChitin::m_bDisplayStale

CASE = {
    'name': 'CBaldurMessage::DemandResourceFromServer',
    'short': 'DemandResourceFromServer',
    'exe': 0x4297C0,
    'ours': ('map',
             '?DemandResourceFromServer@CBaldurMessage@@QAEEABVCString@@IEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'opstr': 0x7FCD07,
        'opstr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        # ours-only: the send arm's copy ctor plays the exe's second
        # op=(const CString&) role (see Masks)
        'opstr2_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'oplit': 0x7FCD57,
        'oplit_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'strcmp': 0x7E7A54,
        'strcmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'peek': 0x7A81C0,
        'peek_ours': ('map',
                      '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z'),
        'fetch': 0x7A8060,
        'fetch_ours': ('map',
                       '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
        'hbm': 0x43C4A0,
        'hbm_ours': ('map', '?HandleBlockingMessages@CBaldurMessage@@QAEXXZ'),
        # bartschneider's row -- stubbed as a CALLEE only (required here)
        'sub': 0x42A3F0,
        'sub_ours': ('map', '?sub_42A3F0@CBaldurMessage@@QAEEPAEIE@Z'),
        'del': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'sleep': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: see Masks
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        # image constants: exe-only asserts (ours folds the literals),
        # except guar which ours really loads
        'staticsize': 0x8ABE0C,
        'msgtype': 0x84CFB0,
        'msgsub': 0x84CFB1,
        'msgpeek': 0x84CFB2,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # net embed / guards / host fields agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert net_rel + net['m_nHostPlayer'][0] == HOSTIDX_REL
        assert net_rel + net['m_psPlayerName'][0] == NAMETAB_REL

    res = inp['res']
    la = len(res)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    baldur = blk_alloc(0x4A00)
    # host-name blob (table arm source) and sResName payload blob: fake
    # CStringData headers (nRefs 1 / len / alloc) + chars -- GetBuffer
    # runs real and pure over these on BOTH sides
    strb = blk_alloc(12 + 8)
    resb = blk_alloc(12 + la)
    argblk = blk_alloc(4)        # the caller's CString& sResName object
    data = blk_alloc(4 + la)     # FetchSpecificMessage's returned payload
    ares = blk_alloc(4)
    anty = blk_alloc(4)
    asnd = blk_alloc(4)
    awat = blk_alloc(4)
    asav = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('sResName', ares, 4, 'val'),
                 ('nType', anty, 4, 'val'),
                 ('bSend', asnd, 4, 'val'),
                 ('bWait', awat, 4, 'val'),
                 ('bSave', asav, 4, 'val')])

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 0x52
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 0x44
        assert struct.unpack('<B', m.uc.mem_read(a('msgpeek'), 1))[0] == 0x52
    # SEND_GUARANTEED: real out-of-line load on BOTH sides (send arm)
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants ------------------------------------------------------------
    m.set_arg('sResName', 0, struct.pack('<I', argblk))
    m.set_arg('nType', 0, struct.pack('<I', inp['ntype']))
    m.set_arg('bSend', 0, struct.pack('<I', inp['send']))
    m.set_arg('bWait', 0, struct.pack('<I', inp['wait']))
    m.set_arg('bSave', 0, struct.pack('<I', inp['save']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', baldur))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + HOSTIDX_REL, struct.pack('<i', inp['hostidx']))
    if inp['hostidx'] >= 0:
        # the table entry is a CString object whose m_pchData is the
        # planted host-name chars; BOTH sides copy from it (exe inline
        # GHPN table arm / ours real GHPN table arm)
        m.uc.mem_write(chitin + NAMETAB_REL + 4 * inp['hostidx'],
                       struct.pack('<I', strb + 12))
    m.uc.mem_write(strb + 0, struct.pack('<iii', 1, 7, 7))
    m.uc.mem_write(strb + 12, b'PLAYER1')
    m.uc.mem_write(resb + 0, struct.pack('<iii', 1, la, la))
    m.uc.mem_write(resb + 12, res)
    m.uc.mem_write(argblk, struct.pack('<I', resb + 12))

    # -- stubs -------------------------------------------------------------
    # op=(const CString&): ONE name both sides; ours registers TWO
    # addresses (op= inside real GHPN for sX, copy ctor for sString) so
    # the exe's single 0x7fcd07 yields identical event streams (see Masks)
    opstr = {'name': 'CString::operator=(const CString&)', 'kind': 'code',
             'addr': a('opstr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
             'action': 'assign_ecx', 'deref': True}
    m.add_stub(opstr)
    if side == 'ours':
        m.add_stub(dict(opstr, addr=addrs['opstr2_ours']))
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('oplit'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False})
    # scripted match/mismatch; the no-host set compares two per-side
    # image literals, the table sets keep the planted nameblob arg0
    m.add_stub({'name': 'CStringCompare', 'kind': 'code', 'addr': a('strcmp'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0] if inp['hostidx'] < 0 else [None, 0],
                'rets': [inp['cmpret']]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                # &sX: per-side frame; buf: per-side static RVA, content
                # compared through the image watch
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    # scripted peek sequence per set (hit ends the wait loop)
    m.add_stub({'name': 'CNetwork::PeekSpecificMessage', 'kind': 'code',
                'addr': a('peek'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'rets': inp['peekrets']})
    # fetch: writes dwSize = la+4 through the &dwSize out slot (stack
    # index 3, masked) and returns the payload blk (same offset both sides)
    m.add_stub({'name': 'CNetwork::FetchSpecificMessage', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 4,
                'pop': 16, 'arg_masks': [None, None, None, None, 0],
                'rets': [data], 'rets_writes': [[(3, [la + 4])]]})
    m.add_stub({'name': 'CBaldurMessage::HandleBlockingMessages',
                'kind': 'code', 'addr': a('hbm'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                # exe receiver baldur+0x4888 vs ours `this` (see Masks)
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::sub_42A3F0', 'kind': 'code',
                'addr': a('sub'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                # exe saved-this frame slot vs ours ecx (see Masks);
                # ret discarded both sides
                'arg_masks': [0, None, None, None], 'default': {'ret': 0}})
    # exe 1-arg delete vs ours sized delete (push 1; push pData) --
    # one-sided arg-count asymmetry, inline_ok
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    # exe calls through the IAT slot (esi preload at 0x429953), ours
    # calls its own cdecl definition -- same name, comparable args
    m.add_stub({'name': 'kernel32!SleepEx',
                'kind': 'iat' if side == 'orig' else 'code', 'addr': a('sleep'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 2,
                'pop': 8 if side == 'orig' else 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # exe inlines CString() (tombstone stores); ours calls it for sX
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe inlines rep movsd/movsb; ours calls the CRT memcpy import
        # (c43b4e0 rule)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, host=0, hostidx=2, ntype=0x52, send=1, wait=1, save=0,
         res=b'RESREF01', cmpret=1, peekrets=[0, 1])

SETS = {
    # session closed -> FALSE before anything else
    'closed': dict(W, open=0),
    # we ARE the host -> FALSE
    'is-host': dict(W, host=1),
    # no host player -> tombstone name, CStringCompare mismatch -> FALSE
    'no-host': dict(W, hostidx=-1, cmpret=0),
    # send + don't wait: demand goes out, success without peeking
    'send-nowait': dict(W, wait=0),
    # full demand: send, one loop iteration (HBM + SleepEx), fetch +
    # sub_42A3F0 + delete, bSaveToTemp 0
    'demand-fetch': dict(W),
    # no resend (bSend 0), message already queued: peek hits first try
    'wait-instant': dict(W, send=0, peekrets=[1]),
    # two full loop iterations, bSaveToTemp 1
    'multi-loop': dict(W, peekrets=[0, 0, 1], save=1),
    # empty resref: la 0, dwSize 4, zero-length payload copy
    'empty-resref': dict(W, res=b''),
    # max static payload: la 255, dwSize 259 <= watch 0x110
    'long-resref': dict(W, res=b'A' * 255),
}
