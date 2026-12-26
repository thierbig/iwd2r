"""0x436B60 CBaldurMessage::OnMovieAnnounce(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The host->client movie-play handler (survey 126 lineage; ours
src/CMessage.cpp:6711, evidence docs/evidence/436B60.md).  The resref
wire-copy receiver of 0x4361D0 (c4361d0) with a shorter tail -- the
copied resref goes straight to CScreenWorld::ReadyMovie(resRef, TRUE):

    CLIENT guards ([g_pChitin]+0x1032 != 0 AND +0x1033 != 1) -- either
        fails -> FALSE (hosting arm is the inverse of the host-side
        senders); exe inlines both byte tests, ours calls its real
        out-of-line accessors -- ours-only inline_ok stubs scripted
        from the SAME planted bytes (c436d40 pattern).
    len = pData[3] (hardcoded index both sides -- ours literal, exe
        byte load at 0x436bc5; the SPEC_MSG_HEADER_LENGTH dword
        [0x85E670] is asserted == 3 as context, c4361d0 rule).
    wireBuf: exe 9-byte stack region zeroed then UNBOUNDED
        rep movsd/movsb from pData+4 -- len >= 9 smashes the frame,
        UB, undriven; ours 8-byte zero-init + the P4-10 bounded
        memcpy clamp, inert for every driven len <= 8 (c4361d0 rule).
    CResRef ctor over the wire bytes runs REAL on both sides (waived
        callee 0x78a9d0; ours' ctor + helper + MakeUpper loop are
        bounded stack traffic, deterministic for len <= 8; only
        MakeUpper's NUL-exit memset goes through ours' vcruntime140
        IAT -- 'fill' not 'copy' -- and len == 8 exits via pop esi/ret
        skipping it, c4361d0 lesson).
    ReadyMovie(&resRef, 1) on g_pBaldurChitin->m_pEngineWorld --
        stubbed both sides under the same name: receiver = the world
        blob (exe reads [baldur+0x1C88]; ours reads its OWN
        m_pEngineWorld offset, planted per side -- behavior compares
        on the blob, addresses may legitimately differ, c4352a0
        rule), bPlay == 1 compared, &CResRef masked (per-side stack
        local holding the same wire bytes; the ctor fidelity was
        observed directly by the real runs).
    return TRUE (bails FALSE).  nMsgFrom/dwSize never read either
        side ((void) casts ours; exe never touches them).

No CString anywhere on this path -- no CString machinery stubs, no
watched lanes (nothing in the image is written).

Plants (c436d40 pattern): g_pChitin AND g_pBaldurChitin -> the same
chitin blob (0x2000); session bytes at 0x1032 (same offset both sides,
asserted live) and the world pointer per side at each side's own
m_pEngineWorld offset (exe literal 0x1C88, ours from the PDB).  pData
blob 0x10: [3] = len, [4 .. 4+len) = the resref chars, zero elsewhere;
len <= 8 in every set.

Expected verdict EQUAL on every set: neither side writes a compared
lane (all copies land on the dropped stack lane, ReadyMovie stubbed
to ret-only), the recorded stream is [ReadyMovie] (empty for the two
bails) and the u8 return matches.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld (exe)
EXE_LEN_IDX = 0x85E670           # image dword: the pData index of the len byte
EXE_READY = 0x68E6E0             # CScreenWorld::ReadyMovie

CASE = {
    'name': 'CBaldurMessage::OnMovieAnnounce',
    'short': 'movie announce: client guards, wire resref copy, ReadyMovie',
    'exe': 0x436B60,
    'ours': ('map', '?OnMovieAnnounce@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'image': [],
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ready_orig': EXE_READY,
        'ready_ours': ('map', '?ReadyMovie@CScreenWorld@@QAEEABVCResRef@@E@Z'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'memsetiat_ours': ('import', 'memset'),
        # image constants (asserted, never planted)
        'lenidx': EXE_LEN_IDX,
    },
}

W = dict(session=1, host=0, resref='AR1000', nmsg=2)
SETS = {
    'reveal':         dict(W),                    # len 6, full happy path
    'reveal-8':       dict(W, resref='MAXRESRF'), # len 8, the clamp boundary
    'reveal-0':       dict(W, resref=''),         # len 0, empty wire name
    'session-closed': dict(W, session=0),         # first guard -> FALSE
    'not-host-gate':  dict(W, host=1),            # second guard -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    resref = inp['resref'].encode('ascii')
    assert len(resref) <= 8                # len >= 9 is the exe UB, undriven

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032/0x1033 and the world ptr
    world = blk_alloc(0x300)
    pdata = blk_alloc(0x10)      # [3] = len, [4..] = resref chars
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pData', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', inp['nmsg']))
    m.set_arg('dwSize', 0, pack('<I', 0x10))     # never read by either side

    # ours-side offsets, read live (never literal): session bytes must sit
    # at the exe's 0x1032/0x1033; the world pointer sits at each side's own
    # m_pEngineWorld offset
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        world_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
    else:
        world_off = EXE_CH_WORLD

    # plants
    m.set_arg('pData', 0, pack('<I', pdata))
    m.uc.mem_write(pdata + 3, bytes([len(resref)]))
    m.uc.mem_write(pdata + 4, resref.ljust(8, b'\0'))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + world_off, pack('<I', world))
    if side == 'orig':
        assert m.uc.mem_read(EXE_LEN_IDX, 4) == pack('<I', 3)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (byte
        # tests at 0x436b65/0x436b6e, rep movsd/movsb copy, zero-stores).
        # c436d40 pattern: scripted rets come from the SAME planted bytes
        # that drive the exe's inline tests.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        # ours' memcpy/memset go through the vcruntime140 IAT (call ->
        # jmp [slot]); the exe inlines rep movsd/movsb and zero-stores
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy', 'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill', 'inline_ok': True})
        # (ours' CResRef ctor runs REAL, like the exe's 0x78a9d0)

    # THE recorded call -- identical name both sides:
    # ReadyMovie(&resRef, 1) on the world blob
    stub('CScreenWorld::ReadyMovie', addrs['ready_' + side], 'thiscall',
         2, 8, arg_masks=[None, 0, None],   # &CResRef per-side frame
         default={'ret': 1})
    return m
