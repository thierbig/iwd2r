"""Case 0x7A84F0 -- CNetwork::SendSpecificMessage(sPlayerName, dwFlags, type,
subtype, lpData, nDataSize).

Single-player contract first (ADR 0002: the game only ever creates the null
service provider): exe 0x7a84f3 loads m_nServiceProvider (this+0x1C) and
returns TRUE at once when it is SERV_PROV_NULL (0x7a8502 mov al,1 /
0x7a850b ret 0x18) -- no buffer touch, no call.  The deep body only runs with
a non-null provider, so the sets plant provider=1 there.

Deep shape (exe listing /tmp/t112/7a84f0.txt):
- RAW precedence: 0x7a8516 `test bh,4` (SEND_RAW 0x400) jumps past the
  compress gate to the raw arm at 0x7a85f1.
- Compress gate (fixed finding): dwFlags without SEND_RAW and
  dwSize = nDataSize + SPEC_MSG_HEADER_LENGTH >= MINIMAL_PACKET_SIZE
  (0x7a8526 `lea eax,[edi+3]`, 0x7a852f `cmp eax,0x80`, 0x7a8534 `jb` raw).
  Ours read plain nDataSize before the fix (nDataSize 125..127 window).
- Compress arm: dwSize += 16 (0x7a853a `lea eax,[edi+0x13]`), dynamic new[]
  when > 0x8000, header 0xFF/type/subtype at +0/+1/+2, CUtil::Compress into
  +7 level 7 (call 0x7a8595 -> 0x780AD0), big-endian nDataSize at +3..+6
  (0x7a85d9), tail SendMessage_(name, flags|RAW|GUARANTEED, buf, dwSize+7)
  via jmp 0x7a86a8.
- Raw arm: dwSize = nDataSize + 3 (0x7a85f1 with eax still edi+3), dynamic
  new[] + DYNAMIC_MESSAGE_SIZE store (0x7a8602) when > 0x8000, same header,
  memcpy payload to +3 (0x7a868e `lea edi,[ebp+3]`, skipped wholly when
  nDataSize == 0 at 0x7a8674 `test edi,edi`), same SendMessage_ tail.
- SendMessage_ (0x7A8250) runs REAL on both sides (in-image internal call):
  SEND_ALL_PLAYERS (0x100) skips the name lookup, its own compress gate sees
  the passed size, and the m_lpDirectPlay == NULL tail returns FALSE -- which
  SendSpecificMessage propagates as its return.

Stub contract (same NAME per side so streams compare):
- CUtil_Compress RECORDED both sides (exe 0x780AD0 cdecl / ours
  ?Compress@CUtil@@SAHPAEPAIPBEIH@Z), nargs 5, callee pops nothing (caller
  `add esp,0x14`), returns 0 (Z_OK), writes nothing -- so dwSize keeps the
  caller's capacity value on both sides and the SendMessage_ size argument,
  buffer bytes and call ORDER stay comparable without dragging zlib in.
  The compress GATE itself stays live and is exactly what the boundary sets
  pin; only the zlib transform is abstracted.
- Nothing else is stubbed: FindPlayerIDByName is never reached
  (SEND_ALL_PLAYERS in every deep set), operator_new/delete only in the
  >0x8000 arms which these sets do not drive.

Plants: provider via class_layout member offsets on both sides (no pinned
ours offset); sPlayerName is a zeroed 4-byte ref block (never dereffed --
ALL_PLAYERS skips the lookup, the sp set returns before it); lpData is a
zeroed 0x20 ref block for the memcpy sets and a val block held at 0 for the
zero-size edge (exe `test edi,edi` skips the copy, so a NULL lpData is safe;
the lpData==NULL&&nDataSize!=0 assert-fallthrough arm is NOT driven).

Watch: CNetwork::STATIC_MESSAGE_BUFFER, exe 0x8FB9D4 / ours by PDB symbol,
0x10 bytes -- covers the 3-byte header, the BE size at +3 and
SendMessage_'s compress-branch scratch at +4; both are zero-init BSS.

SETS: sp-null early-out; raw-arm small / zero-size / 124 bytes (dwSize 127 --
below the gate on both sides; before the fix ours compressed 125..127, so
this set FAILS on the old code); gate-on 125 / 127 / 128 (dwSize 128/130/131
-- compress arm, SendMessage_ second Compress call included); raw-precedence
large payload with SEND_RAW set (200 bytes, no compress despite dwSize>128).

Expected verdict: EQUAL per set, returns 'u8' -- 1 for the sp set, FALSE (0)
for every deep set (DirectPlay is gone on both images).
"""
import struct

