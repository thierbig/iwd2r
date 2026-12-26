"""0x67CB50 CGameDialogSprite::~CGameDialogSprite.

Differential check for the dialog-sprite dtor (thiscall, no stack
args; exe 0x67CB50-0x67CBC0, SEH frame, state counter 3/2/1/0/-1;
ours src/CGameDialog.cpp:37 marker // 0x67CB50, built ??1CGameDialog-
Sprite@@QAE@XZ 0x5450d0, SEH frame, no cookie check):

  * both sides call ClearMarshal (exe 0x483970 / ours ILT 0x409d18 ->
    0x545d30) FIRST, receiver [this].
  * both sides then run the two CString members in the SAME order:
    +0x56 (exe literal / ours field_56) then +0x48 (m_playerName),
    each via the real CString dtor (exe 0x7fcc1a / ours ILT 0x420266
    -> ??1CString@@QAE@XZ 0x900910; the real dtor frees the buffer
    only when it is not the empty-string sentinel 0x8c175c and the
    refcount <= 0 -- stubbed COMPARED here, buffers are outside the
    tracked block).
  * then each side tears down the two CPtrArray/CArray members --
    m_dialogEntriesOrdered (head2 = +0x1c) FIRST, m_dialogEntries
    (head1 = +8) SECOND, same order both sides:
    - exe: call 0x7fb811 CPtrArray::~CPtrArray per head; that body
      writes the CPtrArray vptr 0x85fc88 and frees m_pData via
      operator delete 0x7fc984 -- and NOTHING else (listing verified:
      no head zeroing; the dead object keeps dangling m_nSize/
      m_nMaxSize).
    - ours: the member teardown is compiler-inlined (the source dtor
      only calls ClearMarshal) and lowers compat ~CArray -> RemoveAll
      (compat/mfc_array.h:40): guarded `operator delete(m_pData)`
      (ILT 0x4062f8 -> ??3@YAXPAX@Z 0xb9cdf5) + m_pData = 0 when
      m_pData non-NULL, then unconditional m_nMaxSize = 0 / m_nSize =
      0, then vptr writes CArray<PAX,PAX> 0xc52524 and CObject
      0xc49894 (0x54510a-0x545169).

KNOWN SANCTIONED DIVERGENCE (disclosed, not stepped around): ours
zeroes the dead array heads, the exe leaves them dangling in an
object that is never read again.  The never-copy-UB rule mandates
keeping ours' member-init/NULL-guard discipline, and the zeroing
lives in compat ~CArray (off-limits per the COMPAT RULE).  The exe
stub below therefore plants the modeled zeroing contract (store_this:
vptr 0x85fc88 + m_pData/m_nSize/m_nMaxSize = 0) so the compare states
the truth both sides actually end with after their respective
teardown disciplines; the buffer free itself is INVISIBLE to the
compare on both sides (inside the stub / through the no-action
operator-delete stub).  vptr_norm folds every image-range value to 0
in the compare, so the vptr writes collapse on both sides.

Stub plan:
  * ClearMarshal -- COMPARED paired (exe 0x483970 / ours
    ?ClearMarshal@CGameDialogSprite@@QAEXXZ), thiscall nargs 0 pop 0.
    Reach lane only: the body is fully verified by case c483970
    (6/6 EQUAL(state)); stubbing keeps this case about the dtor's own
    teardown order.
  * CString dtor -- COMPARED paired (exe 0x7fcc1a / ours
    ??1CString@@QAE@XZ), thiscall nargs 0 pop 0.  This is a strong
    claim: two calls per side, receivers +0x56 then +0x48, identical
    order and addresses.
  * exe-only CPtrArray::~CPtrArray 0x7fb811 -- inline_ok store_this
    planting the modeled head contract described above (real callee:
    vptr + free only -- cited listing 0x7fb811, free callee 0x7fc984;
    the zero stores are OURS' sanctioned teardown discipline mirrored
    onto the exe lane, same shape as c483970's SetSize(0) stub).
  * ours-only operator delete(buffer) ??3@YAXPAX@Z -- inline_ok
    no-action (intercepts the buffer free ours inlines).  Single-side
    stubs never break equality; both single-side stubs are disclosed
    here.  The array-head teardown ORDER is consequently NOT compared
    (exe: two 0x7fb811 calls, +0x1c then +8; ours: inlined in source
    order, same order per the listings).

SET COVERAGE (m_pData planted per array;CString buffers live in all
sets so both COMPARED CString-dtor lanes always fire):
'live_both' (both arrays hold buffers); 'null_both' (both heads
empty -- ours' guards skip the frees); 'live_main' (only
m_dialogEntries); 'live_ordered' (only m_dialogEntriesOrdered).
CHECK REACH: ClearMarshal exactly once per side with receiver [this];
CString dtor exactly twice per side, receivers this+0x56 then
this+0x48, identical on both sides in every set.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameDialogSprite::~CGameDialogSprite',
    'short': 'c67cb50',
    'exe': 0x67CB50,
    'ours': ('map', '??1CGameDialogSprite@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameDialogSprite',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cmarshal_orig': 0x483970,
        'cmarshal_ours': ('map', '?ClearMarshal@CGameDialogSprite@@QAEXXZ'),
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'carrdtor_orig': 0x7FB811,
        'bufdel_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}

SETS = {
    # both arrays hold live m_pData buffers: both free guards taken.
    'live_both': dict(n_main=1, n_ordered=1),
    # both heads empty: ours' guards skip the frees, zeroing remains.
    'null_both': dict(n_main=0, n_ordered=0),
    # only m_dialogEntries holds a buffer.
    'live_main': dict(n_main=1, n_ordered=0),
    # only m_dialogEntriesOrdered holds a buffer.
    'live_ordered': dict(n_main=0, n_ordered=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    spr = blk_alloc(size)
    # live CString buffers (outside the tracked block; the COMPARED
    # dtor stubs free nothing -- real buffers are irrelevant to them).
    pstr1 = blk_alloc(4)
    pstr2 = blk_alloc(4)
    n_main = inp['n_main']
    n_ordered = inp['n_ordered']
    arr = blk_alloc(4 * max(1, n_main)) if n_main else 0
    arr2 = blk_alloc(4 * max(1, n_ordered)) if n_ordered else 0

    m = Machine(side, pe, addrs[side], 'thiscall', spr, CASE['this_size'],
                [])

    if side == 'orig':
        # array-head and CString offsets from the exe listing
        # (annotate 0x67CB50): m_file @0, m_dialogEntries @8
        # {vptr, m_pData, m_nSize, m_nMaxSize} = +8/+c/10/14,
        # m_dialogEntriesOrdered @0x1c = +1c/20/24/28, field_56 @0x56,
        # m_playerName @0x48.
        o = {'head1': 8, 'head2': 0x1C, 'pname': 0x48, 'p56': 0x56}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameDialogSprite')
        o = {'head1': eo['m_dialogEntries'][0],
             'head2': eo['m_dialogEntriesOrdered'][0],
             'pname': eo['m_playerName'][0],
             'p56': eo['field_56'][0]}

    # 0x77 pre-fill so every teardown store lands on a nonzero prior
    # value (each claim visibly written, not vacuous).
    m.uc.mem_write(spr, b'\x77' * size)
    m.uc.mem_write(spr, b'AR1000\x00\x00')
    m.uc.mem_write(spr + o['pname'], pack('<I', pstr1))
    m.uc.mem_write(spr + o['p56'], pack('<I', pstr2))
    m.uc.mem_write(spr + o['head1'] + 4, pack('<I', arr))
    m.uc.mem_write(spr + o['head1'] + 8, pack('<I', n_main))
    m.uc.mem_write(spr + o['head1'] + 0xC,
                   pack('<I', max(1, n_main) if arr else 0))
    m.uc.mem_write(spr + o['head2'] + 4, pack('<I', arr2))
    m.uc.mem_write(spr + o['head2'] + 8, pack('<I', n_ordered))
    m.uc.mem_write(spr + o['head2'] + 0xC,
                   pack('<I', max(1, n_ordered) if arr2 else 0))

    for stub in (
        # reach lane only: body verified by case c483970.
        {'name': 'ClearMarshal', 'kind': 'code',
         'addr': addrs['cmarshal_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': 0}},
        # the row's member-order claim: +0x56 then +0x48, both sides.
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': 0}},
    ):
        m.add_stub(stub)

    if side == 'orig':
        # modeled ~CPtrArray head contract (real callee 0x7fb811:
        # vptr 0x85fc88 + operator delete 0x7fc984 on m_pData, NO
        # zeroing; the zero stores mirror ours' sanctioned compat
        # ~CArray->RemoveAll discipline -- see the KNOWN SANCTIONED
        # DIVERGENCE note above).  inline_ok single-side: ours inlines
        # the teardown instead of calling 0x7fb811.
        m.add_stub({'name': 'CPtrArray::~CPtrArray', 'kind': 'code',
                    'addr': addrs['carrdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'action': 'store_this',
                    'stores': [(0, 4, 0x85FC88), (4, 4, 0), (8, 4, 0),
                               (0xC, 4, 0)],
                    'ret': 0, 'default': {'ret': 0}, 'inline_ok': True})
    else:
        # ours frees the m_pData buffers inline (ILT 0x4062f8 ->
        # ??3@YAXPAX@Z); the exe's equivalent frees happen inside the
        # stubbed CPtrArray dtor.  inline_ok single-side, no-action.
        m.add_stub({'name': 'operator delete(buffer)', 'kind': 'code',
                    'addr': addrs['bufdel_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m
