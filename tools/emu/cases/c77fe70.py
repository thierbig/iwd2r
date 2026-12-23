"""0x77FE70 CResCellHeader::ResRefChange() -> void -- free the BAM
derived arrays under the CRes critical section (c77ff50 = the Parse
sibling of this class; same stub kit).

exe decode (0x77fe70 listing, this=esi, plain ret, SEH frame): local
CSingleLock_Construct(this+0x20, FALSE) 0x7e6cbb 0x77fe97 +
CSingleLock_Lock(-1) 0x7e6ce2 0x77fea6; assert !m_bParsing --
UtilAssert 0x780c00 (line 0xc81) fires only when [this+0x76] != 0
(0x77feab je skips it; NOT driven -- m_bParsing seeded 0, an assert
arm aborts the emu).  Four NULL-check free+clear arms, each
`cmp/mov eax,[this+X]; je skip; push eax; call operator_delete
0x7fc984; mov [this+X],0`: m_pFrames 0x5c @0x77fecf, m_pSequences
0x60 @0x77fee2, m_pFrameList 0x64 @0x77fef5, m_pBamHeaderCopy 0x58
@0x77ff0c; between the third and fourth arms the WORD store
`mov [this+0x68],di` clears m_nFrameListSize (0x77ff01, BEFORE the
last compare); CSingleLock_Unlock 0x7e6cf7 twice (explicit 0x77ff1c +
unconditional dtor-inlined 0x77ff2d after the state = -1 store).

Ours (?ResRefChange@CResCellHeader@@QAEXXZ, map-resolved; src
CResCellHeader.cpp ResRefChange): same four delete+NULL arms, same
m_nFrameListSize = 0.  CSingleLock INLINED (crit at this+0x20 both
sides -- c77ff50 precedent), Lock through the fake crit vtable slot
+4, Unlock slot +8; operator delete ??3@YAXPAXI@Z cdecl free.  Same
absorbed compiler divergence as c77ff50: the exe unlocks TWICE
(explicit + unconditional dtor), ours ONCE (explicit; dtor-inlined arm
dead after m_bLocked clears) -- Lock rets [1] both sides, both
Unlocks inline_ok, so the compared call sequence is the four operator
delete fires + Lock on each side.  The exe-only CSingleLock ctor stub
is inline_ok (ours inlines the construction).

Layout resolved LIVE via ctx['off'][side] (c77ff50 precedent: ours'
m_bParsing drifts to 0x78 dword, everything through m_nFrameListSize
is exe-parity -- a layout wave must not rot this case).

Sets: fresh (every pointer NULL), all four non-NULL, three partial
combinations (frames-only / seqs+framelist / copy-only -- the copy-only
set pins the WORD store landing before the last compare), and
fnl-dirty (all NULL but m_nFrameListSize 0xBEEF -> cleared to 0).
"""

import struct

CASE = {
    'name': 'CResCellHeader::ResRefChange',
    'short': 'CResCellHeader::ResRefChange',
    'exe': 0x77FE70,
    'ours': ('map', '?ResRefChange@CResCellHeader@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x90,           # covers exe (ends 0x7A) and ours (0x7C+)
    'members': ('m_pBamHeaderCopy', 'm_pFrames', 'm_pSequences',
                'm_pFrameList', 'm_nFrameListSize', 'm_bParsing'),
    'field_mapped': True,
    'extra': {'cslock_orig': 0x7E6CBB,       # CSingleLock ctor
              'lock_orig': 0x7E6CE2,         # CSingleLock::Lock(-1)
              'unlock_orig': 0x7E6CF7,       # CSingleLock::Unlock
              'opdel_orig': 0x7FC984,        # operator delete(void*)
              'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
              'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
              'opdel_ours': ['??_V@YAXPAX@Z'],
              'sdel_ours': ['??3@YAXPAXI@Z']},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # Fake crit vtable at this+0x20 BOTH sides (ours dispatches slot +4
    # Lock / +8 Unlock through it; exe's CSingleLock methods are stubbed).
    cvt = blk_alloc(0x20)
    lk = addrs['lock_orig'] if side == 'orig' else addrs['lock_ours']
    ul = addrs['unlock_orig'] if side == 'orig' else addrs['unlock_ours']
    m.uc.mem_write(cvt + 4, struct.pack('<I', lk))
    m.uc.mem_write(cvt + 8, struct.pack('<I', ul))
    m.set_this(0x20, struct.pack('<I', cvt))

    # m_bParsing stays 0 (blk_alloc zeroes) so neither side's
    # !m_bParsing UtilAssert arm runs (an assert arm aborts the emu).
    # Members seed through the LIVE per-side layout.
    off = ctx['off'][side]
    for key, member in (('pre_copy', 'm_pBamHeaderCopy'),
                        ('pre_frames', 'm_pFrames'),
                        ('pre_seqs', 'm_pSequences'),
                        ('pre_fl', 'm_pFrameList')):
        if inp.get(key):
            m.set_this(off[member], struct.pack('<I', blk_alloc(0x10)))
    if inp.get('fnl'):
        m.set_this(off['m_nFrameListSize'], struct.pack('<H', inp['fnl']))

    # -- compared on both sides --
    # operator delete: exe 0x7fc984 plain cdecl(void*); ours sized
    # ??3@YAXPAXI@Z(void*, size_t), dead size slot (c77ff50 precedent).
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_orig'] if side == 'orig'
                else addrs['opdel_ours'][0],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'free', 'arg_masks': [0]})
    if side == 'ours':
        # the header copy is one struct, a scalar delete
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['sdel_ours'][0],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'arg_masks': [0]})
    # CSingleLock::Lock -- rets [1] both sides (c77ff50: a scriptless
    # stub records ret 0 and the calls differ cosmetically).
    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': lk, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 1], 'rets': [1]})
    # CSingleLock::Unlock -- inline_ok BOTH sides (exe twice, ours once).
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': ul, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    if side == 'orig':
        # exe-only: CSingleLock ctor (ours inlines it)
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['cslock_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True})
    return m


SETS = {
    'set1-fresh':        dict(),
    'set2-all-four':     dict(pre_copy=1, pre_frames=1, pre_seqs=1,
                              pre_fl=1, fnl=6),
    'set3-frames-only':  dict(pre_frames=1),
    'set4-seqs-framelist': dict(pre_seqs=1, pre_fl=1, fnl=9),
    'set5-copy-only':    dict(pre_copy=1, fnl=3),
    'set6-fnl-dirty':    dict(fnl=0xBEEF),
}
