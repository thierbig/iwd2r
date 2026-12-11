"""
0x4319C0 CBaldurMessage::OnSwapItemRequest -- differential case.

BOOLEAN OnSwapItemRequest(INT nMsgFrom, BYTE* pMessage, DWORD dwSize)
(thiscall, `ret 0xC` both sides; BOOLEAN -> al).

Semantics (exe-verified in /tmp/t97n/4319c0-orig.asm; ours 0x68DAA0):
- parse after the 3-byte spec header (CNetwork::SPEC_MSG_HEADER_LENGTH == 3,
  asserted live BOTH sides): source byte, remotePlayerID (dword),
  remoteObjectID (dword), slotNum (word), count (word), hasItem (byte).
- ORDER NOTE (src change in this commit): the exe resolves the remote object
  BEFORE parsing slotNum/count/hasItem -- Find call at 0x431A1D, slotNum read
  at 0x431A2E. Ours had Find after the cursor assert; reordered to match so
  the recorded call streams interleave identically. Value-neutral for
  well-formed packets (the case is the differential proof).
- Find-fail arm additionally stores errorCode=0 (dead: overwritten by -1).
- hasItem == 1 -> 12-byte zeroed stack buffer, resref copied UNCHECKED by
  (exe) inline rep movsd/movsb / (ours) memcpy through the vcruntime140 IAT
  thunk, then `new CItem(CResRef(szResRef), use1, use2, use3, wear, flags)`.
- UTIL_ASSERT_MSG(nOffset == dwSize) -- never fires in these sets (dwSize is
  the exact packet length), no stub needed.
- blocking gate: m_bInHandleBlockingMessages (OURS this+6, no layout.py
  entry -- disasm-verified; exe baldur+0x488E) == TRUE -> bResult = FALSE.
- bFromServer = low BYTE nMsgFrom == low BYTE [chitin+0x10E0] (the
  CNetwork::m_nHostPlayer embed, no map symbol -- planted).
- errorCode = -1, then switch on source: 0x47 SwapItemGround(localID, slot,
  &pItem, &errorCode, count, bFromServer); 0x67 GetCharacterPortraitNum(
  localID) == -1 -> bResult = FALSE else SwapItemPersonalInventory(portrait,
  pItem, slot, &errorCode, count, bFromServer, TRUE); 0x50 SwapItemPersonal(
  portrait, slot, &pItem, &errorCode, count, bFromServer); default FALSE.
- tail: SwapItemReply(nMsgFrom, bResult, pItem, errorCode); return TRUE.

Fixture notes / masked-arg waivers (all exe+ours disasm-verified):
- struct-size family: exe `operator new` size 0xEE vs ours 0xEC (CItem
  sizeof divergence) -- size arg masked, NO layout change (standing rule).
- slotNum/count masked in the swap arms: exe loads them with 16-bit `mov
  si/di, WORD` into registers whose upper halves hold &out (esi) / caller
  garbage (edi) and stores the FULL dword; ours movzx-es clean. Same family:
  exe's count slot low word is later OVERWRITTEN by the use2 WORD store, so
  exe's count arg = (use2<<16)|count.
- bFromServer masked: exe zeroes its home dword then byte-stores the flag;
  ours `sete BYTE` into the reused dead pMessage home (stack-address upper
  bits survive). Reply's bResult arg masked the same way (exe byte store into
  a dword home).
- portrait masked (ours pushes it with `mov di,ax`, 16-bit merge).
- &pItem / &errorCode masked (per-side stack-local addresses). Find's &out
  masked; the stub writes the scripted localID THROUGH the pointer, and the
  portrait/Ground localID args ARE compared (clean on both sides).
- Find receiver masked: game+0x375A exe vs game+0x3728 ours (divergence
  family); swap/portrait receivers COMPARED (game on both sides).
- CItem ctor: receiver compared (operator new's return on both sides, so the
  reply's pItem arg compares clean as H or 0); all 7 payload args masked
  (exe's garbage-upper len/wear/use stores + per-side CResRef temp). CResRef
  ctor fully masked (per-side temp receiver + buffer pointer).
- ours-only inline_ok stubs: GetObjectGame (exe reads [baldur+0x1C54]
  inline; ours calls the real accessor in FOUR places) + memcpy IAT
  (c431ca0 precedent).
- LIVE asserts: exe switch dispatch bytes at 0x84CF5B sorted == [0x47, 0x50,
  0x67]; SPEC_MSG_HEADER_LENGTH == 3 both sides (exe dword 0x85E670, ours map
  static). Blocking byte planted at BOTH slots (this+6 and baldur+0x488E) on
  BOTH sides so the state compare stays clean.
- 'returns': 'u8'; image [] -- no image watches, both sides copy the resref
  into their own stacks (unwatched) -> plain EQUAL expected per set.

Sets (9): ground (base), personal (src 0x50), personal-inv (src 0x67),
portrait-fail (portrait == -1 -> no swap call), miss (Find fails -> no swap),
no-item (hasItem 0 -> no new/ctor calls, reply pItem 0), blocking (gate
forces bResult FALSE after the item machinery still ran), bad-source (0x58 ->
default arm), fields (distinct tail values + mfrom == host -> bFromServer 1).
"""

