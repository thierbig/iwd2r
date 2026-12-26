"""0x507ED0 CMessageSetNumTimesTalkedTo::Run().

    do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED || rc == DENIED);            (0x599C70)
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == TYPE_SPRITE)         (vtable slot +4;
                                                              EQUALITY: 49)
            pSprite->m_nNumberOfTimesTalkedTo =              (exe +0x4FF4
                m_nNumTimesTalkedTo;                          local_4[0x13fd]
                                                              := [ecx+3])
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);    (0x59A010,
                                                              INSIDE rc-if,
                                                              OUTSIDE
                                                              sprite-if)
    }

The c506FB0 (SetInCutScene::Run) shape with two swaps.  The discriminator
flips back to EQUALITY -- the exe tests `cVar1 == '1'` (0x31 = 49 =
TYPE_SPRITE, row 0x5075A0's form), not the AIBASE mask -- so a TYPE_AIBASE
(1) or TYPE_SPAWNING (32) receiver now skips the store.  And the sprite-side
store is a plain dword (`sprite+0x4FF4 := this+0xC`), NOT a stubbed
CAIObjectType::Set, so it participates directly in the compared heap-diff
stream: the store fires inside the preseeded sprite and the flip shows in
the kept-write counts (1/1 with the store, 0/0 without), plus the stored
dword value itself across sets.

Same mechanics as c506FB0, all reused: sprite on the preseeded heap
(0x5000 -- the store lands at +0x4FF4), fake vtable slot +4 -> shared
STUB_PAGE GetObjectType vstub, GetDeny scripted per set via 'rets' +
'rets_writes' (&pSprite = stack slot 2), ReleaseDeny ret-0 default, chitin
seeded exe 0x1C54 / ours PDB-resolved; ours' m_nNumberOfTimesTalkedTo
offset resolves live from the build's PDB (CGameSprite).

Returns 'void' -- `virtual void Run()`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).
EXE_TARGET = 0x4            # CMessage::m_targetId
EXE_NTTT = 0xC              # CMessageSetNumTimesTalkedTo::m_nNumTimes...
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin::m_pObjectGame (exe = ours now)
EXE_SPRITE_NTTT = 0x4FF4    # CGameSprite::m_nNumberOfTimesTalkedTo (exe)
GOT_VSTUB = 0x20            # STUB_PAGE slot for the GetObjectType vstub

CASE = {
    'name': 'CMessageSetNumTimesTalkedTo::Run',
    'short': 'NumTimesTalkedTo::Run',
    'exe': 0x507ED0,
    'ours': 'CMessageSetNumTimesTalkedTo::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetNumTimesTalkedTo',
    'this_size': 0x10,                      # CMessage 0xC + LONG m_nNumTimes...
    'members': ('m_targetId', 'm_nNumTimesTalkedTo'),
    'field_mapped': True,
    'vptr_norm': True,                      # vtable-dispatched GetObjectType
    'extra': {'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map', 'CGameObjectArray::GetDeny'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map', 'CGameObjectArray::ReleaseDeny'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    # the sprite is body-WRITTEN (+0x4FF4 store), so it lives on the
    # preseeded heap: its store joins the compared heap-diff stream
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    sprite = m.preseed_heap(0x5000, b'', 0)
    vt = bytearray(8)
    vt[4:8] = struct.pack('<I', STUB_PAGE + GOT_VSTUB)
    vtbl = m.preseed_heap(8, bytes(vt), 0)
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == EXE_TARGET and off['m_nNumTimesTalkedTo'] == EXE_NTTT
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
        nttt_off = EXE_SPRITE_NTTT
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
        nttt_off = layout.our_offsets(
            pdb, 'CGameSprite')['m_nNumberOfTimesTalkedTo'][0]
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    got = STUB_PAGE + GOT_VSTUB
    m.uc.mem_write(sprite, struct.pack('<I', vtbl))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))
    m.set_this(off['m_nNumTimesTalkedTo'], struct.pack('<i', inp['times']))

    deny = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
            'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16,
            'arg_masks': [0, None, 0xFF, 0, None]}   # receiver/&out skipped,
                                                     # flag BYTE-width
    if inp.get('rets'):
        deny['rets'] = list(inp['rets'])
        obj = {'SPRITE': sprite}
        deny['rets_writes'] = [[(slot, [obj[n] for n in dws])
                                for (slot, dws) in call]
                               for call in inp.get('rets_writes', [])]
    m.add_stub(deny)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType(obj)', 'kind': 'code',
                'addr': got, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': inp['ot']}})
    return m


SETS = {
    # TYPE_SPRITE (49) receiver: the +0x4FF4 store fires (kept 1/1)
    'set1-sprite-store': dict(target=7, times=5, ot=49,
                              rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_SPAWNING (32): equality fails, no store -- kept 0/0
    'set2-not-sprite': dict(target=7, times=5, ot=32,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_AIBASE (1) passes c506FB0's mask but NOT this equality
    'set3-aibase-fails-equality': dict(target=7, times=5, ot=1,
                                       rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # GetDeny denies and gives up: no ReleaseDeny, no store
    'set4-deny-fail': dict(target=7, times=5, ot=49,
                           rets=[3], rets_writes=[[]]),
    # DENIED then SHARED then SUCCESS: the retry loop, then the store
    'set5-retry-loop': dict(target=3, times=5, ot=49,
                            rets=[5, 4, 0],
                            rets_writes=[[], [], [(2, ['SPRITE'])]]),
    # negative times: the stored dword flips vs set1
    'set6-negative-times': dict(target=7, times=-2, ot=49,
                                rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
}
