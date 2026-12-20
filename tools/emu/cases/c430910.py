"""0x430910 CBaldurMessage::OnObjectControlSuggest(INT nMsgFrom, BYTE* pData, DWORD dwSize).

    if (!g_pChitin->cNetwork.GetSessionOpen()) return FALSE;
                                                       (exe folds the chain to
        one byte read [chitin+0x1032] = cNetwork 0x952 + open 0x6E0; ours
        reaches the same byte through its real outlined accessors over the
        live offsets -- drift-asserted net_rel 0x952 / open 0x6E0, c430720
        pattern.  No hosting gate here, unlike ObjectControlSuggestion.)
    nObject = Find(*(PLAYER_ID*)(pData + SPEC_MSG_HEADER_LENGTH=3),
                   *(LONG*)(pData + 7), &nObject);
                                                       (0x59b300 / ours map;
        the payload pair is read off the wire UNALIGNED at +3/+7 -- the
        blob's first three bytes are junk sentinels so a wrong header
        length produces a different recorded Find arg, not a silent pass.
        Find's arg 1/2 compare fully; the recorded &out is arg-masked, see
        below.  rets/rets_writes deliver the hit's local object id.)
    if (!nObject...) return FALSE;                     (exe: test == 0; ours:
        != TRUE -- identical for the stub's {0,1} rets)
    ObjectControlRequest(nObject);                     (0x430980 / ours map,
        intercepted whole as in c430720: its arg IS the delivered local id
        and compares; its ret flows to eax but is DISCARDED by both sides)
    return TRUE;                                       (find-hit-zero drives
        the stub ret to 0 and both sides still answer 1 -- the discard is
        proven through the compared outer return)

Structure twin of the Find seam in c4f80b0 (UnmarshalMessage): exe inlines
`mov edx,[g_pBaldurChitin]; mov edx,[edx+0x1C54]; lea ecx,[edx+0x375A]`
while ours outlines CBaldurChitin::GetObjectGame (inline_ok stub ret
game_side, unused if ours' codegen inlined it) and leas the same offset.
game_side = rarray - live m_cRemoteObjectArray, so BOTH receivers land on
rarray = game+0x3800 and Find's recorded `this` compares equal; the live
PDB offset is drift-asserted against the frozen exe literal 0x375A (today
they coincide; if layout work moves ours the assert fails loudly instead
of silently desyncing the receivers).

The recorded &out is arg-masked ([None,None,None,0]): the exe reuses the
pData arg slot as its localObjectID (Ghidra's `Find(..., &param_2)` --
arg-slot reuse, with pData's last read already behind it), ours keeps a
frame local [ebp-x]; the addresses are compiler-private stack layout.
The delivered VALUE is still fully verified: rets_writes pushes it
through that pointer and the subsequent ObjectControlRequest arg compare
observes it on both sides (c430720 GetShare &ppObj precedent).

this is never read on either side (0x10 vtable-only shell, members ());
nMsgFrom/dwSize are (void)-cast dead on both sides but their raw arg
values are compared anyway.  Returns BOOL (u32): TRUE 1 / FALSE 0.
"""

import struct
from pathlib import Path

EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe frozen)
EXE_RARRAY = 0x375A        # CInfGame m_cRemoteObjectArray (exe frozen)
EXE_NET = 0x952            # CChitin cNetwork (exe frozen)
EXE_NET_OPEN = 0x6E0       # CNetwork m_bConnectionEstablished (exe frozen)
WIRE_LEN = 11              # header(3) + PLAYER_ID(4) + LONG(4)
THIS_SIZE = 0x10

CASE = {
    'name': 'CBaldurMessage::OnObjectControlSuggest',
    'short': 'CBaldurMessage::OnObjCtrlSuggest',
    'exe': 0x430910,
    'ours': ('map', '?OnObjectControlSuggest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,   # this object is never read or written
    'extra': {'chitin_orig': 0x8CF6D8,
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'chitinb_orig': 0x8CF6DC,
              'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'ocr_orig': 0x430980,
              'ocr_ours': ('map',
                           '?ObjectControlRequest@CBaldurMessage@@QAEHH@Z'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ')},
    'returns': 'u8',   # BOOLEAN: ours' MSVC leaves upper eax dirty (doc)
}


def _wire(inp):
    """SPEC_MSG_HEADER_LENGTH(3) junk + remote id pair + unread pad."""
    return (b'\xAA\xBB\xCC'
            + struct.pack('<I', inp['pid'] & 0xFFFFFFFF)
            + struct.pack('<i', inp['oid'])
            + b'\x55' * 5)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net_open = layout.our_offsets(
            pdb, 'CNetwork')['m_bConnectionEstablished'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        rarr = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        assert net_rel == EXE_NET, hex(net_rel)
        assert net_open == EXE_NET_OPEN, hex(net_open)
        assert ch_game == EXE_CHITIN_GAME, hex(ch_game)
        assert rarr == EXE_RARRAY, hex(rarr)
    else:
        net_rel, net_open = EXE_NET, EXE_NET_OPEN
        ch_game, rarr = EXE_CHITIN_GAME, EXE_RARRAY
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)              # never read (docstring)
    bmsg = blk_alloc(0x10)
    bfrom = blk_alloc(4)
    bsz = blk_alloc(4)
    chitin = blk_alloc(0x2000)               # spans open 0x1032, game 0x1C54
    game = blk_alloc(0x3900)
    rarray = game + 0x3800
    game_side = rarray - rarr
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('nFrom', bfrom, 4, 'val'),
                 ('pData', bmsg, 0x10, 'ref'),
                 ('dwSize', bsz, 4, 'val')])
    m.set_arg('nFrom', 0, struct.pack('<i', inp['mfrom']))
    m.set_arg('pData', 0, _wire(inp))
    m.set_arg('dwSize', 0, struct.pack('<I', WIRE_LEN))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, struct.pack('<I', game_side))
    m.uc.mem_write(chitin + net_rel + net_open, bytes([inp['open']]))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp['find']],
                'rets_writes': [[(2, [inp['loc']])] if inp['find'] == 1
                                else []],
                'arg_masks': [None, None, None, 0]})  # &out slot reuse (doc)
    m.add_stub({'name': 'CBaldurMessage::ObjectControlRequest',
                'kind': 'code',
                'addr': addrs['ocr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['ocr']},
                'arg_masks': [None, None]})
    if side == 'ours':
        # exe inlines the chitin->game getter; ours outlines it (c4f80b0).
        # inline_ok: unused when ours' codegen inlined it instead.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
    return m


SETS = {
    # session closed: guard bails to FALSE before any Find call
    'session-closed': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                           find=1, loc=0x4444, ocr=1, open=0),
    # Find miss: one Find event with distinct payload ids, no OCR tail
    'find-miss': dict(mfrom=0x33, pid=0x0DEAD1E5, oid=-2,
                      find=0, loc=0, ocr=1, open=1),
    # hit: OCR receives the delivered local object id, outer ret TRUE
    'find-hit': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                     find=1, loc=0x4444, ocr=1, open=1),
    # OCR's ret is discarded: stub answers 0, both sides still return TRUE
    'find-hit-zero': dict(mfrom=0x33, pid=0x2002, oid=0x3001,
                          find=1, loc=0x2222, ocr=0, open=1),
}
