"""Differential case for CBaldurChitin::ShutDown(int, const char*, const char*)
(exe 0x424D60, vtable slot 0x9C, `ret 0xC`).

Exe listing (/tmp/task220/424D60.txt): edi = [esp+0xC] (nLineNumber); if
edi == -1 -> `call 0x425040` (CBaldurChitin::SaveOptions, non-virtual --
CChitin.h declares no SaveOptions -- so no vptr deref on either side);
then forwards (edi, [esp+0x10], [esp+0x14]) to 0x7909C0
(CChitin::ShutDown) with ECX = saved this.  `this` is only ever copied
(esi = ecx), never dereferenced -- dummy `this` faithful.

Ours (src/CBaldurChitin.cpp // 0x424D60): identical shape -- `if
(nLineNumber == -1) SaveOptions(); CChitin::ShutDown(nLineNumber,
szFileName, text);`  The qualified base call is direct (non-virtual
dispatch) on both sides.

Stub contract (same NAME per side so streams compare):
- SaveOptions RECORDED both sides: exe 0x425040 / ours
  ?SaveOptions@CBaldurChitin@@QAEXXZ, thiscall, no stack args.  It would
  write the real options file/registry state, so both sides stub it; the
  CALL PRESENCE in the recorded stream IS the -1 branch signal.  Default
  ret 0 (void).
- CChitin::ShutDown RECORDED both sides: exe 0x7909C0 / ours
  ?ShutDown@CChitin@@UAEXHPBD0@Z, thiscall, 3 stack args, callee pops
  0xC.  It terminates the process on both images, so both sides stub it;
  arg_cstr [None, None, True, True] records the forwarded nLineNumber and
  the szFileName/text STRING CONTENT (per-image pointer values would only
  compare the fixture plants), so a wrong forward order or a dropped
  argument is a real DIFF.  Default ret 0 (void).

Fixture: nLineNumber as a 'val' stack arg; szFileName/text as 4-byte 'ref'
blocks holding the planted C strings (exe pushes the block address
straight through).  nLineNumber=-1 exercises the SaveOptions arm; 0/42/-2
exercise the skip arm with -2 as the signedness edge one step from the
gate.
"""
import struct

EXE_SAVEO = 0x425040      # CBaldurChitin::SaveOptions (annotate.py comment)
EXE_CSHUT = 0x7909C0      # CChitin::ShutDown (src/CChitin.cpp:2332)

CASE = {
    'name': 'CBaldurChitin::ShutDown',
    'short': 'options-save-on-(-1) + fatal forward to CChitin::ShutDown',
    'exe': 0x424D60,
    'ours': ('map', '?ShutDown@CBaldurChitin@@UAEXHPBD0@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'saveo': EXE_SAVEO,
        'saveo_ours': ('map', '?SaveOptions@CBaldurChitin@@QAEXXZ'),
        'cshut': EXE_CSHUT,
        'cshut_ours': ('map', '?ShutDown@CChitin@@UAEXHPBD0@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    nblk = blk_alloc(4)
    fblk = blk_alloc(0x40)
    tblk = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nLine', nblk, 4, 'val'), ('szFile', fblk, 0x40, 'ref'),
                 ('text', tblk, 0x40, 'ref')])
    m.set_arg('nLine', 0, struct.pack('<i', inp['n']))
    m.uc.mem_write(fblk, (inp['file'] + '\0').encode('latin-1'))
    m.uc.mem_write(tblk, (inp['text'] + '\0').encode('latin-1'))

    m.add_stub({'name': 'SaveOptions', 'kind': 'code',
                'addr': addrs['saveo'] if side == 'orig' else addrs['saveo_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CChitin_ShutDown', 'kind': 'code',
                'addr': addrs['cshut'] if side == 'orig' else addrs['cshut_ours'],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_cstr': [None, None, True, True],
                'default': {'ret': 0}})
    return m


SETS = {
    # -1 gate: SaveOptions fires, then the forward
    'save-neg1': dict(n=-1, file='CBaldurChitin.cpp', text='fatal: user exit'),
    # skip arm: no SaveOptions, forward still runs with the same args
    'nosave-0': dict(n=0, file='CBaldurChitin.cpp', text='fatal: assert'),
    'nosave-42': dict(n=42, file='Other.cpp', text='second file spelling'),
    # signedness edge one step off the gate
    'nosave-neg2': dict(n=-2, file='CBaldurChitin.cpp', text='edge'),
}
