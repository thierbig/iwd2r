"""CUIControlButton::SetText and CUIControlLabel::SetText: the text split over
the control's lines.  SplitString is a stand-in that writes the lines it is
given.

Ours splits into lines of its own and copies them under a lock (CUITextLines,
a thread guard); so the lines and the count are compared afterwards, and of the
array handed to SplitString only that it is not the control's own in ours.
"""
import sequence

ROWS = {
    'button': dict(name='CUIControlButton::SetText', exe=0x4D58A0, cls='CUIControlButton', access='U', text=0x13A,
                   font=0x13E, count=0x64A, flags=0x657, lines=0x656, many=(0x654, 'field_654')),
    'label': dict(name='CUIControlLabel::SetText', exe=0x4E46F0, cls='CUIControlLabel', access='Q', text=0x52,
                  font=0x58, count=0x55C, flags=0x55A, lines=0x55E, many=(0x55A, 'm_nTextFlags')),
}


def case(kind):
    r = ROWS[kind]
    sym = f'?SetText@{r["cls"]}@@{r["access"]}AEXABVCString@@@Z'
    fn = sequence.functions(('cstring',), SetText=(r['exe'], sym),
                            Split=(0x780CF0, '?SplitString@CUtil@@SAEPAVCVidFont@@ABVCString@@GEPAV3@HHHG@Z'))
    fn.update({'Lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'), 'Unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ')})
    return {'name': r['name'], 'short': 'SetText', 'exe': r['exe'], 'ours': ('map', sym), 'convention': 'thiscall',
            'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': fn}


def builder(kind):
    r = ROWS[kind]

    def build(side, inp, pe, addrs, ctx):
        q = sequence.Seq(side, pe, addrs, ctx)
        at = lambda exe, name: obj + q.at(exe, r['cls'], name)
        obj, panel, manager, text, arg = q.block(0x800), q.block(0x200), q.block(0x200), q.block(4 * 12), q.block(4)
        q.named.update({obj: 'this', text: 'm_pText', at(r['font'], 'm_cVidFont'): 'm_cVidFont'})
        q.poke(at(6, 'm_pPanel'), panel)
        q.poke(panel + q.at(0, 'CUIPanel', 'm_pManager'), manager)
        q.poke(manager + q.at(0xAA, 'CUIManager', 'm_bDoubleSize'), inp.get('double', 0))
        q.half(at(0x16, 'm_size'), inp['width'])
        q.poke(at(r['text'], 'm_pText'), text)
        q.half(at(r['count'], 'm_nTextLines'), 0)
        q.half(at(r['flags'], 'm_nTextFlags'), inp.get('flags', 0))
        if r['many'][0] != r['flags']:
            q.half(at(*r['many']), inp.get('many', 0))
        q.m.uc.mem_write(at(r['lines'], 'm_nMaxLines'), bytes([inp['max']]))
        for i in range(12):
            q.lib.put(text + 4 * i, b'old %d' % i)
        q.lib.put(arg, inp['text'])
        q.vtable(obj, {0x50: ('InvalidateRect', 'thiscall', 0, lambda a: (0, [q.name(a[0])]))})
        if side == 'ours':
            for name, n in (('Lock', 1), ('Unlock', 0)):
                q.stub(name, 'thiscall', n, lambda a: (1, None))

        def split(a):
            for i in range(a[3] & 0xFF if inp['out'] else 0):       # it empties the lines it does not need
                q.lib.put(a[4] + 4 * i, (inp['out'] + [b''] * 256)[i])
            return len(inp['out']), [q.name(a[0]), q.text(a[1]), a[2] & 0xFFFF, a[3] & 0xFF, (a[4] == text) == (side == 'orig'),
                                     a[5], a[6], a[7], a[8] & 0xFFFF]
        q.stub('Split', 'cdecl', 9, split)
        q.call('SetText', obj, arg)
        q.see('lines', lambda: [q.u32(at(r['count'], 'm_nTextLines')) & 0xFF, [q.text(text + 4 * i) for i in range(12)]])
        q.see('text', lambda: q.text(arg))
        return q.done()
    return build
