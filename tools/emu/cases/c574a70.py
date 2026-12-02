"""0x574A70 CProjectileArea850114::CProjectileArea850114(this) -- effect 449
(Call Lightning) area ctor; radius comes from .rdata.

Vanilla: `mov eax,[0x84f1bc]; push esi; mov esi,ecx; push eax;
call 0x56edd0; mov [esi],0x850114; mov cx,word [0x84f084];
mov word [esi+0x2ae],cx; mov eax,esi; pop esi; ret` -- the base ctor
gets the WORD at 0x84F1BC (256, verified in the image), the leaf then
stores the WORD at 0x84F084 (275, verified) over m_nRadius.  Both
constants are real image reads on the exe side (the emu maps the whole
iwd2.exe image), and ours (src/CProjectileArea.cpp:1591) uses the same
literals.

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
256 argument is compared on the call.  field_mapped through
CProjectileArea: the leaf's m_nRadius word write is compared at each
side's own offset.  No stack args; plain ret on the exe side, returns
'ptr' (eax = this).
"""

CASE = {
    'name': 'CProjectileArea850114::CProjectileArea850114',
    'short': 'CProjectileArea850114::ctor',
    'exe': 0x574A70,
    'ours': 'CProjectileArea850114::CProjectileArea850114',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    return m


SETS = {
    'set1-ctor': dict(),
}
