# 0x43DE50 CBaldurMessage::OnCharacterUpdate(INT nMsgFrom, BYTE* pData,
# DWORD dwSize) -> BOOLEAN.
#
# exe map (iwd2.exe 0x43de50, ret 0xc):
#   0x43de51  mov eax,[0x8cf6d8] / 0x43de56 mov cl,[eax+0x1032] /
#             0x43de5c test cl,cl / 0x43de60 je 0x43df33
#             GetSessionOpen INLINED (combined chitin+cNetwork offset
#             0x952+0x6e0); bail xor al,al ret 0xc
#   0x43de66  mov esi,[0x85e670]            SPEC_MSG_HEADER_LENGTH image (=3)
#   0x43de70/0x43de73  mov eax/ecx,[esi+edi(+4)]  dwID=*(DWORD*)(pData+3),
#             nID=*(LONG*)(pData+7)
#   0x43de77/0x43de7d  mov edx,[0x8cf6dc] / mov edx,[edx+0x1c54]
#             GetObjectGame INLINED (CBaldurChitin::m_pObjectGame)
#   0x43de8e  lea ecx,[edx+0x375a]          Find receiver pGame+0x375a
#   0x43de97  call 0x59b300 CGameRemoteObjectArray::Find(dwID, nID,
#             &nObject); 0x43de9c cmp eax,1 / 0x43dea0 jne bail
#   0x43dea6  retry: 0x43deb3 mov dl,[0x851873]  THREAD_ASYNCH image (=0);
#             0x43deb9-0x43dec5 push -1 (INFINITE), &pSprite, dl, nObject
#   0x43dec6  lea ecx,[eax+0x372c]          GetDeny receiver
#             pGame+0x372c (CInfGame::m_cObjectArray, embedded)
#   0x43decc  call 0x599c70 CGameObjectArray::GetDeny(nObject, THREAD_ASYNCH,
#             &pSprite, INFINITE) -> BYTE al
#   0x43ded1  cmp al,[0x851870] (=SHARED 4) / 0x43ded7 je retry
#   0x43ded9  cmp al,[0x851871] (=DENIED 5) / 0x43dedf je retry
#   0x43dee1  cmp al,[0x85186c] (=SUCCESS 0) / 0x43dee7 jne bail (FALSE)
#   0x43deee-0x43def9  push 1 (version), pSprite, dwSize-11, pData+11
#   0x43defa  lea ecx,[eax+0x5526]          Unmarshal receiver
#             pSprite+0x5526 (CGameSprite::m_timedEffectList)
#   0x43df00  call 0x4c0e00 CGameEffectList::Unmarshal(pData+11, dwSize-11,
#             pSprite, 1)
#   0x43df16-0x43df19  push -1, [0x851873] (THREAD_ASYNCH), nObject
#   0x43df20  lea ecx,[edx+0x1c54]+0x372c   ReleaseDeny receiver pGame+0x372c
#   0x43df26  call 0x59a010 CGameObjectArray::ReleaseDeny(nObject,
#             THREAD_ASYNCH, INFINITE); 0x43df2c mov al,1 ret 0xc
#
# ours map (0x685e50, RelWithDebInfo build; src/CMessage.cpp:10214):
#   0x685e?  call GetSessionOpen -- a REAL call where the exe inlines the
#            byte read: single-side stub (inline_ok) answering the planted
#            guard value (c7a6f80 / c43dc40 precedent)
#   call GetObjectGame -- a REAL call where the exe inlines [cell+0x1c54]:
#            single-side stub returning the planted pGame block
#   Find(dwID, nID, &nObject) -> 0x59e490 via thunk, same receiver
#            pGame+0x375a; != TRUE bails FALSE (src 10227-10233)
#   GetDeny 0x59c760 / ReleaseDeny 0x59cce0 / CGameEffectList::Unmarshal
#            0x592ca0 are real calls (src 10237/10247/10252) with the same
#            arg orders; ours' retry loop is `while rc == SHARED(4) ||
#            rc == DENIED(5)` (src 10241) and `rc != SUCCESS(0)` bails
#            (src 10243) -- the exe's image-byte constants 0x851870/71/6c
#            are the same enum values, verified by the compared stub args
#            and the retry ret sequences.
#
# fixture: chitin block plants the guard byte at the asserted combined
# live offset; bchitin block plants pGame at +0x1c54; pkt is a 'ref'
# block holding the 3-byte spec header + dwID@+3 + nID@+7; Find is
# stubbed both sides (ret drives the miss branch, 'default' write
# through the masked &nObject slot); GetDeny is stubbed both sides with
# a per-set ret sequence driving the retry loop and a write through the
# masked &pSprite slot that materializes the compared Unmarshal receiver
# pSprite+0x5526 and arg2 (psprite=0x1000 is a fixture sentinel -- never
# dereferenced, the stub intercepts -- so a nonzero value proves both
# sides propagate the write-through into `pSprite + 0x5526` rather than
# reading a slot that merely holds 0); ReleaseDeny/Unmarshal stubbed both
# sides with receivers and args compared; image constants asserted, never
# planted.
import struct
from pathlib import Path

