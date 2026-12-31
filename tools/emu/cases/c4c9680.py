"""0x4C9680 CGameSound::Marshal(pSoundObject).

exe 0x4C9680: assert pSoundObject != NULL (0x4C968D; set 'null-arg'
stops there on both sides), operator
new(0xD4) 0x4C96AA with the value-init rep stosd of 0x35 dwords
(0x4C96C1) inlined after it, store *pSoundObject (0x4C96C9), then
rep movsd of the same 0x35 dwords from this+0x6E (m_soundObject,
0x4C96EF).  ours: `*pSoundObject = new CAreaFileSoundObject` (the
ctor's memset(this,0,212) is the same zero-init; FileFormat.h
static offsets make the object 0xD4 in both images) + memcpy of
sizeof(CAreaFileSoundObject) from &m_soundObject.

So the observable contract is: *pSoundObject written exactly once
with the fresh block, the block fully zeroed, then all 0xD4 bytes
of m_soundObject copied into it.  The operator new stub (exe
0x7FC95B / ours map-named ??2@YAPAXI@Z, cdecl pop 4) returns one
shared preseeded heap block per side, seeded 0xCC so the zero-init
must demonstrably overwrite it; the copy is compared byte-for-byte
through the final state, so the sets vary the m_soundObject seed
pattern (including 0xFF everywhere and boundary values in the
fields the loader cares about).

sizeof(CAreaFileSoundObject) = 0x94 + 0x40 = 0xD4 both images (exe
new size 0xD4 / rep count 0x35; ours header pins the same layout).

Returns 'void' -- `void Marshal(CAreaFileSoundObject**)`
(src/CGameSound.h); exe `ret 4` (0x4C96F4), EAX not part of the
contract.

RE-READ 2026-12-30 (second read: exe 0x4C9680-0x4C96F4, ours 0x5D7830-
0x5D78A9 in this build, src/CGameSound.cpp:270): same.  The NULL test
of the argument (0x4C9685 / 0x5D783B); operator new asked for 0xD4
(0x4C96A5 / 0x5D783F), cdecl, the caller pops; a NULL result goes to
*pSoundObject as 0 and ends in UtilAssert (0x4C96C5 / 0x5D787C); the
block is zeroed over 0xD4 bytes (exe rep stosd of 0x35 dwords 0x4C96C1,
ours memset(block, 0, 0xD4) 0x5D7855); *pSoundObject is stored once
(0x4C96C9 / 0x5D7865); the copy takes *pSoundObject back (the exe
re-reads it at 0x4C96E5, ours keeps it in edi) and 0x35 dwords from
this+0x6E (0x4C96E7 / 0x5D786B); ret 4.

The first four sets fill m_soundObject with one byte each, which cannot
tell the copy's source offset: set 'gradient' puts a byte pattern over
the whole object.  Two sets now take the paths the note called "never
fires": 'null-arg' (the argument is NULL: both sides stop in UtilAssert
with the expression "pSoundObject != NULL"; line 0x1B0 there, 0x112 in
ours) and 'new-null' (operator new returns NULL: *pSoundObject gets 0
on both sides, then UtilAssert "*pSoundObject != NULL", 0x1B3 / 0x118).
UtilAssert is stubbed as noreturn; its line and file arguments are each
build's own and masked, the expression is compared as text, the fourth
argument (the pointer's value, 0) at full width.

Sets: 7, all EQUAL (the first version had 4).  In 'gradient' both
sides leave the 53 zero dwords of the zero-init and then the 53 dwords
of the pattern as it stands from this+0x6E (first 0x726B645D, last
0x221B140D) in the kept writes.  Original side: 9 of 11 blocks (were
6); not reached: the `add esp,0x10` after each UtilAssert (0x4C96A2,
0x4C96E2), which does not return.

Not tested: the bodies of operator new, memset, memcpy and UtilAssert.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CGameSound::Marshal',
    'short': 'CGameSound::Marshal',
    'exe': 0x4C9680,
    'ours': 'CGameSound::Marshal',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1B8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),   # operator new
        'memcpyiat_ours': ('import', 'memcpy'),
        'memsetiat_ours': ('import', 'memset'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

SO_SIZE = 0xD4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # exe frozen m_soundObject +0x6E; ours resolved live from the PDB.
    if side == 'orig':
        off_so = 0x6E
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_so = layout.our_offsets(pdb, 'CGameSound')['m_soundObject'][0]

    this = blk_alloc(0x1B8)
    argp = blk_alloc(4)
    out = blk_alloc(SO_SIZE)
    # 'ref' pushes the address of the cell that holds the out pointer (the
    # cell is then compared); set null-arg needs the pointer itself to be
    # NULL: 'val' pushes the cell's dword, which is 0 there.
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSoundObject', argp, 4, 'val' if inp.get('null') else 'ref')])
    m.set_arg('pSoundObject', 0, struct.pack('<I', 0 if inp.get('null') else out))

    if inp.get('grad') is not None:
        # a byte pattern over the whole object: every byte of the copy
        # has its own value, so a wrong source offset or direction shows
        m.uc.mem_write(this, bytes(((i * 7 + inp['grad']) & 0xFF) for i in range(0x1B8)))
    else:
        seed = bytes([inp['seed'] & 0xFF]) * SO_SIZE
        m.uc.mem_write(this + off_so, seed)

    # the fresh allocation: 0xCC-filled so both the zero-init and the
    # copy must overwrite every byte for the state to come out equal.
    block = m.preseed_heap(SO_SIZE, b'\xCC' * SO_SIZE, 0)

    # cdecl: the caller pops (exe 0x4C96B1 add esp,4; ours 0x5D784B).
    # A scripted 'rets' replaces 'default' (an empty list too), so it is
    # added only for set new-null: operator new returns NULL.
    new_stub = {'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': block}}
    if inp.get('newnull'):
        new_stub['rets'] = [0]
    m.add_stub(new_stub)
    # UtilAssert(line, file, expression, text), noreturn: line and file
    # are each build's own (masked); the expression is compared as text.
    m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0xFFFFFFFF, 0xFFFFFFFF],
                'arg_cstr': [False, False, True, False]})
    if side == 'ours':
        # our rebuild imports memset (the new'd object's ctor memset) and
        # memcpy through IAT thunks (jmp dword ptr [slot], 0xbc9499 shape);
        # vanilla inlines rep stosd (0x4c96c1) + rep movsd (0x4c96ef).
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # typical field pattern
    'set1-typical': dict(seed=0xA7),
    # all-ones: proves the zero-init + copy cover every byte
    'set2-ff': dict(seed=0xFF),
    # all-zero m_soundObject: copy of a zeroed source over a zeroed block
    'set3-zero': dict(seed=0x00),
    # alternate low-bit pattern (0x55 / 0xAA walker coverage)
    'set4-stripes': dict(seed=0x55),
    # byte pattern over the whole object (see the RE-READ paragraph)
    'gradient': dict(grad=0x5B),
    # the argument is NULL: both sides stop in UtilAssert, nothing written
    'null-arg': dict(seed=0xA7, null=1),
    # operator new returns NULL: *pSoundObject = 0, then UtilAssert
    'new-null': dict(seed=0xA7, newnull=1),
}
