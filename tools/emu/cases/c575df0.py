"""0x575DF0 CProjectileArea850690::ApplyToTargets(this, std::list<LONG>&)
-- Shroud of Flame's area walk: strike EVERY sprite not already in the
SPLSTATE_SHROUD_OF_FLAME state (multiple strikes per walk, the key
differentiator from Mold Touch's one-strike 0x575CF0), keep walking
past strikes and past GetShare misses, and release every target the
walk touches exactly once.

Vanilla (annotate + c566070 spellStates geometry): walks the list at
[esp+4] (VC6 std::list head at list+4, node value at node+8); per node:
GetShare(id, THREAD_ASYNCH, &pObject, 0) (0x599A50 via the inlined
[chitin+0x1C54]->game->[game+0x372C] array chain); ret != SUCCESS
(byte [0x85186C]==0) -> SKIP the target without releasing it and keep
walking; else GetObjectType vcall [po+4] compared to byte
[0x84C507]==0x31 and the sprite's spellStates word 1 read inlined at
[po+0xA10] (derived base po+0x920, bitset word 1 at +0xF0) tested
against 0x8000 (SPLSTATE_SHROUD_OF_FLAME, bit 47): clear sprite ->
CreateSecondary vcall through this's vtable slot +0x98 with the id,
then ReleaseShare (0x599E70) and CONTINUE to the next target;
in-state or nonsprite -> ReleaseShare and continue.  No trailing
sentinel deref.  Ours (src/CProjectileArea.cpp, vtable 0x850690) is
the same loop; ours' real one-instruction GetDerivedStats is stubbed
one-sided inline_ok (c566070 pattern) ret'ing po+0x920 so ours'
bitset read lands on the same [po+0xA10] dword the exe reads inline.

Fixture: lref trick (VC6 head at list+4 vs MSVC2022 at list+0, shared
sentinel anchor at lst+0x20, shared size at lst+8; nodes {next,prev,val}
identical both sides, c575b30 precedent); chitin->game->array seam with
ours' two offsets resolved LIVE from the build PDB (layout.our_offsets,
c571a60 discipline) and GetShare's `this` + THREAD_ASYNCH byte masked
(c572c60 masks); per-target sprites get a fake vtable (slot +4 = the
GetObjectType stub) and the spell dword planted at po+0xA10 both sides;
CreateSecondary stubbed as a compared thiscall pair at the per-side
REAL bodies reached through the fake vtable at this+0x600 slot +0x98.
GetShare returns objects in lockstep via rets/rets_writes (c572c60);
the one-sided GetDerivedStats stub and the per-visit GetObjectType
rets are scripted per set with the expected visit order (helper below),
which EXCLUDES a missed target (the walk never calls GetObjectType for
it) -- any ours deviation desyncs the lockstep feed and shows up as a
DIFF.

Sets cover: empty; single strike; in-state (release only); nonsprite;
the MOLD bit set (0x4000 -- must still strike: exact bit selection);
mixed clear/in-state/nonsprite all visited (1 create, 3 releases);
two clears -> two strikes, two releases (the mold differentiator);
miss on the first target (skipped, walk continues, second struck);
strike, mid-list miss, in-state tail (per-visit rets across a miss).
"""

import struct
from pathlib import Path

SPELL_BIT = 0x8000          # SPLSTATE_SHROUD_OF_FLAME = bit 47 -> word 1 bit 15
GOT_SPRITE = 0x31
N_POBJ = 4

