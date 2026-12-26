"""0x506FB0 CMessageSetInCutScene::Run().

    do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED || rc == DENIED);            (0x599C70, site
                                                      m_targetId [ecx+4])
    if (rc == SUCCESS) {
        if ((pSprite->GetObjectType() & TYPE_AIBASE) != 0)   (vtable slot +4,
                                                              TYPE_AIBASE = 1)
            pSprite->m_inCutScene = m_status;    (exe +0x574 CGameAIBase BOOL;
                                                  ours PDB-resolved live)
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);    (0x59A010,
                                                      INSIDE the rc-if,
                                                      OUTSIDE the sprite-if)
    }

CMessageSetHappiness::Run's shape (c506d20) with the discriminator and
store swapped: the mask is `(ot & TYPE_AIBASE) != 0` (TYPE_AIBASE = 1,
CGameObject.cpp:22 -- so a TYPE_SPRITE 49 object passes, TYPE_SPAWNING 32
does not), and the sprite store carries m_status (this+0xC) into
m_inCutScene.  Same mechanics, all reused from c506d20:

- the sprite is body-WRITTEN (+0x574 store), so it lives on the preseeded
  heap (preseed_heap(0x600)) and its store participates in the compared
  heap-diff stream; this/game/chitin are blk_alloc'd,
- the fake vtable's slot +4 points at a shared STUB_PAGE vstub standing in
  for CGameObject::GetObjectType (absent from functions.tsv; c45c290
  pattern), one stub per side at the same address,
- GetDeny is scripted per set via 'rets' + 'rets_writes' (the &pSprite
  out-param is stack slot 2), ReleaseDeny has a ret-0 default,
- chitin seeding: exe game ptr at chitin+0x1C54 (frozen), ours via
  layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame']; the chitin
  ptr lands in g_pBaldurChitin per side.

Ours (src/CMessage.cpp:17971-17993) nests identically: ReleaseDeny inside
the SUCCESS if, outside the sprite if.  TYPE_AIBASE itself is never
planted: each side reads its own image static and TYPE_AIBASE = 1 byte
for both (statics compare-by-value, c4668b0 rule).

Returns 'void' -- `virtual void Run()`; EAX is not part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).
EXE_TARGET = 0x4            # CMessage::m_targetId
EXE_STATUS = 0xC            # CMessageSetInCutScene::m_status
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin::m_pObjectGame (exe = ours now)
EXE_INCUT_OFF = 0x574       # CGameAIBase::m_inCutScene (exe)
GOT_VSTUB = 0x20            # STUB_PAGE slot for the GetObjectType vstub

CASE = {
    'name': 'CMessageSetInCutScene::Run',
    'short': 'SetInCutScene::Run',
    'exe': 0x506FB0,
    'ours': 'CMessageSetInCutScene::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetInCutScene',
    'this_size': 0x10,                      # CMessage 0xC + BOOL m_status
    'members': ('m_targetId', 'm_status'),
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
    # the sprite is body-WRITTEN (+0x574 store), so it lives on the
    # preseeded heap: its store joins the compared heap-diff stream
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    sprite = m.preseed_heap(0x600, b'', 0)
    vt = bytearray(8)
    vt[4:8] = struct.pack('<I', STUB_PAGE + GOT_VSTUB)
    vtbl = m.preseed_heap(8, bytes(vt), 0)
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == EXE_TARGET and off['m_status'] == EXE_STATUS
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
        incut_off = EXE_INCUT_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
        incut_off = layout.our_offsets(pdb, 'CGameAIBase')['m_inCutScene'][0]
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    got = STUB_PAGE + GOT_VSTUB
    m.uc.mem_write(sprite, struct.pack('<I', vtbl))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))
    m.set_this(off['m_status'], struct.pack('<I', inp['status']))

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
    # TYPE_AIBASE (1) object, m_status TRUE: the m_inCutScene store fires
    'set1-aibase-store': dict(target=7, status=1, ot=1,
                              rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_SPAWNING (32) fails the & 1 mask: no store, ReleaseDeny still runs
    'set2-not-aibase': dict(target=7, status=1, ot=32,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # GetDeny denies and gives up: no ReleaseDeny, no store
    'set3-deny-fail': dict(target=7, status=1, ot=1,
                           rets=[3], rets_writes=[[]]),
    # DENIED then SHARED then SUCCESS: the retry loop, then the store
    'set4-retry-loop': dict(target=3, status=1, ot=1,
                            rets=[5, 4, 0],
                            rets_writes=[[], [], [(2, ['SPRITE'])]]),
    # aibase object, m_status FALSE: the stored dword flips vs set1
    'set5-status-false': dict(target=7, status=0, ot=1,
                              rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_SPRITE (49 = 0b110001) passes the & 1 mask: sprite subclass stores
    'set6-sprite-passes-mask': dict(target=7, status=1, ot=49,
                                    rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
}
