"""emu case 0x794190 CTlkTable::CloseFile(BYTE a2, BYTE a3) -> BOOL.

exe (listing-verified, /tmp/task217 scripts 0x794190):
`xor edx,edx; lea eax,[esp+8]` (thiscall: [esp+4]=a2, [esp+8]=a3, this in
ecx); `mov dh,[esp+8]` (a3 -> high), `push eax` (&a3cell = Lookup out),
`mov dl,[esp+8]` (now the original [esp+4] = a2 -> low); `push edx` ->
key = (a3<<8)|a2; `push ecx`-side map in ecx; `call 0x7FC4D5`
(CMapWordToPtr::Lookup(key, out), thiscall callee-pops 8).  found ->
read out (pFile), `cmp byte [pFile+0x10],0` (m_bOpened); set -> vcall
`call [pFileVT+0x4C]` (CTlkFile::Close), clear m_bOpened, `mov al,1`;
not-found / not-opened -> `xor al,al`.  `ret 8`.

ours (listing-verified, /tmp/task217/u794full.txt 0x7ED680, iwd2r.map
?CloseFile@CTlkTable@@QAEHEE@Z):
`movzx edx,byte [ebp+0xc]` (a3), `movzx eax,byte [ebp+8]` (a2),
`shl dx,8; or dx,ax` -> key = (a3<<8)|a2, SAME composition; the RelWithDebInfo
compiler reuses both dead arg cells for its locals (`mov [ebp+8],eax;
mov [ebp+0xc],eax` at 0x7ED699/C -- stack writes, dropped by the
non-strict write lane, and harmless caller scratch), then
`lea eax,[ebp+0xc]; push eax; call` std::_Hash_representation<WORD>
(0x7EA270 via thunk 0x407987, cdecl const-WORD& hash), `mov ecx,edi;
push eax; push &[ebp+8]; push &[ebp-8]; call` _Hash::_Find_last<WORD>
(0x7EA010 via thunk 0x404D31, thiscall callee-pops 12, sret = stack arg
0: [sret+0]=node, [sret+4]=node/0).  Body: `mov esi,[eax+4]` (node),
`test esi,esi` -> miss `xor al,al`; `cmp esi,[edi+4]` (end sentinel at
map offset 4 -- the embedded CMapBase<_Hash> is at CTlkTable offset 0);
`mov esi,[esi+0x10]` (CPair value = pFile), `cmp byte [pFile+0x10],0`;
set -> vcall `call [pFileVT+0x20]` (ours CTlkFile::Close slot 0x20),
clear the byte, `mov al,1`.  `ret 8`.

Fixture strategy: the map internals are stubbed on both sides at each
side's own callee (exe 0x7FC4D5 vs ours _Find_last -- the caller-choice
shape differs but the observable contract is the same: found flag out,
map value through the out cell).  The pFile materialization differs
structurally (exe writes it through the caller's out cell on the stack;
ours' real _Find_last writes an sret pair in the body's own frame) --
both lanes are stack writes the non-strict comparison drops, so the
stub rets_writes stay minimal: exe Lookup writes pFile through its out
slot only on found sets (what the real MFC Lookup does); ours' FindLast
stub just returns a preseeded pair block ([+4] = CPair for found,
[+4] = 0 for miss) -- the body's `test`/`cmp sentinel`/`+0x10` deref
chain then runs REAL and identically.  The byte-order proof is the
listing decode above (0x794196/0x79419B vs 0x7ED686-0x7ED695) plus the
asymmetric a2/a3 sets; the stubbed map cannot see the key value, so the
byte order itself is documented, not dynamically asserted.

Fixture notes:
1. this blob (0xE0, same as c7940c0) is zeroed; [this+4] = 0 doubles as
   the _Hash end sentinel that ours' `cmp esi,[edi+4]` must not match,
   and no side writes the blob.
2. pFile is preseeded in the HEAP region so the compared state carries
   the one real state change of this function: the m_bOpened byte at
   +0x10 clearing when Close runs.  [pFile+0] points at a scratch fake
   vtable (blk region, never compared) whose slot holds each side's own
   real CTlkFile::Close target read from the mapped image at build time
   (exe 0x85DD78+0x4C, ours ??_7CTlkFile@@6B@+0x20) -- both stubbed with
   the same name/shape so the Close-vcall record IS the compared call
   stream (found+opened sets must show it on both sides, all other sets
   must show neither).
3. returns 'u8': the exe tail materializes only AL (`mov al,1` /
   `xor al,al`), ours loads full EAX.
4. The dtor-side composed behavior (~CTlkTable calling CloseFile with a
   byteswapped key) was checked against the exe dtor 0x793EB0 and
   matches ours including the byteswap (0x793F23-33 inlines
   Lookup((Y<<8)|X)); ours keeps it as an out-of-line CloseFile call
   (NOTE: Uninline, src/CTlkTable.cpp:56) -- deliberate deviation, not
   re-verified here.  exe's real CloseFile callers pass (0, langbyte)
   (0x422EDB xor ebx,ebx; 0x422F31-44), covered by the a3=0 set.
"""

import struct

