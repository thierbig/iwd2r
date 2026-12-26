"""0x51D670 CPathSearch::~CPathSearch()

exe 0x51D670 (thiscall, no stack args, `ret`):

- m_pathBegin arm 0x51D673-0x51D690: eax = [esi+0x10]; `test eax,eax;
  je 0x51d696` -- the reset stores are INSIDE the arm (a NULL m_pathBegin
  skips delete AND the reset).  Non-null: push eax, `call 0x7fc984`
  (operator delete, plain cdecl 1-arg) 0x51D67B, then m_pathBegin = 0
  (0x51D683), m_nPathNodes = 0 (0x51D68A), m_pathCurrent = 0xffff
  (0x51D690).
- instance tail 0x51D696-0x51D6B5: `dec WORD ds:0x8DE064`
  (m_nInstances); jne 0x51D6B8 skip; last instance (result 0):
  eax = m_nodeList static 0x8DE068, push, `call 0x7fc984` 0x51D6A6,
  m_nodeList = 0 (0x51D6AE).

ours (src/CPathSearch.cpp:104) has the same two arms; member/static
writes match the exe listing (reset triple only under the non-null arm).
Static lanes m_nInstances / m_nodeList live at per-binary image
addresses (extra keys mninst_*/nodelist_*, resolved via map for ours, per
the c51d520 ctor case), so sets touching them compare as EQUAL(state) by
design (image-region writes stay in the write-seq, invisible to final
state -- Task 124 precedent).

The operator delete is a real COMPARED call on both sides ('free'
action, NOT inline_ok, c4051f0 pattern): exe literal 0x7FC984 plain
cdecl 1-arg, ours the map-named ??3@YAXPAX@Z scalar delete (what a
plain `delete LONG*` emits; the sized ??3@YAXPAXI@Z variant is the
class-dtor shape from Task 138c).

Sets drive: non-last instance with a live m_pathBegin (delete + reset
triple + dec), last instance (both deletes, m_nodeList static zeroed),
NULL m_pathBegin skipping the whole first arm (no reset stores at all),
and a non-last instance with m_nodeList still set (proves the second
delete is gated on the instance count, not on the pointer).
"""
import struct

CASE = {
    'name': 'CPathSearch::~CPathSearch',
    'short': 'PathSearch::~CPathSearch',
    'exe': 0x51D670,
    'ours': ('map', '??1CPathSearch@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CPathSearch',
    'this_size': 0x18,
    'members': ('m_pathBegin', 'm_nPathNodes', 'm_pathCurrent'),
    'field_mapped': False,
    'extra': {
        'mninst_orig': 0x8DE064,
        'mninst_ours': ('map', '?m_nInstances@CPathSearch@@2FA'),
        'nodelist_orig': 0x8DE068,
        'nodelist_ours': ('map', '?m_nodeList@CPathSearch@@2PAVCPathNode@@A'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    pathblk = blk_alloc(16)
    nodeblk = blk_alloc(16)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # this-side path state: m_pathBegin non-null unless nullpath, plus
    # the two other members seeded so the reset stores are observable
    m.uc.mem_write(
        this + off['m_pathBegin'],
        struct.pack('<I', 0 if inp.get('nullpath') else pathblk))
    m.uc.mem_write(this + off['m_nPathNodes'], struct.pack('<h', 4))
    m.uc.mem_write(this + off['m_pathCurrent'], struct.pack('<h', 3))

    # static lanes at per-binary addresses (c51d520 pattern)
    m.uc.mem_write(addrs['mninst_' + side],
                   struct.pack('<h', inp.get('inst', 1)))
    if inp.get('nodelist'):
        m.uc.mem_write(addrs['nodelist_' + side],
                       struct.pack('<I', nodeblk))

    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    # live m_pathBegin, instances 5 -> delete + reset triple, dec 5->4,
    # m_nodeList NOT deleted
    's1-nonlast-delete-pathbegin': dict(inst=5),
    # live m_pathBegin, last instance -> both deletes, m_nodeList -> 0
    's2-last-instance-both-deletes': dict(inst=1, nodelist=1),
    # NULL m_pathBegin: whole first arm skipped (NO reset stores), dec
    's3-null-pathbegin-skip': dict(inst=7, nullpath=1),
    # NULL m_pathBegin on the last instance: only m_nodeList deleted
    's4-last-null-pathbegin': dict(inst=1, nullpath=1, nodelist=1),
    # live m_pathBegin, instances 2, m_nodeList set but KEPT (dec 2->1)
    's5-nodelist-kept-nonlast': dict(inst=2, nodelist=1),
}
