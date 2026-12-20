"""0x443050 CColorEffects::Marshal -- pack the list into an 8-byte-per-record
buffer (inverse of 0x4430A0).

Vanilla 0x443050-0x44309C (76 B, thiscall ret 4):
`mov dword [ebx],0` @0x443059 (ppData = NULL first);
`mov edi,[esi+0xC]` @0x44305f, `shl edi,3` @0x443062 (nSize = count*8);
`test edi,edi; jle 0x443097` @0x443064 (SIGNED compare, empty arm skips
allocation and returns 0);
`push edi` + `call 0x7fc95b` (operator new, cdecl `add esp,4` @0x443071)
@0x44306a;
head `mov ecx,[esi+4]` @0x44306e, NULL-list guard `test ecx,ecx; je
0x443095` @0x443074;
walk @0x44307c: element = [node+8] @0x44307f, next = [node] @0x443081,
TWO dword copies `mov ebp,[esi]` / `mov [edx],ebp` @0x443081/0x443085 and
`mov esi,[esi+4]` / `mov [edx+4],esi` @0x443087/0x44308a (the packed
struct layout equals the packed record layout: m_effectType@0, m_range@1,
m_tintColor@2 dword, m_periodLength@6), `add edx,8` @0x44308d;
`mov dword [ebx],eax` @0x443095 (ppData = buffer);
`mov eax,edi` @0x443097, ret 4 @0x44309c.
No RemoveAll, no element mutation -- pure read of (count, head-chain).

Ours 0x4a77d0-0x4a7831 (map ?Marshal@CColorEffects@@QAEIPAPAE@Z, thiscall
ret 4): `mov dword [ebx],0` @0x4a77db; `mov edi,[esi+0xC]` @0x4a77e1,
`shl edi,3` @0x4a77e4, `test edi,edi; jle 0x4a782b` @0x4a77e7;
`push edi` + `call 0x40c536` (jmp ??_U@YAPAXI@Z 0xb9cd17 -- operator
new[], NOT the scalar ??2 the Unmarshal row used) @0x4a77eb-0x4a77f4;
head `mov esi,[esi+4]` @0x4a77f1, NULL guard `je 0x4a7829` @0x4a77fa;
walk @0x4a7801: element = [node+8], next = [node] @0x4a7807, per-record
stores byte [ecx] @0x4a7809/0x4a780c, byte [ecx+1] @0x4a780f/0x4a7813,
dword [ecx+2] @0x4a7816/0x4a7819, byte [ecx+6] @0x4a781c/0x4a781f
(byte/byte/dword/byte == the exe's two dword copies); `mov [ebx],eax`
@0x4a7829, `mov eax,edi` @0x4a782b, ret 4 @0x4a7831.

Fixture: `this` = blk 0x1C CPtrList planted with a real node chain
(CNode {pNext@0, pPrev@4, data@8}, c4808a0 layout precedent) whose
elements are 8-byte blocks packed '<BBIB' (same packing as c4430a0's
records); ppData = a 4-byte out cell pushed by 'ref'; operator new
stubbed bump_new on BOTH sides (cdecl nargs 1 pop 0) so the nSize-byte
buffers land at identical addresses (c4808a0 rule; c4430a0/c442ea0
precedent).  No other stubs: the walk is real code on both sides.

Verdict: EQUAL(state) expected -- same final buffer bytes, but the copy
granularity differs (exe TWO dword copies @0x443081-0x44308a vs ours
byte/byte/dword/byte) -> store-sequence compare falls to state.
vptr_norm is OFF: Marshal stores no vptr/image pointer, and tint VALUES
like 0x00808000 (planted in the elements) fall in the image range the
zap pass would corrupt (row-7 lesson, c4430a0 precedent).
Returns 'int' (ULONG nSize compared).  Sets vary the planted chain
(count 0/1/3/5, 0x00/0xFF extremes, high-bit tints).
"""

import struct

EXE_NEW = 0x7FC95B

CASE = {
    'name': 'CColorEffects::Marshal',
    'short': 'CColorEffects::Marshal',
    'exe': 0x443050,
    'ours': '?Marshal@CColorEffects@@QAEIPAPAE@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    # Marshal stores no vptr or image pointer (see docstring).
    'vptr_norm': False,
    'extra': {
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    recs = inp['recs']
    n = len(recs)
    nodes = [blk_alloc(0xC) for _ in recs]
    elems = [blk_alloc(8) for _ in recs]
    out = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pData', out, 4, 'ref')])
    head = nodes[0] if n else 0
    tail = nodes[-1] if n else 0
    # CObList fields at +4 head, +8 tail, +0xC count, +0x10 free,
    # +0x14 blocks (c4808a0 layout precedent, planted identically both
    # sides).
    m.set_this(4, struct.pack('<IIIII', head, tail, n, 0, 0))
    for i, (typ, rng, tint, period) in enumerate(recs):
        pnext = nodes[i + 1] if i + 1 < n else 0
        pprev = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', pnext, pprev,
                                             elems[i]))
        m.uc.mem_write(elems[i], struct.pack('<BBIB', typ, rng, tint,
                                             period))

    # operator new -- bump_new keeps the nSize-byte buffer allocation
    # at identical addresses on both sides (c4808a0 rule).
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'arg_masks': [None],
                  'action': 'bump_new'}
    m.add_stub(dict(new_common, addr=addrs['new_orig']))
    m.add_stub(dict(new_common, addr=addrs['new_ours']))
    return m


SETS = {
    # count 0: jle arm, no allocation, ppData stays NULL, return 0.
    'empty': {'recs': ()},
    # one record.
    'one': {'recs': ((2, 0, 0x00FF8000, 30),)},  # lint: ok (tint color value)
    # three records: all-zero fields, 0xFF extremes, tint straddling
    # the exe's two dword copies (bytes 2-5).
    'three': {'recs': ((0, 0, 0, 0), (0xFF, 0xFF, 0xFFFFFFFF, 0xFF),
                       (1, 0x80, 0x00808000, 60))},
    # five records: tint values from the c4430a0 Unmarshal sets
    # (round-trip shape), including in-image-range values the
    # vptr_norm zap pass would corrupt.
    'five': {'recs': ((2, 0x10, 0x00C0C0C0, 5),  # lint: ok (tint color value)
                      (0x3F, 0xC0, 0x00FF0000, 10),  # lint: ok (tint color value)
                      (0, 0xFF, 0x00FF8000, 15),  # lint: ok (tint color value)
                      (0xFF, 0, 0x007FFFFF, 20),
                      (0x7F, 0x81, 0xFFFFFFFF, 25))},
}