CASE = {
    'name': 'CTlkTable::CloseFile',
    'short': 'TlkTable::closefile',
    'exe': 0x794190,
    'ours': ('map', '?CloseFile@CTlkTable@@QAEHEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkTable',
    'this_size': 0xE0,
    # Map members are stubbed (see docstring); no exe-offset member map
    # exists for CTlkTable, same as c7940c0.
    'members': (),
    'field_mapped': False,
    # No side stores an image vtable here (the fake vtable is scratch),
    # but keep the c7940c0-class setting for uniformity.
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'vtfile': ('map', '??_7CTlkFile@@6B@'),
        # ours' hash helper over the composed key (cdecl const WORD&)
        'hashrep': ('map', '??$_Hash_representation@G@std@@YAIABG@Z'),
        # ours' map find (thiscall, sret pair, callee-pops 12)
        'findlast': (
            'map',
            '??$_Find_last@G@?$_Hash@V?$_Umap_traits@GUEntry@?$CMapBase@GPAX@@V?$_Uhash_compare@GUCMapKeyHash@@U?$equal_to@G@std@@@std@@V?$allocator@U?$pair@$$CBGUEntry@?$CMapBase@GPAX@@@std@@@4@$0A@@std@@@std@@IBE?AU?$_Hash_find_last_result@PAU?$_List_node@U?$pair@$$CBGUEntry@?$CMapBase@GPAX@@@std@@PAX@std@@@1@ABGI@Z'),
    },
}

EXE_LOOKUP = 0x7FC4D5
EXE_VTFILE = 0x85DD78
CPAIR_VAL_OFF = 0x10   # CPair+0x10 = value (pFile)
NODE_OFF = 0x10        # pFile+0x10 = m_bOpened (same offset both sides)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a2b = blk_alloc(4)
    a3b = blk_alloc(4)
    fakevt = blk_alloc(0x60)
    cpair = blk_alloc(0x18)      # CPair: [+0x10] = pFile

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('a2', a2b, 4, 'val'),
                 ('a3', a3b, 4, 'val')))
    m.uc.mem_write(a2b, struct.pack('<I', inp['a2']))
    m.uc.mem_write(a3b, struct.pack('<I', inp['a3']))

    # CTlkFile block in the HEAP region: its m_bOpened byte is the
    # compared state; [+0] = fake vtable pointer (scratch block).
    pf = m.preseed_heap(
        0x24,
        struct.pack('<II', fakevt, 0) + b'\0' * 8 + bytes([inp['opened']]) + b'\0' * 0xB,
        0)
    m.uc.mem_write(cpair + CPAIR_VAL_OFF, struct.pack('<I', pf))

    # pair block for ours' _Find_last stub: [+4] = node (found) or 0.
    pairblk = blk_alloc(8)
    m.uc.mem_write(pairblk + 4, struct.pack(
        '<I', cpair if inp['found'] else 0))

    if side == 'orig':
        # real CTlkFile::Close target from the exe vtable slot 0x4C
        slot = struct.unpack('<I', bytes(m.uc.mem_read(EXE_VTFILE + 0x4C, 4)))[0]
        m.uc.mem_write(fakevt + 0x4C, struct.pack('<I', slot))
        m.add_stub({'name': 'CMapWordToPtr::Lookup', 'kind': 'code',
                    'addr': EXE_LOOKUP, 'conv': 'thiscall', 'nargs': 2,
                    'pop': 8, 'inline_ok': True,
                    'default': {'ret': 1 if inp['found'] else 0},
                    # found sets only: real Lookup writes the value
                    # through &out (stack arg slot 1)
                    'rets_writes': [[(1, [pf])]] if inp['found'] else []})
        m.add_stub({'name': 'CTlkFile::Close', 'kind': 'code',
                    'addr': slot, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'ret': 0})
        return m

    # ours: fake vtable slot 0x20 = ours' real CTlkFile::Close target
    vt = addrs['vtfile']
    slot = struct.unpack('<I', bytes(m.uc.mem_read(vt + 0x20, 4)))[0]
    m.uc.mem_write(fakevt + 0x20, struct.pack('<I', slot))
    m.add_stub({'name': 'std::_Hash_representation<WORD>', 'kind': 'code',
                'addr': addrs['hashrep'], 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'inline_ok': True, 'default': {'ret': 0x2A}})
    m.add_stub({'name': '_Hash::_Find_last<WORD>', 'kind': 'code',
                'addr': addrs['findlast'], 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'inline_ok': True, 'default': {'ret': pairblk}})
    m.add_stub({'name': 'CTlkFile::Close', 'kind': 'code',
                'addr': slot, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'ret': 0})
    return m


SETS = {
    # found + opened: TRUE, Close vcall on both sides, m_bOpened clears
    'found-open': dict(a2=0x11, a3=0x22, found=1, opened=1),
    # found + not opened: TRUE, no Close, byte stays 0
    'found-closed': dict(a2=0x11, a3=0x22, found=1, opened=0),
    # miss: FALSE
    'miss': dict(a2=0x11, a3=0x22, found=0, opened=1),
    # exe's real callers pass (0, langbyte): found + opened, a3 = 0
    'zero-lang': dict(a2=0x34, a3=0x00, found=1, opened=1),
    # high byte only, miss
    'hi-miss': dict(a2=0x00, a3=0xAB, found=0, opened=1),
    # mirrored byte order of found-open
    'swapped-open': dict(a2=0x22, a3=0x11, found=1, opened=1),
}