GUARD_OPEN_ORIG = 0x1032

CASE = {
    'name': 'CBaldurMessage::OnCharacterUpdate',
    'short': 'OnCharacterUpdate',
    'exe': 0x43DE50,
    'ours': ('map', '?OnCharacterUpdate@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin_orig': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'hdrlen_orig': 0x85E670,
        'hdrlen_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'gdeny_orig': 0x599C70,
        'gdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rdeny_orig': 0x59A010,
        'rdeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'unm_orig': 0x4C0E00,
        'unm_ours': ('map', '?Unmarshal@CGameEffectList@@QAEXPAEIPAVCGameSprite@@E@Z'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN_ORIG
        # exe GetDeny/ReleaseDeny receiver pGame+0x372c (0x43dec6/0x43df20):
        # ours' embedded m_cObjectArray must sit at the same offset
        assert layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0] == 0x372C
        # exe Unmarshal receiver pSprite+0x5526 (0x43defa): ours'
        # m_timedEffectList must sit at the same offset
        assert layout.our_offsets(pdb, 'CGameSprite')['m_timedEffectList'][0] == 0x5526

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    bchitin = blk_alloc(0x1D00)
    pgame = blk_alloc(0x40)
    pkt = blk_alloc(0x40)
    cell_from = blk_alloc(4)
    cell_size = blk_alloc(4)
    psprite = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('msgfrom', cell_from, 4, 'val'),
        ('pdata', pkt, 0x40, 'ref'),
        ('dwsize', cell_size, 4, 'val'),
    ])

    # packet: 3-byte spec header, dwID at +3, nID at +7 (exe 0x43de70/
    # 0x43de73); Unmarshal reads pData+11 for dwSize-11 bytes (stubbed),
    # so dwSize must cover the 11-byte fixed part
    m.set_arg('pdata', 0, b'\x01\x02\x03')
    m.set_arg('pdata', 3, struct.pack('<I', inp['dwid'] & 0xFFFFFFFF))
    m.set_arg('pdata', 7, struct.pack('<i', inp['nid']))
    m.set_arg('msgfrom', 0, struct.pack('<i', inp['msgfrom']))
    m.set_arg('dwsize', 0, struct.pack('<I', inp['dwsize']))

    # globals: chitin cell + guard byte (exe inline 0x43de56, ours via the
    # GetSessionOpen stub), baldur-chitin cell + pGame at +0x1c54 (exe
    # inline 0x43de7d, ours via the GetObjectGame stub)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbchitin_' + side], struct.pack('<I', bchitin))
    m.uc.mem_write(bchitin + 0x1C54, struct.pack('<I', pgame))
    m.uc.mem_write(chitin + GUARD_OPEN_ORIG, bytes([inp['conn']]))

    # image constants both sides read (never planted)
    assert m.uc.mem_read(addrs['hdrlen_' + side], 4) == struct.pack('<i', 3)
    if side == 'orig':
        # exe enum bytes the retry/bail logic compares against
        # (0x43ded1/0x43ded9/0x43dee1, THREAD_ASYNCH at 0x43deb3):
        # SUCCESS=0, SHARED=4, DENIED=5, THREAD_ASYNCH=0.  Ours' values
        # are pinned live by the stub ret sequences (retry-shared/
        # retry-denied/deny-fail call counts) and the byte-masked
        # compared arg1.
        assert m.uc.mem_read(0x85186C, 1) == b'\x00'
        assert m.uc.mem_read(0x851870, 1) == b'\x04'
        assert m.uc.mem_read(0x851871, 1) == b'\x05'
        assert m.uc.mem_read(0x851873, 1) == b'\x00'

    for spec in (
        # CGameRemoteObjectArray::Find(dwID, nID, &nObject) on pGame+0x375a
        # (exe 0x43de97, ours via thunk): dwID/nID are the packet payload
        # (compared); &nObject is a caller local (masked) that the stub
        # fills through the pointer so GetDeny's compared nObject arg and
        # ReleaseDeny's arg0 read real bytes.  ret drives the branch: !=
        # TRUE (0x43de9c / src 10231) bails FALSE.
        {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
         'addr': addrs['find_' + side], 'conv': 'thiscall', 'nargs': 3,
         'pop': 12, 'arg_masks': [None, None, None, 0],
         'rets': [inp['found']],
         'default': {'writes': [(2, [inp['nobject'] & 0xFFFFFFFF])]}},
        # CGameObjectArray::GetDeny(nObject, THREAD_ASYNCH, &pSprite,
        # INFINITE) on pGame+0x372c (exe 0x43decc, ours src 10237): all
        # args compared except the masked &pSprite caller local, filled by
        # the stub write so Unmarshal's receiver pSprite+0x5526 and arg2
        # read real bytes.  The per-set ret sequence drives the retry
        # loop: SHARED(4)/DENIED(5) retry (exe 0x43ded7/0x43dedf, ours
        # src 10241), SUCCESS(0) proceeds, anything else bails FALSE.
        {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
         'addr': addrs['gdeny_' + side], 'conv': 'thiscall', 'nargs': 4,
         'pop': 16,
         # threadNum is a BYTE param: ours' codegen loads it with
         # `mov cl, [const]` into an ECX that still holds the pGame
         # pointer (0x685eb3/0x685ebf), so the ABI-legal upper bits are
         # compared away at the byte; &pSprite (caller local) is masked.
         'arg_masks': [None, None, 0xFF, 0, None],
         'rets': list(inp['denyseq']),
         'default': {'ret': inp['denyseq'][-1],
                     'writes': [(2, [inp['psprite']])]}},
        # CGameEffectList::Unmarshal(pData+11, dwSize-11, pSprite, 1) on
        # pSprite+0x5526 (exe 0x43df00, ours src 10247): receiver and all
        # four args compared (pData+11 and dwSize-11 are both derived from
        # the planted packet/dwSize; version 1 is the exe push at
        # 0x43def1).  void return.
        {'name': 'CGameEffectList::Unmarshal', 'kind': 'code',
         'addr': addrs['unm_' + side], 'conv': 'thiscall', 'nargs': 4,
         'pop': 16, 'arg_masks': [None, None, None, None, None],
         'default': {'ret': 0}},
        # CGameObjectArray::ReleaseDeny(nObject, THREAD_ASYNCH, INFINITE)
        # on pGame+0x372c (exe 0x43df26, ours src 10252): all args
        # compared; nObject is the Find write-through value again.
        {'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
         'addr': addrs['rdeny_' + side], 'conv': 'thiscall', 'nargs': 3,
         'pop': 12, 'arg_masks': [None, None, 0xFF, None],
         'default': {'ret': 0}},
    ):
        m.add_stub(spec)

    if side == 'ours':
        # ours: GetSessionOpen and GetObjectGame are real calls where the
        # exe inlines the byte/pointer read (c43dc40 precedent): stubs
        # answer the planted guard value / planted pGame so both sides
        # branch on the same bytes.
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['conn']}, 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': pgame}, 'inline_ok': True})
    return m


