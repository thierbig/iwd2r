"""0x7ACD70 CVidCell::CVidCell(void) -- differential emu case
(evidence docs/evidence/7ACD70.md; scratch listings /tmp/t129/,
addresses listing-verified).

Exe default ctor 0x7acd70 (SEH, this = esi, returns this):
  base CVidImage ctor  lea ecx,[esi+4] call 0x7aca60   0x7acd95
  CResRef ctor +0xAC   (ebx = esi+0xac) call 0x78a960  0x7acda8
  m_resRef = ""        operator= 0x78ad40, empty-string
                       constant 0x8c5cf8               0x7acdad-dbf
  +0xa8 = 0 0x7acdb9; +0xa4 = 0 0x7acdc4
  CResRef ctor +0xBC   (ebp = esi+0xbc) call 0x78a960  0x7acddb
  operator= +0xBC (temp) 0x7acde0-f2; +0xb8 = 0 0x7acdec;
  +0xb4 = 0 0x7acdfb; word +0xc4 = 0 0x7ace01; word +0xc6 = 0
  0x7ace08; +0xcc = 0 0x7ace0f; +0xd0 = 0 0x7ace15; +0xd6 = 0
  0x7ace1b
  vtable 0x85e6f4      0x7ace21; +0xc8 = 1 0x7ace27; byte +0xd4
  = 1 0x7ace2d; mov eax,esi 0x7ace33; ret 0x7ace43.

Ours 0x81c400 (ebp frame + /GS cookie + SEH, this = edi, src/
CVidCell.cpp marked #binary-identical): identical stores -- base
ctor ILT 0x4168ce -> 0x82d560, CResRef ctor ILT 0x40e435 ->
0x6f0c90, operator= ILT 0x407347 -> 0x6f0d90
(??4CResRef@@QAE?AV0@PBD@Z) with OUR empty-string constant
0xc494eb; mov eax,edi 0x81c4cb; cookie check 0x40c590
0x81c4f0; ret 0x81c4f8.

Base ctor comparison, all driven by raw image data that is
BYTE-IDENTICAL in both PEs (read + compared before writing this
case): the allocate-helper argument word 0x85e848 / 0xc7d8f8 = 0
-> both take the arg==0 arm (NO operator new/delete fires);
replicate byte 0x85e856 / 0xc7d8fe = 0xff -> +0x30 = 0xffffffff
(exe shl/or idiom 0x7acaa5-acd, ours mov 0x100/shl/bts idiom
0x82d5b2-cb -- same value); zero-fill size word 0x85e84e /
0xc7d900 = 7 -> 7*4 = 28 bytes at +0x34 and again at +0x58.  The
exe fills INLINE rep stosd/stosb (0x7acad2-e8...), ours calls
memset through the IAT thunk 0xbc94d9 (jmp [0x1036a28]) --
store ORDER differs, final state matches (order-blind compare,
Task 124 precedent), so the only stub is ours-side memset
'fill' (records the synthetic bytes; inline_ok, single-side).

Everything else runs as REAL code on both sides: exe callees
0x7aca60 / 0x7beea0 / 0x7bef30 / 0x78a960 / 0x78ad40 are
in-image, ours' ILT thunks execute as ordinary code.

SETS: one -- a default ctor has no inputs; the compared payload
is the full post-construction state of the 0x120-byte object
plus eax = this ('returns': 'ptr').
"""

import struct

CASE = {
    'name': 'CVidCell::CVidCell',
    'short': 'VidCell::ctor',
    'exe': 0x7ACD70,
    'ours': ('map', '??0CVidCell@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    # ctor stores the own-image vtable (exe 0x85e6f4 0x7ace21, ours
    # 0xc7ca74) -- vptr_norm zeroes it per side; the comparison then
    # asks "vptr stored at +0", not "same address".
    'vptr_norm': True,
    # EXCEPT m_cPalette and m_paletteAffects, which are plain data the
    # zap must compare by value: the zap zeroes every 'this' store
    # whose value lands inside the side's own image span, and ours'
    # rebuild image is bigger (ends ~0xEB5000 vs the exe's ~0x8C0000),
    # so the TINT COLOR CONSTANT 0xffffff stored by both ctors
    # (CVidPalette member +0x10 = outer +0x18: exe mov dword
    # [esi+0x10],0xffffff 0x7beec1, ours same 0x843999;
    # m_paletteAffects.rgbTintColor = outer +0x2C: exe 0x7aca97, ours
    # 0x82d5a4) falls inside OURS' span while missing the exe's, and
    # the heuristic would eat it and fake a DIFF (+0x18/+0x2c read 0
    # on ours, 0xffffff on orig).  'vptr_keep_members' exempts the
    # members; the stores still compare by value on both sides
    # (c48c310 m_dwFlags / 0x52CCE0 m_strikeRange precedent), and the
    # two real image vptrs stay normalized.
    'vptr_keep_members': ['m_cPalette', 'm_paletteAffects'],
    # eax = this on both sides (exe mov eax,esi 0x7ace33, ours mov
    # eax,edi 0x81c4cb).
    'returns': 'ptr',
    'extra': {
        'memset_ours': ('import', 'memset'),
        # lazy one-time 128KB palette-ramp table: exe base ctor tail
        # test-incs counter [0x9068f8], old==0 -> push 0x20000, call
        # operator new 0x7fc95b 0x7acba0 -> global [0x9060f0], then a
        # pure-computation 0x40 x 0x800 byte-table build (0x7acbb1-ea).
        # ours 0x82d656-67 same counter pattern -> ILT 0x4137c8 -> jmp
        # 0x82eec0 helper: push 0x20000, call operator new[] via ILT
        # 0x40c536 -> ??_U@YAPAXI@Z 0xb9cec7 -> global [0x102ae38],
        # identical table build 0x82eee0+.  CRT heap cannot run in the
        # emu (fs-relative TEB reads) -> bump_new both sides; the
        # counter/global stores are image-lane (invisible to
        # final_state), the table bytes are block writes and compare.
        'op_new_orig': 0x7FC95B,
        'op_new_ours': ('map', '??_U@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    # lazy static palette-ramp init (see CASE['extra'] note): stub the
    # allocation on both sides -- exe scalar operator new, ours'
    # operator new[] -- bump_new zeroes the 128KB so the table build
    # starts equal.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['op_new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    if side == 'ours':
        # exe fills the base-ctor arrays with inline rep stos; ours
        # calls memset through the IAT -- single-side stub, 'fill'
        # records synthetic bytes comparable to the exe's real writes.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'fill'})
    return m


SETS = {
    'A-default': {},
}
