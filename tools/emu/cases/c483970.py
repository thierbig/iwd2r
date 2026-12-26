"""0x483970 CGameDialogSprite::ClearMarshal.

Differential check for the dialog reset (thiscall, no stack args --
exe 0x483970-0x4839ff, plain ebp-free frame):

  * exe scalar stores in order: [this+0x30]=0 / [this+0x34]=0 /
    [this+0x4c]=6 / [this+0x50]=0 (dialogFreeze fields), then
    `m_file = ""` -- call 0x78ad40 (CResRef::operator=(const char*),
    hidden by-value return buffer at [esp+4], empty-resref constant
    0x8c5cf8, ecx = this) whose real body zeroes m_file[0..8];
    then [this+0x3c]=0 (waitingForResponse), [this+0x38]=0
    (currentEntryIndex), [this+0x40]=[0x84c960] (responseMarker,
    global holds 0xffffffff in the image -- probe verified).
  * loop re-reading [this+0x10] (m_dialogEntries.m_nSize) each
    iteration: entry = [[this+0xc]+i*4]; if non-NULL,
    `push 1; call [eax+4]` -- the CGameDialogEntry scalar deleting
    dtor through vtable slot 1 (exe vtable 0x848fc4, slot 1 =
    0x484660 -- probe verified).
  * tail: CPtrArray::SetSize(0,-1) 0x7fbc5f on m_dialogEntries
    (this+8) and again on m_dialogEntriesOrdered (this+0x1c); each
    frees m_pData and zeroes m_pData/m_nSize/m_nMaxSize
    (head+4/+8/+0xc).

ours (src/CGameDialog.cpp:508, marker // 0x483970; build disassembled
at 0x545d30): IDENTICAL scalar-store order; `m_file = ""` also a real
call (ILT 0x407347 -> ours' CResRef::operator=(const char*) 0x6f0cb0,
same zeroing contract); [this+0x40] gets a literal -1 instead of the
global read -- same value; the loop is the SAME instruction shape
(`mov eax,[ecx]; push 1; call [eax+4]`, vtable ??_7CGameDialogEntry@
0xc52574 slot 1 -> ILT 0x41e759 -> ??_GCGameDialogEntry 0x545530 --
probes verified); RemoveAll is FULLY INLINED twice: non-sized
??3@YAXPAX@Z (ILT 0x4062f8 -> 0xb9cdf5) frees m_pData, then
m_pData=0 / m_nMaxSize=0 / m_nSize=0.

EXPECTED VERDICT: EQUAL(state) BY DESIGN -- the only divergence is
teardown write ORDER on the array heads (exe: inside the stubbed
SetSize, m_pData/m_nSize/m_nMaxSize; ours: m_pData before the free
guard, m_nMaxSize then m_nSize after it).  Final state, delete
sequence and freed pointers match; write-seq order is compiler
lowering, the Task 124 rep-stosd-vs-memset precedent.

Stub plan:
  * CGameDialogEntry deleting dtor -- COMPARED (not inline_ok): it
    is the row's observable claim (which entries die, in what order,
    with the scalar-delete flag 1).  Paired at each side's real
    callee (exe 0x484660 / ours ??_GCameDialogEntry@@UAEPAXI@Z);
    nargs 1 (the stack flag; Task 130: thiscall nargs counts stack
    args only), pop 4 both sides.
  * exe-only CPtrArray::SetSize(0,-1) 0x7fbc5f -- inline_ok
    store_this planting the VC6 SetSize(0) contract (m_pData=NULL,
    m_nSize=0, m_nMaxSize=0) so the exe lane reaches the same final
    state ours' inlined RemoveAll writes; disclosed here because the
    free inside the real SetSize is invisible to the compare (both
    sides' frees are invisible: ours' goes through the no-action
    buffer-delete stub below).
  * ours-only operator delete(m_pData buffer) ??3@YAXPAX@Z --
    inline_ok no-action (intercepts the buffer free ours inlines).
    Single-side stubs never break equality; both are disclosed here.
  * m_file = "" runs REAL on both sides (no stub): exe 0x78ad40 and
    ours 0x6f0cb0 both zero m_file[0..8]; the hidden by-value return
    buffers are stack temps outside the tracked state.

SET COVERAGE (m_dialogEntries slots, 1 = live entry block / 0 =
NULL; ordered = m_dialogEntriesOrdered holds a live buffer so the
second tail teardown exercises its free path):
'empty' (count 0, no buffers); 'one_live'; 'one_null' (NULL guard);
'two_live' (delete order 0 then 1); 'two_mixed' (NULL first, live
second, ordered buffer live); 'empty_ordered_buf' (only the ordered
array's tail free).  Entries are planted with their REAL vtable so
the `call [eax+4]` dispatches to each side's real deleting dtor;
norm_vptr folds the per-side image addresses in the compare.
CHECK REACH: every live entry shows exactly one deleting-dtor call
with that entry's address and flag 1 on both sides; NULL slots and
'empty' show none.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameDialogSprite::ClearMarshal',
    'short': 'c483970',
    'exe': 0x483970,
    'ours': ('map', '?ClearMarshal@CGameDialogSprite@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameDialogSprite',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'deldtor_orig': 0x484660,
        'deldtor_ours': ('map', '??_GCGameDialogEntry@@UAEPAXI@Z'),
        'vtbl_orig': 0x848FC4,
        'vtbl_ours': ('map', '??_7CGameDialogEntry@@6B@'),
        'bufdel_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}

SETS = {
    # count 0, no buffers: pure scalar tail + two SetSize(0) heads.
    'empty': dict(replies=[], buf=False, ordered=False),
    # one live entry: full delete path.
    'one_live': dict(replies=[1], buf=True, ordered=False),
    # one NULL slot: guard skips it.
    'one_null': dict(replies=[0], buf=True, ordered=False),
    # two live entries: delete order 0 then 1.
    'two_live': dict(replies=[1, 1], buf=True, ordered=False),
    # NULL first, live second; ordered array carries a live buffer.
    'two_mixed': dict(replies=[0, 1], buf=True, ordered=True),
    # empty main array; only the ordered array's tail free runs.
    'empty_ordered_buf': dict(replies=[], buf=False, ordered=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    spr = blk_alloc(size)
    n = len(inp['replies'])
    arr = blk_alloc(4 * max(1, n)) if (inp['buf'] or n) else 0
    arr2 = blk_alloc(4) if inp['ordered'] else 0

    m = Machine(side, pe, addrs[side], 'thiscall', spr, CASE['this_size'],
                [])

    if side == 'orig':
        # array-head offsets from the exe listing (annotate 0x483970):
        # m_file @0, m_dialogEntries @8 {vptr, m_pData, m_nSize,
        # m_nMaxSize} = +0x8/+0xc/+0x10/+0x14, m_dialogEntriesOrdered
        # @0x1c = +0x1c/+0x20/+0x24/+0x28.
        o = {'head1': 8, 'head2': 0x1C}
        vtbl = addrs['vtbl_orig']
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameDialogSprite')
        o = {'head1': eo['m_dialogEntries'][0],
             'head2': eo['m_dialogEntriesOrdered'][0]}
        vtbl = addrs['vtbl_ours']

    # 0x77 pre-fill so every store ClearMarshal makes lands on a
    # nonzero prior value (each claim visibly written, not vacuous).
    m.uc.mem_write(spr, b'\x77' * size)
    # m_file starts nonempty: the real operator=("") on each side
    # must visibly zero all 8 bytes.
    m.uc.mem_write(spr, b'AR1000\x00\x00')
    m.uc.mem_write(spr + o['head1'] + 4, pack('<I', arr))
    m.uc.mem_write(spr + o['head1'] + 8, pack('<I', n))
    m.uc.mem_write(spr + o['head1'] + 0xC,
                   pack('<I', max(1, n) if arr else 0))
    m.uc.mem_write(spr + o['head2'] + 4, pack('<I', arr2))
    for i, r in enumerate(inp['replies']):
        if r:
            # entry block: real vtable at +0 so the loop's
            # `call [eax+4]` dispatches to the real deleting dtor;
            # contents beyond that are irrelevant to the stubbed dtor.
            eb = blk_alloc(0x44)
            m.uc.mem_write(eb, pack('<I', vtbl))
            m.uc.mem_write(arr + 4 * i, pack('<I', eb))

    for stub in (
        # the row's claim: which entries die, in what order, flag 1.
        {'name': 'CGameDialogEntry deleting dtor', 'kind': 'code',
         'addr': addrs['deldtor_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None],
         'default': {'ret': 0}},
    ):
        m.add_stub(stub)

    if side == 'orig':
        # VC6 SetSize(0,-1) contract on BOTH array heads (the exe
        # calls it twice): free m_pData (invisible to the compare --
        # no free lane), then zero the head.  inline_ok single-side:
        # ours inlines RemoveAll instead.
        m.add_stub({'name': 'CPtrArray::SetSize(0)', 'kind': 'code',
                    'addr': 0x7FBC5F, 'conv': 'thiscall', 'nargs': 2,
                    'pop': 8, 'arg_masks': [None, None, None],
                    'action': 'store_this',
                    'stores': [(4, 4, 0), (8, 4, 0), (0xC, 4, 0)],
                    'ret': 0, 'default': {'ret': 0}, 'inline_ok': True})
    else:
        # ours frees the m_pData buffers inline (ILT 0x4062f8 ->
        # ??3@YAXPAX@Z); the exe's equivalent frees happen inside the
        # stubbed SetSize.  inline_ok single-side, no-action.
        m.add_stub({'name': 'operator delete(buffer)', 'kind': 'code',
                    'addr': addrs['bufdel_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m
