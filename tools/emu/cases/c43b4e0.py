"""0x43B4E0 CBaldurMessage::ResolveDeleteAreaPoll(CString sAreaString,
BOOLEAN bResult) -> BOOLEAN.

The host's DELETE_AREA_RESULT broadcast (survey 122, caller CScreenWorld::
DeleteAreaMultiplayer 0x693910 at 0x693BB0).  Listing 0x43b4e0..0x43b649:

    if (!chitin [+0x8cf6d8]->m_bConnectionEstablished [+0x1032]) bail 0;
    if (!chitin->m_bIsHost [+0x1033])                            bail 0;
        (bail dtors only the by-value sAreaString copy, 0x43b649)
    m_sDeleteAreaString [+0x74] = ""   (operator=(LPCTSTR) 0x7fcd57 from
        the image literal [0x8c5cf8], 0x43b52c)
    m_bDeleteAreaPolling [+0x73] = 0   (0x43b539)
    m_dwDeleteAreaTimeout [+0x78] = 0  (0x43b53d)
    for 6: voters[i] [+0x82+4i] = 0; votes[i] [+0x7c+i] = [0x84cf76]
        (0x43b54e..0x43b55d -- the vote constant rides in the image)
    len = [sAreaString.m_pchData - 8] & 0xff   (CStringData nDataLength,
        0x43b55f..0x43b56e; the len+2 > [0x8abe0c] arm would call operator
        _new 0x7fc95b but is UNREACHABLE with the mask, len <= 255)
    buf = STATIC_MESSAGE_BUFFER [0x8d8fe4]      (0x43b57f)
    if (!buf) bail 0;
    buf[0] = (BYTE)len                 (0x43b59d)
    GetBuffer(len) 0x7fcffe runs REAL (planted nAllocLength == len: the
        no-realloc arm, returns m_pchData; pure, unstubbed)
    memcpy buf+1 <- chars, len bytes   (rep movsd/movsb 0x43b5ba..0x43b5c1)
    buf[len+1] = (BYTE)bResult         (0x43b5c6; al loaded at 0x43b5b3)
    temp = CString("") over the dead arg slot   (ctor(LPCTSTR) 0x7fcc88
        from [0x8c5cf8], 0x43b5d3)
    cNetwork [chitin+0x952].SendSpecificMessage(&temp,
        [0x85e660] | [0x85e664], (BYTE)[0x84cf72], (BYTE)[0x84cf75],
        buf, len+2)                    (0x7a84f0, 0x43b610)
    dtor temp (0x43b61e); DestroyBuffer inline (cmp 0x8d8fe4, no delete on
        the static arm); dtor the by-value sAreaString copy (0x43b640);
    return 1

Comparison surface = stub stream + u8 ret + the this-region reset/vote
writes + the marshalled envelope through the image watch: orig watches
STATIC_MESSAGE_BUFFER [0x8d8fe4], ours watches ('map',
'?STATICBUFFER@@3PAEA') (src/CMessage.cpp:55), 0x110 bytes -- len byte,
name chars, result byte.  Both spans are BSS-zero before the run
(pefile-verified for the exe), so untouched tail bytes compare.

Masks (width/frame only):
* SSM slot 1 (&temp CString): per-side frame slot (exe reuses its dead
  arg slot 0x43b5ce/0x43b5fd, ours its own local).
* SSM slot 5 (pMessage): the static buffer lives at a different RVA per
  side -- the CONTENT is compared by the image watch instead.
* ctol/ctorl source: per-side image literal pointers; assign_ecx stores
  them and the per-side image-pointer zap normalizes (CASE vptr_norm --
  the this+0x74 literal store is a this-region write of an own-image
  pointer).
* ctd this: per-side temp/param slots.
* ours' payload copy compiles to the CRT memcpy import (`call thunk; jmp
  *[.idata slot]`); the harness leaves IAT slots unpopulated, so the slot
  is stubbed ours-only with the established c42adf0 idiom ('copy' action,
  inline_ok -- the exe inlines rep movsd and never calls it).  ours'
  compiler also constant-folds CreateBuffer to the static buffer (len
  <= 255 < STATICBUFFERSIZE provable from the BYTE mask), so no
  CreateBuffer event fires on either side.

Layout: the exe compiles CBaldurMessage at pack(2) -- voters at +0x82,
sizeof 0xF6 -- and ours now matches via pragma pack(2) around the class
(src/CMessage.h, static_assert-pinned on the 32-bit build).  this_size
0x9C is the exe's real this extent; ours' larger this block only
enlarges the region.  The by-value CString param rides a dedicated
argblk (4 bytes) so the pointer write of set_arg can never land in the
planted chars region at strb+12.

Ours (src/CMessage.cpp:9050) reads the chars straight off m_pchData for
the memcpy (inline operator conversion, no GetBuffer call); the exe calls
GetBuffer 0x7fcffe -- pure, no-realloc over the planted header, unstubbed
and record-free both sides (c430dc0 real-pure-code rule).

Image constants asserted live, never planted: [0x85e660]=0x100
(SEND_ALL_PLAYERS), [0x85e664]=0x200 (SEND_GUARANTEED), [0x84cf72]=0x6b
(MSG_TYPE_DELETEAREA), [0x84cf75]=0x64 (MSG_SUBTYPE_DELETEAREA_RESULT),
[0x84cf76]=0x65 (= DELETEAREA_EMPTY_VOTE, src/CMessage.cpp:541),
[0x8abe0c]=0x4000 (STATICBUFFERSIZE, src/CMessage.cpp:49).  Ours compiles
the literals; equality is enforced by the SSM arg compare (flags, type,
subtype, cnt all compared -- only the CString& and the buffer RVA are
masked).

Session gates: exe reads the bytes inline (0x43b502/0x43b516, re-tested
0x43b524 -- compiler artifact); ours calls real GetSessionOpen/
GetSessionHosting over the same planted bytes (c43ba50 rule): no stub
events either side.  Chitin embed at chitin+0x952 and the guard bytes
0x1032/0x1033 asserted equal per side.

Expected verdicts: the two guard bails land EQUAL (no image writes); every
reaching set lands EQUAL(state) -- same state, calls and ret, write
granularity through the per-side static-buffer RVA.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: resolved live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost

CASE = {
    'name': 'CBaldurMessage::ResolveDeleteAreaPoll',
    'short': 'ResolveDeleteAreaPoll',
    'exe': 0x43B4E0,
    'ours': ('map', '?ResolveDeleteAreaPoll@CBaldurMessage@@QAEEVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    # the reset stores the per-side image literal "" into this+0x74
    # (operator=(LPCTSTR) assign_ecx) -- a this-region write of an
    # own-image pointer; zap() normalizes it per side.
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctorl': 0x7FCC88,
        'ctorl_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours' payload copy compiles to the CRT memcpy import
        # (VCRUNTIME140.dll) -- stubbed ours-side only in build()
        'memcpy_ours': ('import', 'memcpy'),
        # image constants: asserted live, never planted
        'flags_all': 0x85E660,
        'flags_guar': 0x85E664,
        'type': 0x84CF72,
        'subtype': 0x84CF75,
        'vote': 0x84CF76,
        'staticsize': 0x8ABE0C,
    },
    # marshalled envelope: [len byte][name chars][result byte], tail BSS-zero
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # session-guard bytes agree per side (asserted; drift = loud)
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST

    area_s = inp['area']
    la = len(area_s)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    strb = blk_alloc(0x110)                 # fake CStringData for the param
    bres = blk_alloc(4)
    argblk = blk_alloc(4)                   # param slot, decoupled from strb
    data_ptr = strb + 12
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('sAreaString', argblk, 4, 'val'),
                 ('bResult', bres, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        for nm, val in (('flags_all', 0x100), ('flags_guar', 0x200),
                        ('staticsize', 0x4000)):
            assert struct.unpack('<I', m.uc.mem_read(addrs[nm], 4))[0] == val
        for nm, val in (('type', 0x6B), ('subtype', 0x64), ('vote', 0x65)):
            assert m.uc.mem_read(addrs[nm], 1)[0] == val

    # -- plants ------------------------------------------------------------
    m.set_arg('sAreaString', 0, struct.pack('<I', data_ptr))
    m.set_arg('bResult', 0, struct.pack('<I', inp['result']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    # session guards: same bytes at the same addresses both sides (asserted)
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    # CStringData header: nRefs / nDataLength / nAllocLength / chars
    m.uc.mem_write(strb + 0, struct.pack('<i', 1))
    m.uc.mem_write(strb + 4, struct.pack('<i', la))
    m.uc.mem_write(strb + 8, struct.pack('<i', la))
    m.uc.mem_write(strb + 12, area_s)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                # &temp: per-side frame; pMessage: per-side static-buffer RVA
                # (content compared through the image watch)
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('ctorl'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # ours' payload copy is the CRT memcpy import (see Masks note);
        # one-sided: the exe inlines rep movsd and never calls it
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, host=1, area=b'AR1000', result=1)

SETS = {
    # session closed -> FALSE, nothing else
    'closed': dict(W, open=0),
    # open but not hosting -> FALSE
    'not-host': dict(W, host=0),
    # plain accept: reset + votes + broadcast envelope
    'poll-accept': dict(W),
    # reject vote broadcasts 0
    'poll-reject': dict(W, result=0),
    # empty area name: buf[0]=0, buf[1]=result
    'empty-name': dict(W, area=b''),
    # max masked length 255
    'long-name': dict(W, area=b'A' * 255),
    # raw high bytes survive the memcpy
    'high-bytes': dict(W, area=b'\x80\xe9\xff\x7f'),
}
