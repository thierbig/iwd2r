"""CASE 0x786E50 CDimm::GetResID(CResRef, USHORT) (ours
?GetResID@CDimm@@QAEIVCResRef@@G@Z, src/CDimm.cpp:1653; key-table lookup
forwarder: pKey = m_cKeyTable.FindKey(cResRef, nResType, TRUE); return
pKey ? pKey->nID : -1).

exe body 0x786e50-0x786e8d vs ours 0x4b8170-0x4b8198:
  exe: sub esp,8 / copies the incoming 8-byte CResRef into the stack temp
       ([esp]/[esp+4]) / push 1 (TRUE) / push nResType / push &temp /
       add ecx,0x24c / call 0x78b410 (CDimmKeyTable::FindKey)
  ours: movzx eax, word [ebp+0x10] / add ecx,0x24c (SAME m_cKeyTable
        offset) / push 1 / push eax / lea eax,[ebp+8] (passes &incoming
        directly, no temp copy) / call ILT 0x417102 ->
        ?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z
  join: test eax,eax / je -> or eax,-1 / else mov eax,[eax+0xc]
        (pKey->nID at +0xC BOTH sides) / ret 0xc

The only cross-side observable difference is WHERE the CResRef pointer
arg points (exe stack temp vs ours incoming arg) -- content is the same
8 planted bytes; the pointer arg is masked, everything else compares.

Compared stub pair (same name both sides):
- 'fk' CDimmKeyTable::FindKey  exe 0x78B410  ours map
  ?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z
  thiscall 3 stack args pop 0xC; every record field COMPARED (no
  masks).  build() resets the module blk cursor (BLK_PTR[0] = BLK_LO,
  the c4016d0 precedent) so both sides allocate the IDENTICAL sequence
  this/rr/entry/typ from the same per-side blk page (each Machine maps
  its own page; run.py resets the cursor per SET, not per side, which
  had shifted ours' addresses after orig's):
  arg0 (ecx) = cDimm+0x24C -> 'blk+0x24c' both sides, pinning the SAME
  m_cKeyTable offset the listings show (`add ecx,0x24c` exe 0x786e6f /
  ours 0x4b8177); arg1 = &CResRef -> exe's stack temp and ours &incoming
  ([ebp+8]) BOTH normalize to 'STACK*'; arg2 = nResType compared, arg3
  = TRUE compared; ret scripted per set: 0 (miss -> -1) or the entry
  address (hit -> caller reads [entry+0xC] = planted nID) -- with the
  per-build reset the entry lands at the same blk+X on both sides so
  the normalized ret compares equal.

Fixture: this = 0x300 CDimm blk (m_cKeyTable at +0x24C must be inside);
the by-value CResRef rides two 'val' dword cells (machine pushes one
dword per entry, reconstructing the 8-byte struct on the stack); nResType
rides a dword cell (callee movzxs the low word).  Entry blk planted with
nID at +0xC per hit set.

Sets: gid-miss (FindKey -> 0, ret -1) / gid-hit-cre (nID 0x1234, type
0x0802) / gid-hit-hi (nID 0xFEDCBA98, type 0x0001) / gid-miss-alt (miss
with a different type; type compares on the stub record every set).
"""
import struct

CASE = {
    'name': 'CDimm::GetResID',
    'short': 'DimmResID',
    'exe': 0x786E50,
    'ours': ('map', '?GetResID@CDimm@@QAEIVCResRef@@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x300,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'image': [],
    'extra': {
        'entcs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'levcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'fk': 0x78B410,
        'fk_ours': ('map',
                    '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@'
                    'ABVCResRef@@HH@Z'),
    },
}

W = dict(hit=1, nid=0x1234, typ=0x0802)
SETS = {
    'gid-miss': dict(W, hit=0),
    'gid-hit-cre': dict(W),
    'gid-hit-hi': dict(W, nid=0xFEDCBA98, typ=0x0001),
    'gid-miss-alt': dict(W, hit=0, typ=0x0801),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_LO, BLK_PTR

    # per-SIDE cursor reset: run.py resets BLK_PTR per SET, not per side,
    # so ours' allocations would otherwise sit after orig's within the set
    # and every blk-derived record (stub this-arg, scripted ret) DIFF.
    BLK_PTR[0] = BLK_LO

    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    this = blk_alloc(0x300)
    rr = blk_alloc(8)
    entry = blk_alloc(0x10)
    typ = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, 0x300,
                [('rrlo', rr, 4, 'val'), ('rrhi', rr + 4, 4, 'val'),
                 ('typ', typ, 4, 'val')])
    m.uc.mem_write(rr, b'AR1000\x00\x00')
    m.uc.mem_write(typ, pack('<I', inp['typ']))
    m.uc.mem_write(entry + 0xC, pack('<I', inp['nid']))

    m.add_stub({
        'name': 'fk', 'addr': a('fk'), 'conv': 'thiscall', 'nargs': 3,
        'pop': 0xC,
        'rets': [entry if inp['hit'] else 0],
    })
    # DEVIATION: ours takes the key table's lock. Ours only, so the calls are
    # stubbed but not compared.
    if side == 'ours':
        for name, key in (('EnterCriticalSection', 'entcs'),
                          ('LeaveCriticalSection', 'levcs')):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key + '_ours'],
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'default': {'ret': 0}, 'inline_ok': True})

    return m