import struct

EXE_SWAPREQ = 0x4319C0
EXE_G_CHITIN = 0x8CF6D8
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame
EXE_BLOCKING = 0x488E         # baldur blocking-message byte (exe)
EXE_DISPATCH = 0x84CF5B       # switch case-value bytes
CH_HOSTPLAYER = 0x10E0        # chitin CNetwork::m_nHostPlayer embed (both)

CASE = {
    'name': 'CBaldurMessage::OnSwapItemRequest',
    'short': 'swapreq',
    'exe': EXE_SWAPREQ,
    'ours': ('map', '?OnSwapItemRequest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'resrefc_orig': 0x78A990,
        'resrefc_ours': ('map', '??0CResRef@@QAE@PAE@Z'),
        'itemc_orig': 0x4E7E90,
        'itemc_ours': ('map', '??0CItem@@QAE@VCResRef@@GGGHI@Z'),
        'sig_orig': 0x5AF4E0,
        'sig_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'ground_orig': 0x5B7850,
        'ground_ours': ('map', '?SwapItemGround@CInfGame@@QAEEHFAAPAVCItem@@AAIGE@Z'),
        'pers_orig': 0x5B81C0,
        'pers_ours': ('map', '?SwapItemPersonal@CInfGame@@QAEHFFAAPAVCItem@@AAIGE@Z'),
        'inv_orig': 0x5BAD70,
        'inv_ours': ('map', '?SwapItemPersonalInventory@CInfGame@@QAEHFAAPAVCItem@@FAAIGEH@Z'),
        'reply_orig': 0x431CA0,
        'reply_ours': ('map', '?SwapItemReply@CBaldurMessage@@QAEEHEPAVCItem@@I@Z'),
        'spec_orig': 0x85E670,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'memcpyiat_ours': ('import', 'memcpy'),
    },
}

_BASE = dict(src=0x47, pid=0x11223344, oid=0x55667788, slot=2, cnt=3, has=1,
             rlen=6, resref=b'ABCDEF', use1=1, use2=2, use3=3, wear=4,
             flags=0x41424344, host=0x2A, mfrom=0x41, blocking=0, find=1,
             portrait=0x2A, swap=1)

SETS = {
    'ground':        dict(_BASE),
    'personal':      dict(_BASE, src=0x50),
    'personal-inv':  dict(_BASE, src=0x67),
    'portrait-fail': dict(_BASE, src=0x50, portrait=0xFFFFFFFF),
    'miss':          dict(_BASE, find=0),
    'no-item':       dict(_BASE, has=0),
    'blocking':      dict(_BASE, blocking=1),
    'bad-source':    dict(_BASE, src=0x58),
    'fields':        dict(_BASE, src=0x67, pid=0x778899AA, oid=0x11223344,
                          slot=6, cnt=9, rlen=8, resref=b'MYAREA01',
                          use1=0x11, use2=0x22, use3=0x33, wear=0x44,
                          mfrom=0x99, host=0x99),
}