BASE = dict(conn=1, found=1, dwid=0x3A2, nid=5, nobject=7, msgfrom=3,
            dwsize=0x1B, psprite=0x1000, denyseq=[0])
SETS = {
    # base: session open, Find TRUE, GetDeny SUCCESS -> Unmarshal +
    # ReleaseDeny, TRUE
    'hit': dict(BASE),
    # GetDeny SHARED(4) first: both sides retry (exe cmp al,[0x851870] je
    # 0x43dea6, ours src 10241) -> 2 GetDeny calls then Unmarshal
    'retry-shared': dict(BASE, denyseq=[4, 0]),
    # GetDeny DENIED(5) first: the second retry arm (exe cmp
    # al,[0x851871] je 0x43dea6)
    'retry-denied': dict(BASE, denyseq=[5, 0]),
    # GetDeny returns neither SHARED/DENIED nor SUCCESS: bail FALSE with
    # no Unmarshal/ReleaseDeny (exe 0x43dee7 jne 0x43df33, ours src 10243)
    'deny-fail': dict(BASE, denyseq=[7]),
    # Find != TRUE -> FALSE with no GetDeny (ret-flip on Find 0x43de9c /
    # src 10231)
    'miss': dict(BASE, found=0),
    # closed session -> FALSE before any payload read (ret-flip on the
    # inlined guard 0x43de60 / stub ret)
    'closed': dict(BASE, conn=0),
    # wider dwSize: Unmarshal's compared length arg is dwSize-11 both
    # sides (exe 0x43def4 sub edx,esi, ours src 10248)
    'dwsize-wide': dict(BASE, dwsize=0x2B),
}
