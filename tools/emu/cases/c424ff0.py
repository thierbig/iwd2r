"""0x424FF0 CBaldurChitin::PreLoadFonts() -> void.

Font preload (survey row; ours src/CBaldurChitin.cpp:1701).
Listing 0x424ff0..0x425035 (exe, all boundaries verified) vs ours
0x48f820..:

    sub esp, 8                          local CResRef (8 bytes)
    CResRef cResRef("NORMAL")           ctor exe 0x78a990 (ecx=&local,
                                        arg 0x8a7008 "NORMAL"), 0x424fff
    field_4A34.SetResRef(cResRef,       exe 0x793170 receiver esi =
        0, 1)                           this+0x4a34 (0x42500c add esi,0x4a34),
                                        args push 1/push 0/push &local
                                        (0x425004..0x425015): (resref,
                                        bDoubleSize=0, bSetAutoRequest=1)
    field_4A34.SetColor(0xFFFFFF,       exe 0x7930f0 (0x425025), args
        0, 0)                           push 0/push 0/push 0xffffff ->
                                        (fg=0xffffff, bg=0, force=0)
    field_4A34.RegisterFont()           exe 0x7a05a0 (0x42502c), no args,
                                        int return discarded
    add esp, 8 / ret                    0x425032/0x425035

ours' source matches the shape 1:1 -- no src change.  field_4A34 is
the CVidFont embed: exe receiver = this+0x4A34 (0x42500c add esi,0x4a34)
but ours' live offset is 0x4A58 -- the same pre-existing +0x24
CBaldurChitin drift documented over m_cBaldurMessage (exe 0x4888 vs
ours 0x48AC, 4257B0.md/425C10.md); the three CVidFont receiver lanes
are MASKED over it (row-10 rule) and build() asserts ours' live
offset == exe literal + 0x24 so the drift stays pinned, not silent.
All four callees are annotated in ours' src with these exe addresses
(CResRef.cpp:15, CVidFont.cpp:206/182/556).

Comparison surface = the 4-call stream + arg lanes.  Every callee is
stubbed REAL both sides (exe code addresses / ours map symbols):

* CResRef::CResRef(const char*) -- receiver lane live (`STACK*`
  token: the local sits on the emulated stack both sides), literal
  arg compared by arg_cstr ('cstr:NORMAL' -- each side pushes its own
  .rdata address, bytes must match).  Stubbed with action
  'assign_ecx' deref=False so the stub RETURNS ECX (= &temp): ours'
  clang emits `push eax` for the SetResRef ref arg (0x48f848 -- its
  ctor convention leaves `this` in EAX), so a plain ret-0 stub would
  hand SetResRef a null pointer; the exe re-derives the address
  itself (`lea eax,[esp+0xc]` 0x425008) so returning ECX is a no-op
  there.  The stub's 4-byte store lands in the temp's stack slot --
  dropped by keep() like every other stack write.
* CVidFont::SetResRef -- receiver lane MASKED (exe this+0x4a34 vs
  ours this+0x4a58, the documented +0x24 CBaldurChitin drift, see
  above), resref lane 'STACK*', the two BOOL lanes live (0, 1).
* CVidFont::SetColor -- receiver masked over the same drift,
  (0xffffff, 0, 0) live.
* CVidFont::RegisterFont -- receiver masked, int return scripted
  per set (the body discards it; the stream records it).

The body is straight-line with fixed literals, so the only walk
variation available is the RegisterFont return lane; three sets
exercise determinism plus distinct ret records.  `this` is one
chitin blk; no other image memory is touched on either side.

Expected verdicts: all three sets EQUAL.
"""

from pathlib import Path

CASE = {
    'name': 'CBaldurChitin::PreLoadFonts',
    'short': 'PreLoadFonts',
    'exe': 0x424FF0,
    'ours': ('map', '?PreLoadFonts@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ctor': 0x78A990,          # exe CResRef::CResRef(const char*)
        'ctor_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'setres': 0x793170,        # exe CVidFont::SetResRef
        'setres_ours': ('map', '?SetResRef@CVidFont@@QAEXABVCResRef@@HH@Z'),
        'setcol': 0x7930F0,        # exe CVidFont::SetColor
        'setcol_ours': ('map', '?SetColor@CVidFont@@QAEXIIH@Z'),
        'regfont': 0x7A05A0,       # exe CVidFont::RegisterFont
        'regfont_ours': ('map', '?RegisterFont@CVidFont@@QAEHXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        off = layout.our_offsets(pdb, 'CBaldurChitin')
        # exe embed at +0x4A34 (0x42500c add esi,0x4a34; CBaldurChitin.h:202
        # pin); ours sits +0x24 higher (0x4A58) -- the pre-existing CBaldurChitin
        # layout drift documented over m_cBaldurMessage (4257B0.md:62-65).
        assert off['field_4A34'][0] == 0x4A34 + 0x24

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CResRef::CResRef(const char*)', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_cstr': [None, True], 'action': 'assign_ecx',
                'deref': False, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidFont::SetResRef', 'kind': 'code',
                'addr': a('setres'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidFont::SetColor', 'kind': 'code',
                'addr': a('setcol'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidFont::RegisterFont', 'kind': 'code',
                'addr': a('regfont'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'rets': [inp['regret']]})
    return m


W = dict(regret=0)

SETS = {
    'reg-0': dict(W),
    'reg-5': dict(W, regret=5),
    'reg-neg': dict(W, regret=-1),
}
