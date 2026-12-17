"""0x43D520 CBaldurMessage::OnSettingsNightmareMode(INT nMsgFrom, BYTE* pByteMessage, DWORD dwSize).

Differential emu case: session/hosting gates, host-player-id (-1->0)
map, sender-location match gate, nightmare byte store.

Waivers (exe vs ours, all compared through state/args unless noted):
1. Gates: exe inlines BYTE tests [chitin+0x1032] (open, 0x43d525) and
   [+0x1033]==1 (hosting, 0x43d52f); ours calls real GetSessionOpen /
   GetSessionHosting (unstubbed, pure - verified lea/mov/cmp bodies)
   on CNetwork at CChitin+0x952: 0x952+0x6E0=0x1032, 0x952+0x6E1=0x1033
   - the SAME planted gate bytes, one chitin blob. Both sides fail only
   on hosting==1.
2. Static slots: exe g_pChitin 0x8CF6D8 / g_pBaldurChitin 0x8CF6DC,
   ours map-resolved - both planted with the same deterministic chitin
   block. pgame: exe derefs [gbc+0x1c54] inline (0x43d577); ours via
   real GetObjectGame (mov eax,[ecx+0x1c54]) - same slot, one plant.
3. Host id map: exe inlines m_nHostPlayer(-1)->0 then m_pPlayerID[id]
   (0x43d53e..0x43d554); ours calls real GetHostPlayerID (unstubbed;
   body 0x6ae5c0 mov eax,[ecx+0x78e] / cmp -1 / mov eax,[ecx+eax*4+
   0x74e] / xor eax,eax - identical shape). The mapped id is the
   compared observable (stub arg0); offsets live-PDB-asserted
   (0x78e/0x74e, matching the exe).
4. FindPlayerLocationByID STUBBED on both sides (exe 0x7a7320 thiscall
   ret 8, verified prologue/ret; ours map ?FindPlayerLocationByID@
   CNetwork@@QAEHIE@Z): args playerID (full) and bInvisible (low BYTE)
   compared; stub 'this' (net on both sides) masked. Scripted rets
   drive the match/mismatch arms.
5. SPEC_MSG_HEADER_LENGTH: compile-time 3 in both images - exe .rdata
   0x85E670 = 03 00 00 00, ours ?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB
   .rdata = 03 00 00 00; watched as an image lane (transcription drift
   is loud). Load: exe mov edx,ds:0x85e670 + mov al,[edx+ecx*1]
   (0x43d562/0x43d56e); ours mov eax,ds:<static> + movzx esi,BYTE
   [eax+ecx*1] (0x68d403/0x68d408) - the same zero-extended byte load
   of pByteMessage[3].
6. Store target drift: exe pgame+0x44AC (0x43d57d; m_cOptions exe
   0x43EA + 0xC2) vs ours pgame+0x43c4+0xC4 (m_cOptions/m_nNightmareMode
   live-PDB-asserted; ours' CGameOptions.h comment 00C2 is stale) =
   0x4488. Bridged by planting the pgame POINTER per side into the
   heap region, orig +0x24 (0x44ac-0x4488): both 4-byte stores land at
   the same heap offset (0x54d0) with the same zero-extended byte
   value - compared twice (write-seq AND heap state replay). No
   field_map: the this block is never written by either side.
7. Returns: exe mov eax,1 / xor eax,eax (0x43d583/0x43d58b); ours mov
   al,1 / xor al,al with garbage upper EAX (0x68d424 - options-pointer
   residue) - returns 'u8' compares AL only.
8. dwSize (arg3) and this are untouched by both sides (exe reads only
   [esp+0x4]/[esp+0x8] and overwrites eax at entry 0x43d520; ours
   reads [ebp+0x8]/[ebp+0xc]); harness pushes three dword args, ret
   0xc pops 12 both sides.
9. ours' GetSessionOpen/GetSessionHosting/GetHostPlayerID/GetObjectGame/
   GetOptions run real and unstubbed (all pure) - real calls are never
   recorded into calls_eq.
10. Plants (static slots, gate bytes, pgame pointers, host id state,
    message bytes) happen after Machine construction - runtime-visible
    only, not in the state baseline; symmetric on both sides.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CBaldurMessage::OnSettingsNightmareMode',
    'short': 'OnSettingsNightmareMode',
    'exe': 0x43D520,
    'ours': ('map', '?OnSettingsNightmareMode@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [
        {'name': 'specmsg', 'orig': 0x85E670,
         'ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'), 'size': 4},
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fpli': 0x7A7320,
        'fpli_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, Machine, blk_alloc
    import layout

    BLK_PTR[0] = BLK_LO
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    nblk = blk_alloc(4)
    mblk = blk_alloc(8)
    dblk = blk_alloc(4)

    host_off = 0x78e
    pid_off = 0x74e
    store_off = 0x44ac
    pgame_shift = 0x20
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        host_off = net['m_nHostPlayer'][0]
        assert host_off == 0x78e, hex(host_off)
        pid_off = net['m_pPlayerID'][0]
        assert pid_off == 0x74e, hex(pid_off)
        assert net['m_pbPlayerVisible'][0] == 0x766
        oinf_rel = layout.our_offsets(pdb, 'CInfGame')['m_cOptions'][0]
        assert oinf_rel == 0x43c8, hex(oinf_rel)
        nm_rel = layout.our_offsets(pdb, 'CGameOptions')['m_nNightmareMode'][0]
        assert nm_rel == 0xc4, hex(nm_rel)
        store_off = oinf_rel + nm_rel
        assert 0x44ac - store_off == pgame_shift, hex(0x44ac - store_off)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [
        ('nMsgFrom', nblk, 4, 'val'),
        ('pByteMessage', mblk, 8, 'ref'),
        ('dwSize', dblk, 4, 'val'),
    ])
    m.set_arg('nMsgFrom', 0, struct.pack('<I', inp['nmsg'] & 0xffffffff))
    m.set_arg('pByteMessage', 0,
              bytes([0x11, 0x22, 0x33, inp['byte'] & 0xff, 0, 0, 0, 0]))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['size']))

    # static slots -> same chitin block (waiver 2)
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbc'), struct.pack('<I', chitin))
    # gates: exe [chitin+0x1032/33]; ours net@chitin+0x952 + 0x6E0/0x6E1
    m.uc.mem_write(chitin + 0x1032, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + 0x1033, struct.pack('<B', inp['hosting']))
    # pgame pointers in the heap region, orig shifted -0x24 so the
    # drifted store targets (exe +0x44ac / ours +0x4488) converge
    # (waiver 6): base_orig + 0x44ac == base_ours + 0x4488
    pgame = HEAP_LO + 0x1000 - (pgame_shift if side == 'orig' else 0)
    m.uc.mem_write(chitin + 0x1c54, struct.pack('<I', pgame))
    # host id map state (waiver 3)
    m.uc.mem_write(chitin + 0x952 + host_off, struct.pack('<i', inp['nhost']))
    for i, pid in enumerate(inp['ids']):
        m.uc.mem_write(chitin + 0x952 + pid_off + 4 * i,
                       struct.pack('<I', pid))

    m.add_stub({'name': 'FindPlayerLocationByID', 'kind': 'code',
                'addr': a('fpli'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, 0xFF], 'default': {'ret': 0},
                'rets': list(inp['fp'])})
    return m


W = dict(open=0, hosting=0, nhost=-1, ids=[0x41, 0x52, 0x63, 0x74, 0x85, 0x96],
         nmsg=0, byte=0x37, fp=[0], size=8)

SETS = {
    'closed': W,
    'hosting': dict(W, open=1, hosting=1),
    'mismatch': dict(W, open=1, hosting=0, nhost=1, fp=[2], nmsg=5),
    'match0': dict(W, open=1, hosting=0),
    'host-id': dict(W, open=1, hosting=0, nhost=1, fp=[2], nmsg=2, byte=1),
    'host-neg': dict(W, open=1, hosting=0, fp=[-1], nmsg=-1, byte=0),
    'byte-ff': dict(W, open=1, hosting=0, nhost=0, fp=[2], nmsg=2, byte=0xff),
}
