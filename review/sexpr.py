"""Small span-aware reader for KiCad S-expressions (no third party dependency)."""
import re, json
class Node(list):
    pass
def parse(text):
    stack=[]; root=None
    for m in re.finditer(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+',text):
        t=m.group()
        if t=='(':
            n=Node(); n.start=m.start()
            if stack: stack[-1].append(n)
            else: root=n
            stack.append(n)
        elif t==')': stack.pop().end=m.end()
        else: stack[-1].append(json.loads(t) if t.startswith('"') else t)
    assert not stack
    return root
def children(n,key): return [c for c in n if isinstance(c,Node) and c[0]==key]
def child(n,key): return next(c for c in n if isinstance(c,Node) and c[0]==key)
def prop(n,key): return next(c for c in children(n,'property') if c[1]==key)
