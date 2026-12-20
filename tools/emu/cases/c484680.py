"""0x484680 CGameDialogEntry::~CGameDialogEntry.

Differential check for the dialog-entry destructor (thiscall, no
stack args, virtual -- exe 0x484680-0x484720, SEH frame):

  * exe @0x4846a0 writes the CGameDialogEntry vptr, then walks
    m_pData/m_nSize ([this+4]/[this+8]) re-reading m_nSize each
    iteration @0x4846e9: per non-NULL reply esi --
    ~CAIResponse 0x40dae0 (ecx = esi+0x28) @0x4846ce,
    ~CAICondition 0x403f10 (ecx = esi+0xc) @0x4846db, then
    `push esi / call operator delete 0x7fc984 / add esp,4`
    @0x4846e1.  Tail: CPtrArray::SetSize(0,-1) 0x7fbc5f @0x4846f8
    (frees m_pData, zeroes m_pData/m_nSize/m_nMaxSize),
    ~CAICondition on the member at this+0x18 @0x484705, and
    CPtrArray::~CPtrArray 0x7fb811 @0x484714.

ours (src/CGameDialog.cpp:839, marker // 0x484680): same walk --
~CAIResponse (ILT 0x403689 -> 0x475710) at reply+0x28, ~CAICondition
(ILT 0x419b00 -> 0x46b3f0) at reply+0xc, sized `delete pReply`
(ILT 0x404b33 -> 0xb9bf13 ??3@YAXPAXI@Z, size 0x64).  RemoveAll and
the CPtrArray base dtor are FULLY INLINED: non-sized
??3@YAXPAX@Z (ILT 0x4062f8 -> 0xb9cde5) frees m_pData, [this+4]=0,
then the member ~CAICondition at this+0x18, then [this+0xc]=0 /
[this+8]=0 (written twice -- RemoveAll and again in the base dtor)
and the CObject vptr.  Same sub-object offsets, same per-reply
call order, loop re-reads the count both sides.

EXPECTED VERDICT: EQUAL(state) BY DESIGN -- the zeroing write ORDER
for m_nSize/m_nMaxSize differs (exe: inside the stubbed SetSize,
before the member-dtor call; ours: [this+4] before, [this+0xc]/
[this+8] after it) and ours repeats the two zero stores.  Final
state, call sequence and freed pointers match; write-seq order is
compiler lowering, the Task 124 rep-stosd-vs-memset precedent.

Stub plan:
  * CAIResponse::~CAIResponse / CAICondition::~CAICondition /
    operator delete(reply) -- COMPARED (not inline_ok): they are the
    row's observable claims (which sub-objects die, in what order,
    and which reply pointers are freed).  The delete pair is both
    nargs 2 (exe's non-sized call reads one garbage dword above its
    single push -- masked 0, harmless; ours pushes the 0x64 size)
    so the same-name lanes pair at equal arity; pop 0 both, callers
    clean (exe `add esp,4`, ours `add esp,8`).
  * exe-only CPtrArray::SetSize(0,-1) 0x7fbc5f -- inline_ok
    store_this planting the VC6 SetSize(0) contract (m_pData=NULL,
    m_nSize=0, m_nMaxSize=0) so the exe lane reaches the same final
    state ours' inlined RemoveAll writes; disclosed here because the
    free inside the real SetSize is invisible to the compare.
  * exe-only CPtrArray::~CPtrArray 0x7fb811 -- inline_ok no-action
    (empty-array dtor; ours inlines it).
  * ours-only operator delete(m_pData buffer) ??3@YAXPAX@Z --
    inline_ok no-action (intercepts the buffer free ours inlines;
    the exe's equivalent free happens inside the stubbed SetSize).
    Single-side stubs never break equality; all three are disclosed
    here rather than hidden.

SET COVERAGE (replies list, 1 = live block / 0 = NULL slot):
'empty' count 0 with m_pData NULL (pure tail); 'empty_buf' count 0
with a live buffer (tail free path); 'one_live'; 'one_null' (NULL
guard); 'two_live'; 'two_mixed' (NULL first, live second).  CHECK
REACH: every live reply shows ~CAIResponse + ~CAICondition +
operator delete with that reply's address on both sides; every set
shows the tail member ~CAICondition at this+0x18; 'empty' shows no
per-reply calls at all.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameDialogEntry::~CGameDialogEntry',
    'short': 'c484680',
    'exe': 0x484680,
    'ours': ('map', '??1CGameDialogEntry@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameDialogEntry',
    'this_size': 0x44,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'respdtor_orig': 0x40DAE0,
        'respdtor_ours': ('map', '??1CAIResponse@@QAE@XZ'),
        'conddtor_orig': 0x403F10,
        'conddtor_ours': ('map', '??1CAICondition@@QAE@XZ'),
        'rdelete_orig': 0x7FC984,
        'rdelete_ours': ('map', '??3@YAXPAXI@Z'),
        'bufdel_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}

SETS = {
    # count 0, m_pData NULL: no loop iterations, no buffer free.
    'empty': dict(replies=[], buf=False),
    # count 0 but a live buffer: tail free path only.
    'empty_buf': dict(replies=[], buf=True),
    # one live reply: full per-reply teardown + tail.
    'one_live': dict(replies=[1], buf=True),
    # one NULL slot: guard skips it, tail still runs.
    'one_null': dict(replies=[0], buf=True),
    # two live replies: teardown order 0 then 1.
    'two_live': dict(replies=[1, 1], buf=True),
    # NULL first, live second: mixed guard + teardown.
    'two_mixed': dict(replies=[0, 1], buf=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    entry = blk_alloc(size)
    arr = blk_alloc(4 * max(1, len(inp['replies']))) if (
        inp['buf'] or inp['replies']) else 0

    m = Machine(side, pe, addrs[side], 'thiscall', entry, CASE['this_size'],
                [])

    if side == 'orig':
        # CArray head {vptr, m_pData, m_nSize, m_nMaxSize}, all from
        # the exe listing (annotate 0x484680).
        o = {'pdata': 4, 'pnsize': 8, 'pmax': 0xC}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameDialogEntry')
        o = {'pdata': eo['m_pData'][0], 'pnsize': eo['m_nSize'][0],
             'pmax': eo.get('m_nMaxSize', [eo['m_nSize'][0] + 4])[0]}

    m.uc.mem_write(entry + o['pdata'], pack('<I', arr))
    m.uc.mem_write(entry + o['pnsize'], pack('<I', len(inp['replies'])))
    m.uc.mem_write(entry + o['pmax'],
                   pack('<I', max(1, len(inp['replies'])) if arr else 0))
    for i, r in enumerate(inp['replies']):
        if r:
            # reply contents are irrelevant: the stubbed dtors only
            # compare receivers, so just pin the block address.
            rb = blk_alloc(0x64)
            m.uc.mem_write(arr + 4 * i, pack('<I', rb))

    for stub in (
        # the row's claims: which sub-objects die, in what order, and
        # which reply pointers are freed.  COMPARED (not inline_ok).
        {'name': 'CAIResponse::~CAIResponse', 'kind': 'code',
         'addr': addrs['respdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}},
        {'name': 'CAICondition::~CAICondition', 'kind': 'code',
         'addr': addrs['conddtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}},
        # both nargs 2 so the same-name lanes pair at equal arity:
        # exe's non-sized call reads one garbage dword above its
        # single push (masked 0, harmless); ours pushes the 0x64
        # size.  pop 0 both -- callers clean (exe add esp,4 / ours
        # add esp,8).
        {'name': 'operator delete(reply)', 'kind': 'code',
         'addr': addrs['rdelete_' + side], 'conv': 'cdecl',
         'nargs': 2, 'pop': 0, 'arg_masks': [None, 0],
         'default': {'ret': 0}},
    ):
        m.add_stub(stub)

    if side == 'orig':
        for stub in (
            # VC6 SetSize(0,-1) contract: free m_pData (invisible to
            # the compare -- no free lane), then zero the head.
            # inline_ok single-side: ours inlines RemoveAll instead.
            {'name': 'CPtrArray::SetSize(0)', 'kind': 'code',
             'addr': 0x7FBC5F, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
             'arg_masks': [None, None, None], 'action': 'store_this',
             'stores': [(4, 4, 0), (8, 4, 0), (0xC, 4, 0)],
             'ret': 0, 'default': {'ret': 0}, 'inline_ok': True},
            # empty-array base dtor: ours inlines it (vptr + dead
            # free check).  inline_ok single-side, no-action.
            {'name': 'CPtrArray::~CPtrArray', 'kind': 'code',
             'addr': 0x7FB811, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
             'arg_masks': [None], 'default': {'ret': 0}, 'inline_ok': True},
        ):
            m.add_stub(stub)
    else:
        # ours frees the m_pData buffer inline (ILT 0x4062f8 ->
        # ??3@YAXPAX@Z); the exe's equivalent free happens inside
        # the stubbed SetSize.  inline_ok single-side, no-action.
        m.add_stub({'name': 'operator delete(buffer)', 'kind': 'code',
                    'addr': addrs['bufdel_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m
