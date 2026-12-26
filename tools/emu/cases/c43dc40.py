# 0x43DC40 CBaldurMessage::OnDemandCharacterUpdate(INT nMsgFrom, BYTE*
# pData, DWORD dwSize) -> BOOLEAN.
#
# exe map (iwd2.exe 0x43dc40, ret 0xc):
#   0x43dc56  mov eax,[0x8cf6d8] / 0x43dc5b mov al,[eax+0x1032] /
#             0x43dc61 test al,al / 0x43dc66 je 0x43dd04
#             GetSessionOpen INLINED (combined chitin+cNetwork offset
#             0x952+0x6e0); bail xor al,al ret 0xc
#   0x43dc6c  mov eax,[0x85e670]            SPEC_MSG_HEADER_LENGTH image (=3)
#   0x43dc75/0x43dc78  mov edx/eax,[eax+ecx(+4)]  dwID=*(DWORD*)(pData+3),
#             nID=*(LONG*)(pData+7)
#   0x43dc7c/0x43dc82  mov ecx,[0x8cf6dc] / mov ecx,[ecx+0x1c54]
#             GetObjectGame INLINED (CBaldurChitin::m_pObjectGame)
#   0x43dc96  call 0x59b300 CGameRemoteObjectArray::Find(dwID, nID,
#             &nObject) on pGame+0x375a; 0x43dc9b cmp eax,1 / jne bail
#   0x43dca1  mov edx,[0x8c1758]            empty CString static ->
#             sPlayerName ctor INLINED (no exe ctor call)
#   0x43dcc9  call 0x7a7240 CNetwork::GetPlayerName(nMsgFrom, &sPlayerName)
#             on [chitin+0x952] (void)
#   0x43dcda  call 0x43dd20 SendCharacterUpdate(&sPlayerName, nObject) on
#             this; 0x43dceb call 0x7fcc1a CString_Destruct; 0x43dcf0 mov
#             al,1 ret 0xc.  Bail paths skip ctor AND dtor (exe builds
#             sPlayerName only after Find succeeds).
#
# ours map (0x686890, RelWithDebInfo build):
#   0x6868c2  mov ecx,[0xecc280] / 0x6868cf lea ecx,[ecx+0x952] /
#             0x6868d5 call 0x40eeb7 GetSessionOpen -- a REAL call where
#             the exe inlines the byte read: single-side stub (inline_ok)
#             answering the planted guard value (c7a6f80 precedent)
#   0x6868de  mov ecx,[0xecc284] / 0x6868e4 call GetObjectGame -- a REAL
#             call where the exe inlines [cell+0x1c54]: single-side stub
#             returning the planted pGame block
#   0x6868e9  mov edx,[0xc63488]            SPEC_MSG_HEADER_LENGTH image (=3)
#   0x6868f2-0x686900  push &nObject / nID / dwID -> Find(dwID, nID,
#             &nObject) 0x41adbb -> 0x59e490, same receiver pGame+0x375a
#   0x686908  cmp eax,1 / jne 0x686937      same bail
#   0x6868bd  call 0x416176 CString() -- ours default-constructs
#             sPlayerName BEFORE the guards (exe inlines the empty static
#             after Find); single-side inline_ok stub
#   0x686920  call GetPlayerName 0x419335 -> 0x6ad6d0 -- same receiver,
#             same arg order (nMsgFrom, &sPlayerName)
#   0x68692e  call SendCharacterUpdate 0x4139f3 -> 0x69aa60, receiver
#             this (normalized), args (&sPlayerName, nObject); nObject is
#             read from [ebp-0x14], which the Find stub filled through the
#             caller-local pointer both sides
#   0x68693c  call dtor 0x420266 -> 0x900a90 -- shared epilogue, ours
#             destructs on every path (exe only on the hit path); dtors
#             stubbed no-op inline_ok both sides, traffic never compared
#   0x686941  mov al,bl ret 0xc; bail xor bl,bl -> al=0
#
# fixture: chitin block plants the guard byte at the asserted combined
# live offset (exe reads it inline at 0x43dc5b); bchitin block plants
# pGame at +0x1c54 for the exe's inlined GetObjectGame (ours' stub
# answers the same block); pkt is a 'ref' block holding the 3-byte spec
# header + dwID@+3 + nID@+7; Find is stubbed both sides with its ret
# driving the miss/hit branch and a 'default' write through the masked
# &nObject slot; GetPlayerName/SendCharacterUpdate stubbed both sides
# with receivers/args compared; image constants asserted, never planted.
import struct
from pathlib import Path

GUARD_OPEN_ORIG = 0x1032