# exe listing literals (see docstring citations)
EXE_COMPRESS = 0x780AD0  # CUtil::Compress(BYTE*, DWORD*, const BYTE*, DWORD, int)

CASE = {
    'name': 'CNetwork::SendSpecificMessage',
    'short': 'SPEC_MSG builder + SendMessage_ handoff, DirectPlay-gone tail',
    'exe': 0x7A84F0,
    'ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nServiceProvider',),
    'field_mapped': True,
    'extra': {
        'comp': EXE_COMPRESS,
        'comp_ours': ('map', '?Compress@CUtil@@SAHPAEPAIPBEIH@Z'),
        'memcpyiat_ours': ('import', 'memcpy'),
    },
    'image': [{'name': 'static_message_buffer',
               'orig': 0x8FB9D4,
               'ours': ('map', '?STATIC_MESSAGE_BUFFER@CNetwork@@2PAEA'),
               'size': 0x10}],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO  # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    nameblk = blk_alloc(4)
    payblk = blk_alloc(0x20)
    flgblk = blk_alloc(4)
    typblk = blk_alloc(4)
    subblk = blk_alloc(4)
    datblk = blk_alloc(4)
    sizblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sPlayerName', nameblk, 4, 'ref'),
                 ('dwFlags', flgblk, 4, 'val'),
                 ('nSpecMsgType', typblk, 4, 'val'),
                 ('nSpecMsgSubType', subblk, 4, 'val'),
                 ('lpData', datblk, 4, 'val'),
                 ('nDataSize', sizblk, 4, 'val')])
    off = ctx['off'][side]['m_nServiceProvider']
    m.set_this(off, struct.pack('<I', inp['provider']))
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    m.set_arg('nSpecMsgType', 0, struct.pack('<B', inp.get('type', 0x2A)))
    m.set_arg('nSpecMsgSubType', 0, struct.pack('<B', inp.get('subtype', 7)))
    if inp.get('lpnull'):
        m.set_arg('lpData', 0, struct.pack('<I', 0))
    else:
        m.set_arg('lpData', 0, struct.pack('<I', payblk))
    m.set_arg('nDataSize', 0, struct.pack('<I', inp['size']))

    # RECORDED both sides, name-only: zlib transform abstracted, gate + order
    # + buffer bytes fully live (see docstring).  arg0 (dst) masked to zero:
    # each side compresses into its own image's buffer VA, which _norm can
    # never match -- the bytes themselves still compare via the image lane.
    m.add_stub({'name': 'CUtil_Compress', 'kind': 'code',
                'addr': addrs['comp'] if side == 'orig' else addrs['comp_ours'],
                'conv': 'cdecl', 'nargs': 5, 'pop': 0,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the payload copy (rep movsb, recorded by the write
        # hook); ours calls CRT memcpy through the import thunk
        # `call 0xbc5225 -> jmp [IAT]` -- without this stub the jump lands
        # in unresolved-import bytes and the run dies reading 0x8d033a.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'sp-null-provider': dict(provider=0, flags=0x100, size=0, lpnull=True),
    'else-small': dict(provider=1, flags=0x100, size=3),
    'else-zero-size': dict(provider=1, flags=0x100, size=0, lpnull=True),
    'else-124-below-gate': dict(provider=1, flags=0x100, size=124),
    'cmp-125-at-gate': dict(provider=1, flags=0x100, size=125),
    'cmp-127': dict(provider=1, flags=0x100, size=127),
    'cmp-128': dict(provider=1, flags=0x100, size=128),
    'raw-precedence-large': dict(provider=1, flags=0x500, size=200),
}
