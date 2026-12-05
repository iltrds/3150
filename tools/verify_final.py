import itertools, re
# ---------- Sets (review slide 7) ----------
E=frozenset()
A=frozenset([E]); B=frozenset([177, frozenset([E]), frozenset([E, frozenset([E])])])
print('8:', (A & B)==frozenset([E]), 'intersection =', set(A&B))
X=[1,'x',2,'y']; Y=[2,'y',1,'x']; prod={(a,b) for a in X for b in Y}
print('9:', {(1,2),('x','x'),('x','y'),('y',1)} <= prod)
print('10:', E<=E, '11:', E in set(), '13:', E in {E}, '14:', E <= frozenset([E]))
# ---------- Relation (review slide 11) ----------
dom='abc'; R={('a','a'),('a','c'),('b','b'),('c','a'),('c','c')}
refl=all((x,x) in R for x in dom); sym=all((b,a) in R for a,b in R); trans=all((a,d) in R for a,b in R for c,d in R if b==c)
print('relation refl/sym/trans', refl, sym, trans)
R2={(1,1),(1,2),(2,2),(3,2)}
print('table relation', sorted(R2), 'size of P({1,2,3})', 2**3)
# ---------- Postage ≥ 8 with 3 and 5 ----------
ok=all(any(3*a+5*b==n for a in range(n) for b in range(n)) for n in range(8,60)); print('postage 8..59', ok, '7 possible?', any(3*a+5*b==7 for a in range(5) for b in range(5)))
# ---------- DFA slide 17 ----------
d={('q0','0'):'q2',('q0','1'):'q1',('q1','0'):'q3',('q1','1'):'q0',('q2','0'):'q0',('q2','1'):'q3',('q3','0'):'q1',('q3','1'):'q2'}
def acc(w):
    s='q0'
    for c in w: s=d[(s,c)]
    return s=='q0'
allok=all(acc(w)==(w.count('0')%2==0 and w.count('1')%2==0) for L in range(9) for w in map(''.join, itertools.product('01',repeat=L)))
print('DFA = even 0s and even 1s:', allok, [w for w in ['0101','110','1001','0','11','1010','111'] if acc(w)])
# ---------- NFA slide 19 ----------
n={('q0','1'):{'q1','q2'},('q1','0'):{'q1'},('q1','1'):{'q2'},('q2','0'):{'q0'}}
def nacc(w):
    S={'q0'}
    for c in w: S=set().union(*[n.get((s,c),set()) for s in S]) if S else set()
    return 'q2' in S
print('NFA accepts', [w for w in ['1','11','101','10','0','1001','110','10011'] if nacc(w)])
# subset construction reachable states
from collections import deque
start=frozenset({'q0'}); seen={start}; q=deque([start])
while q:
    S=q.popleft()
    for c in '01':
        T=frozenset(set().union(*[n.get((s,c),set()) for s in S])) if S else frozenset()
        if T not in seen: seen.add(T); q.append(T)
print('subset states', len(seen), sorted([sorted(s) for s in seen]))
# ---------- Minimization slide 22 ----------
M={'a':('b','f'),'b':('g','c'),'c':('a','c'),'e':('h','f'),'f':('c','g'),'g':('g','e'),'h':('g','c')}
F={'c'}; P=[set(F), set(M)-F]
while True:
    def blk(s): return next(i for i,b in enumerate(P) if s in b)
    NP=[]
    for b in P:
        groups={}
        for s in b: groups.setdefault((blk(M[s][0]),blk(M[s][1])),set()).add(s)
        NP+=groups.values()
    if len(NP)==len(P): break
    P=NP
print('minimized blocks', sorted([''.join(sorted(b)) for b in P]))
# ---------- Useless variables ----------
def useless(G, S):
    gen=set(); ch=True
    while ch:
        ch=False
        for A_,rs in G.items():
            if A_ not in gen and any(all((c not in G) or (c in gen) for c in r) for r in rs): gen.add(A_); ch=True
    G1={A_:[r for r in rs if all((c not in G) or (c in gen) for c in r)] for A_,rs in G.items() if A_ in gen}
    reach={S}; ch=True
    while ch:
        ch=False
        for A_ in list(reach):
            for r in G1.get(A_,[]):
                for c in r:
                    if c in G1 and c not in reach: reach.add(c); ch=True
    return gen, {A_:rs for A_,rs in G1.items() if A_ in reach}
print('useless1', useless({'S':[['A','B'],['a']],'A':[['b']],'B':[['B','c']]},'S'))
print('useless2', useless({'S':[['a','S'],['A'],['C']],'A':[['a']],'B':[['a','a']],'C':[['a','C','b']]},'S'))
# wrong order (reachability first) for G1
print('order trap: reach first keeps A? S->AB reaches A,B; after removing B, A unreachable -> must redo')
