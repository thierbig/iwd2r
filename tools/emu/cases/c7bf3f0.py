"""0x7BF3F0 CVidPalette::SetPaletteEntry(sret, nEntry, rgbColor) -> RGBQUAD.

Overwrites one 256-entry master-palette RGBQUAD from a COLORREF and
returns the previous entry through the hidden sret.  Both sides use the
same ABI -- ret 0xC = 3 stack dwords (sret, USHORT nEntry, COLORREF
rgbColor), the sret pointer returned in EAX: exe 0x7bf3f6 mov
eax,[esp+8] / 0x7bf3f9 and eax,0xffff / 0x7bf3fd shl eax,2 / tail
0x7bf423 mov eax,[esp+0x10] + 0x7bf427 mov [eax],edi (old dword, read
at entry BEFORE the byte stores) + 0x7bf42b ret 0xC; ours 0x846137 mov
esi,[ebp+8] (sret) / 0x846142 mov eax,[edx+edi*4] (old) / 0x846145 mov
[esi],eax / 0x846163 mov eax,esi / 0x846169 ret 0xC.  Byte stores
touch only +0/+1/+2 of the entry (B=byte 0, G=+1, R=+2): exe
0x7bf416-0x7bf422, ours 0x84614a-0x846160 -- entry byte +3 (reserved)
is never written and the returned old dword keeps its verbatim byte 3,
so the fixture seeds reserved bytes nonzero to pin that.

nEntry masking: exe truncates the raw arg dword with and eax,0xffff;
ours movzx edi, word ptr [ebp+0xc] -- identical for any pushed dword,
covered by the 0x12345 set.  No stubs: neither side calls anything.
Expected verdict EQUAL per set (sret parked at the same stack-region
address on both sides, so even the returned pointer matches).
"""

import struct

CASE = {
    'name': 'CVidPalette::SetPaletteEntry',
    'short': 'SetPaletteEntry: overwrite one RGBQUAD, return the old',
    'exe': 0x7BF3F0,
    'ours': ('map', '?SetPaletteEntry@CVidPalette@@QAE?AURGBQUAD@@GI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,           # m_pPalette@8 dereferenced, not mapped
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # sret on both sides
    'extra': {},
}

SRET = 0x10030000               # parked returned-RGBQUAD slot (stack region)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    pal = blk_alloc(0x400)
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    eblk = blk_alloc(4)          # nEntry (pushed as a 4-byte arg slot)
    cblk = blk_alloc(4)          # rgbColor
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('sret', rblk, 4, 'val'), ('nEntry', eblk, 4, 'val'),
                 ('rgbColor', cblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('nEntry', 0, struct.pack('<I', inp['entry']))
    m.set_arg('rgbColor', 0, struct.pack('<I', inp['color']))
    # 256-entry master palette; byte 3 (reserved) seeded nonzero per set
    # so any stray write or masked-out old byte shows up in the state.
    seed = inp['palseed']
    words = b''.join(struct.pack(
        '<I', (seed << 24) | ((i * 0x04040404 + seed) & 0x00FFFFFF))
        for i in range(256))
    m.uc.mem_write(pal, words)
    m.set_this(8, struct.pack('<I', pal))   # m_pPalette
    return m


SETS = {
    # shadow entry (the one every CGameAnimationType caller uses)
    'shadow-entry': dict(entry=1, color=0x00102030, palseed=0x5A),
    # first entry
    'entry-0': dict(entry=0, color=0x00C0FFEE, palseed=0x11),
    # last entry
    'entry-255': dict(entry=255, color=0x00000000, palseed=0x7E),
    # mid-range entry inside the sub-range band
    'entry-88': dict(entry=88, color=0x00FF8040, palseed=0xA5),  # lint: ok (COLORREF value)
    # COLORREF with a nonzero high byte: stores must ignore it and the
    # returned old dword must keep its seeded reserved byte
    'color-reserved-byte': dict(entry=7, color=0xFF102030, palseed=0x63),
    # raw arg dword above 0xffff: exe and 0xffff / ours movzx word
    'entry-truncated': dict(entry=0x12345, color=0x00341278, palseed=0x2C),
}
