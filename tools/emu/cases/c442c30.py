"""Case 0x442C30: CChatBuffer::AddMessage (exe) vs the port.

exe 0x442C30 / ours ?AddMessage@CChatBuffer@@QAEXABVCString@@@Z
(0x49a870).  void thiscall ret 4: operator-new a CString (exe
0x7fc95b; ours ??2@YAPAXI@Z via ILT 0x408652 -> 0xb9c025), init it
from the source CString (exe inline empty-static store
mov [eax],0x8c1758 + CString::operator= 0x7fcd07; ours CString copy
ctor ??0CString@@QAE@ABV0@@Z via ILT 0x413fe8 -> 0x9008e0 -- paired
under one stub name, assign_ecx deref=True: both bodies reduce to
"store [src] at ecx"), AddTail the new string (exe CObList::AddTail
0x7fbe4e; ours CPtrList::AddTail ?AddTail@CPtrList@@QAEPAU__POSITION@
@PAX@Z 0x902030 via ILT 0x41df0c -- paired, store_this: link a node
at the tail + bump the count), then cap the list at MAX_MESSAGES
0x1e (cmp [esi+0xC],0x1e): the overflow arm destroys the HEAD data
(CString dtor + operator delete) and drops the head node (exe CALLS
CObList::RemoveHead 0x7fbe77; ours has it fully INLINED: head/tail
unlink + push 4/push node/push 0xC sized ??3@YAXPAXI@Z of the
12-byte node).  Finally inc m_nMessageCount [esi+0x1C], ret 4.

Seam decisions:
1.  AddTail is stubbed with store_this on BOTH sides (same name ->
    compared call pair): the real VC6 CObList/CPtrList AddTail
    maintains the m_pNodeFree/m_pBlocks free list (this+0x10/+0x14)
    which ours' compat CList (compat/mfc_list.h) never writes
    despite carrying the members for layout parity -- running
    either side native diverges on the free-list members.
2.  exe RemoveHead is a ONE-SIDED inline_ok store_this stub that
    mimics ours' inline RemoveHead exactly (head unchanged via the
    self-linked [NODE]=NODE plant, count back down through ecx);
    ours performs the same unlink inline, so the final states meet
    without a compared call.
3.  operator new is a compared bump_new pair (one 4-byte CString
    each run, same deterministic heap address); the CString
    dtor/assign pairs are compared; operator delete (exe 0x7fc984
    1-arg cdecl vs ours ??3@YAXPAXI@Z 2-arg sized) is inline_ok on
    both sides (arg-count mismatch, teardown only, no-op).
4.  The exe's inline mov [eax],0x8c1758 empty-static init write is
    immediately overwritten by the assign_ecx stub store, so the
    final heap block holds the same planted m_pchData on both
    sides (write-seq-only delta -> EQUAL(state) shape).
5.  exe SEH (fs:[0] chain) and ours' /GS cookie + SEH frame are
    TIB/stack traffic, exempt from the compare.

Fixture: this blob 0x20 (list head +4 / tail +8 / count +0xC /
m_nMessageCount +0x1C -- the SAME offsets on both sides, confirmed
from the built-code listings: ours 0x49a870 reads [esi+4],
cmp [esi+0xC],0x1e, inc [esi+0x1C]; exe ditto); the msg CString is
a 'ref' arg cell whose [cell] = m_pchData points at a planted
CStringData blob {nRefs=1, len=4, alloc=4} + chars via blk_alloc
(BLK_PTR reset per build -> identical addresses both sides); NODE
(old head), NEWNODE (the node AddTail conceptually allocates) and
OLDHEAD constants for the list arms.  No vtable dword at this+0 is
read or written by either implementation.
"""

import struct

# exe-side seams, frozen listing literals (exe 0x442C30 + callees)
EXE_OPNEW = 0x7FC95B
EXE_ASSIGN = 0x7FCD07        # CString::operator=
EXE_ADDTAIL = 0x7FBE4E       # CObList::AddTail
EXE_REMOVEHEAD = 0x7FBE77    # CObList::RemoveHead (exe-only call)
EXE_CSTR_DTOR = 0x7FCC1A
EXE_DELETE = 0x7FC984

CASE = {
    'name': 'CChatBuffer::AddMessage',
    'short': 'append message, cap list at 30 (overflow drops head)',
    'exe': 0x442C30,
    'ours': ('map', '?AddMessage@CChatBuffer@@QAEXABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CChatBuffer',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'extra': {
        'opnew_orig': EXE_OPNEW,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'csassign_orig': EXE_ASSIGN,
        'csassign_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'atail_orig': EXE_ADDTAIL,
        'atail_ours': ('map',
                       '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'rh_orig': EXE_REMOVEHEAD,
        'dtor_orig': EXE_CSTR_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'del_orig': EXE_DELETE,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cell = blk_alloc(0x10)       # the msg CString: [cell] = m_pchData
    blob = blk_alloc(0x20)       # CStringData {nRefs, len, alloc} + chars
    node = blk_alloc(0x10)       # old head node (overflow set)
    newnode = blk_alloc(0x10)    # node AddTail conceptually allocates
    oldhead = blk_alloc(0x10)    # head node of the add-under set
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('msg', cell, 4, 'ref')])
    m.uc.mem_write(cell, pack('<I', blob + 12))
    m.uc.mem_write(blob, pack('<iii', 1, 4, 4) + b'hai\0')

    # this blob: planted list state per set (head +4, tail +8,
    # count +0xC, m_nMessageCount +0x1C)
    m.uc.mem_write(this + 4, pack('<I', node if inp['overflow']
                                  else oldhead))
    m.uc.mem_write(this + 8, pack('<I', node if inp['overflow'] else 0))
    m.uc.mem_write(this + 0xC, pack('<i', inp['count0']))
    m.uc.mem_write(this + 0x1C, pack('<i', inp['mcount0']))
    if inp['overflow']:
        # old head self-linked: ours' inline RemoveHead keeps it
        # (mov eax,[ecx] / mov [esi+4],eax with [NODE]=NODE, else-arm
        # writes [NODE+4]=0 in the uncompared block area, tail kept)
        m.uc.mem_write(node + 0, pack('<I', node))
        m.uc.mem_write(node + 4, pack('<I', node))
        m.uc.mem_write(node + 8, pack('<I', inp['data']))

    # AddTail: link the new node at the tail + bump the count
    stores = [(8, 4, newnode), (0xC, 4, inp['count0'] + 1)]
    m.add_stub({'name': 'CObList::AddTail', 'kind': 'code',
                'addr': addrs['atail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'action': 'store_this', 'stores': stores})
    # CString init: exe operator= / ours copy ctor under one name
    m.add_stub({'name': 'CString copy-init', 'kind': 'code',
                'addr': addrs['csassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'action': 'assign_ecx'})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # mimic ours' INLINED RemoveHead (exe still calls it): keep
        # the self-linked head, count back down through ecx
        m.add_stub({'name': 'CObList::RemoveHead', 'kind': 'code',
                    'addr': addrs['rh_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True, 'action': 'store_this',
                    'stores': [(4, 4, node),
                               (0xC, 4, inp['count0'])]})
    return m


SETS = {
    # plain append below the cap: count 5 -> 6, mcount 5 -> 6
    'add-under': dict(count0=5, mcount0=5, overflow=False, data=0),
    # append at the cap: count 31 -> AddTail 32 -> head dropped -> 31,
    # mcount 30 -> 31
    'add-overflow': dict(count0=31, mcount0=30, overflow=True,
                         data=0x5A5A5A5A),
}