CASE = {
    'name': 'CProjectileArea850690::ApplyToTargets',
    'short': 'ProjectileArea850690::ApplyToTargets',
    'exe': 0x575DF0,
    'ours': ('map', '?ApplyToTargets@CProjectileArea850690@@UAEXAAV?$list@'
                    'HV?$allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'sec_orig': 0x5701E0,
        'sec_ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z'),
        'got_orig': 0x45B680,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'getds_ours': ('map', 'CGameSprite::GetDerivedStats'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

EXE_OFF = {'game_in_chitin': 0x1C54, 'array': 0x372C}


def _plan(inp):
    """Indices where the walk calls GetObjectType, in order, under the
    exe semantics the case asserts (shroud: no early returns; a
    GetShare miss skips the target WITHOUT calling GetObjectType).
    Used ONLY to script the one-sided ours-only GetDerivedStats stub
    and the per-visit GetObjectType rets; any ours deviation desyncs
    the lockstep feed and shows up as a DIFF."""
    got = inp.get('got', ())
    hits = []
    for i in range(len(inp['targets'])):
        if inp.get('miss_at') == i:
            continue
        hits.append(i)
    return hits


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # Per-image seams: exe frozen from the listing, ours live from the
    # build PDB (c571a60 discipline).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {'game_in_chitin': layout.our_offsets(pdb, 'CBaldurChitin')
               ['m_pObjectGame'][0],
               'array': layout.our_offsets(pdb, 'CInfGame')
               ['m_cObjectArray'][0]}
    else:
        off = EXE_OFF

    this = blk_alloc(CASE['this_size'])
    lst = blk_alloc(0x40)
    game = blk_alloc(0x3740)            # spans both sides' array offsets
    pobjs = [blk_alloc(0xA20) for _ in range(N_POBJ)]
    lref = lst if side == 'orig' else lst + 4   # VC6 head at +4, ours at +0
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('targets', lref, 0, 'ref')])
    # Fake vtable: [this+0] -> table at this+0x600; slot +0x98 -> the
    # side's real CreateSecondary (stubbed there).
    m.set_this(0, struct.pack('<I', this + 0x600))
    m.set_this(0x600 + 0x98, struct.pack('<I', addrs['sec_' + side]))

    # chitin -> game -> object array (GetShare's `this` is masked; only
    # the read path must be mapped on both sides)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', game))
    m.uc.mem_write(game + off['array'], struct.pack('<I', game))

    # sprite fixtures: fake vtable (slot +4 = GetObjectType stub) and the
    # spellStates word 1 at +0xA10 -- the exe reads it inline (derived
    # base po+0x920, bitset word 1 +0xF0), ours reads it through the
    # one-sided GetDerivedStats stub ret'ing po+0x920.
    got = inp.get('got', ())
    for i, po in enumerate(pobjs):
        m.uc.mem_write(po, struct.pack('<I', po + 0x10))
        m.uc.mem_write(po + 0x14, struct.pack('<I', addrs['got_' + side]))
        dw = inp['spell'][i] if i < len(inp['spell']) else 0
        m.uc.mem_write(po + 0xA10, struct.pack('<I', dw))

    # input list (VC6 and MSVC2022 nodes share {next,prev,val}; one
    # physical chain serves both sides via the lref trick)
    anchor = lst + 0x20
    m.uc.mem_write(lst + 4, struct.pack('<I', anchor))
    m.uc.mem_write(lst + 8, struct.pack('<I', len(inp['targets'])))
    nodes = []
    for value in inp['targets']:
        node = blk_alloc(0x10)
        m.uc.mem_write(node + 8, struct.pack('<I', value))
        nodes.append(node)
    chain = [anchor] + nodes + [anchor]
    for i, n in enumerate(chain[1:-1], start=1):
        m.uc.mem_write(n + 0, struct.pack('<I', chain[i + 1]))  # next
        m.uc.mem_write(n + 4, struct.pack('<I', chain[i - 1]))  # prev
    m.uc.mem_write(anchor + 0, struct.pack('<I', chain[1]))
    m.uc.mem_write(anchor + 4, struct.pack('<I', chain[-2]))

    # GetShare: per-call object identity via rets_writes in lockstep
    # (slot 2 = &pObject); a rets-path default must carry NO writes --
    # default writes fire on EVERY call (machine._apply_stub).
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # mask this (array sub-object at drifted offsets) and the flag
          # byte (per-image THREAD_ASYNCH global), c572c60 precedent
          'arg_masks': [0, None, 0xFF, None, None]}
    miss = inp.get('miss_at')
    n = len(inp['targets'])
    if miss is None:
        gs['rets'] = [0] * n
        gs['rets_writes'] = [[(2, [pobjs[i]])] for i in range(n)]
    else:
        gs['rets'] = [2 if i == miss else 0 for i in range(n)]
        gs['rets_writes'] = [[(2, [pobjs[i]])] if i != miss else []
                             for i in range(n)]
    gs['default'] = {'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    got_stub = {'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': GOT_SPRITE}}
    hits = _plan(inp)
    if any((got[i] if i < len(got) else GOT_SPRITE) != GOT_SPRITE
           for i in hits):
        got_stub['rets'] = [got[i] if i < len(got) else GOT_SPRITE
                            for i in hits]
    m.add_stub(got_stub)

    # ours only: the real one-instruction GetDerivedStats, stubbed
    # one-sided inline_ok (the exe reads [po+0xA10] inline); rets carry
    # each visited sprite's own derived base so ours' bitset read lands
    # on the same planted dword.
    if side == 'ours':
        ds = [pobjs[i] + 0x920 for i in hits
              if (got[i] if i < len(got) else GOT_SPRITE) == GOT_SPRITE]
        m.add_stub({'name': 'CGameSprite::GetDerivedStats', 'kind': 'code',
                    'addr': addrs['getds_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'rets': ds, 'default': {'ret': 0}})

    m.add_stub({'name': 'CProjectileArea::CreateSecondary', 'kind': 'code',
                'addr': addrs['sec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-empty':            dict(targets=(), spell=()),
    'set2-single-strike':    dict(targets=(0x11,), spell=(0,)),
    'set3-in-state':         dict(targets=(0x22,), spell=(0x8000,)),
    'set4-nonsprite':        dict(targets=(0x22,), spell=(0,), got=(0x30,)),
    'set5-moldbit-strike':   dict(targets=(0x22,), spell=(0x4000,)),
    'set6-mixed-all-visited': dict(targets=(0x11, 0x22, 0x33),
                                   spell=(0, 0x8000, 0),
                                   got=(GOT_SPRITE, GOT_SPRITE, 0x30)),
    'set7-two-strikes':      dict(targets=(0x11, 0x22), spell=(0, 0)),
    'set8-miss-first-continues': dict(targets=(0x11, 0x22), spell=(0, 0),
                                      miss_at=0),
    'set9-strike-miss-intate': dict(targets=(0x11, 0x33, 0x22),
                                    spell=(0, 0, 0x8000), miss_at=1),
}
