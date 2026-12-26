"""0x7B6070 CTlkFileOverrideHeader::AddKey(CTlkFileOverrideHeaderEntry *)..

Vanilla (0x7B6070-0x7B6130, ret 4): fixed-size (60) open-addressing hash
insert.  home = entry->strId % m_nEntryCount (0x7B607C-0x7B6085, div edx),
probe from home (0x7B6091): slot NULL -> place (0x7B60A1 je 0x7B60D3);
slot->strId == entry->strId -> replace (0x7B60A3-0x7B60A5 je 0x7B60C4);
entry->dwFlags & 0x8000 -> tombstone stop, replace (0x7B60A7-0x7B60AD
jne 0x7B60C4); else advance with wrap (0x7B60AF-0x7B60B4, xor edi,edi)
until back at home -> wrapped flag (0x7B60BA) -> next iteration grows.
Place at 0x7B60C4: operator delete(old) 0x7FC984 (0x7B60CA, unconditional
-- delete(NULL) is the CRT no-op), m_ppEntries[i] = entry (0x7B60DB),
return 1 (0x7B60D6).  Grow at 0x7B60E6: operator new(count*4+4) 0x7FC95B
(0x7B60ED-0x7B60EE), copy loop count entries (0x7B60FB-0x7B6112, re-reads
m_ppEntries each iteration), new[count] = entry (0x7B6117), operator
delete(old array) (0x7B611E), m_ppEntries = new (0x7B6126), return 0
(0x7B6129).  m_nEntryCount is NEVER updated -- the table stays 60 and
grow-appends beyond the probed range.
Ours (src/CTlkFileOverride.cpp AddKey, map ?AddKey@... 0x7e5340): same
modulo probe (0x7e534e-0x7e5350), same three probe exits (NULL
0x7e536e je 0x7e540e; match 0x7e5374-0x7e5376 je 0x7e53ef; tombstone
test [ebx+4],0x8000 0x7e5378-0x7e537f jne 0x7e53ef), wrap via
cmovl (0x7e5381-0x7e538b), back-at-home -> grow (0x7e538e-0x7e5391),
replace deletes old with MSVC-sized ??3 (push 0x1c, 0x7e53ef-0x7e53f2),
grow computes (count+1)*4 with a cmovb overflow clamp to 0xffffffff
(0x7e5398-0x7e53a7; exe's lea [ecx*4+4] would silently wrap), new via
ILT 0x40c536 -> ??2@YAPAXI@Z (0x7e53ab), same copy/append/delete/swap
(0x7e53c0-0x7e53df), return 0 (0x7e53e4); NULL-place (0x7e540e-0x7e5411)
and replace-place return 1 (0x7e5400/0x7e5414).  Field-for-field equal;
the only deltas are compiler traffic (sized-delete constants, overflow
clamp in an unreachable arm).

Fixture: this = zeroed 0x2E block seeded m_ppEntries +0x12 -> 240-byte
bump array, m_nEntryCount +0x16 = 60; the entry arg is a bump 0x1C block
([+0]=strId, [+4]=dwFlags).  Stub pairs: operator new KEPT bump_new both
sides (exe 0x7FC95B; ours ??2@YAPAXI@Z -- the grow-size arg compares:
244 both sides), operator delete KEPT free both sides (exe 0x7FC984
1-arg; ours ??3@YAXPAXI@Z 2-arg sized -- ours' stub declares nargs 1,
stack balanced by the caller's add esp,8; size args are sizeof traffic).
thiscall, arg = entry pointer (plain int arg), returns 'u32'.
"""

CASE = {
    'name': 'CTlkFileOverrideHeader::AddKey',
    'short': 'TlkFileOverrideHeader::AddKey',
    'exe': 0x7B6070,
    'ours': ('map', '?AddKey@CTlkFileOverrideHeader@@QAEHPAVCTlkFileOverrideHeaderEntry@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideHeader',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl_orig': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'dla_ours': ('map', '??_V@YAXPAX@Z'),
    },
}

COUNT = 60


def build(side, inp, pe, addrs, ctx):
    import struct as _s
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    arr = blk_alloc(4 * COUNT)
    ents = [blk_alloc(0x1C) for _ in range(COUNT)]
    entry = blk_alloc(0x1C)
    argb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('entry', entry, 0x1C, 'ref'), ('arg', argb, 4, 'val')])
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['dl_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    if side == 'ours':
        # the grown table itself goes through delete[]
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dla_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    m.uc.mem_write(this + 0x12, _s.pack('<I', arr))
    m.uc.mem_write(this + 0x16, _s.pack('<I', COUNT))
    m.uc.mem_write(entry, _s.pack('<II', inp['sid'], inp['flg']))
    m.uc.mem_write(argb, _s.pack('<I', entry))
    mode = inp['mode']
    if mode == 'match':
        # slot 5 holds an entry with the SAME strId -> replace arm
        m.uc.mem_write(arr + 4 * 5, _s.pack('<I', ents[5]))
        m.uc.mem_write(ents[5], _s.pack('<II', inp['sid'], 0))
    elif mode == 'tomb':
        # slot 5 holds any entry; the NEW entry is a 0x8000 tombstone,
        # so the probe stops there and replaces
        m.uc.mem_write(arr + 4 * 5, _s.pack('<I', ents[5]))
        m.uc.mem_write(ents[5], _s.pack('<II', 6, 0))
    elif mode == 'probe':
        # slot 5 occupied by a non-matching entry, slot 6 NULL ->
        # probe advances once and places at 6
        m.uc.mem_write(arr + 4 * 5, _s.pack('<I', ents[5]))
        m.uc.mem_write(ents[5], _s.pack('<II', 7, 0))
    elif mode == 'full':
        # every slot occupied, no strId match, no tombstone ->
        # probe walks a full circle back to home and grows
        for k in range(COUNT):
            m.uc.mem_write(arr + 4 * k, _s.pack('<I', ents[k]))
            m.uc.mem_write(ents[k], _s.pack('<II', 7 if k == 5 else k, 0))
    return m


SETS = {
    # 65 % 60 == 5: empty slot at home, place + return 1
    'empty-slot': dict(sid=65, flg=0x1234, mode=None),
    # slot 5 already holds strId 65 -> replace (delete old) + return 1
    'replace-match': dict(sid=65, flg=0x1234, mode='match'),
    # new entry is a 0x8000 tombstone -> probe stops at any entry
    'tombstone-stop': dict(sid=65, flg=0x8000, mode='tomb'),
    # probe advances past a non-match to the next empty slot
    'probe-to-null': dict(sid=5, flg=0, mode='probe'),
    # table full, no match, no tombstone -> grow-append + return 0
    'wrap-grow': dict(sid=5, flg=0, mode='full'),
}
