"""emu case 0x7940C0 CTlkTable::AddTlkFile(CString&, BYTE a3, BYTE a4, BYTE bOpen).

exe (listing-verified, /tmp/t152bin/disx.py 0x7940C0; 7 pushes = 0x1C shift):
SEH setup; `push 0x24; call 0x7FC95B` (operator new) -> esi = pFile;
`mov ecx,esi; call 0x7FD58A` (CFile::CFile, real) then the inlined
CTlkFile::CTlkFile body: `mov dword [esi],0x85DD78` (CTlkFile vtable),
zero words +0x12/+0x16/+0x1A/+word 0x22, `mov byte [esi+0x10],al`
(m_bOpened=0); SetFilePath via virtual slot: `mov edx,[esi]` /
`mov ecx,[eax]` (CString m_pchData) / `call dword [edx+0x1C]` (exe vtable
slot 7 = 0x793D80); key: `mov ebx,[esp+0x28]` (a4) / `mov dh,bl` /
`mov dl,[esp+0x24]` (a3) -> edx = (a4<<8)|a3, `push edx; call 0x7FC4F7`
(CMapWordToPtr::operator[], thiscall) -> eax = value slot,
`mov dword [eax],esi` (slot = pFile); `mov al,[esp+0x2C]` (bOpen);
bOpen!=0 -> `call 0x794930` (OpenFile(a3,a4)), return its eax; else
return TRUE.

ours (listing-verified, /tmp/t152bin/disu.py 0x7EA440 after iwd2r.map
?AddTlkFile@CTlkTable@@QAEHABVCString@@EEE@Z): same shape -- `push 0x24;
call` operator new thunk -> CTlkFile ctor thunk (real ctor, sets vtable
+CFile base init+field zeroes out of line); virtual SetFilePath via
`mov edx,[eax+0x2C]` (ours vtable slot 11); key `shl cx,8; or cx,ax`;
`push &key; push sret; call` _Try_emplace thunk; `cmp byte [sret+4],0`
(inserted flag) -> je 0x7EA593 which is the COMMON tail: bOpen test at
0x7EA593, `mov eax,[sret]; mov dword [eax+0x10],edi` (slot = pFile,
0x7EA597-9A), OpenFile thunk or `mov eax,1` (0x7EA5C0).

Fixture strategy: the two insert paths differ structurally (exe delegates
the insert to a single MFC operator[] call; ours inlines the full
std::unordered_map emplace -- sequence bump, tree lower_bound, tree node
operator new, list/bucket linking, 0x7EA4D6-0x7EA592 -- which only runs
when the _Try_emplace inserted-flag is set).  Matching that inline block
would mean replicating ours' whole container write stream on the exe's
stubbed operator[], so the case exercises the flag=0 ("key already
present") landing, which both listings route to the SAME common tail
(exe je 0x794174 sibling; ours je 0x7EA593 verified above): the pFile
slot store and the bOpen branch stay REAL and compared, the insert
itself is stubbed symmetrically (exe operator[] rets slot+0x10;
ours _Try_emplace rets_writes sret=[node, 0]).  The flag=1 sequence
assignment path is ours-internal container mechanics documented in
c793eb0.py and is deliberately not re-verified here.

Fixture notes:
1. Allocation order identical on both sides so addresses match:
   this(0xE0), CString cell, string bytes, CTlkFile block(0x24) and the
   three arg cells are blk regions; the value-slot node(0x20) is
   preseeded into the HEAP region after Machine construction (same
   deterministic bump order both sides), so the runtime pFile store at
   node+0x10 (= the same CTlkFile block address on both sides; exe
   `mov [eax],esi`, ours `mov [eax+0x10],edi`) IS state-compared.  The
   CTlkFile block stays 'other' because the two ctors zero with
   different granularity (exe inlines dword zeroing at 0x794109-118;
   ours' out-of-line ctor uses movups xmmword + word), so its writes
   are compared in the write-sequence lane only and the verdict lands
   as EQUAL(state).
2. operator new is stubbed to ret the pre-planted CTlkFile block on both
   sides (same block address, same recorded size arg); the ctors run REAL
   and write their own vtables (vptr_norm zaps both image-base stores to
   0) plus m_hFile/field init, so the block end state is compared.
3. SetFilePath is stubbed at each side's own vtable-slot target read from
   the mapped image at build time (exe vtable 0x85DD78 slot 0x1C;
   ours ??_7CTlkFile@@6B@ slot 0x2C per the listings) -- no ours-side
   address literal is pinned.  Same stub name/args both sides.
4. Sets drive bOpen: 0 -> return TRUE without OpenFile; 1 -> OpenFile
   stub ret 1 -> return 1; 1 with OpenFile ret 0 -> return 0 (the
   control-flow-driving stub ret flip).
"""

import struct

