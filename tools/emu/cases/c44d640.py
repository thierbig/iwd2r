"""0x44D640 CGameAIBase::ClearActions(BOOL a1) -- differential case.

exe body (iwd2.exe 0x44D640): `cmp dword ptr [esp+4],1 / jne 0x44D6D8` --
the spare-the-spell-family branch is taken only for exactly TRUE; the FALSE
branch dtor+deletes every queued action and then calls RemoveAll. When TRUE,
the queue walk reads actionID as the WORD at CAIAction+0
(`mov ax, word ptr [esi]`) and spares ids matching 8 word globals
(0x8477C0/0x847832/0x847856/0x847858/0x8478B4/0x8478DE/0x8478F2/0x8478F4 =
31/95/113/114/160/181/191/192 -- ours src/CAIAction.cpp constants). A
removable action is dropped with RemoveAt 0x7FB3E3 (thiscall, POSITION arg,
`ret 4`), then dtor 0x403B40 (pinned src/CAIAction.cpp:268) and operator
delete 0x7FC984. The exe's RemoveAt continues into MFC FreeNode 0x7FBE35,
which threads m_pNodeFree (list+0x10) and node->pNext -- allocator state
ours never materializes -- so RemoveAt is stubbed on the exe side only with
machine.py's dynamic 'remove_at' action: it records the exact unlink +
count-dec stores ours inlines (ours 0x4CD729..0x4CD756), and the free-list
threading stays unrecorded on both sides (precedent CGameJournal::DeleteEntry).
RemoveAll 0x7FB278 runs native on the exe: with m_pNodeFree and the arena
block (list+0x14) planted 0 its body writes the same five fields ours zeroes
inline (ours 0x4CD7D6..0x4CD7F0: head/tail/count at this+0x416/0x41A/0x41E)
and the arena free 0x7FB7C8 is a NULL-guarded no-op (`test ecx,ecx; je`).
The CAIAction dtors form a compared stub pair (exe 0x403B40 vs ours
??1CAIAction@@QAE@XZ; ours calls the ILT thunk 0x41A5AA which the harness
follows to the map body); both sides action-less, so the matched call streams
prove the removal stream. operator delete is inline_ok on both sides (exe
0x7FC984 1-arg cdecl vs ours ??3@YAXPAXI@Z 2-arg -- arg-count mismatch,
teardown only; ours also deletes the list NODE per removal and in the FALSE
branch, where the exe folds node freeing into the arena free). Tail: when
the queue emptied, three WORD 0xFFFF stores at this+0x46A/0x46C/0x46E; both
sides `ret 4`. Node layout pNext+0/pPrev+4/data+8; the list is embedded at
this+0x412 (src/CGameAIBase.h:210 m_queuedActions, exe lea ecx,[ebx+0x412]).
The sets include a1=2 (boundary of the exact-1 compare; ours' `if (a1)`
deviation was fixed in efa387691) and a NULL node->data entry (skipped by
both walk branches).
"""

from struct import pack

EXE_CLEAR = 0x44D640
EXE_REMOVEAT = 0x7FB3E3
EXE_DTOR = 0x403B40
EXE_DELETE = 0x7FC984

CASE = {
    'name': 'CGameAIBase::ClearActions',
    'short': 'clear-actions',
    'exe': EXE_CLEAR,
    'ours': ('map', '?ClearActions@CGameAIBase@@UAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x480,
    'members': (),
    'field_mapped': False,
    'extra': {
        'rm_orig': EXE_REMOVEAT,
        'dtor_orig': EXE_DTOR,
        'del_orig': EXE_DELETE,
        'dtor_ours': ('map', '??1CAIAction@@QAE@XZ'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x480)
    ids = list(inp['ids'])
    nodes = []
    actions = []
    for aid in ids:
        nodes.append(blk_alloc(0x10))
        actions.append(blk_alloc(0xD6))
    if inp.get('nulldata'):
        nodes.append(blk_alloc(0x10))
        actions.append(0)

    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x480,
                [('a1', a1, 4, 'val')])

    count = len(nodes)
    m.uc.mem_write(a1, pack('<i', inp['a1']))
    m.uc.mem_write(this + 0x416, pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + 0x41A, pack('<I', nodes[-1] if nodes else 0))
    m.uc.mem_write(this + 0x41E, pack('<I', count))
    m.uc.mem_write(this + 0x422, pack('<I', 0))   # m_pNodeFree
    m.uc.mem_write(this + 0x426, pack('<I', 0))   # arena block (NULL-safe)
    for off in (0x46A, 0x46C, 0x46E):             # tail sentinels
        m.uc.mem_write(this + off, pack('<H', 0x1234))
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < count else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node + 0, pack('<I', nxt))
        m.uc.mem_write(node + 4, pack('<I', prv))
        m.uc.mem_write(node + 8, pack('<I', actions[i]))
    for i, act in enumerate(actions):
        if act:
            m.uc.mem_write(act, pack('<H', ids[i]))

    m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'CPtrList::RemoveAt', 'kind': 'code',
                    'addr': addrs['rm_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True, 'action': 'remove_at',
                    'default': {'ret': 0}})
    return m


SETS = {
    'true-single-removable': dict(a1=1, ids=[50]),
    'true-single-family': dict(a1=1, ids=[31]),
    'true-four-mixed': dict(a1=1, ids=[31, 50, 192, 50]),
    'true-null-data': dict(a1=1, ids=[50], nulldata=True),
    'true-empty': dict(a1=1, ids=[]),
    'false-two': dict(a1=0, ids=[50, 192]),
    'false-empty': dict(a1=0, ids=[]),
    'true-a1-2-boundary': dict(a1=2, ids=[31]),
}