CASE = {
    'name': 'CBaldurMessage::OnDemandCharacterUpdate',
    'short': 'OnDemandCharacterUpdate',
    'exe': 0x43DC40,
    'ours': ('map', '?OnDemandCharacterUpdate@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'gpn_orig': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'scu_orig': 0x43DD20,
        'scu_ours': ('map', '?SendCharacterUpdate@CBaldurMessage@@QAEEABVCString@@H@Z'),
        'destruct_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),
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

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    bchitin = blk_alloc(0x1D00)
    pgame = blk_alloc(0x40)
    pkt = blk_alloc(0x40)
    cell_from = blk_alloc(4)
    cell_size = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('msgfrom', cell_from, 4, 'val'),
        ('pdata', pkt, 0x40, 'ref'),
        ('dwsize', cell_size, 4, 'val'),
    ])

    # packet: 3-byte spec header, dwID at +3, nID at +7 (exe 0x43dc75/
    # 0x43dc78, ours 0x6868f9/0x6868fc/0x686900)
    m.set_arg('pdata', 0, b'\x01\x02\x03')
    m.set_arg('pdata', 3, struct.pack('<I', inp['dwid'] & 0xFFFFFFFF))
    m.set_arg('pdata', 7, struct.pack('<i', inp['nid']))
    m.set_arg('msgfrom', 0, struct.pack('<i', inp['msgfrom']))
    m.set_arg('dwsize', 0, struct.pack('<I', inp['dwsize']))

    # globals: chitin cell + guard byte (exe inline 0x43dc5b, ours via the
    # GetSessionOpen stub), baldur-chitin cell + pGame at +0x1c54 (exe
    # inline 0x43dc82, ours via the GetObjectGame stub)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbchitin_' + side], struct.pack('<I', bchitin))
    m.uc.mem_write(bchitin + 0x1C54, struct.pack('<I', pgame))
    m.uc.mem_write(chitin + GUARD_OPEN_ORIG, bytes([inp['conn']]))

    # image constants both sides read (never planted)
    assert m.uc.mem_read(addrs['hdrlen_' + side], 4) == struct.pack('<i', 3)

    for spec in (
        # CGameRemoteObjectArray::Find(dwID, nID, &nObject) on pGame+0x375a
        # (exe 0x43dc96, ours 0x686903): receiver is the same planted block
        # chain both sides (compared); dwID/nID are the packet payload
        # (compared); &nObject is a caller local (masked) that the stub
        # fills through the pointer so SendCharacterUpdate's compared
        # nObject arg reads real bytes.  ret drives the branch: != TRUE
        # (0x43dc9b / 0x686908) bails FALSE.
        {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
         'addr': addrs['find_' + side], 'conv': 'thiscall', 'nargs': 3,
         'pop': 12, 'arg_masks': [None, None, None, 0],
         'rets': [inp['found']],
         'default': {'writes': [(2, [inp['nobject'] & 0xFFFFFFFF])]}},
        # CNetwork::GetPlayerName(nMsgFrom, &sPlayerName) on
        # [chitin+0x952] (exe 0x43dcc9, ours 0x686920): receiver is the
        # same block both sides (compared); nMsgFrom compared;
        # &sPlayerName is a caller local (masked).  void return.
        {'name': 'CNetwork::GetPlayerName', 'kind': 'code',
         'addr': addrs['gpn_' + side], 'conv': 'thiscall', 'nargs': 2,
         'pop': 8, 'arg_masks': [None, None, 0],
         'default': {'ret': 0}},
        # CBaldurMessage::SendCharacterUpdate(&sPlayerName, nObject) on
        # this (exe 0x43dcda, ours 0x68692e): receiver is the main this
        # (normalized, compared); &sPlayerName is a caller local (masked);
        # nObject compared -- this is the arg the Find write feeds.
        {'name': 'CBaldurMessage::SendCharacterUpdate', 'kind': 'code',
         'addr': addrs['scu_' + side], 'conv': 'thiscall', 'nargs': 2,
         'pop': 8, 'arg_masks': [None, 0, None],
         'default': {'ret': 0}},
    ):
        m.add_stub(spec)

    if side == 'orig':
        # exe CString traffic: ctor is inlined (empty static 0x43dca1, no
        # call); destruct 0x43dceb runs only on the hit path.  No-op stub
        # (inline_ok) -- ours' ctor/dtor traffic asymmetry (ours
        # constructs before the guards) is never compared.
        m.add_stub({'name': 'CString::destruct', 'kind': 'code',
                    'addr': addrs['destruct_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        # ours: CString() ctor 0x416176 and dtor 0x420266 are real calls
        # (exe inlines both) -- single-side no-op stubs (inline_ok,
        # c7a6f80 precedent).  GetSessionOpen 0x40eeb7 and GetObjectGame
        # 0x40c8c9 are real calls where the exe inlines the byte/pointer
        # read: stubs answer the planted guard value / planted pGame so
        # both sides branch on the same bytes.
        m.add_stub({'name': 'CString::ctor', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::dtor', 'kind': 'code',
                    'addr': addrs['dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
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
            dwsize=0xB)
SETS = {
    # base: session open, Find TRUE -> GetPlayerName + SendCharacterUpdate
    # + dtor, TRUE
    'hit': dict(BASE),
    # Find != TRUE -> FALSE with no GetPlayerName/SendCharacterUpdate
    # (ret-flip on Find at 0x43dc9b / 0x686908)
    'miss': dict(BASE, found=0),
    # closed session -> FALSE before any payload read (ret-flip on the
    # inlined guard 0x43dc66 / stub ret)
    'closed': dict(BASE, conn=0),
    # negative nID: both sides read *(LONG*)(pData+7) and pass it as the
    # compared Find arg1 (exe mov eax,[eax+ecx+4] 0x43dc78, ours push
    # [edx+eax+4] 0x6868fc)
    'nid-neg': dict(BASE, nid=-3),
    # dwSize is never read by either side (exe pops it with ret 0xc)
    'dwsize-ignored': dict(BASE, dwsize=0),
}
