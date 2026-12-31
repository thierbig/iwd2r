"""0x7B6070 CTlkFileOverrideHeader::AddKey(CTlkFileOverrideHeaderEntry *)..

Vanilla (0x7B6070-0x7B6130, ret 4): fixed-size (60) open-addressing hash
insert.  home = entry->strId % m_nEntryCount (0x7B607C-0x7B6085, unsigned
div edx), probe from home (0x7B6091): slot NULL -> place (0x7B60A1 je
0x7B60D3, no delete call); slot->strId == entry->strId -> replace
(0x7B60A3-0x7B60A5 je 0x7B60C4); entry->dwFlags & 0x8000 -> tombstone
stop, replace (0x7B60A7-0x7B60AD jne 0x7B60C4); else advance with wrap
(0x7B60AF-0x7B60B4, xor edi,edi) until back at home -> wrapped flag
(0x7B60BA) -> next iteration grows.  Replace at 0x7B60C4: operator
delete(the slot's entry) 0x7FC984 (0x7B60CA; never NULL there -- the
NULL slot jumped over the call to 0x7B60D3), m_ppEntries[i] = entry
(0x7B60DB), return 1 (0x7B60D6).  Grow at 0x7B60E6: operator new(count*4+4)
0x7FC95B (0x7B60ED-0x7B60EE), copy loop count entries (0x7B60FB-0x7B6112,
re-reads m_ppEntries and m_nEntryCount each iteration), new[count] = entry
(0x7B6117), operator delete(old array) (0x7B611E), m_ppEntries = new
(0x7B6126), return 0 (0x7B6129).  m_nEntryCount is NEVER updated -- the
table keeps its size and the grown array is beyond the probed range (the
source's FIXME at src/CTlkFileOverride.cpp:361).

Ours (src/CTlkFileOverride.cpp:324 AddKey, map
?AddKey@CTlkFileOverrideHeader@@QAEHPAVCTlkFileOverrideHeaderEntry@@@Z,
0x8233E0 in the build of 2026-12-30): same modulo probe (0x8233EE-0x8233F0,
unsigned div), same three probe exits (NULL 0x82340E je 0x8234AC, no
delete call; match 0x823414-0x823416 je 0x82348D; tombstone test
[ebx+4],0x8000 0x823418-0x82341F jne 0x82348D), wrap via cmovl
(0x823421-0x82342B), back-at-home -> grow (0x82342E-0x823431), replace
deletes old with MSVC-sized ??3 (push 0x1C, 0x82348D-0x823490), grow
computes (count+1)*4 with a cmovb overflow clamp to 0xFFFFFFFF
(0x823438-0x823447; exe's lea [ecx*4+4] would silently wrap), new via the
ILT (0x82344B), same copy/append/delete[]/swap (0x823460-0x82347F),
return 0 (0x823482); NULL-place (0x8234AC-0x8234AF) and replace-place
(0x82349B) return 1 (0x8234B2 / 0x82349E).  The loop takes m_ppEntries
from a spill slot (0x823433) where the exe re-reads the member
(0x7B6099): no call inside the loop, so the member cannot change.

RE-READ 2026-12-30 (exe 0x7B6070-0x7B6130 against ours 0x8233E0-0x8234BD
and the source, lines 324-366): same, branch for branch, store for store,
call for call.  strId is a DWORD in both (unsigned div; a signed idiv
would give another home for 0x80000000, set 'sid-80000000').

Fixture: this = zeroed 0x2E block seeded m_ppEntries +0x12 -> the set's
array (4 * count bytes), m_nEntryCount +0x16 = the set's count (60 unless
the set says 150); the entry arg is a bump 0x1C block ([+0]=strId,
[+4]=dwFlags); every occupied slot the set names holds its own bump 0x1C
entry ([+0]=strId, [+4]=0 unless the set says otherwise).  Stub pairs:
operator new KEPT bump_new both sides (exe 0x7FC95B; ours ??2@YAPAXI@Z --
the grow-size arg compares: 244 for 60, 604 for 150), operator delete KEPT
free both sides (exe 0x7FC984 1-arg; ours ??3@YAXPAXI@Z 2-arg sized --
ours' stub declares nargs 1, stack balanced by the caller's add esp,8;
size args are sizeof traffic).  thiscall, arg = entry pointer (plain int
arg), returns 'u32'.

Sets: 18, all EQUAL (the first version had 5).  The five first sets only
had home 5, a match at home, one probe step and one full circle: new sets
put the match one step past home and in the last slot, wrap the index from
59 to 0, wrap from home 0, read bit 15 alone (every other bit set does
not stop, bit 15 among all others does, the slot entry's flags are not
read), take the tombstone with an empty home slot and with a full table,
use the unsigned halves of strId, and run the other real size, 150, with
one slot free and full.

Not tested: the bodies of operator new and operator delete; a count of 0
(both sides divide by zero at 0x7B6085 / 0x8233F0, undefined in the
source too); a failed new in the grow arm (neither side checks).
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
    cnt = inp.get('cnt', COUNT)
    this = blk_alloc(CASE['this_size'])
    arr = blk_alloc(4 * cnt)
    ents = [blk_alloc(0x1C) for _ in range(cnt)]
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
    m.uc.mem_write(this + 0x16, _s.pack('<I', cnt))
    m.uc.mem_write(entry, _s.pack('<II', inp['sid'], inp['flg']))
    m.uc.mem_write(argb, _s.pack('<I', entry))
    # occupied slots: index -> strId of the entry already there
    for k, sid in inp['slots'].items():
        m.uc.mem_write(arr + 4 * k, _s.pack('<I', ents[k]))
        m.uc.mem_write(ents[k], _s.pack('<II', sid, inp.get('sflags', 0)))
    return m


# every slot occupied; the slot at the home index of the set's strId holds
# a strId that does not match, every other slot holds its own index
FULL_60 = {k: (7 if k == 5 else k) for k in range(COUNT)}
FULL_150 = {k: (150 if k == 149 else k) for k in range(150)}

SETS = {
    # 65 % 60 == 5: empty slot at home, place + return 1 (no delete call)
    'empty-slot': dict(sid=65, flg=0x1234, slots={}),
    # slot 5 already holds strId 65 -> replace (delete old) + return 1
    'replace-match': dict(sid=65, flg=0x1234, slots={5: 65}),
    # new entry is a 0x8000 tombstone -> probe stops at any entry
    'tombstone-stop': dict(sid=65, flg=0x8000, slots={5: 6}),
    # probe advances past a non-match to the next empty slot
    'probe-to-null': dict(sid=5, flg=0, slots={5: 7}),
    # table full, no match, no tombstone -> full circle back to 5, grow
    'wrap-grow': dict(sid=5, flg=0, slots=FULL_60),
    # the match sits one step past home: slot 6's entry is deleted, not 5's
    'match-after-probe': dict(sid=65, flg=0x1234, slots={5: 7, 6: 65}),
    # home is the last slot and occupied: the index wraps to 0, place there
    'wrap-to-slot0': dict(sid=59, flg=0, slots={59: 7}),
    # full table whose last slot holds the match: replaced, no wrap, no grow
    'match-at-last-slot': dict(sid=5, flg=0,
                               slots={k: (5 if k == 59 else (7 if k == 5 else k))
                                      for k in range(COUNT)}),
    # tombstone flag, but the home slot is empty: place, no delete
    'tombstone-empty': dict(sid=65, flg=0x8000, slots={}),
    # tombstone flag in a full table: stops at home, no grow
    'tombstone-full-table': dict(sid=65, flg=0x8000, slots=FULL_60),
    # bit 15 is the one tombstone bit: every other bit set does not stop
    'flags-all-but-15': dict(sid=5, flg=0xFFFF7FFF, slots={5: 7}),
    # bit 15 among all the others does stop
    'tombstone-with-others': dict(sid=65, flg=0xFFFFFFFF, slots={5: 6}),
    # only the SLOT entry carries the flag: the new entry's flags decide
    'slot-flags-not-read': dict(sid=5, flg=0, slots={5: 7}, sflags=0x8000),
    # unsigned division: 0x80000000 % 60 == 8 (a signed one gives -8)
    'sid-80000000': dict(sid=0x80000000, flg=0, slots={}),
    # 0xFFFFFFFF % 60 == 15
    'sid-ffffffff': dict(sid=0xFFFFFFFF, flg=0, slots={}),
    # the other real size (the loader grows to 150): 149 % 150 == 149
    'count-150-home-149': dict(sid=149, flg=0, slots={}, cnt=150),
    # full table of 150: copies 150, asks new for (150 + 1) * 4 = 604
    'count-150-grow': dict(sid=149, flg=0, slots=FULL_150, cnt=150),
    # full circle from home 0 (probes 1..59, back to 0)
    'wrap-grow-home0': dict(sid=0, flg=0,
                            slots={k: (7 if k == 0 else k) for k in range(COUNT)}),
}