def _packet(inp):
    d = bytes([0x11, 0x22, 0x33, inp['src']])
    d += struct.pack('<I', inp['pid'])
    d += struct.pack('<I', inp['oid'])
    d += struct.pack('<h', inp['slot']) + struct.pack('<h', inp['cnt'])
    d += bytes([inp['has']])
    if inp['has']:
        d += bytes([len(inp['resref'])]) + inp['resref']
        d += struct.pack('<HHHH', inp['use1'], inp['use2'], inp['use3'],
                         inp['wear'])
        d += struct.pack('<I', inp['flags'])
    return d


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    H = 0x120000    # operator new ret -> the CItem (reply's pItem arg)
    LID = 0x3C00    # Find's scripted *out localID

    BLK_PTR[0] = BLK_LO
    Z = blk_alloc(8)   # mapped zeroed blob BOTH CResRef-ctor stubs return
    this = blk_alloc(CASE['this_size'])
    bfrom = blk_alloc(4)
    data = _packet(inp)
    bmsg = blk_alloc(len(data))
    bsize = blk_alloc(4)
    baldur = blk_alloc(0x48A0)
    chit = blk_alloc(0x1200)
    game = blk_alloc(0x40)

    o = 'orig' if side == 'orig' else 'ours'
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('mfrom', bfrom, 4, 'val'), ('msg', bmsg, len(data), 'ref'),
                 ('size', bsize, 4, 'val')])

    m.set_arg('mfrom', 0, struct.pack('<i', inp['mfrom']))
    m.set_arg('msg', 0, data)
    m.set_arg('size', 0, struct.pack('<I', len(data)))

    # globals + game pointer (exe reads [baldur+0x1C54] inline; ours goes
    # through the stubbed GetObjectGame but the plant stays honest)
    m.uc.mem_write(addrs['chitin_' + o], struct.pack('<I', chit))
    m.uc.mem_write(addrs['baldur_' + o], struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))

    # blocking flag: ours reads this+6, exe reads baldur+0x488E -- plant BOTH
    # slots on BOTH sides so the state compare stays clean
    m.uc.mem_write(this + 6, bytes([inp['blocking']]))
    m.uc.mem_write(baldur + EXE_BLOCKING, bytes([inp['blocking']]))

    # host player byte -- both sides read it at the same embed offset
    m.uc.mem_write(chit + CH_HOSTPLAYER, bytes([inp['host']]))

    # Z must read as 8 zero bytes: ours' generated code derefs the CResRef
    # ctor's return to push the by-value temp (see stub note below)
    m.uc.mem_write(Z, b'\x00' * 8)

    # live asserts
    if side == 'orig':
        assert sorted(bytes(m.uc.mem_read(EXE_DISPATCH, 3))) == \
            [0x47, 0x50, 0x67], 'exe switch case bytes moved'
        assert bytes(m.uc.mem_read(addrs['spec_orig'], 4)) == \
            struct.pack('<I', 3), 'exe SPEC_MSG_HEADER_LENGTH moved'
    else:
        assert bytes(m.uc.mem_read(addrs['spec_ours'], 4)) == \
            struct.pack('<i', 3), 'ours SPEC_MSG_HEADER_LENGTH moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # recorded on both sides -- these ARE the semantic observables
    stub('CGameRemoteObjectArray::Find', addrs['find_' + o], 'thiscall', 3,
         12, arg_masks=[0, None, None, 0], rets=[inp['find']],
         default={'writes': [(2, [LID])], 'ret': inp['find']})
    stub('operator new', addrs['new_' + o], 'cdecl', 1, 0, arg_masks=[0],
         rets=[H], default={'ret': H})
    # ret = Z (mapped, 8 zero bytes) BOTH sides: ours reads its ctor return
    # (mov edx,[eax]; mov ecx,[eax+4] at 0x68DBBC) to push the by-value
    # CResRef; the exe constructs into the arg slot and ignores its return.
    # A dummy unmapped ret crashes ours; Z keeps the read defined and the
    # recorded rets equal. Payload dwords land in masked CItem ctor slots.
    stub('CResRef::CResRef(BYTE*)', addrs['resrefc_' + o], 'thiscall', 1, 4,
         arg_masks=[0, 0], default={'ret': Z})
    stub('CItem::CItem', addrs['itemc_' + o], 'thiscall', 7, 28,
         arg_masks=[None] + [0] * 7, default={'ret': H})
    stub('CInfGame::GetCharacterPortraitNum', addrs['sig_' + o], 'thiscall',
         1, 4, arg_masks=[None, None], rets=[inp['portrait']],
         default={'ret': inp['portrait']})
    # swap-arm ABI (call-site push counts + callee ret constants, both sides
    # disasm-verified; the MAP MANGLES LIE for ours' personal (7->6) and
    # personal-inv (8->7)):
    #   ground (ret 0x18):  localID, slotNum, &pItem, &errorCode, count, bfs
    #   personal (ret 0x18): portrait, slotNum, &pItem, &errorCode, count, bfs
    #   personal-inv (ret 0x1c): portrait, &pItem, slotNum, &errorCode, count,
    #                            bfs, TRUE(1)
    # masks follow that ABI order: slotNum masked (exe stale-upper si / ours
    # clean), count masked (exe count-home low word reused by the use2 store
    # -> (use2<<16)|count; ours clean), &pItem / &errorCode per-side stack
    # addrs, bfs masked (ours sete BYTE into the reused dead pMessage pointer
    # home -- stack-address upper bits survive; exe clean 0/1), portrait
    # masked (ours mov si,ax 16-bit merge; exe's eax is stub-clean full
    # dword). localID (ground) / portrait-vs-0xffff decision stay live.
    stub('CInfGame::SwapItemGround', addrs['ground_' + o], 'thiscall', 6, 24,
         arg_masks=[None, None, 0, 0, 0, 0, 0], rets=[inp['swap']],
         default={'ret': inp['swap']})
    stub('CInfGame::SwapItemPersonal', addrs['pers_' + o], 'thiscall', 6, 24,
         arg_masks=[None, 0, 0, 0, 0, 0, 0], rets=[inp['swap']],
         default={'ret': inp['swap']})
    stub('CInfGame::SwapItemPersonalInventory', addrs['inv_' + o], 'thiscall',
         7, 28, arg_masks=[None, 0, 0, 0, 0, 0, 0, None],
         rets=[inp['swap']], default={'ret': inp['swap']})
    stub('CBaldurMessage::SwapItemReply', addrs['reply_' + o], 'thiscall',
         4, 16, arg_masks=[None, None, 0, None, None], default={'ret': 1})

    if side == 'ours':
        # exe reads [baldur+0x1C54] inline; ours calls the real accessor
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'], 'thiscall',
             0, 0, inline_ok=True, default={'ret': game})
        # ours imports memcpy through the vcruntime140 IAT (c431ca0)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})

    return m
