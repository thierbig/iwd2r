"""0x426600 CBaldurChitin::GetPlayedMovies() -> CStringList*.

Lists the names in the ini's [Movies] section that are marked played and whose
.mve file exists.  From the listing 0x426600..0x4268e5:

- a new CStringList(10); every key of [Movies] at once through
  GetPrivateProfileStringA("Movies", NULL, "", buffer, 0x1000, ini file)
  (0x4266b5), the file name from the virtual GetIniFileName;
- for each name "hd0:\\override\\X.mve", then "hd0:\\data\\X.mve", then
  "cd2:\\data\\X.mve" is resolved by the alias list at g_pChitin+0x1916 (only an
  answer of exactly 1 counts, 0x426749) and looked for with FindFirstFileA; the
  first hit closes its find handle and ends the search;
- GetPrivateProfileIntA("Movies", X, 0, ini file) is asked for every name, found
  or not; a signed value above 0 (`jle` 0x426853) and a file append X.

The string, find and alias helpers are lib_model's, so the compared stream holds
every resolved name, every search pattern, each ini question and each appended
name by its text, in order.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurChitin::GetPlayedMovies',
    'short': 'GetPlayedMovies',
    'exe': 0x426600,
    'ours': ('map', '?GetPlayedMovies@CBaldurChitin@@QAEPAVCStringList@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    # the list vtables (exe 0x85fb60, ours 0xc6b298) are zapped both sides
    'vptr_norm': True,
    'extra': {
        **lib_model.extra('cstring', 'win32'),
        'vt': 0x847F90,
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'empty': 0x8C1758,             # afxEmptyString, the inlined CString()
        'new': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'list': 0x7FB43D,
        'list_ours': ('map', '??0CStringList@@QAE@H@Z'),
        'addtail': 0x7FB5E6,
        'addtail_ours': ('map', '?AddTail@?$CList@VCString@@ABV1@@@QAEPAU__POSITION@@ABVCString@@@Z'),
        'resolve': 0x781AC0,
        'resolve_ours': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
        'gpps': 0x84730C,
        'gpps_ours': ('map', '?GetPrivateProfileStringA@@YAIPBD00PADI0@Z'),
        'gppi': 0x847310,
        'gppi_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    u32 = lambda v: struct.pack('<I', v)
    at = lambda key: addrs[key if side == 'orig' else key + '_ours']

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    lib = lib_model.Lib(m, side, addrs, files={f: b'mve' for f in inp['files']})
    alias = 0x1916
    if side == 'ours':
        import layout
        alias = layout.our_offsets(ctx['pdb'], 'CChitin')['lAliases'][0]
    # the caller's object and the global are two objects here: the function
    # takes the ini name from the first and the alias list from the second
    chitin = lib.big_block(0x5000)
    m.uc.mem_write(this, u32(at('vt')))
    m.uc.mem_write(at('gchitin'), u32(chitin))
    if side == 'orig':
        m.uc.mem_write(addrs['empty'], u32(lib.empty))

    def stub(name, key, conv, nargs, action, iat=False):
        iat = iat and side == 'orig'
        conv = 'stdcall' if iat else conv
        m.add_stub({'name': name, 'kind': 'iat' if iat else 'code', 'addr': at(key),
                    'conv': conv, 'nargs': nargs, 'pop': 0 if conv == 'cdecl' else 4 * nargs,
                    'action': action})

    # both sides build the list from one heap bump cursor: ours' ??2 serves
    # the list itself and one node per append, the exe's serves only the list
    # because the stubbed ctor/AddTail absorb theirs, so the addtail mirror
    # bumps the same cursor once per append and the node addresses pair
    def new(mach, _a):
        # sizeof(CStringList) is each library's own
        return mach._bump(0x40), None

    def ctor(mach, a):
        # ours inlines this ctor (seven plain stores, vtable last); the exe
        # stub mirrors the stores so the replayed final state matches
        lst = a[0]

        def store(off, val):
            data = u32(val)
            mach.uc.mem_write(lst + off, data)
            mach._rec_write_bytes(lst + off, data)

        store(0, 0x85FB60)  # CStringList vtable, zapped by vptr_norm
        store(4, 0)         # m_pNodeHead
        store(8, 0)         # m_pNodeTail
        store(12, 0)        # m_nCount
        store(16, 0)        # m_pNodeFree
        store(20, 0)        # m_pBlocks
        store(24, a[1])     # m_nBlockSize
        return lst, None

    def addtail(mach, a):
        # ours inlines AddTail too (CNode ctor stores, then the link stores);
        # mirror the shape the comparison sees: the node from the shared bump
        # cursor, the data cell through lib.put so the 'CString store' record
        # pairs with ours' node-data put, every link store recorded
        lst = a[0]
        node = mach._bump(0x40)
        head, tail, count = lib.u32(lst + 4), lib.u32(lst + 8), lib.u32(lst + 12)

        def store(addr, val):
            data = u32(val)
            mach.uc.mem_write(addr, data)
            mach._rec_write_bytes(addr, data)

        store(node, 0)                    # CNode::pNext
        store(node + 4, tail)             # CNode::pPrev
        lib.put(node + 8, lib.get(a[1]))  # CNode::data, the CString copy
        if tail:
            store(tail, node)             # the old tail's pNext
        else:
            store(lst + 4, node)          # head
        store(lst + 8, node)              # tail
        store(lst + 12, count + 1)
        return node, None

    def resolve(_m, a):
        name = lib.get(a[1]).decode()
        rec = [a[0] - chitin == alias, name]
        drive, rest = name.split(':', 1)
        answer, out = inp['drives'].get(drive, (0, ''))
        if out:
            lib.put(a[2], (out + rest).encode())
        return answer, rec

    def gpps(mach, a):
        text = b''.join(n.encode() + b'\0' for n in inp['movies']) + b'\0'
        mach.uc.mem_write(a[3], text)
        return len(text) - 1, [lib.chars(a[0]), a[1], lib.chars(a[2]), a[4], lib.chars(a[5])]

    def gppi(_m, a):
        key = lib.chars(a[1])
        return (inp['movies'].get(key.decode(), a[2]) & 0xFFFFFFFF,
                [lib.chars(a[0]), key, a[2], lib.chars(a[3])])

    stub('operator new', 'new', 'cdecl', 1, new)
    stub('CStringList::CStringList', 'list', 'thiscall', 1, ctor)
    stub('CStringList::AddTail', 'addtail', 'thiscall', 1, addtail)
    stub('CAliasList::ResolveFileName', 'resolve', 'thiscall', 2, resolve)
    stub('GetPrivateProfileStringA', 'gpps', 'cdecl', 6, gpps, iat=True)
    stub('GetPrivateProfileIntA', 'gppi', 'cdecl', 4, gppi, iat=True)
    return m


HD, CD = (1, 'C:\\IWD2'), (1, 'D:')
W = dict(movies={'INTRO': 1}, files=['C:\\IWD2\\override\\INTRO.mve'],
         drives={'hd0': HD, 'cd2': CD})

SETS = {
    'no-movies': dict(W, movies={}),
    'override': dict(W),
    # in both folders: the override hit ends the search
    'override-first': dict(W, files=['C:\\IWD2\\override\\INTRO.mve', 'C:\\IWD2\\data\\INTRO.mve']),
    'data': dict(W, files=['C:\\IWD2\\data\\INTRO.mve']),
    'cd2': dict(W, files=['D:\\data\\INTRO.mve']),
    'nowhere': dict(W, files=[]),
    # not marked: the file is found, the name stays out
    'marked-zero': dict(W, movies={'INTRO': 0}),
    'marked-negative': dict(W, movies={'INTRO': -1}),
    'marked-seven': dict(W, movies={'INTRO': 7}),
    # hd0 does not resolve, so only the cd2 name is looked for
    'no-hd0': dict(W, drives={'cd2': CD}, files=['D:\\data\\INTRO.mve']),
    # an answer other than 1 is no resolution even with a name filled in
    'answer-two': dict(W, drives={'hd0': (2, 'C:\\IWD2'), 'cd2': CD}),
    # five names: order kept, the found state does not leak to the next name
    'several': dict(W, movies={'A': 1, 'BB': 1, 'CCC': 0, 'MISSING': 1, 'LAST0001': 1},
                    files=['C:\\IWD2\\override\\A.mve', 'C:\\IWD2\\data\\BB.mve',
                           'C:\\IWD2\\override\\CCC.mve', 'D:\\data\\LAST0001.mve']),
}
