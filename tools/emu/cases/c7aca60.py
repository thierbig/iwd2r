"""0x7ACA60 CVidImage::CVidImage -- differential emu case.

thiscall ctor, 0x7ACA60-0x7ACC25 (+ shared epilogue).  The exe (annotate
disasm): SEH frame; word default-nType global 0x85E848 pushed for the
nested CVidPalette::CVidPalette (0x7BEEA0) on the member at this+4;
m_nFxSurface [this]=-1 (0x7ACA91); rgbTintColor [this+0x28]=0xFFFFFF;
rgbAddColor [this+0x2C]=0; rgbLightColor built as (1<<s)|(1<<s)<<8|
(1<<s)<<16 with s = byte global 0x85E856; six zero-fills over
pRangeTints/pRangeAdds/pRangeLights/aRange*Periods (inline rep stos);
suppressTints [this+0x9F]=0; then m_nBlendTableRefs++ on 0x9068F8 and
on the 0-> transition the blend-table build INLINED into the ctor
(operator_new(0x20000) -> 0x9060F0, NULL check, the same triple loop as
0x7ACCB0).  Ours (src/CVidImage.cpp 74) matches field-for-field; the
table build stays a real call to ?BuildBlendTable@CVidImage@@SAHXZ
(c7accb0) and the zero-fills compile to CRT memsets.

Layout -- sizeof(CVidImage)=0xA0 both sides (pack(2): 0x28 header +
CVIDIMG_PALETTEAFFECT 0x78).  this is garbage-seeded 0x99 across all
0xA0 bytes: every member write the ctor makes is proven by the write
lane.

Stub contract -- three stubs, per-side addresses, SAME NAMEs:
  CVidPalette_ctor  nested member ctor (c7beea0 territory), plain ret,
                    inline_ok -- the member's field writes are out of
                    scope on both sides symmetrically.
  operator_new      exe 0x7FC95B / ours ??_U@YAPAXI@Z, ret the fixed
                    heap block (0x20000 does not fit the blk area);
                    'refs0'/'refs3' ret block, 'refs0-fail' ret 0.
  memset            OURS-side only (iat 'fill'): the exe inlines its
                    zero-fills; ours' CRT import.  The zero bytes land
                    in the write lane on both sides regardless.
BuildBlendTable is deliberately NOT stubbed: exe side it is inlined
(no call exists), ours side it runs live, so the refs0 set compares
all 0x20000 table bytes through the shared stub allocator.

Static seeding -- m_nBlendTableRefs (exe 0x9068F8 / ours
?m_nBlendTableRefs@CVidImage@@2HA) and m_pBlendTable (0x9060F0 / map)
seeded per side via CASE['extra'] and watched as image lanes; both
globals land in the final state.

Data defaults cross-checked before casing: exe word 0x85E848 = 0 ==
ours TYPE_RESOURCE (push value is swallowed by the stub anyway), exe
byte 0x85E856 = 3 == ours CVidPalette::LIGHT_SCALE = 3.

Sets (the operator-new ret flips between refs0 and refs0-fail; refs3
flips the refs gate):
  refs0      first image: table built, global = block, refs 0->1
  refs0-fail new returns NULL: global stays 0, no fill, refs 0->1
  refs3      table already referenced: no allocation, refs 3->4
"""
import struct

EXE_BLEND = 0x9060F0          # CVidImage::m_pBlendTable
EXE_REFS = 0x9068F8           # CVidImage::m_nBlendTableRefs
EXE_PAL_CTOR = 0x7BEEA0       # CVidPalette::CVidPalette
EXE_NEW = 0x7FC95B            # operator new (VC6, one for all flavors)
THIS_SIZE = 0xA0              # 0x28 + CVIDIMG_PALETTEAFFECT 0x78 (pack 2)

CASE = {
    'name': 'CVidImage::CVidImage',
    'short': 'Ctor: palette member + paletteAffects init + blend gate',
    'exe': 0x7ACA60,
    'ours': ('map', '??0CVidImage@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVidImage',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',
    'extra': {
        'nw': EXE_NEW,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
        'pc': EXE_PAL_CTOR,
        'pc_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'refs': EXE_REFS,
        'refs_ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'),
        'blend': EXE_BLEND,
        'blend_ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
        # memset exists only in OURS' import table (the exe's CRT is
        # statically linked and inlines it) -- ours-side stub only
        'ms_ours': ('import', 'memset'),
    },
    'image': [
        {'name': 'refs', 'orig': EXE_REFS,
         'ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'), 'size': 4},
        {'name': 'blend', 'orig': EXE_BLEND,
         'ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'), 'size': 4},
    ],
}


def build(side, inp, pe, addrs, ctx):
    from machine import HEAP_LO, HEAP_SZ, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    table = HEAP_LO + HEAP_SZ - 0x30000
    assert table + 0x20000 <= HEAP_LO + HEAP_SZ
    this = blk_alloc(0xA0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.add_stub({'name': 'CVidPalette_ctor', 'kind': 'code', 'addr': a('pc'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': this + 4}, 'inline_ok': True})
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0 if inp.get('fail') else table},
                'inline_ok': True})
    if side != 'orig':                 # exe inlines its memsets (static CRT)
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': a('ms'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    m.uc.mem_write(this, b'\x99' * THIS_SIZE)
    m.uc.mem_write(a('refs'), struct.pack('<I', inp.get('refs', 0)))
    m.uc.mem_write(a('blend'), struct.pack('<I', 0))
    return m


SETS = {
    'refs0': dict(refs=0),
    'refs0-fail': dict(refs=0, fail=1),
    'refs3': dict(refs=3),
}
