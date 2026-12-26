"""0x5075A0 CMessageSetLastAttacker::Run().

    do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED || rc == DENIED);            (0x599C70)
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == TYPE_SPRITE)         (vtable slot +4;
                                                              EQUALITY: 49)
            pSprite->m_lAttacker.Set(this->m_lAttacker);     (0x40B6E0,
                                                              dst ECX =
                                                              sprite+0x6E,
                                                              src push =
                                                              this+0xC)
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);    (0x59A010,
                                                              INSIDE rc-if,
                                                              OUTSIDE
                                                              sprite-if)
    }

CMessageSetHappiness::Run's shape (c506d20) with two swaps.  The
discriminator is GetObjectType() == TYPE_SPRITE (49) -- EQUALITY, not the
AIBASE mask: a TYPE_AIBASE (1) or TYPE_SPAWNING (32) receiver skips the
Set.  And the sprite-side work is CAIObjectType::Set, STUBBED on both
sides: the real 0x40B6E0 copies the 60-byte exe CAIObjectType while ours
carries the known 64-byte layout delta, so running both real bodies would
DIFF on raw bytes for a reason the port already documents (BLOCKED-LAYOUT
family).  The stub's recorded call shape carries the proof instead: the
source pointer (this+0xC on both sides -- m_lAttacker at 0x000C in both
headers) is a COMPARED argument, and the masked receiver (sprite+0x6E,
masked because Set's dst base is sprite-relative) is not.  The arm thus
flips on the call count: 3/3 with Set, 2/2 without.

Everything else reuses c506d20 verbatim: the sprite is body-WRITTEN by
nothing here (Set is stubbed) but still preseed-heap'd for uniformity;
the fake vtable's slot +4 -> shared STUB_PAGE GetObjectType vstub; GetDeny
scripted per set via rets/rets_writes (&pSprite = stack slot 2); ReleaseDeny
default ret 0; chitin seeded exe 0x1C54 / ours PDB-resolved.

Returns 'void' -- `virtual void Run()`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).
EXE_TARGET = 0x4            # CMessage::m_targetId
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin::m_pObjectGame (exe = ours now)
EXE_LATTACKER = 0xC         # CMessageSetLastAttacker::m_lAttacker (both)
GOT_VSTUB = 0x20            # STUB_PAGE slot for the GetObjectType vstub

CASE = {
    'name': 'CMessageSetLastAttacker::Run',
    'short': 'SetLastAttacker::Run',
    'exe': 0x5075A0,
    'ours': 'CMessageSetLastAttacker::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastAttacker',
    'this_size': 0x48,                      # CMessage 0xC + CAIObjectType
                                            # (exe 60B; ours 64B -- the
                                            # known layout delta)
    'members': ('m_targetId', 'm_lAttacker'),
    'field_mapped': True,
    'vptr_norm': True,                      # vtable-dispatched GetObjectType
    'extra': {'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map', 'CGameObjectArray::GetDeny'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map', 'CGameObjectArray::ReleaseDeny'),
              'set_orig': 0x40B6E0,
              'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    sprite = m.preseed_heap(0x100, b'', 0)
    vt = bytearray(8)
    vt[4:8] = struct.pack('<I', STUB_PAGE + GOT_VSTUB)
    vtbl = m.preseed_heap(8, bytes(vt), 0)
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == EXE_TARGET
        assert off['m_lAttacker'] == EXE_LATTACKER
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    got = STUB_PAGE + GOT_VSTUB
    m.uc.mem_write(sprite, struct.pack('<I', vtbl))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))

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
    # CAIObjectType::Set: dst ECX (sprite-relative) masked, src pointer
    # COMPARED (this+0xC on both sides -- the m_lAttacker offset is 0x000C
    # in both headers).
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType(obj)', 'kind': 'code',
                'addr': got, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': inp['ot']}})
    return m


SETS = {
    # TYPE_SPRITE (49) receiver: Set fires -- 3 compared calls
    'set1-sprite-set': dict(target=7, ot=49,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_SPAWNING (32): equality fails, no Set -- 2 calls
    'set2-not-sprite': dict(target=7, ot=32,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_AIBASE (1) passes the c506FB0-style mask but NOT this equality:
    # proves the discriminator is ==, not &
    'set3-aibase-fails-equality': dict(target=7, ot=1,
                                       rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # GetDeny denies and gives up: 1 call, no ReleaseDeny
    'set4-deny-fail': dict(target=7, ot=49,
                           rets=[3], rets_writes=[[]]),
    # DENIED then SHARED then SUCCESS: retry loop, then Set
    'set5-retry-loop': dict(target=3, ot=49,
                            rets=[5, 4, 0],
                            rets_writes=[[], [], [(2, ['SPRITE'])]]),
    # different target id through the sprite arm
    'set6-other-target': dict(target=0x1234, ot=49,
                              rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
}