CASE = {
    'name': 'CTlkTable::AddTlkFile',
    'short': 'TlkTable::addtlkfile',
    'exe': 0x7940C0,
    'ours': ('map', '?AddTlkFile@CTlkTable@@QAEHABVCString@@EEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkTable',
    'this_size': 0xE0,
    # Container members are entirely stubbed here (see docstring); no
    # exe-offset comments exist for CTlkTable's members, so `members`
    # stays empty and field_map is unusable.
    'members': (),
    'field_mapped': False,
    # Both sides store their own CTlkFile vtable into the new'd block
    # (exe 0x85DD78, ours shim); vptr_norm zaps both stores to 0.
    'vptr_norm': True,
    # BOOL: the exe tail materializes it in AL only (noopen path
    # `mov al,1` at 0x79417A -- eax's high bits keep the operator[]
    # stub ret garbage, e.g. 0x12000101), ours loads full EAX
    # (mov eax,1 at 0x7EA5C0).  The semantically returned byte is
    # identical, so the return is compared as u8.
    'returns': 'u8',
    'extra': {
        'new': ('map', '??2@YAPAXI@Z'),
        # ours' _Try_emplace thunk target (CMapBase<WORD,Entry>::_Try_emplace)
        'tremplace': (
            'map',
            '??$_Try_emplace@ABG$$V@?$_Hash@V?$_Umap_traits@GUEntry@?$CMapBase@GPAX@@V?$_Uhash_compare@GUCMapKeyHash@@U?$equal_to@G@std@@@std@@V?$allocator@U?$pair@$$CBGUEntry@?$CMapBase@GPAX@@@std@@@4@$0A@@std@@@std@@IAE?AU?$pair@PAU?$_List_node@U?$pair@$$CBGUEntry@?$CMapBase@GPAX@@@std@@PAX@std@@_N@1@ABG@Z'),
        'openfile': ('map', '?OpenFile@CTlkTable@@QAEHEE@Z'),
        'vtfile': ('map', '??_7CTlkFile@@6B@'),
    },
}

A3 = 0x02
A4 = 0x01
KEY = (A4 << 8) | A3  # 0x0102, matches both listings' key build


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    cstr = blk_alloc(8)      # CString object: [cstr+0] = m_pchData
    strdata = blk_alloc(0x10)
    ctlf = blk_alloc(0x24)   # CTlkFile block, operator new rets it
    a3b = blk_alloc(4)
    a4b = blk_alloc(4)
    bob = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('filePath', cstr, 4, 'ref'),
                 ('a3', a3b, 4, 'val'),
                 ('a4', a4b, 4, 'val'),
                 ('bOpen', bob, 4, 'val')))
    m.uc.mem_write(cstr, struct.pack('<I', strdata))
    m.uc.mem_write(strdata, b'file.tlk\x00')
    m.uc.mem_write(a3b, struct.pack('<I', A3))
    m.uc.mem_write(a4b, struct.pack('<I', A4))
    m.uc.mem_write(bob, struct.pack('<I', inp['bOpen']))

    # Value-slot node lives in the HEAP region (preseed_heap), so the
    # runtime pFile store at node+0x10 is state-compared on both sides.
    node = m.preseed_heap(0x20, b'\0' * 0x20, 0)

    if side == 'orig':
        # Exe vtable 0x85DD78, SetFilePath slot 0x1C (listing: call [edx+0x1C]).
        vt = 0x85DD78
        slot = struct.unpack('<I', bytes(m.uc.mem_read(vt + 0x1C, 4)))[0]
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': 0x7FC95B, 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': ctlf}})
        m.add_stub({'name': 'CTlkFile::SetFilePath', 'kind': 'code',
                    'addr': slot, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'ret': 0})
        m.add_stub({'name': 'CMapWordToPtr::operator[]', 'kind': 'code',
                    'addr': 0x7FC4F7, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True,
                    'default': {'ret': node + 0x10}})
        m.add_stub({'name': 'CTlkTable::OpenFile', 'kind': 'code',
                    'addr': 0x794930, 'conv': 'thiscall', 'nargs': 2,
                    'pop': 8, 'inline_ok': True,
                    'default': {'ret': inp['open_ret']}})
        return m

    # Ours: ctor runs real; stubs only for operator new, the virtual
    # SetFilePath target, _Try_emplace and OpenFile.
    vt = addrs['vtfile']
    # ours' slot offset 0x2C (listing: mov edx,[eax+0x2C] at 0x7EA45A).
    slot = struct.unpack('<I', bytes(m.uc.mem_read(vt + 0x2C, 4)))[0]
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new'], 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'inline_ok': True, 'default': {'ret': ctlf}})
    m.add_stub({'name': 'CTlkFile::SetFilePath', 'kind': 'code',
                'addr': slot, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'inline_ok': True, 'ret': 0})
    # inserted-flag=0 ("key already present"): sret+0 = node, sret+4 = 0
    # -> the caller's `cmp byte [ebp-0x1C],0 / je 0x7EA593` takes the
    # common tail, skipping ours' inline emplace block (see docstring).
    m.add_stub({'name': 'CMapBase::_Try_emplace', 'kind': 'code',
                'addr': addrs['tremplace'], 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'inline_ok': True, 'ret': 0,
                'rets_writes': [[(0, [node, 0])]]})
    m.add_stub({'name': 'CTlkTable::OpenFile', 'kind': 'code',
                'addr': addrs['openfile'], 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'inline_ok': True,
                'default': {'ret': inp['open_ret']}})
    return m


SETS = {
    'noopen': dict(bOpen=0, open_ret=1),
    'open': dict(bOpen=1, open_ret=1),
    'openfail': dict(bOpen=1, open_ret=0),
}
