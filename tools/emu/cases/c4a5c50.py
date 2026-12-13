"""0x4A5C50 CGameEffectBarbarianRage::OnRemove(this, CGameSprite*) --
opcode 440's removal (stream stats-spell fix round 1), __thiscall ret 4.

Evidence docs/evidence/4A5C50.md; read from the vanilla disassembly
(0x4A5C50-0x4A5DB8).  Shape: when the sprite's barbarian class level
(CDerivedStats::GetClassLevel(1) on m_derivedStats) is below 20 and
fatigue (0x5D) is not in m_derivedStats.m_naturalImmunities, the
"EffBBR" spell's effects -- IcewindMisc::GetSpellResrefEffects(sprite,
resref, byte m_casterLevel), returned BY VALUE -- are walked: each gets
this effect's m_sourceRes (+0x90, CResRef::operator=), m_target
(+0x84/+0x88) and m_casterLevel (+0xC4) and is added to the sprite with
AddEffect (sprite vtable +0x78, TIMED = byte [0x8485E8], 1, 1); the list
is then torn down (every node and the sentinel through operator delete).
The sound CResRef("EFF_E05") plays in EVERY case -- the tail the level
gate jumps to.

Ours (src/CGameEffect.cpp:2938) is the same arm for arm: the same
GetClassLevel/m_naturalImmunities gates, the same by-value
std::list<CGameEffect*> (MSVC6 and MSVC2022 share the {next, prev, value}
node with the value at +8), the same field stores and AddEffect
arguments, the same PlaySound.  CGameEffect's layout is byte-identical on
both sides (0x48C310 measured), so the effect offsets are one literal.

The fixture, and why this row used to resist:
GetSpellResrefEffects returns `std::list<CGameEffect*>` by value, so the
caller walks the list the CALLEE copy-constructed into its own frame.
The end() test is `_Myhead->_Next == _Myhead`, i.e. the head sentinel is
self-referential; a stubbed callee that just returns leaves that buffer
zeroed (head = NULL -> the loop faults), and a planted literal head can
never equal the pointer the loop compares against.  machine.py's
`list_init` action builds the structure the real callee would have
(0x586220's copy ctor): a self-linked sentinel plus one node per planted
effect value, with the list object's head/size dwords at each side's own
layout (VC6 std::list: _Myhead +4, count +8; ours: _Myhead +0, _Mysize
+4).  The nodes are bump-allocated in the same order on both sides, so
the AddEffect/delete arguments and the field stores compare as literals.

The immunity gate is real code on both sides against an empty set planted
at the sprite's own offset (exe m_derivedStats +0x920, m_naturalImmunities
+0xDA0; ours +0x978/+0xDF0 from the build PDB): the exe's VC6 tree takes
_Myhead from [set + 4] and its root from [_Myhead + 4], so the head of an
empty set points its parent at the image's _Nil node; ours' MSVC2022 set
keeps _Myhead at [set] and the sentinel self-links, _Isnil = 1 at +0xD
(the byte our inlined `find == end()` test reads after the call).  With
both empty, both finds answer end() and the body runs.

Compared surface: the two gate calls (receiver masked -- each side's
m_derivedStats is at its own offset), the GetSpellResrefEffects arguments
(resref compared by content: both sides push their own image's "EffBBR"
literal), every per-effect field store and AddEffect argument in the live
arms, the teardown's deletes in call order, and the PlaySound resref.

MEASURED (oracle emu, 2026-12-13, fresh x86 RelWithDebInfo link of
3773a3dde86c): all 5 sets EQUAL -- set1/set2 plain EQUAL, set3/set4/set5
EQUAL(state) (the two `m_sourceRes` dwords replay in a different order than
the exe's inline stores; values, calls and the return agree).
"""

import struct

EF = {'m_target': 0x84, 'm_sourceRes': 0x90, 'm_casterLevel': 0xC4}

