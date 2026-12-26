"""0x507BA0 CMessageSetLastObject::Run().

    do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED || rc == DENIED);            (0x599C70)
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() & TYPE_AIBASE)          (vtable slot +4;
                                                              MASK test)
            switch (m_type) {                                (exe @507c10:
                                                              movzx
                                                              [esi+0x48])
            case 2:      pSprite->m_lAttacker.Set(...);      recv +0x6E
            case 3:      pSprite->m_lHelp.Set(...);          recv +0x1DA
            case 6:      pSprite->m_lOrderedBy.Set(...);     recv +0xAE
            case 7:      pSprite->m_lTalkedTo.Set(...);      recv +0x28E
            case 32:     pSprite->m_lHitter.Set(...);        recv +0x19E
            case 47:     pSprite->m_lHeard.Set(...);         recv +0x2CA
            case 16412:  pSprite->m_lSeen.Set(...);          recv +0x252
            default:     pSprite->m_lTrigger.Set(...);       recv +0x216
            }                                                (arg always
                                                              this+0xC)
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);    (0x59A010)
    }

CMessageSetLastAttacker::Run's shape (c5075A0) with two swaps.  The
discriminator flips to the MASK form -- `(GetObjectType() & 1) != 0` per the
exe (`test al, 1`; @507c06) -- so TYPE_AIBASE (1) now PASSES and
TYPE_SPAWNING (32) fails, the reverse of c5075A0.  The switch itself was
verified against the exe disassembly: case values 2/3/6/7/32/47/16412 plus
default, each arm `CAIObjectType::Set` with the message's &m_lAttacker
(this+0xC, @507c2f/3f/4f/5c/7d/8d/9d/ad push) as the COMPARED argument and a
sprite-relative receiver (masked -- the exe receiver offsets above are
non-uniform and ride the known CAIObjectType 60B-vs-64B layout delta, so
exe and ours cannot agree on absolute member addresses; the stub does not
run either body for the same blocked-layout reason as c5075A0).  The
m_type->member SEMANTICS match arm-for-arm; only the byte offsets differ,
which the masked receiver deliberately excludes from the compare.

Everything else reuses c5075A0 verbatim: fake vtable slot +4 -> shared
STUB_PAGE GetObjectType vstub; GetDeny scripted per set via
rets/rets_writes (&pSprite = stack slot 2); ReleaseDeny default ret 0;
chitin seeded exe 0x1C54 / ours PDB-resolved.

Returns 'void' -- `virtual void Run()`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).
EXE_TARGET = 0x4            # CMessage::m_targetId
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin::m_pObjectGame (exe = ours now)
EXE_LATTACKER = 0xC         # CMessageSetLastObject::m_lAttacker (both)
GOT_VSTUB = 0x20            # STUB_PAGE slot for the GetObjectType vstub

CASE = {
    'name': 'CMessageSetLastObject::Run',
    'short': 'SetLastObject::Run',
    'exe': 0x507BA0,
    'ours': 'CMessageSetLastObject::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastObject',
    'this_size': 0x4A,                      # CMessage 0xC + CAIObjectType
                                            # 0x3C + WORD m_type (ours
                                            # 0x4E -- the known layout
                                            # delta; size = max covers)
    'members': ('m_targetId', 'm_type', 'm_lAttacker'),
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
    sprite = m.preseed_heap(0x400, b'', 0)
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
    m.set_this(off['m_type'], struct.pack('<H', inp['mtype']))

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
    # one set per switch arm -- all take the Set path (calls 4/4); the
    # case values below are the exe's own jump-chain keys (@507c14-507c74)
    'set1-case2-attacker': dict(target=7, mtype=2, ot=49,
                                rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    'set2-case3-help': dict(target=7, mtype=3, ot=49,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    'set3-case6-orderedby': dict(target=7, mtype=6, ot=49,
                                 rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    'set4-case7-talkedto': dict(target=7, mtype=7, ot=49,
                                rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    'set5-case32-hitter': dict(target=7, mtype=32, ot=49,
                               rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    'set6-case47-heard': dict(target=7, mtype=47, ot=49,
                              rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    'set7-case16412-seen': dict(target=7, mtype=16412, ot=49,
                                rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # 99 hits no case key -> default arm (m_lTrigger)
    'set8-default-trigger': dict(target=7, mtype=99, ot=49,
                                 rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # TYPE_SPAWNING (32): & 1 == 0, no Set -- 3 calls
    'set9-not-aibase': dict(target=7, mtype=2, ot=32,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # GetDeny denies and gives up: 1 call, no ReleaseDeny
    'set10-deny-fail': dict(target=7, mtype=2, ot=49,
                            rets=[3], rets_writes=[[]]),
    # DENIED then SHARED then SUCCESS: retry loop, then Set
    'set11-retry-loop': dict(target=3, mtype=2, ot=49,
                             rets=[5, 4, 0],
                             rets_writes=[[], [], [(2, ['SPRITE'])]]),
}
