"""0x5088A0 CMessageSetSequence::Run().

    do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);            (0x599C70)
    if (rc == SUCCESS) {
        if (pObject->GetObjectType() == '1' (49 SPRITE)) {
            anim = *(sprite+0x50F0);                 m_animation, NULL-checked
                if (!anim) UtilAssert(0x843);        (not exercised here)
            if (*(short*)(anim+4) != 0xEC0B)         GetAnimationId INLINED
                CheckSequence(&m_sequence);          (0x720310, BYTE& = pointer
                                                      push: lea eax,[esi+0xC])
            SetSequence(m_sequence);                 (0x707230, movzx byte arg)
            if (*(icbase+0x96E) == 0                 InControl INLINED:
                || *(icbase+0x104C)                      icbase = *(0x8CF6D8);
                    == *(sprite+0x62))               cond-a zero-test, cond-b
                *(sprite+0x752E) = 1;                id match; receiver reloaded
                                                     (mov ecx,[esp+8] @0x50896B)
                                                     => the store lands on the
                                                     SPRITE, m_bSendSpriteUpdate
        } else if (GetObjectType() == '0' (48 STATIC)) {
            SequenceSet(m_sequence);                 2nd GetObjectType vcall;
                                                     receiver lea [static+0xBA]
                                                     (m_vidCell, static_assert'd
                                                     same offset in ours), byte
                                                     arg (0x7AE290)
        }
        ReleaseDeny(...);                            inside rc-if, outside arm
    }

Three deliberate deviations in ours (all `// NOTE: Uninline.` in the source --
ours calls the out-of-line helpers where the exe inlined them): GetAnimation +
GetAnimationId, and InControl.  They are stubbed ours-side-only with
`inline_ok`, scripted to agree with the exe's inline reads: GetAnimation rets
the anim block, GetAnimationId rets the seeded anim+4 word, InControl rets the
set's ic bit while the icbase seeds make the exe's inline decide the same way
(cond-a: *(icbase+0x96E)=0; cond-b: =1 with *(icbase+0x104C) == the seeded
sprite+0x62 token; off: =1 with a mismatched id).  The stubs' agreement with
the inline reads is itself under test: if ours' inline-equivalent decision
disagreed with the exe's, the +0x752E store would land on one side only and
the preseeded-sprite heap diff would flip.

Witnesses per behaviour: the CheckSequence stub writes 0x7777 through its
BYTE& arg (= &m_sequence, same address both sides) so its firing shows in the
compared this-state, the SetSequence/SequenceSet args compare at SHORT width
(ours' SHORT param, exe's movzx byte), and the m_bSendSpriteUpdate store is a
real store into the preseeded sprite (offset 0x752E static_assert'd equal).

Same GetDeny/ReleaseDeny/vstub mechanics as c507ED0, all reused; sprite on
the preseeded heap (0x8000 -- the store lands at +0x752E), fake vtable slot
+4 -> shared STUB_PAGE GetObjectType vstub (the static arm vcalls it a
second time), chitin seeded exe 0x1C54 / ours PDB-resolved.

Returns 'void' -- `virtual void Run()`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern) or static_assert'd equal.
EXE_TARGET = 0x4            # CMessage::m_targetId
EXE_SEQUENCE = 0xC          # CMessageSetSequence::m_sequence (BYTE)
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin::m_pObjectGame (exe = ours now)
EXE_SPRITE_ANIM = 0x50F0    # CGameSprite::m_animation (exe deref + NULL test)
EXE_ANIM_ID = 0x4           # CGameAnimation id WORD (exe inline [anim+4])
EXE_SPRITE_ICMP = 0x62      # sprite dword the InControl inline compares
EXE_SPRITE_SEND = 0x752E    # CGameSprite::m_bSendSpriteUpdate (exe = ours)
EXE_IC_GPTR = 0x8CF6D8      # exe global: InControl inline's base pointer
EXE_IC_MODE = 0x96E         # *(icbase+0x96E) == 0 => InControl TRUE
EXE_IC_ID = 0x104C          # *(icbase+0x104C) == *(sprite+0x62) => TRUE
EXE_VIDCELL = 0xBA          # CGameStatic::m_vidCell (exe; ours asserted eq)
GOT_VSTUB = 0x20            # STUB_PAGE slot for the GetObjectType vstub
CHECKSEQ_WITNESS = 0x7777   # CheckSequence stub's write through the BYTE&
SEQ_ANIM_MATCH = 0xEC0B     # GetAnimationId == this skips CheckSequence
SPRITE_TOKEN = 0xC0FFEE     # seeded *(sprite+0x62), the cond-b comparand

CASE = {
    'name': 'CMessageSetSequence::Run',
    'short': 'SetSequence::Run',
    'exe': 0x5088A0,
    'ours': 'CMessageSetSequence::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetSequence',
    'this_size': 0x10,                      # CMessage 0xC + BYTE m_sequence
    'members': ('m_targetId', 'm_sequence'),
    'field_mapped': True,
    'vptr_norm': True,                      # vtable-dispatched GetObjectType
    'extra': {'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map', 'CGameObjectArray::GetDeny'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map', 'CGameObjectArray::ReleaseDeny'),
              'checkseq_orig': 0x720310,
              'checkseq_ours': ('map', 'CGameSprite::CheckSequence'),
              'setseq_orig': 0x707230,
              'setseq_ours': ('map', 'CGameSprite::SetSequence'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', 'CVidCell::SequenceSet'),
              'getanim_orig': 0x45B730,
              'getanim_ours': ('map', 'CGameSprite::GetAnimation'),
              'animid_orig': 0x45B690,
              'animid_ours': ('map', 'CGameAnimation::GetAnimationId'),
              'incontrol_orig': 0x4530C0,
              'incontrol_ours': ('map', 'CGameObject::InControl'),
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
    icbase = blk_alloc(0x1100)              # covers the +0x104C seed
    anim = blk_alloc(0x10)
    # the sprite is body-WRITTEN (+0x752E store), so it lives on the
    # preseeded heap: its store joins the compared heap-diff stream
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    sprite = m.preseed_heap(0x8000, b'', 0)
    static = m.preseed_heap(0x1000, b'', 0)
    vt = bytearray(8)
    vt[4:8] = struct.pack('<I', STUB_PAGE + GOT_VSTUB)
    vtbl = m.preseed_heap(8, bytes(vt), 0)
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == EXE_TARGET and off['m_sequence'] == EXE_SEQUENCE
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
        m.uc.mem_write(EXE_IC_GPTR, struct.pack('<I', icbase))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    got = STUB_PAGE + GOT_VSTUB
    m.uc.mem_write(sprite, struct.pack('<I', vtbl))
    m.uc.mem_write(static, struct.pack('<I', vtbl))
    # InControl inline inputs: the exe reads these; ours' InControl is
    # stubbed to ret the same decision the seeds force on the exe side.
    mode = {'a': 0, 'b': 1, 'off': 1}[inp['icmode']]
    icid = SPRITE_TOKEN if inp['icmode'] == 'b' else 0xDEADBE
    m.uc.mem_write(icbase + EXE_IC_MODE, struct.pack('<I', mode))
    m.uc.mem_write(icbase + EXE_IC_ID, struct.pack('<I', icid))
    m.uc.mem_write(sprite + EXE_SPRITE_ICMP, struct.pack('<I', SPRITE_TOKEN))
    # GetAnimation source: exe derefs sprite+0x50F0 (ours' stub rets anim)
    m.uc.mem_write(sprite + EXE_SPRITE_ANIM, struct.pack('<I', anim))
    m.uc.mem_write(anim + EXE_ANIM_ID, struct.pack('<H', inp['animId']))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))
    m.set_this(off['m_sequence'], struct.pack('<B', inp['seq'] & 0xFF))

    deny = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
            'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16,
            'arg_masks': [0, None, 0xFF, 0, None]}   # receiver/&out skipped,
                                                     # flag BYTE-width
    if inp.get('rets'):
        deny['rets'] = list(inp['rets'])
        obj = {'SPRITE': sprite, 'STATIC': static}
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
    m.add_stub({'name': 'CGameSprite::CheckSequence(BYTE&)', 'kind': 'code',
                'addr': addrs['checkseq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],           # &m_sequence: same addr
                'default': {'writes': [(0, [CHECKSEQ_WITNESS])], 'ret': 0}})
    m.add_stub({'name': 'CGameSprite::SetSequence(SHORT)', 'kind': 'code',
                'addr': addrs['setseq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0xFFFF],         # ours SHORT, exe movzx
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::SequenceSet(SHORT)', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0xFFFF],
                'default': {'ret': 0}})
    if side == 'ours':
        # the exe inlined these three (NOTE: Uninline. in ours' source --
        # a deliberate deviation, kept): ours calls them, the exe doesn't.
        m.add_stub({'name': 'CGameSprite::GetAnimation', 'kind': 'code',
                    'addr': addrs['getanim_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'arg_masks': [None],
                    'default': {'ret': anim}})
        m.add_stub({'name': 'CGameAnimation::GetAnimationId', 'kind': 'code',
                    'addr': addrs['animid_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'arg_masks': [None],
                    'default': {'ret': inp['animId']}})
        m.add_stub({'name': 'CGameObject::InControl', 'kind': 'code',
                    'addr': addrs['incontrol_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'arg_masks': [None],
                    'default': {'ret': inp['ic']}})
    return m


SETS = {
    # sprite arm, InControl cond-a (*(icbase+0x96E)==0): CheckSequence fires
    # (witness 0x7777 into m_sequence) and the +0x752E store lands both sides
    'set1-sprite-check-ic-a': dict(target=7, seq=5, ot=49, animId=0x1234,
                                   ic=1, icmode='a',
                                   rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # GetAnimationId == 0xEC0B: CheckSequence SKIPPED (calls 0), SetSequence
    # still fires, the store still lands
    'set2-sprite-skip-check': dict(target=7, seq=5, ot=49, animId=0xEC0B,
                                   ic=1, icmode='a',
                                   rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # InControl cond-b: mode != 0 but *(icbase+0x104C) == *(sprite+0x62)
    'set3-sprite-ic-b': dict(target=7, seq=5, ot=49, animId=0x1234,
                             ic=1, icmode='b',
                             rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # InControl FALSE both routes: NO +0x752E store on either side
    'set4-sprite-ic-off': dict(target=7, seq=5, ot=49, animId=0x1234,
                               ic=0, icmode='off',
                               rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # static arm: SequenceSet on the vidcell at static+0xBA (same offset
    # both sides, static_assert'd), seq byte
    'set5-static': dict(target=7, seq=0x7E, ot=48, animId=0x1234,
                        ic=0, icmode='off',
                        rets=[0], rets_writes=[[(2, ['STATIC'])]]),
    # spawning receiver: neither arm, just ReleaseDeny
    'set6-other-type': dict(target=7, seq=5, ot=32, animId=0x1234,
                            ic=0, icmode='off',
                            rets=[0], rets_writes=[[(2, ['STATIC'])]]),
    # GetDeny denies and gives up: no ReleaseDeny, no arm
    'set7-deny-fail': dict(target=7, seq=5, ot=49, animId=0x1234,
                           ic=1, icmode='a', rets=[3], rets_writes=[[]]),
    # DENIED then SHARED then SUCCESS, animId == 0xEC0B (no witness write),
    # seq 0xFF: the retry loop then the store
    'set8-retry-loop': dict(target=3, seq=0xFF, ot=49, animId=0xEC0B,
                            ic=1, icmode='a',
                            rets=[5, 4, 0],
                            rets_writes=[[], [], [(2, ['SPRITE'])]]),
}