CASE = {
    'name': 'CGameEffectBarbarianRage::OnRemove',
    'short': 'BarbarianRage::OnRemove',
    'exe': 0x4A5C50,
    'ours': ('map', '?OnRemove@CGameEffectBarbarianRage@@UAEXPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,          # identical layout both sides (0x48C310)
    'this_size': 0x190,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'cls_orig': 0x447990,
        'cls_ours': ('map', '?GetClassLevel@CDerivedStats@@QAEIH@Z'),
        'gsr_orig': 0x586220,
        'gsr_ours': ('map', '?GetSpellResrefEffects@IcewindMisc@@SA?AV?$list'
                     '@PAVCGameEffect@@V?$allocator@PAVCGameEffect@@@std@@@std@@'
                     'PAVCGameObject@@PBEH@Z'),
        'ps_orig': 0x4A2E40,
        'ps_ours': ('map', '?PlaySoundA@CGameEffect@@QAEXABVCResRef@@'
                    'PAVCGameSprite@@@Z'),
        'od_orig': 0x7FC984,
        'od_ours': ('map', '??3@YAXPAXI@Z'),
        'nil_orig': 0x8D13F0,     # the VC6 xtree _Nil node pointer global
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    AEV = STUB_PAGE + 0x700

    this = blk_alloc(0x190)
    spr = blk_alloc(0xE00)       # covers the exe's +0xDA0 and ours' +0xDF0
    sprvt = blk_alloc(0x100)
    setnode = blk_alloc(0x20)
    effs = [blk_alloc(0x190) for _ in range(inp['nEffects'])]

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref')])

    m.set_this(EF['m_target'], pack('<II', inp['tx'] & 0xFFFFFFFF,
                                    inp['ty'] & 0xFFFFFFFF))
    m.set_this(EF['m_casterLevel'], pack('<I', inp['casterLevel']))
    m.set_this(EF['m_sourceRes'], inp['resref'].ljust(8, b'\0')[:8])

    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x78, pack('<I', AEV))

    # the empty immunity set, at each side's own std::set/std::-tree shape
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ds = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
        imm = layout.our_offsets(pdb, 'CDerivedStats')['m_naturalImmunities'][0]
        set_off = ds + imm
        # MSVC2022 _Tree: _Myhead at [set], _Mysize at [set + 4]; the
        # sentinel self-links and carries _Isnil at +0xD (the byte the
        # inlined `find == end()` test reads)
        m.uc.mem_write(setnode, pack('<III', setnode, setnode, setnode))
        m.uc.mem_write(setnode + 0xC, b'\x01\x01' + b'\0\0')
        m.uc.mem_write(setnode + 0x10, pack('<I', 0))
        m.uc.mem_write(spr + set_off, pack('<II', setnode, 0))
    else:
        set_off = 0xDA0
        # VC6 xtree: _Myhead at [set + 4]; an empty tree's root is the
        # image's _Nil node, reachable through the global at 0x8D13F0
        nil = struct.unpack('<I', m.uc.mem_read(addrs['nil_orig'], 4))[0]
        m.uc.mem_write(setnode + 4, pack('<I', nil))
        m.uc.mem_write(spr + set_off, pack('<II', 0, setnode))

    m.add_stub({'name': 'CDerivedStats::GetClassLevel', 'kind': 'code',
                'addr': addrs['cls_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['level']}})

    m.add_stub({'name': 'CGameAIBase::AddEffect', 'kind': 'code',
                'addr': AEV, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'IcewindMisc::GetSpellResrefEffects', 'kind': 'code',
                'addr': addrs['gsr_' + side], 'conv': 'cdecl', 'nargs': 4,
                'pop': 0, 'action': 'list_init',
                'head_off': 4 if side == 'orig' else 0,
                'size_off': 8 if side == 'orig' else 4,
                'values': effs,
                'arg_cstr': [None, None, True, None],
                'arg_masks': [None, None, None, 0xFF]})

    # the teardown is stdlib: the exe deletes through operator delete(void*)
    # (0x7FC984), ours through the sized MSVC operator delete(void*, size_t)
    # -- record the pointer only (ours' size argument is a per-side constant)
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['od_' + side], 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameEffect::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, None],
                'arg_cstr': [None, True, None], 'default': {'ret': 0}})
    return m


SETS = {
    # level 20: both gates are short-circuited, only the sound plays
    'set1-level20': dict(level=20, casterLevel=9, tx=-1, ty=-1,
                         resref=b'BRAGE', nEffects=0),
    # level 5, fatigue not immune, no effects: the gates run, the list is
    # empty and just gets torn down
    'set2-empty':   dict(level=5, casterLevel=3, tx=0x100, ty=0x200,
                         resref=b'BRAGE', nEffects=0),
    # two effects: the full live loop (field stores + AddEffect order)
    'set3-two':     dict(level=0, casterLevel=7, tx=-5, ty=9,
                         resref=b'BRAGE', nEffects=2),
    # one effect, a different caster level byte and target
    'set4-one':     dict(level=19, casterLevel=0xAB, tx=0x7EAD, ty=0,
                         resref=b'BBR', nEffects=1),
    # level 1 with a full 8-character resref (CResRef keeps exactly 8)
    'set5-eight':   dict(level=1, casterLevel=1, tx=1, ty=2,
                         resref=b'EFFBBR12', nEffects=1),
}
