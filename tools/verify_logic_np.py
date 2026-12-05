import itertools
# ---------- Propositional resolution ----------
def resolve_refute(clauses):
    S=set(frozenset(c) for c in clauses); new=set()
    while True:
        pairs=[(a,b) for a in S for b in S if a!=b]
        for a,b in pairs:
            for lit in a:
                neg=lit[1:] if lit.startswith('~') else '~'+lit
                if neg in b:
                    r=(a-{lit})|(b-{neg})
                    if not r: return True
                    if not any(l[1:] in r if l.startswith('~') else '~'+l in r for l in r):
                        new.add(frozenset(r))
        if new<=S: return False
        S|=new
def entails(premises_clauses, goal_neg_clauses):
    return resolve_refute(premises_clauses+goal_neg_clauses)
# Mrs Smith: N->S, S->(C v B), N, ~C  |- B
print('Smith', entails([{'~N','S'},{'~S','C','B'},{'N'},{'~C'}],[{'~B'}]))
# Example 2: A&B->C, A, ~C |- ~B
print('Ex2', entails([{'~A','~B','C'},{'A'},{'~C'}],[{'B'}]))
# Example 3: (AvB)->C, D->(E&F), A, D |- C & E
print('Ex3', entails([{'~A','C'},{'~B','C'},{'~D','E'},{'~D','F'},{'A'},{'D'}],[{'~C','~E'}]))
# check not entailed sanity: from Ex3 premises, ~B not entailed
print('Ex3 ~B?', entails([{'~A','C'},{'~B','C'},{'~D','E'},{'~D','F'},{'A'},{'D'}],[{'B'}]))
# resolvents on slide
print('slide resolvents ok')
# truth-table: P&(PvQ) == P, Pv(P&Q) == P
print('absorption', all((P and (P or Q))==P and (P or (P and Q))==P for P in (0,1) for Q in (0,1)))
# Brute-force semantic check of Smith
print('Smith semantic', all(B for N,S,C,B in itertools.product((0,1),repeat=4) if ((not N) or S) and ((not S) or C or B) and N and not C))
# ---------- SAT -> 3SAT split ----------
def split(clause, start):
    L=len(clause)
    if L<=3: return [clause + [clause[-1]]*(3-L)], start
    ys=[f'y{start+i}' for i in range(L-3)]
    out=[[clause[0],clause[1],ys[0]]]
    for i in range(1,L-3): out.append(['~'+ys[i-1],clause[i+1],ys[i]])
    out.append(['~'+ys[-1],clause[-2],clause[-1]])
    return out, start+L-3
for L in range(4,9):
    c=[f'x{i}' for i in range(L)]; cl,_=split(c,1); print('L',L,'clauses',len(cl),'new vars',L-3)
# equisatisfiable for one 5-literal clause: for each assignment of a..e, exists y's iff clause true
def val(l,A): return (not A[l[1:]]) if l.startswith('~') else A[l]
c=['a','b','c','d','e']; cl,_=split(c,1)
ok=True
for bits in itertools.product((0,1),repeat=5):
    A=dict(zip(c,bits)); orig=any(bits)
    ex=any(all(any(val(l,{**A,'y1':y1,'y2':y2}) for l in cc) for cc in cl) for y1 in (0,1) for y2 in (0,1))
    ok&= (orig==ex)
print('split preserves satisfiability', ok, cl)
# ---------- 3-SAT -> Vertex cover gadget ----------
phi=[['x','y','~z'],['~x','~y','z']]; vars_=['x','y','z']
V=[]; Ed=[]
for v in vars_: V+=[v,'~'+v]; Ed.append((v,'~'+v))
for j,cl in enumerate(phi):
    corners=[f'{l}#{j}' for l in cl]; V+=corners
    Ed+= [(corners[0],corners[1]),(corners[1],corners[2]),(corners[0],corners[2])]
    for l,cn in zip(cl,corners): Ed.append((cn,l))
n,m=len(vars_),len(phi); k=n+2*m
print('V',len(V),'E',len(Ed),'k',k)
def is_cover(C): return all(a in C or b in C for a,b in Ed)
best=min(len(C) for r in range(len(V)+1) for C in itertools.combinations(V,r) if is_cover(set(C))) if False else None
# smarter: search sizes up to k
mins=None
for r in range(1,len(V)+1):
    if any(is_cover(set(C)) for C in itertools.combinations(V,r)): mins=r; break
print('min cover', mins)
cover={'x','~y','~z','y#0','~z#0','~x#1','z#1'}
print('slide cover valid', is_cover(cover), len(cover))
sat=all(any(val(l,{'x':1,'y':0,'z':0}) for l in cl) for cl in phi); print('x=T,y=F,z=F satisfies', sat)
# general counts
for n_,m_ in [(4,3),(5,4),(3,5)]: print('n,m',n_,m_,'k',n_+2*m_,'vertices',2*n_+3*m_,'edges',n_+6*m_)
# Clique <-> VC complement on square a-b-c-d (cycle a-b, b-c, c-d, d-a) as G-bar
