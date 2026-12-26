"""0x710000 CGameObject85BF7C::~CGameObject85BF7C()

Destroys a shattered/gibbed creature chunk (vtable 0x85BF7C class,
src/CGameChunk.cpp:47).  The exe (0x710000) tears down: SEH frame;
~CSound at +0xA0 (0x7A8E20); the embedded CGameAnimation member at
+0x7E INLINED (vptr reset to 0x84F1B8, then if the +0x82 type pointer
is non-NULL a virtual deleting dtor vcall push 1 through slot 0 of its
vtable -- the exe CGameAnimationType vftable is 0x84EF8C, slot 0 raw
dword 0x55D240); then the CGameObject base INLINED (vptr reset to
0x8486B0, direct CGameObject::RemoveFromArea 0x4C7F60, ~CString of the
+0x20 name member 0x7FCC1A).

ours (??1CGameObject85BF7C@@UAE@XZ) has the SAME teardown with
different shapes: member-vptr store first; ~CSound out-of-line
(ILT 0x40ECA5 -> 0x7E72D0); ~CGameAnimation OUT-OF-LINE (ILT
0x40BAB4 -> 0x4E96A0 -- body byte-shape identical to the exe's inline:
vptr write, +4 type pointer test, push 1 vcall); tail-jmp into the
base dtor ??1CGameObject@@UAE@XZ (ILT 0x40735B -> 0x5A3750, SEH +
security cookie + vptr 0xCA877C + RemoveFromArea + ~CString via ILT
chain -> 0x942DD0).  The harness's FS/TIB support makes both SEH
frames execute naturally (writes land in the TIB, not compared).

Fixture contract (inlining-asymmetry doctrine):
- ours' out-of-line member/base dtors run UNSTUBBED so their real
  bodies execute; the shared leaf callees are stubbed under one
  compared name per side: ~CSound, CGameObject::RemoveFromArea,
  ~CString, and the animation deleting dtor.  ours' internal thunk
  chains resolve naturally and land on the map-symbol stubs.
- vptr_norm absorbs every vptr write at any offset (exe 0x84F1B8 /
  0x8486B0 vs ours 0xCA1E3C / 0xC9E99C / 0xCA877C); the compare is
  final-state + ret + call records, so the write-order difference
  (ours stores the member vptr before ~CSound, the exe after) does
  not matter.
- The CGameAnimationType heap object is planted by hand (no ctor
  runs): an 8-byte scratch block, [anim] = anim+4 (its vtable
  pointer), [anim+4] = the per-side deleting-dtor address (exe raw
  dword of vftable 0x84EF8C slot 0; ours ??_ECGameAnimationType map
  symbol).  The +0x82 member (exe listing literal 0x82; ours
  layout.nested_offset('m_animation','m_pAnimation')) is written with
  the block address; anim-null zeroes it -- the flip: the vcall must
  fire compared on the taken sets and NOT on anim-null (control-flow
  proof, --verbose).
- m_ptExact is prefilled in the preserve set: neither side's teardown
  may clobber untouched members (state compare).
- Offsets: exe listing literals on orig; layout on ours (live, no
  ours literals).
returns 'void'.
"""
from pathlib import Path
from struct import pack

EXE_ANIM_PTR = 0x82      # CGameAnimation::m_pAnimation (exe listing)
EXE_PTEXACT = 0x8C       # m_ptExact (exe listing)

CASE = {
    'name': 'CGameObject85BF7C::~CGameObject85BF7C',
    'short': 'CGameObject85BF7C::~CGameObject85BF7C',
    'exe': 0x710000,
    'ours': ('map', '??1CGameObject85BF7C@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x104,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'snd_orig': 0x7A8E20,   # ~CSound
        'snd_ours': ('map', '??1CSound@@UAE@XZ'),
        'rmf_orig': 0x4C7F60,   # CGameObject::RemoveFromArea
        'rmf_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'str_orig': 0x7FCC1A,   # ~CString (MFC release/free)
        'str_ours': ('map', '??1CString@@QAE@XZ'),
        'anim_orig': 0x55D240,  # vftable 0x84EF8C slot 0 raw dword
        'anim_ours': ('map', '??_ECGameAnimationType@@UAEPAXI@Z'),
        'vtbl_orig': 0x85BF7C,  # CGameObject85BF7C vftable
        'vtbl_ours': ('map', '??_7CGameObject85BF7C@@6B@'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, blk_alloc, Machine

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)

    this = blk_alloc(size)
    anim = blk_alloc(8)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # no ctor runs: plant the receiver's vtable pointer (the dtor
    # overwrites it per side; vptr_norm normalizes) ...
    m.uc.mem_write(this, pack('<I', addrs['vtbl_' + side]))
    # ... and the CGameAnimationType heap object its +0x82 pointer
    # targets: [anim] = vtable pointer = anim+4, [anim+4] = slot 0
    m.uc.mem_write(anim, pack('<II', anim + 4, addrs['anim_' + side]))

    # per-side offsets: exe listing literals on orig, layout on ours
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        o_aptr = EXE_ANIM_PTR
        o_pt = EXE_PTEXACT
    else:
        o_aptr = layout.nested_offset(pdb, 'CGameObject85BF7C',
                                      ('m_animation', 'm_animation'))
        og = layout.our_offsets(pdb, 'CGameObject85BF7C')
        o_pt = og['m_ptExact'][0]
    m.uc.mem_write(this + o_aptr, pack('<I', anim if inp['ap'] else 0))
    m.uc.mem_write(this + o_pt, pack('<I', inp['pv']))

    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rmf_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['str_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # the in-~CGameAnimation vcall (push 1 through vtable slot 0 of
    # the +0x82 type object) -- fires only when the pointer is set
    m.add_stub({'name': 'CGameAnimationType deleting dtor',
                'kind': 'code', 'addr': addrs['anim_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(ap=1, pv=0)
    base.update(kw)
    return base


SETS = {
    # base: type pointer set -> the deleting-dtor vcall fires on both
    # sides (ours through its out-of-line ~CGameAnimation body)
    'base': _s(),
    # the flip: NULL type pointer -> no vcall on either side
    # (control-flow proof)
    'anim-null': _s(ap=0),
    # untouched members must survive the teardown on both sides
    'preserve': _s(pv=0x11223344),
}
