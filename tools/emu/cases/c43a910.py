"""0x43A910 CBaldurMessage::SendBiographyToServer(BYTE id, CString szBio)
-> BOOLEAN.

The biography-change notify (sibling of 0x432C50; port src/CMessage.cpp).
Listing 0x43a910..0x43a9xx (boundaries raw-byte verified):

    frame: 7-push prologue, base = entry-0x1c (epilogue-verified twice:
        fs restored from base+0x10, `add esp,0x10; ret 8`).
        sHostName CString local at base+0xc (the this-spill slot, the
        prologue seeds it inline from the empty-CString global
        0x8c1758); the szBio by-value temp sits at base+0x24 = entry+8.
        Standard ABI: id @entry+4, szBio @entry+8 -- the sole caller
        0x5c384b construct-in-places the CString temp at the future arg
        slot with the id dword below it (confirmed by the callee's own
        dtor/GetBuffer/gate slots).
    if (!GetSessionOpen() [byte chitin+0x1032] || GetSessionHosting()
        [byte chitin+0x1033]): return FALSE -- dtor x2, no hostname op,
        no send.  BOTH reads run REAL on both sides (pure one-liners,
        src/CNetwork.cpp:2814/2819; ours calls its out-of-line
        0x6ae8d0/0x6ae880 through ILT).
    GetHostPlayerName(&sHostName) -- ours calls the real out-of-line
        0x6ae630 (stubbed); the exe INLINED it as an operator= split:
        idx < 0 [dword chitin+0x10e0] -> sHostName = "" through
        op=(LPCTSTR) 0x7fcd57; idx >= 0 -> sHostName = m_psPlayerName
        [dword chitin+0x1088+4*idx] through op=(const CString&)
        0x7fcd07.  ONE stream name, THREE registrations (Masks).
    if (CStringCompare(sHostName, "") == 0) [exe strcmp 0x7e7a54, ours
        CStringCompare 0x8fc120]: return FALSE -- sending to yourself.
        The "" literals are per-image (exe 0x8c5cf8 renders "" in
        Ghidra; ours 0xc444cb is a single 0x00 byte -- raw-verified),
        semantics-preserving equivalence, masked.
    build the packet: dwSize = szBio.GetLength() + 5 (inline GetLength
        on both sides -- exe reads [szBio-8], ours [szBio-4]; the
        planted CStringData header nRefs=1/len==alloc serves both).
        dwSize > [STATICBUFFERSIZE 0x8abe0c] (asserted 0x4000) ->
        operator new 0x7fc95b / ours ??_U@YAPAXI@Z, else STATICBUFFER
        0x8d8fe4 / ours 0xedd428.  The allocation-failure bail
        (test ebx,ebx -> FALSE) is UNDRIVABLE: bump_new never NULL.
    *buf = BYTE(len); copy: GetBuffer runs REAL and pure on both sides
        over the planted header; exe rep movsd/movsb copies len bytes
        to buf+4, ours CRT memcpy (iat stub) -- content proven through
        the watched image region on the static sets; the huge set's
        copy lands in the new'd blk (not watched) and is proven by the
        comparable dwSize/new-arg instead.
    buf[4+len] = id byte -- KEPT DIVERGENCE (see below).
    SendSpecificMessage(&sHostName, SEND_GUARANTEED [0x85e664]
        (asserted 0x200 both sides), 0x62, 0x63, buf, dwSize)
        (0x7a84f0 / ours 0x6b0ba0; this = chitin+0x952 both sides;
        flags/type/subtype/dwSize compare UNMASKED -- the per-set
        content proof together with the image watch).  Return ignored.
    DestroyBuffer inline (cmp buf, static; je skip); heap: operator
        delete 0x7fc984 (1-arg) vs ours sized ??3@YAXPAXI@Z (push 1;
        push buf) -- arg-count asymmetry, inline_ok (c4297c0 rule).
    return TRUE; dtor x2 on every path (COMPARABLE 2v2: the exe and
        ours tear down exactly sHostName + szBio, no extras).

KEPT DIVERGENCE (buf[4+len], raw-byte evidence): the exe NEVER reads
its id param -- `mov cl,[esp+0x24]` @0x43aa4e with esp = base-8 reads
base+0x1c = entry+0 = the RETURN-ADDRESS slot, so vanilla writes
LOBYTE(return address) into buf[4+len] (under the emu harness the
return address is RET_MAGIC 0x60000000, so vanilla's byte is 0x00).
Ours reads the real param: `mov al,[ebp+0x8]` @0x69b3af, stored via
`mov [edi+esi+0x4],al` @0x69b3b5.  We keep ours' protocol-intended id
and MASK the watched offsets (6 = 4+2 in `open`, 34 = 4+30 in
`bio-long`): the project has no multiplayer (engine-state exemption),
the exe byte is caller-dependent garbage, and mimicking it would copy
a read of undefined stack contents.  The `huge` set plants id=0 so
BOTH sides write 0x00 there -- the heap block IS state-replayed, so a
divergent byte would be a hard DIFF the image mask cannot reach; the
divergence stays proven and masked in `open`/`bio-long`.

ANOMALY 2 (masked, frame artifact): the exe passes SendSpecificMessage
its name& lea'd at base+8 -- the saved-ebx slot, 4 BELOW the real
sHostName at base+0xc; ours passes its real &sHostName.  SSM's name&
arg is masked (c431ca0/c432c50 lineage).

Masks (width/frame only):
* GetHostPlayerName (all three registrations): exe this = the
  &sHostName frame slot vs ours' receiver chitin+0x952, and the
  CString& arg is per-side frame/slot -- [0, 0].  Scripted (no rets),
  so the ledger carries presence only: 1v1 pairing per set.
* CStringCompare: both args per-image/frame (sHostName slot + the ""
  literal) -> [0, 0]; the return IS the per-set proof (0 = self-send
  FALSE, 1 = send).
* SendSpecificMessage: this comparable (chitin+0x952); name& and buf
  masked; flags/type/subtype/dwSize UNMASKED.
* operator new: NO mask, NO inline_ok -- the dwSize arg (0x4001 in
  `huge`) is the heap-arm proof, 1v1.
* operator delete: inline_ok (exe 1-arg vs ours sized 2-arg,
  c4297c0 rule).
* ~CString: NO inline_ok -- counts are 2v2 on every set, so the
  teardown shape is comparable proof.
* ours-only CString() (exe inlines tombstone stores) and memcpy (exe
  inlines rep movs) -- inline_ok.

Layout: chitin embed +0x952, guard open +0x1032 and host +0x1033
asserted against ours' PDB per side.  Image constants asserted live,
never planted: exe [0x8abe0c] = 0x4000 (static/heap split), the packet
type/subtype bytes [0x84cf6b] = 98 / [0x84cf6c] = 99
(MSG_TYPE_BIOGRAPHY / MSG_SUBTYPE_BIOGRAPHY_CHANGE), SEND_GUARANTEED
0x200 on BOTH sides.

Expected verdicts: bail sets (`closed`/`host`/`idx-1`/`empty-host`)
EQUAL or EQUAL(state); `open`/`bio-long` EQUAL(state) (the masked id
byte plus ours' memcpy dword-ljust over-record, <=3 zero bytes past
the payload); `huge` EQUAL or EQUAL(state) (id planted 0, copy length
a dword multiple so no over-record).  No DIFF/ERROR tolerated -- a
DIFF at offsets outside the documented mask is a finding.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
IDX_REL = 0x10E0         # + CNetwork::nHostPlayerNameIndex (word slot)
NAMES_REL = 0x1088       # + CNetwork::m_psPlayerName[] base
WATCH = 35               # static-buffer watch: 5 + max static len (30)

CASE = {
    'name': 'CBaldurMessage::SendBiographyToServer',
    'short': 'SendBiographyToServer',
    'exe': 0x43A910,
    'ours': ('map', '?SendBiographyToServer@CBaldurMessage@@QAEEEVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    # mask = the kept-divergence id byte at 4+len (open: len 2 -> 6,
    # bio-long: len 30 -> 34); see docstring
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': WATCH,
               'mask': [6, 34]}],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'static': 0x8D8FE4,
        'static_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # the exe's inlined GetHostPlayerName operator= split (exe
        # only); ours calls the real out-of-line CNetwork method
        'oplit': 0x7FCD57,        # op=(LPCTSTR): sHostName = ""
        'opstr': 0x7FCD07,        # op=(const CString&): sHostName = name
        'ghpn_ours': ('map',
                      '?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z'),
        'cmp': 0x7E7A54,
        'cmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@'
                     'QAEEABVCString@@IEEPAXI@Z'),
        'new': 0x7FC95B,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: see Masks
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        # image constants (asserted, never planted)
        'staticsize': 0x8ABE0C,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        # exe-only: the packet type/subtype bytes
        'bio_const': 0x84CF6B,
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

    host = inp['hostname']
    bio = inp['bio']
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    # the planted blobs: the player-name CString m_psPlayerName[idx]
    # points at, and the szBio by-value temp -- real CStringData
    # headers (nRefs 1, len == alloc: GetBuffer pure, c43b4e0 rule)
    hostb = blk_alloc(12 + len(host))
    biob = blk_alloc(12 + len(bio))
    idblk = blk_alloc(4)
    bioptr = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('id', idblk, 4, 'val'), ('szBio', bioptr, 4, 'val')])

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('bio_const'), 1))[0] == 98
        assert struct.unpack('<B', m.uc.mem_read(a('bio_const') + 1, 1))[0] \
            == 99
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants ------------------------------------------------------------
    m.set_arg('id', 0, struct.pack('<I', inp['id']))
    m.set_arg('szBio', 0, struct.pack('<I', biob + 12))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + IDX_REL, struct.pack('<i', inp['idx']))
    m.uc.mem_write(chitin + NAMES_REL + 4 * max(inp['idx'], 0),
                   struct.pack('<I', hostb + 12))
    m.uc.mem_write(hostb + 0, struct.pack('<iii', 1, len(host), len(host)))
    m.uc.mem_write(hostb + 12, host)
    m.uc.mem_write(biob + 0, struct.pack('<iii', 1, len(bio), len(bio)))
    m.uc.mem_write(biob + 12, bio)
    # deterministic watch baseline both sides (the raw images' .data
    # bytes for STATICBUFFER need not be zero)
    m.uc.mem_write(a('static'), b'\x00' * WATCH)

    # -- stubs -------------------------------------------------------------
    # GetHostPlayerName: ONE stream name; the exe registers its inlined
    # operator= split (oplit/opstr), ours the real out-of-line call.
    # All three PLAIN scripted, args fully masked: presence-only 1v1
    # pairing, and the ret column must match -- an action-bearing exe
    # stub would record 'STACK*' where ours records 0 (hard DIFF).
    # Nothing downstream reads sHostName's bytes (cmp/SSM args masked),
    # so the skipped assign-side store is invisible.
    ghpn = {'name': 'CNetwork::GetHostPlayerName', 'kind': 'code',
            'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'arg_masks': [0, 0]}
    if side == 'orig':
        m.add_stub(dict(ghpn, addr=a('oplit')))
        m.add_stub(dict(ghpn, addr=a('opstr')))
    else:
        m.add_stub(dict(ghpn, addr=a('ghpn')))
    # self-send test: ret IS the per-set proof (0 -> FALSE, 1 -> send)
    m.add_stub({'name': 'CStringCompare', 'kind': 'code', 'addr': a('cmp'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0], 'rets': [inp['cmpret']]})
    # SSM: flags/type/subtype/dwSize compare UNMASKED (per-set proof)
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6,
                'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    # operator new: only the huge set reaches it, arg dwSize comparable
    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('new'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    # exe 1-arg delete vs ours sized delete -- inline_ok (c4297c0 rule)
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    # teardown shape: 2v2 every set, COMPARABLE (no inline_ok)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines CString() (tombstone stores) for sHostName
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


W = dict(open=1, host=0, idx=0, id=0x5A, hostname=b'HOST', bio=b'hi',
         cmpret=1)

SETS = {
    # session closed -> FALSE, no hostname op, teardown only
    'closed': dict(W, open=0, cmpret=0),
    # hosting -> FALSE (clients only), same shape as closed
    'host': dict(W, host=1, cmpret=0),
    # no host player name (idx -1): sHostName = "" through the
    # op=(LPCTSTR) arm, then the self-send test FALSEs it
    'idx-1': dict(W, idx=-1, cmpret=0),
    # empty host name: op=(const CString&) arm, self-send FALSE again
    'empty-host': dict(W, hostname=b'', cmpret=0),
    # the send: 7-byte packet {BYTE 2, pad, 'hi', id}; buf[6] = the
    # masked kept-divergence byte (exe 0x00 = LOBYTE(RET_MAGIC), ours
    # 0x5A = the real id)
    'open': dict(W),
    # dwSize 35: same packet shape with a 30-char bio; buf[34] masked
    'bio-long': dict(W, bio=b'B' * 30),
    # dwSize 0x4001 > STATICBUFFERSIZE: heap arm both sides (operator
    # new + delete, wxbuf untouched).  id planted 0 (heap IS
    # state-replayed -- see docstring) and copy length 0x3FFC is a
    # dword multiple (no ljust over-record).  The allocation-failure
    # bail is UNDRIVABLE (bump_new never NULL).
    'huge': dict(W, bio=b'H' * 0x3FFC, id=0),
}
