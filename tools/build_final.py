"""Builds assets/f/final.js: the Final unit's new questions, flashcards and topic map.

The page loads Midterm 1 and Midterm 2 question banks first (each followed by
assets/f/stash.js), then final.js merges them into one 12-topic course map and
adds the material that is new since Midterm 2 (review lecture, L21, L25).

Answers here were checked by computation (see tools/verify_final.py).
Answer positions are balanced automatically: options are rotated so the correct
one lands on a, b, c, d in turn, keeping a trailing "None of these" in place.
Run:  python3 tools/build_final.py
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets', 'f', 'final.js')


def gram(lines):
    return '<pre class="g">' + '\n'.join(lines) + '</pre>'


def tbl(head, rows, cls='ttable'):
    h = '<table class="mini ' + cls + '"><thead><tr>' + ''.join('<th>%s</th>' % c for c in head) + '</tr></thead><tbody>'
    for r in rows:
        h += '<tr>' + ''.join(('<th scope="row">%s</th>' if i == 0 else '<td>%s</td>') % c for i, c in enumerate(r)) + '</tr>'
    return h + '</tbody></table>'


TOPICS = {
    1: ('Math preliminaries', 'Sets & proofs', 'Sipser 0, review lecture'),
    2: ('Finite automata and minimization', 'DFAs', 'Sipser 1.1, Midterm 1'),
    3: ('NFAs and regular expressions', 'NFAs & regex', 'Sipser 1.2–1.3, Midterm 1'),
    4: ('Regular pumping lemma and CFG basics', 'Pumping & CFGs', 'Sipser 1.4, 2.1, Midterm 1'),
    5: ('CFG design and ambiguity', 'Ambiguity', 'Sipser 2.1, L06'),
    6: ('Simplifying CFGs and CNF', 'CNF & useless', 'Sipser 2.1, L06, review'),
    7: ('PDAs and the CFL pumping lemma', 'PDAs & CFL pumping', 'Sipser 2.2–2.3, L07, review'),
    8: ('LL(1) parsing and parse tables', 'LL(1)', 'Aho 2.4, L07, L09'),
    9: ('Turing machines', 'Turing machines', 'Sipser 3.1, L12–13'),
    10: ('Decidability, enumerability and PCP', 'Decidability & PCP', 'Sipser 4.2, 5.2, L13–14'),
    11: ('Logical theories and resolution', 'Logic', 'L21'),
    12: ('Complexity and NP reductions', 'Complexity & NP', 'Sipser 7, L25, review'),
}

# How each midterm's topics land on the final's course map.
MAP = {'m1': {1: 1, 2: 2, 3: 3, 4: 4}, 'm2': {1: 5, 2: 6, 3: 7, 4: 8, 5: 8, 6: 9, 7: 10, 8: 10}}

# Final practice exam: the real format has not been announced; the page has a Custom mode.
EXAM = {'n': 50, 'mix': {1: 3, 2: 4, 3: 4, 4: 4, 5: 4, 6: 4, 7: 4, 8: 4, 9: 4, 10: 5, 11: 5, 12: 5},
        'modes': {'real': {'label': 'Full (120 min)', 'min': 120}, 'tight': {'label': 'Tight (100 min)', 'min': 100}}}

NONE = 'None of these'

GROUPS = {
    'f:dfa17': '<p>The review lecture’s DFA M = (Q, Σ, δ, q₀, F) with Q = {q₀, q₁, q₂, q₃}, Σ = {0, 1}, start q₀ and F = {q₀}:</p>' +
        tbl(['State', '0', '1'], [['→ q₀ (final)', 'q₂', 'q₁'], ['q₁', 'q₃', 'q₀'], ['q₂', 'q₀', 'q₃'], ['q₃', 'q₁', 'q₂']]),
    'f:nfa19': '<p>The review lecture’s NFA with Q = {q₀, q₁, q₂}, Σ = {0, 1}, start q₀ and F = {q₂}:</p>' +
        tbl(['State', '0', '1'], [['→ q₀', '∅', '{q₁, q₂}'], ['q₁', '{q₁}', '{q₂}'], ['q₂ (final)', '{q₀}', '∅']]),
    'f:min22': '<p>The review lecture’s minimization example (start a, the only final state is c):</p>' +
        tbl(['State', '0', '1'], [['→ a', 'b', 'f'], ['b', 'g', 'c'], ['c (final)', 'a', 'c'], ['e', 'h', 'f'], ['f', 'c', 'g'], ['g', 'g', 'e'], ['h', 'g', 'c']]),
    'f:use1': '<p>Consider the grammar (start S):</p>' + gram(['S → AB | a', 'A → b', 'B → Bc']),
    'f:use2': '<p>Consider the grammar (start S):</p>' + gram(['S → aS | A | C', 'A → a', 'B → aa', 'C → aCb']),
    'f:fol': '<p>Lecture 21 writes three famous statements in a formal language:</p>' + gram([
        '1. ∀q ∃p ∀x, y [p > q ∧ (x, y > 1 → xy ≠ p)]',
        '2. ∀a, b, c, n [a, b, c > 0 ∧ n > 2 → aⁿ + bⁿ ≠ cⁿ]',
        '3. ∀q ∃p ∀x, y [p > q ∧ (x, y > 1 → (xy ≠ p ∧ xy ≠ p + 2))]']),
    'f:smith': '<p>Lecture 21’s argument: if it’s a nice day, Mrs. Smith goes shopping (N → S); if she goes shopping, the children go to Cathy’s house or Mr. Smith baby-sits (S → (C ∨ B)); it’s a nice day (N); the children will not go to Cathy’s house (~C). Conclusion: B.</p>' +
        gram(['1. N → S', '2. S → (C ∨ B)', '3. N', '4. ~C']),
    'f:vc': '<p>Lecture 25 reduces 3-SAT to Vertex Cover with φ = (x ∨ y ∨ ¬z) ∧ (¬x ∨ ¬y ∨ z), so n = 3 variables and m = 2 clauses. Each variable gets an edge x — ¬x; each clause gets a triangle with one corner per literal; each corner is linked to the variable vertex with the same literal.</p>',
}

Q = []


def q(id, t, s, text, c, a, x, **kw):
    d = dict(id=id, t=t, s=s, q=text, c=c, a=a, x=x)
    d.update(kw)
    Q.append(d)


# ---------- Topic 1: math preliminaries (review lecture) ----------
q('f1-01', 1, 'Sets', 'True or false: {∅} ∩ {177, {∅}, {∅, {∅}}} = {∅}', ['True', 'False'], 1,
  'The only element of {∅} is ∅. The other set’s elements are 177, {∅} and {∅, {∅}}; ∅ itself is not one of them (∅ ≠ {∅}). So the intersection is ∅, not {∅}.', rev=1)
q('f1-02', 1, 'Sets', 'True or false: {(1, 2), (x, x), (x, y), (y, 1)} ⊆ {1, x, 2, y} × {2, y, 1, x}', ['True', 'False'], 0,
  'Every pair has its first entry in {1, x, 2, y} and its second in {2, y, 1, x}, so each one is in the Cartesian product.', rev=1)
q('f1-03', 1, 'Sets', 'Which of these is false?', ['∅ ⊆ ∅', '∅ ∈ ∅', '∅ ∈ {∅}', '∅ ⊆ {∅}', NONE], 1,
  'The empty set has no elements, so nothing is in it, not even ∅. The empty set is a subset of every set, and {∅} has ∅ as its one element.', rev=1)
q('f1-04', 1, 'Relations', 'Let A = {a, b, c} and R = {(a, a), (a, c), (b, b), (c, a), (c, c)}. Then R is…',
  ['reflexive, but not symmetric.', 'symmetric but not transitive.', 'transitive but not an equivalence relation.', 'an equivalence relation.', 'None of the Above.'], 3,
  'Reflexive: (a, a), (b, b), (c, c) are all there. Symmetric: (a, c) and (c, a). Transitive: (a, c), (c, a) gives (a, a) and (c, a), (a, c) gives (c, c), both present. All three hold, so R is an equivalence relation with classes {a, c} and {b}.', rev=1, keep_order=1)
q('f1-05', 1, 'Relations', 'A relation R from A = {1, 2, 3} to B = {1, 2} has an X at (1, 1), (1, 2), (2, 2) and (3, 2) in its table (rows are A, columns are B). Which set is R?',
  ['{(1, 1), (2, 1), (2, 2), (2, 3)}', '{(1, 1), (1, 2), (2, 2), (3, 2)}', '{(1, 1), (2, 2), (3, 2)}', '{(1, 1), (1, 2), (2, 2), (2, 3)}', NONE], 1,
  'Each X in row a, column b is the pair (a, b) with a ∈ A first. The first option swaps the coordinates.', rev=1)
q('f1-06', 1, 'Sets', 'If |A| = 4, how many elements does the power set ℘(A) = 2ᴬ have?', ['8', '4', '16', '24', NONE], 2,
  'Each element is in or out of a subset: 2⁴ = 16 subsets, including ∅ and A itself.', rev=1)
q('f1-07', 1, 'Relations', 'A binary relation R on A is an equivalence relation when it is',
  ['reflexive, antisymmetric and transitive', 'reflexive, symmetric and transitive', 'symmetric and transitive only', 'reflexive and total', NONE], 1,
  'All three: reflexive, symmetric and transitive. Reflexive, antisymmetric and transitive is a partial order.', rev=1)
q('f1-08', 1, 'Induction', 'The review proves that every amount of 8¢ or more can be made from 3¢ and 5¢ stamps. Which amount below 8¢ cannot be made?',
  ['6¢', '5¢', '7¢', '3¢', NONE], 2, '6 = 3 + 3, 5 and 3 are single stamps, but 7 is neither a multiple of 3 nor 5 + a multiple of 3. That is why the claim starts at 8.', rev=1)
q('f1-09', 1, 'Induction', 'Proving the stamp claim by strong induction with base cases 8, 9 and 10, the step for n ≥ 11 uses the case',
  ['n − 1, then adds a 1¢ stamp', 'n − 5, then adds two 3¢ stamps', 'n − 3, then adds a 3¢ stamp', 'n − 8, then adds both stamps', NONE], 2,
  'n − 3 ≥ 8 is already covered, so one more 3¢ stamp makes n. Three base cases are needed because the step jumps by 3.', rev=1)
q('f1-10', 1, 'Induction', 'To prove 1 + 2 + … + n = n(n + 1)/2, the inductive step adds k + 1 to k(k + 1)/2. What must the result equal?',
  ['k(k + 2)/2', '(k + 1)(k + 2)/2', '(k + 1)²/2', 'k² + 1', NONE], 1,
  'k(k + 1)/2 + (k + 1) = (k + 1)(k/2 + 1) = (k + 1)(k + 2)/2, which is the formula with n = k + 1.', rev=1)
q('f1-11', 1, 'Languages', 'In automata theory, a problem is',
  ['an algorithm that always runs in polynomial time on any input', 'deciding whether a given string is in a particular language', 'a grammar in which no string has two parse trees', 'a machine that halts on every input given to it', NONE], 1,
  'From the review: a problem is the question of deciding whether a given string is a member of some particular language.', rev=1)
q('f1-12', 1, 'Languages', 'A string is',
  ['a finite sequence of symbols from an alphabet', 'an infinite sequence of symbols from an alphabet', 'a set of symbols with no order', 'any subset of Σ*', NONE], 0,
  'Strings are finite (a language may be infinite, but each string in it is finite). A subset of Σ* is a language.', rev=1)

# ---------- Topic 2: finite automata ----------
q('f2-01', 2, 'DFAs', 'Which language does M accept?',
  ['strings with an even number of 0s and an even number of 1s', 'strings with an even number of symbols in total', 'strings that begin and end with the same symbol', 'strings with exactly as many 0s as there are 1s', NONE], 0,
  'q₀ means (even 0s, even 1s); a 0 flips the first parity (q₀ ↔ q₂, q₁ ↔ q₃) and a 1 flips the second (q₀ ↔ q₁, q₂ ↔ q₃). Only q₀ is final. Checked on every string up to length 8.', g='f:dfa17', rev=1)
q('f2-02', 2, 'DFAs', 'Which input takes M to its final state?', ['110', '111', '0', '1001', NONE], 3,
  '1001 has two 0s and two 1s, so it ends in q₀. 110 has one 0, 111 three 1s and 0 one 0.', g='f:dfa17', rev=1)
q('f2-03', 2, 'Minimization', 'How many states does the minimized DFA have?', ['4', '5', '6', '7', NONE], 1,
  'Start with {c} and {a, b, e, f, g, h} and refine. The blocks settle at {a, e}, {b, h}, {c}, {f}, {g}: five states. (This is Hopcroft’s example without its unreachable state d.)', g='f:min22', rev=1)
q('f2-04', 2, 'Minimization', 'Which states are equivalent?',
  ['a ≡ e and b ≡ h', 'a ≡ b and e ≡ h', 'f ≡ g and a ≡ e', 'c ≡ g only', NONE], 0,
  'a and e both go to b/h on 0 and f on 1; b and h both go to g on 0 and c on 1. Everything else is split apart by refinement.', g='f:min22', rev=1)
q('f2-05', 2, 'DFAs', 'In a DFA (Q, Σ, δ, q₀, F), the transition function δ maps',
  ['Q × Σ to ℘(Q)', 'Q × Σ to Q', 'Q to Σ', 'Q × Σ_ε to Q', NONE], 1,
  'A DFA has exactly one next state: δ: Q × Σ → Q. Q × Σ → ℘(Q) is an NFA.', rev=1)

# ---------- Topic 3: NFAs and regular expressions ----------
q('f3-01', 3, 'NFAs', 'Which string does the NFA accept?', ['10', '0', '110', '101', NONE], 3,
  '101: {q₀} → {q₁, q₂} → {q₁, q₀} → {q₂, q₁, q₂}, which contains q₂. 10 ends in {q₁, q₀} and 110 in {q₀}.', g='f:nfa19', rev=1)
q('f3-02', 3, 'Subset construction', 'Running the subset construction from {q₀}, how many DFA states are reachable, counting ∅?', ['4', '5', '6', '8', NONE], 2,
  'Reachable sets: {q₀}, {q₁, q₂}, {q₀, q₁}, {q₂}, {q₁} and ∅. Six of the eight possible subsets.', g='f:nfa19', rev=1)
q('f3-03', 3, 'NFAs', 'In an NFA, δ maps',
  ['Q × Σ to Q', 'Q × Σ to ℘(Q)', 'Q to ℘(Σ)', 'Q × Q to Σ', NONE], 1,
  'Each move leads to a set of states, which can be empty (δ(q₀, 0) = ∅ above).', rev=1)
q('f3-04', 3, 'Regular expressions', 'Which are the base cases of a regular expression?',
  ['∅, ε and each single symbol x ∈ Σ', 'A + B, AB and A* for expressions A and B', 'The alphabet Σ and the set of all strings Σ*', 'Every finite string over Σ, written out in full', NONE], 0,
  'Base cases are the expressions for strings of length 0 or 1; A + B, AB and A* are the three inductive rules.', rev=1)
q('f3-05', 3, 'Constructions', 'Thompson’s construction builds',
  ['a DFA from an NFA', 'an NFA from a regular expression', 'a minimal DFA from any DFA', 'a regular expression from a DFA', NONE], 1,
  'The review lists three methods: subset construction (NFA → DFA), Thompson’s construction (regex → NFA) and the minimization algorithm.', rev=1)

# ---------- Topic 4 / 5: CFG basics, ambiguity ----------
q('f4-01', 4, 'Parse trees', 'Reading the leaves of a parse tree from left to right gives its',
  ['derivation', 'yield', 'root', 'height', NONE], 1, 'The yield: for the review’s tree of E → E + E | E − E | (E) | V it is x + (y − z).', rev=1)
q('f5-01', 5, 'Ambiguity', 'With E → E + E | E * E | (E) | x | y | z, how many leftmost derivations does x + y + z have?', ['1', '2', '3', '4', NONE], 1,
  'Two: the root E + E can split as x + (y + z) or (x + y) + z, so the grammar is ambiguous.', rev=1)

# ---------- Topic 6: useless variables ----------
q('f6-01', 6, 'Useless variables', 'A variable X is useless if',
  ['it appears on the right side of only one rule', 'it generates no terminal string, or S cannot reach it', 'it has an ε-rule, so it can derive the empty string', 'it is the right side of some unit rule A → B', NONE], 1,
  'Type 1: X generates no string of terminals. Type 2: S cannot generate X (no S ⇒* αXβ). X is useful only if S ⇒* αXβ ⇒* ω with ω ∈ T*.', rev=1)
q('f6-02', 6, 'Useless variables', 'What is left after removing all useless variables?',
  ['S → a, A → b', 'S → AB | a, A → b', 'S → a', 'Nothing: the grammar is empty', NONE], 2,
  'B → Bc never finishes, so B generates nothing (type 1); drop B and S → AB. Now A is unreachable (type 2), so drop it too. Only S → a remains.', g='f:use1', rev=1)
q('f6-03', 6, 'Useless variables', 'Why remove variables that generate nothing before removing unreachable ones?',
  ['It keeps the grammar in CNF', 'Dropping one can make others unreachable', 'Unreachable variables never exist', 'The other order removes too much', NONE], 1,
  'In S → AB | a, A → b, B → Bc, A looks reachable until S → AB goes with B. Checking reachability first would leave A behind.', rev=1)
q('f6-04', 6, 'Useless variables', 'Which variables are useless?', ['C only', 'B only', 'B and C', 'A and B', NONE], 2,
  'C → aCb never reaches terminals (type 1). B → aa generates aa but no rule mentions B, so S cannot reach it (type 2). What remains: S → aS | A, A → a.', g='f:use2', rev=1)
q('f6-05', 6, 'Simplification', 'Which three things does the review say can be removed when simplifying a CFG?',
  ['useless variables, ε-productions and unit productions', 'left recursion, ε-productions and long rules', 'terminals, unit productions and the start symbol', 'ambiguous rules, ε-productions and useless variables', NONE], 0,
  'Useless variables, ε-productions (A → ε) and unit productions (A → B). Converting to CNF then splits long rules.', rev=1)

# ---------- Topic 7: PDAs and the CFL pumping lemma ----------
q('f7-01', 7, 'CFL pumping lemma', 'Which is NOT a condition of the pumping lemma for context-free languages?',
  ['uvⁱxyⁱz ∈ A for every i ≥ 0', '|vy| > 0', '|vxy| ≤ p', '|xy| ≤ p', NONE], 3,
  '|xy| ≤ p belongs to the regular pumping lemma (s = xyz). The CFL version splits s = uvxyz and needs |vy| > 0 and |vxy| ≤ p.', rev=1)
q('f7-02', 7, 'CFL pumping lemma', 'Into how many pieces does the CFL pumping lemma divide a long string s?', ['2', '3', '4', '5', NONE], 3,
  'Five: s = uvxyz, and v and y are pumped together. The regular lemma uses three (xyz).', rev=1)
q('f7-03', 7, 'CFL pumping lemma', 'Why can long strings in a CFL be pumped?',
  ['A DFA for the language must repeat a state', 'A tall parse tree repeats a variable A on one path', 'Every CFG is in Chomsky normal form', 'The stack of a PDA has finite size', NONE], 1,
  'A long enough string has a tall parse tree, so some path repeats a variable A. Repeating the A…A part gives uv²xy²z; removing it gives uxz.', rev=1)
q('f7-04', 7, 'CFL pumping lemma', 'In the pumping lemma, uv⁰xy⁰z is',
  ['uvxyz', 'uxz', 'vxy', 'uz', NONE], 1, 'With i = 0, v and y disappear: removing the A…A part of the parse tree leaves uxz, which must still be in the language.', rev=1)
q('f7-05', 7, 'CFL pumping lemma', 'Which language is NOT context-free?',
  ['{ aⁿbⁿ | n ≥ 0 }', '{ wwᴿ | w ∈ {a, b}* }', '{ aⁿbⁿcⁿ | n ≥ 0 }', '{ aⁿb²ⁿ | n ≥ 0 }', NONE], 2,
  'A PDA can match one count against another, but not three. The pumping lemma on aᵖbᵖcᵖ proves aⁿbⁿcⁿ is not context-free.')
q('f7-06', 7, 'CFL pumping lemma', 'For s = aᵖbᵖcᵖ, why does every split uvxyz fail?',
  ['|vy| > 0 forces both v and y to be nonempty', 'vxy is at most p long, so it misses one letter block', 'u and z must both be empty for the split to work', 'Pumping down with i = 0 always gives the empty string', NONE], 1,
  '|vxy| ≤ p means vxy touches at most two of the three blocks. Pumping changes those counts but not the third, so the string leaves the language.')
q('f7-07', 7, 'CFL pumping lemma', 'True or false: if a language satisfies the conditions of the CFL pumping lemma, it must be context-free.',
  ['True', 'False'], 1, 'The lemma is a necessary condition only. It is used to prove a language is not context-free, never that it is.')
q('f7-08', 7, 'PDAs', 'In the review’s table for M₁, δ(q₂, 1, 0) = {(q₃, ε)}. What does that move do?',
  ['Reads 1, pushes 0, stays in q₂', 'Reads 1, pops 0, goes to q₃', 'Reads 0, pops 1, goes to q₃', 'Reads nothing, pops $, accepts', NONE], 1,
  'δ(state, input, top of stack) = (next state, string pushed). Pushing ε means the 0 is popped and nothing replaces it.', rev=1)

# ---------- Topic 9 / 10 ----------
q('f9-01', 9, 'TM examples', 'Of the review’s suggested Turing machine exercises, which is the easy one?',
  ['Add 1 to a binary number', 'Convert a unary number to binary', 'Add 1 to a unary number', 'Compare two binary numbers', NONE], 2,
  'In unary, adding 1 is just writing one more 1 at the end. The binary versions need carries or comparisons.', rev=1)
q('f10-01', 10, 'Diagonalization', 'The diagonal bits of T₁, T₂, T₃ on inputs 1, 2, 3 are 0, 0, 1. Diagonalization builds a row that starts',
  ['0 0 1', '1 1 0', '0 1 1', '1 0 1', NONE], 1, 'Complement each diagonal bit: 0 → 1, 0 → 1, 1 → 0. The new row differs from every Tₖ in position k.', rev=1)

# ---------- Topic 11: logical theories (L21) ----------
L = dict(src='lecture')
q('f11-01', 11, 'Theorems and proofs', 'According to Lecture 21, a theorem is',
  ['a statement that is true in every model of the theory', 'a statement established by proof within a formal system', 'an axiom that is assumed because it cannot be proved', 'a conjecture that has been checked on many examples', NONE], 1,
  'A theorem is proved within a formal system. A proof is a finite logical derivation from axioms and inference rules.', **L)
q('f11-02', 11, 'Theorems and proofs', 'A proof is',
  ['a finite derivation from axioms and inference rules', 'a truth table in which every row comes out true', 'any argument that convinces a careful reader', 'an infinite chain of implications from the axioms', NONE], 0,
  'Finite and formal: each line follows from axioms or earlier lines by an inference rule. Lecture 21’s example proves the sum of two even integers is even: 2m + 2n = 2(m + n).', **L)
q('f11-03', 11, 'Truth vs proof', 'Truth is a ___ property; provability is a ___ property.',
  ['syntactic; semantic', 'semantic; syntactic', 'semantic; semantic', 'syntactic; syntactic', NONE], 1,
  'Truth depends on the interpretation (semantics); provability depends only on the formal rules (syntax). A statement may be true with no proof in a given system.', **L)
q('f11-04', 11, 'Truth vs proof', 'What does Lecture 21 say about Goldbach’s Conjecture (every even integer greater than 2 is a sum of two primes)?',
  ['It is false in standard arithmetic', 'Its truth remains unknown', 'It is provably undecidable', 'It was proved by Gödel', NONE], 1,
  'It is the lecture’s example of a statement whose truth is still unknown.', **L)
q('f11-05', 11, 'Decidability', 'Can an algorithm decide every truth?',
  ['Yes, by listing every proof until one is found', 'No: some systems are decidable, but expressive ones are not', 'Yes, for any system with finitely many axioms', 'No, not even for propositional logic with truth tables', NONE], 1,
  'Propositional logic is decidable (truth tables). Systems expressive enough to state program termination are not, because the Halting Problem is undecidable.', **L)
q('f11-06', 11, 'Truth tables', 'The truth table in Lecture 21 shows that P ∧ (P ∨ Q) is equivalent to',
  ['P ∨ Q', 'P ∧ Q', 'P', 'Q', NONE], 2,
  'Its column matches P’s exactly (T, T, F, F), and so does P ∨ (P ∧ Q). These are the absorption laws.', **L)
q('f11-07', 11, 'Decidability', 'Why does the undecidability of H(P, x) (does P halt on x?) rule out a universal truth-deciding algorithm?',
  ['Because H is not a mathematical statement', 'Mathematics can express program termination', 'Because every program halts eventually', 'Because truth tables grow exponentially', NONE], 1,
  'Statements about termination are mathematical statements, so an algorithm deciding every truth would decide H(P, x) too, which Turing showed is impossible (1936).', **L)
q('f11-08', 11, 'Formal statements', 'Which statement is Fermat’s Last Theorem?', ['Statement 1', 'Statement 2', 'Statement 3', 'None of them', 'All of them'], 1,
  'Statement 2: no positive a, b, c satisfy aⁿ + bⁿ = cⁿ for n > 2. Statement 1 says there are infinitely many primes; statement 3, infinitely many twin primes.', g='f:fol', keep_order=1, **L)
q('f11-09', 11, 'Formal statements', 'What does statement 3 say?',
  ['There are infinitely many primes', 'There are infinitely many twin primes', 'Every even number is a sum of two primes', 'No prime is even', NONE], 1,
  'For every q there is a p > q with neither p nor p + 2 a product xy of numbers greater than 1: both are prime.', g='f:fol', **L)
q('f11-10', 11, 'Models', 'A logical theory is consistent if',
  ['every true statement in its model is a theorem', 'you cannot conclude a contradiction from it', 'all of its axioms are independent of each other', 'it has exactly one model, up to renaming', NONE], 1,
  'Consistent means no contradiction can be derived. If a theory has a model, it is consistent.', **L)
q('f11-11', 11, 'Models', 'Completeness of a logical theory means',
  ['all its theorems are true in the model', 'all true statements in the model are theorems', 'no two axioms can be derived from each other', 'it has at least one model', NONE], 1,
  'Complete: the whole truth (recall = 100%). Sound: nothing but the truth, every theorem true in the model (precision = 100%).', **L)
q('f11-12', 11, 'Models', 'How do you show two axioms are independent?',
  ['Derive each one of the axioms from the other one', 'Find a model where one is true and the other is not', 'Show that the theory as a whole has no model at all', 'Show that both axioms are true in every model', NONE], 1,
  'Independence means neither can be proved from the other; a model separating them proves it.', **L)
q('f11-13', 11, 'Models', 'With sum(x, y, z), associativity has models addition, multiplication and string concatenation. Adding the commutativity axiom eliminates which?',
  ['addition of numbers', 'multiplication of numbers', 'concatenation of strings', 'none of them', NONE], 2,
  'ab ≠ ba for strings, so concatenation is not a model of commutativity. In general, adding axioms eliminates models.', **L)
q('f11-14', 11, 'Inference rules', 'From P → Q and ~Q, infer ~P. Which rule is this?',
  ['Modus Ponens', 'Modus Tollens', 'Hypothetical Syllogism', 'Disjunctive Syllogism', NONE], 1,
  'MT. Modus Ponens is P → Q, P ⊢ Q; Hypothetical Syllogism chains P → Q, Q → R ⊢ P → R; Disjunctive Syllogism is P ∨ Q, ~P ⊢ Q.', **L)
q('f11-15', 11, 'Inference rules', 'From P ∨ Q and ~P, infer Q. Which rule is this?',
  ['Addition', 'Simplification', 'Disjunctive Syllogism', 'Hypothetical Syllogism', NONE], 2,
  'DS. Addition is P ⊢ P ∨ Q and Simplification is P ∧ Q ⊢ P.', **L)
q('f11-16', 11, 'Inference rules', 'Which steps 5–7 complete the proof of B?',
  ['5. S (MP 1, 3)   6. C ∨ B (MP 2, 5)   7. B (DS 6, 4)', '5. S (MT 1, 3)   6. C ∨ B (MP 2, 5)   7. B (DS 6, 4)', '5. S (MP 1, 3)   6. C (DS 2, 4)   7. B (MP 5, 6)', '5. ~S (MT 1, 4)   6. B (DS 2, 5)   7. B (Add 6)', NONE], 0,
  'N → S with N gives S (Modus Ponens). S → (C ∨ B) with S gives C ∨ B (MP again). C ∨ B with ~C gives B (Disjunctive Syllogism).', g='f:smith', **L)
q('f11-17', 11, 'Resolution', 'What is the resolvent of {B, C} and {¬B, ¬D}?',
  ['{C, ¬D}', '{B, ¬B}', '{C, D}', '□ (the empty clause)', NONE], 0,
  'B and ¬B clash; the resolvent is everything else from both clauses: {C, ¬D}.', **L)
q('f11-18', 11, 'Resolution', 'Resolving {D} with {¬D} gives',
  ['{D, ¬D}', '□, the empty clause, a contradiction', 'nothing, since they cannot be resolved', '{D}', NONE], 1,
  'Nothing is left once D and ¬D cancel. Deriving □ shows the clause set is unsatisfiable.', **L)
q('f11-19', 11, 'Resolution', 'How does resolution prove that a query follows from a consistent set of clauses?',
  ['Add the query and derive □', 'Add the negated query and derive □', 'Resolve until no new clauses appear', 'Build the truth table', NONE], 1,
  'Refutation: if the clauses plus ¬query are unsatisfiable, resolution can derive the empty clause, so the query must be true.', **L)
q('f11-20', 11, 'Clausal form', 'What is the clausal form of S → (C ∨ B)?',
  ['{S, C, B}', '{¬S, C, B}', '{¬S, ¬C, ¬B}', '{¬S, C}, {¬S, B}', NONE], 1,
  'P → Q is ~P ∨ Q (Impl), so S → (C ∨ B) is ¬S ∨ C ∨ B: one clause. The Smith proof by resolution adds ¬B to {¬N, S}, {¬S, C, B}, {N}, {¬C} and derives □.', **L)
q('f11-21', 11, 'Clausal form', 'Lecture 21’s Example 2 proves ~B from A ∧ B → C, A and ~C. What is the clausal form of A ∧ B → C?',
  ['{¬A, ¬B, C}', '{A, B, ¬C}', '{¬A, C}, {¬B, C}', '{¬A ∧ ¬B, C}', NONE], 0,
  '¬(A ∧ B) ∨ C = ¬A ∨ ¬B ∨ C by De Morgan. With {A}, {¬C} and the negated goal {B}, resolution reaches □ (checked by computation).', **L)
q('f11-22', 11, 'Clausal form', 'Example 3 has D → (E ∧ F). Which clauses does it become?',
  ['{¬D, E, F}', '{¬D, E} and {¬D, F}', '{D, E} and {D, F}', '{¬D, E ∧ F}', NONE], 1,
  '¬D ∨ (E ∧ F) distributes to (¬D ∨ E) ∧ (¬D ∨ F): two clauses. Similarly (A ∨ B) → C gives {¬A, C} and {¬B, C}. With A, D and the negated goal {¬C, ¬E}, resolution proves C ∧ E.', **L)
q('f11-23', 11, 'Skolemization', 'Skolemizing (∃x) p(x) gives',
  ['(∀x) p(x)', 'p(A)', 'p(f(x))', '¬p(x)', NONE], 1,
  'An existential with no ∀ in front is replaced by a new Skolem constant A: some specific (unknown) object with p(A).', **L)
q('f11-24', 11, 'Skolemization', 'Why does (∀x)(∃y) p(x, y) become (∀x) p(x, f(x)) and not (∀x) p(x, A)?',
  ['Functions are shorter to write', 'The y that works can depend on x', 'Constants are not allowed in clauses', 'Because x and y must be renamed', NONE], 1,
  'Each x may need a different y, so y is replaced by a Skolem function of the universally quantified variables in front of it.', **L)
q('f11-25', 11, 'Clausal form', 'In which order does Lecture 21 convert first-order logic to clause form?',
  ['Eliminate → and ↔; move ¬ inside; rename variables; Skolemize; move ∀ out (prenex); put the matrix in CNF',
   'Skolemize; eliminate → and ↔; move ∀ out; move ¬ inside; rename variables; put the matrix in CNF',
   'Move ∀ out; eliminate → and ↔; Skolemize; move ¬ inside; put the matrix in CNF; rename variables',
   'Eliminate → and ↔; Skolemize; move ¬ inside; put the matrix in CNF; move ∀ out; rename variables', NONE], 0,
  'Negations must be inside before Skolemizing (¬∃ becomes ∀¬), and variables must have distinct names before the quantifiers are pulled to the front.', **L)
q('f11-26', 11, 'Skolemization', 'Lecture 21’s class exercise: Skolemize ∀x[(∀y P(x, y)) → ¬∀y(Q(x, y) → R(x, y))] and convert to CNF. Which clauses result?',
  ['{¬P(x, f(x)), Q(x, g(x))} and {¬P(x, f(x)), ¬R(x, g(x))}', '{¬P(x, f(x)), Q(x, f(x))} and {¬P(x, f(x)), ¬R(x, f(x))}', '{P(x, y), Q(x, g(x))} and {P(x, y), ¬R(x, g(x))}', '{¬P(x, A), Q(x, B), ¬R(x, B)}', NONE], 0,
  'Eliminate →: ¬∀y P ∨ ¬∀y(¬Q ∨ R). Move ¬ in: ∃y ¬P(x, y) ∨ ∃z (Q(x, z) ∧ ¬R(x, z)). Both existentials sit under ∀x, so y → f(x) and z → g(x), with different function names. Distribute ∨ over ∧ for the two clauses.', **L)
q('f11-27', 11, 'Translation', 'Which formula represents “A man builds a boat”?',
  ['(∀x, y)[man(x) ∧ build(x, y) ∧ boat(y)]', '(∃x, y)[man(x) ∧ build(x, y) ∧ boat(y)]', '(∃x, y)[man(x) → build(x, y) ∧ boat(y)]', '(∀x)(∃y)[man(x) → build(x, y)]', NONE], 1,
  'Some man x and some boat y with build(x, y). The ∀ versions claim far more, and → inside ∃ is true whenever x is not a man.', **L)
q('f11-28', 11, 'Logical theories', 'In a logical theory, the theorems are',
  ['the axioms, which are taken to be true without proof', 'the expressions derivable from the axioms and inference rules', 'all statements that are true in at least one model', 'the inference rules, such as Modus Ponens, themselves', NONE], 1,
  'Logical theory = the logic plus a set of axioms. Rules of inference such as Modus Ponens and universal instantiation (from (∀x) p(x) infer p(A)) derive the theorems.', **L)

# ---------- Topic 12: complexity and NP reductions (review, L25) ----------
q('f12-01', 12, 'Big O', 'What is the running time of binary search?', ['n', 'lg n', 'n lg n', 'n²', NONE], 1, 'Each step halves the search range: O(lg n).', rev=1)
q('f12-02', 12, 'Big O', 'What is the running time of merge sort?', ['lg n', 'n', 'n lg n', 'n²', NONE], 2, 'lg n levels of splitting, n work per level: O(n lg n).', rev=1)
q('f12-03', 12, 'NP', 'According to Lecture 25, what puts a problem in NP?',
  ['It needs exponential time to solve in the worst case', 'A proposed answer can be checked in polynomial time', 'It can always be solved in polynomial time', 'It reduces to SAT with a single gadget step', NONE], 1,
  'NP: easy to check, possibly hard to solve. SAT certificates (a truth assignment), Vertex Cover (k vertices) and Sudoku (a filled grid) can each be checked in one pass.', **L)
q('f12-04', 12, 'NP', 'With n = 60 variables, roughly how many truth assignments would brute force have to try?',
  ['60² ≈ 3600', '2⁶⁰ ≈ 10¹⁸', '60! ≈ 10⁸²', '60 · 2 = 120', NONE], 1, '2ⁿ assignments: 2⁶⁰ ≈ 1.15 × 10¹⁸. No shortcut is known, so the worst case tries them all.', **L)
q('f12-05', 12, 'Reductions', 'A ≤ₚ B (“A reduces to B”) means',
  ['A is at least as hard as B', 'B is at least as hard as A', 'A and B are both in P', 'B can be solved by solving A', NONE], 1,
  'A fast solver for B would also solve A (translate, then solve), so B is at least as hard as A.', **L)
q('f12-06', 12, 'Reductions', 'What is “the one rule” a reduction f from A to B must satisfy?',
  ['x is YES for A ⇔ f(x) is YES for B', 'x is YES for A ⇒ f(x) is YES for B', 'f(x) is NO for B ⇒ x is YES for A', 'f must run in exponential time', NONE], 0,
  'Both directions, plus polynomial time. A one-way implication would let NO instances map to YES instances.', **L)
q('f12-07', 12, 'Reductions', 'To prove Vertex Cover is NP-hard, which reduction do you build?',
  ['Vertex Cover ≤ₚ SAT', '3-SAT ≤ₚ Vertex Cover', 'Vertex Cover ≤ₚ 3-SAT', 'Vertex Cover ≤ₚ Vertex Cover', NONE], 1,
  'The arrow points from the known-hard problem to the new one. Vertex Cover ≤ₚ SAT only shows Vertex Cover is no harder than SAT, the lecture’s “common mistake”.', **L)
q('f12-08', 12, 'NP-completeness', 'The four steps are: (1) show B ∈ NP, (2) choose a known NP-complete A, (3) build f, (4) prove both directions. Steps 2–4 alone show B is',
  ['in P', 'NP-complete', 'NP-hard', 'in NP', NONE], 2,
  'All four steps give NP-complete. Without step 1, B is only shown to be at least as hard as everything in NP: NP-hard.', **L)
q('f12-09', 12, 'NP-completeness', 'Every chain of NP-completeness reductions starts at the Cook–Levin theorem, which shows',
  ['3-SAT reduces to CLIQUE', 'CIRCUIT-SAT is NP-complete', 'P ≠ NP', 'TSP is NP-complete', NONE], 1,
  'Cook (1971) and Levin (1973): any NP checker can be built as a boolean circuit, so every NP problem reduces to CIRCUIT-SAT. That proof is done once, from scratch.', **L)
q('f12-10', 12, 'NP-completeness', 'Which chain appears on Lecture 25’s reduction tree?',
  ['3-SAT → CLIQUE → VERTEX-COVER → HAM-CYCLE → TSP', 'TSP → HAM-CYCLE → VERTEX-COVER → CLIQUE → 3-SAT', 'SAT → TSP → CLIQUE → 3-SAT → PARTITION', 'PARTITION → SUBSET-SUM → 3-SAT → SAT → CIRCUIT-SAT', NONE], 0,
  'CIRCUIT-SAT → SAT → 3-SAT, then 3-SAT → CLIQUE → VERTEX-COVER → HAM-CYCLE → TSP and 3-SAT → SUBSET-SUM → PARTITION.', **L)
q('f12-11', 12, 'SAT → 3-SAT', 'How does Lecture 25 split (a ∨ b ∨ c ∨ d ∨ e) into 3-literal clauses?',
  ['(a ∨ b ∨ y₁) ∧ (¬y₁ ∨ c ∨ y₂) ∧ (¬y₂ ∨ d ∨ e)', '(a ∨ b ∨ c) ∧ (c ∨ d ∨ e)', '(a ∨ b ∨ y₁) ∧ (y₁ ∨ c ∨ y₂) ∧ (y₂ ∨ d ∨ e)', '(a ∨ b ∨ y₁) ∧ (¬y₁ ∨ c ∨ d ∨ e)', NONE], 0,
  'New linking variables y₁, y₂ pass the job on, negated in the next clause. Without the negations every clause could be satisfied by the y’s alone. Checked over all 32 assignments.', **L)
q('f12-12', 12, 'SAT → 3-SAT', 'A clause with 7 literals becomes how many 3-literal clauses, with how many new variables?',
  ['7 clauses, 7 new variables', '5 clauses, 4 new variables', '4 clauses, 5 new variables', '3 clauses, 2 new variables', NONE], 1, 'L > 3 literals: L − 2 clauses and L − 3 new variables. For L = 7: 5 and 4.', **L)
q('f12-13', 12, 'SAT → 3-SAT', 'In the SAT → 3-SAT conversion, the 2-literal clause (a ∨ b) becomes',
  ['(a ∨ b ∨ y₁)', '(a ∨ b ∨ b)', '(a ∨ b ∨ ¬b)', '(a ∨ a ∨ b ∨ b)', NONE], 1,
  'Repeat a literal: (a ∨ b ∨ b) is true exactly when (a ∨ b) is. A one-literal clause (a) becomes (a ∨ a ∨ a). Adding ¬b would make the clause always true.', **L)
q('f12-14', 12, 'SAT → 3-SAT', 'In the split of (a ∨ b ∨ c ∨ d ∨ e), suppose only c is true. Which values of y₁, y₂ satisfy all three pieces?',
  ['y₁ = F, y₂ = F', 'y₁ = T, y₂ = F', 'y₁ = F, y₂ = T', 'y₁ = T, y₂ = T', NONE], 1,
  'Every y before the true literal is T and every y after it is F: y₁ = T satisfies (a ∨ b ∨ y₁), c satisfies the middle, and ¬y₂ the last.', **L)
q('f12-15', 12, 'SAT → 3-SAT', 'Why is the split formula unsatisfiable when a, b, c, d and e are all false?',
  ['The first piece forces y₁ = T, then y₂ = T, and the last piece fails', 'The new y variables cannot be assigned any value at all', 'Each of the three pieces has too few literals to be satisfied', 'The middle piece contains no literal from the original clause', NONE], 0,
  'The y’s pass an IOU down the chain and only a real literal can pay it off.', **L)
q('f12-16', 12, 'SAT → 3-SAT', 'Starting from an arbitrary formula, why use the Tseitin transformation instead of multiplying out with the distributive law?',
  ['Tseitin keeps the size linear; distributing can blow it up exponentially', 'Distributing changes which truth assignments satisfy the formula', 'Tseitin produces an equivalent formula in disjunctive normal form', 'The distributive law only works on formulas with two variables', NONE], 0,
  'Tseitin gives each sub-formula its own new variable, so the output stays linear in size while preserving satisfiability.', **L)
q('f12-17', 12, 'SAT → Vertex Cover', 'What cover size k does the reduction ask for, with n variables and m clauses?',
  ['k = n + m', 'k = 2n + 3m', 'k = n + 2m', 'k = 3m', NONE], 2,
  'One vertex per variable edge and two per triangle, with nothing to spare: k = n + 2m.', **L)
q('f12-18', 12, 'SAT → Vertex Cover', 'For this φ, what is k?', ['5', '6', '7', '9', NONE], 2,
  'k = n + 2m = 3 + 2 · 2 = 7. A brute-force search confirms the smallest cover of the 12-vertex graph has exactly 7 vertices.', g='f:vc', **L)
q('f12-19', 12, 'SAT → Vertex Cover', 'How many vertices does the graph for this φ have?', ['9', '12', '15', '7', NONE], 1,
  '2n variable vertices plus 3m triangle corners: 6 + 6 = 12. (It has n + 3m + 3m = 15 edges: variable edges, triangle edges and link edges.)', g='f:vc', **L)
q('f12-20', 12, 'SAT → Vertex Cover', 'The slide’s cover takes x, ¬y and ¬z on the variable edges. Which assignment satisfies φ?',
  ['x = T, y = T, z = T', 'x = T, y = F, z = F', 'x = F, y = T, z = F', 'x = F, y = F, z = T', NONE], 1,
  'The chosen end of each variable edge is the TRUE literal: x, ¬y, ¬z. It satisfies x ∨ y ∨ ¬z (by x) and ¬x ∨ ¬y ∨ z (by ¬y).', g='f:vc', **L)
q('f12-21', 12, 'SAT → Vertex Cover', 'Why must a cover take two corners of every clause triangle?',
  ['Only two corners have link edges', 'One vertex cannot cover all three triangle edges', 'The budget k requires it', 'Triangles always contain a false literal', NONE], 1,
  'Any single corner misses the opposite edge, so at least two of the three corners are needed. The corner left out must have its link edge covered from the variable side, so its literal is TRUE.', **L)
q('f12-22', 12, 'SAT → Vertex Cover', 'A 3-SAT formula has 4 variables and 3 clauses. What cover size k does the reduction ask for?', ['7', '10', '17', '12', NONE], 1,
  'k = n + 2m = 4 + 6 = 10. (The graph has 2 · 4 + 3 · 3 = 17 vertices.)', **L)
q('f12-23', 12, 'CLIQUE → Vertex Cover', 'Why does a clique S in G give a vertex cover in the complement graph Ḡ?',
  ['S is also a clique in Ḡ, since complementing keeps cliques', 'S is independent in Ḡ, so every edge of Ḡ touches V − S', 'Ḡ has no edges at all once S is removed from it', 'Every vertex of S has degree |V| − 1 in the graph Ḡ', NONE], 1,
  'S is a clique in G ⇔ S is an independent set in Ḡ ⇔ V − S is a vertex cover of Ḡ. A clique of size m gives a cover of size |V| − m.', **L)
q('f12-24', 12, 'Reductions', 'For the homework reduction VERTEX-COVER ≤ₚ DOMINATING-SET, what does Lecture 25 warn about?',
  ['Isolated vertices', 'Triangles', 'Self-loops on every vertex', 'Graphs with no edges at all being NP-hard', NONE], 0,
  'An isolated vertex must be in every dominating set, but no vertex cover needs it, so the translation has to deal with them.', **L)
q('f12-25', 12, 'NP-completeness', 'After Cook–Levin, how is every new NP-completeness proof done?',
  ['From scratch, by building a boolean circuit for its checker', 'By a reduction from a problem already known to be NP-complete', 'By showing a polynomial-time algorithm for the new problem', 'By reducing the new problem to SAT, then checking the result', NONE], 1,
  'Pick a known NP-complete problem that resembles the new one and reduce from it.', **L)
q('f12-26', 12, 'NP', 'The Vertex Cover problem asks whether a graph has',
  ['k vertices touching every edge', 'a cycle through every vertex', 'k vertices that are all adjacent', 'a set of edges touching every vertex', NONE], 0,
  'A cover of size k: every edge has at least one end among the chosen k vertices. A cycle through every vertex is HAM-CYCLE; k pairwise-adjacent vertices is CLIQUE.', **L)

# ---------- Flashcards ----------
CARDS = [
    (1, 'Set exercises from the review', '{∅} ∩ {177, {∅}, {∅, {∅}}} = ∅ (not {∅}); ∅ ⊆ ∅ true; ∅ ∈ ∅ false; ∅ ∈ {∅} true; ∅ ⊆ {∅} true.'),
    (1, 'Equivalence relation', 'Reflexive, symmetric and transitive. R = {(a,a), (a,c), (b,b), (c,a), (c,c)} on {a, b, c} is one, with classes {a, c} and {b}.'),
    (1, 'Power set', '℘(A) = 2ᴬ has 2^|A| elements: |A| = 4 gives 16.'),
    (1, 'Stamps 3¢ and 5¢', 'Every amount ≥ 8¢: base cases 8 = 3 + 5, 9 = 3 + 3 + 3, 10 = 5 + 5; then n uses n − 3 plus a 3¢ stamp. 7¢ is impossible.'),
    (1, 'Problem (automata theory)', 'Deciding whether a given string is a member of some particular language. A string is a finite sequence of symbols from an alphabet.'),
    (2, 'Review DFA: F = {q₀}, 0 flips q₀↔q₂, q₁↔q₃; 1 flips q₀↔q₁, q₂↔q₃', 'Accepts strings with an even number of 0s and an even number of 1s.'),
    (2, 'Review minimization (a–h without d)', 'Blocks {a, e}, {b, h}, {c}, {f}, {g}: 5 states.'),
    (3, 'Review NFA: q₀ –1→ {q₁, q₂}, q₁ –0→ q₁, q₁ –1→ q₂, q₂ –0→ q₀', 'Accepts 1, 11, 101, 1001; rejects 10, 0, 110. Subset construction reaches 6 sets including ∅.'),
    (3, 'Three FA constructions', 'Subset construction (NFA → DFA), Thompson’s construction (regex → NFA), minimization algorithm (DFA → smallest DFA).'),
    (6, 'Useless variable', 'Type 1: generates no terminal string. Type 2: unreachable from S. Remove type 1 first, then type 2: S → AB | a, A → b, B → Bc leaves only S → a.'),
    (6, 'Simplifying a CFG', 'Remove useless variables, ε-productions (A → ε) and unit productions (A → B).'),
    (7, 'Pumping lemma for CFLs', 'Infinite CFL A has p: every s ∈ A with |s| ≥ p splits as uvxyz with uvⁱxyⁱz ∈ A for all i ≥ 0, |vy| > 0 and |vxy| ≤ p.'),
    (7, 'Why CFL pumping works', 'A tall parse tree repeats a variable A on some path; repeat the A…A part (uv²xy²z) or remove it (uxz).'),
    (7, 'aⁿbⁿcⁿ is not context-free', 'For aᵖbᵖcᵖ, |vxy| ≤ p touches at most two of the three blocks, so pumping unbalances the counts.'),
    (7, 'Regular vs CFL pumping', 'Regular: s = xyz, |xy| ≤ p, |y| > 0. CFL: s = uvxyz, |vxy| ≤ p, |vy| > 0. Both only prove a language is NOT in the class.'),
    (11, 'Theorem and proof (L21)', 'Theorem: a statement established by proof within a formal system. Proof: a finite logical derivation from axioms and inference rules.'),
    (11, 'Truth vs provability', 'Truth is semantic (holds under an interpretation); provability is syntactic. Goldbach’s Conjecture: truth unknown.'),
    (11, 'Can algorithms decide all truths?', 'No. Propositional logic is decidable by truth tables, but sufficiently expressive systems are not: they can state H(P, x), and the Halting Problem is undecidable (Turing 1936).'),
    (11, 'Consistent, independent, sound, complete', 'Consistent: no contradiction (a model proves it). Independent axioms: a model with one true, one false. Sound: every theorem true (precision 100%). Complete: every truth a theorem (recall 100%).'),
    (11, 'Inference rules', 'MP: P→Q, P ⊢ Q. MT: P→Q, ~Q ⊢ ~P. HS: P→Q, Q→R ⊢ P→R. DS: P∨Q, ~P ⊢ Q. Add: P ⊢ P∨Q. Simp: P∧Q ⊢ P. DN: ~~P ≡ P. DM: ~(P∨Q) ≡ ~P∧~Q. Impl: ~P∨Q ≡ P→Q.'),
    (11, 'Mrs. Smith proof', '5. S (MP 1, 3); 6. C ∨ B (MP 2, 5); 7. B (DS 6, 4).'),
    (11, 'Resolution', 'Clash a literal with its negation and keep the rest: {B, C}, {¬B, ¬D} → {C, ¬D}; {D}, {¬D} → □. To prove a query, add its negation and derive □.'),
    (11, 'Clause form steps (first-order)', 'Eliminate → ↔; move ¬ inside; rename variables; Skolemize; move ∀ out (prenex); matrix to CNF; break into clauses.'),
    (11, 'Skolem constants and functions', '(∃x) p(x) → p(A). (∀x)(∃y) p(x, y) → (∀x) p(x, f(x)), since y can depend on x.'),
    (11, 'L21 class exercise', '∀x[(∀y P(x,y)) → ¬∀y(Q(x,y) → R(x,y))] gives {¬P(x,f(x)), Q(x,g(x))} and {¬P(x,f(x)), ¬R(x,g(x))}.'),
    (11, 'Logical theory', 'The logic plus axioms. Theorems are what the axioms and inference rules (Modus Ponens, universal instantiation) derive. Adding axioms eliminates models (commutativity rules out string concatenation).'),
    (12, 'Complexities from the review', 'Binary search lg n; merge sort n lg n; TSP by dynamic programming exponential (the slide writes n·2ⁿ). Vertex Cover and SAT are NP-complete.'),
    (12, 'NP', 'Easy to check, possibly hard to solve: a proposed answer is verified in polynomial time. SAT has 2ⁿ assignments (2⁶⁰ ≈ 10¹⁸).'),
    (12, 'Reduction A ≤ₚ B', 'A polynomial-time translator f with x YES for A ⇔ f(x) YES for B. Then B is at least as hard as A.'),
    (12, 'Mind the direction', 'Reduce FROM the known-hard problem TO the new one: 3-SAT ≤ₚ Vertex Cover. Vertex Cover ≤ₚ SAT proves nothing about hardness.'),
    (12, 'NP-completeness proof', '1 Show B ∈ NP. 2 Pick a known NP-complete A. 3 Build f in polynomial time. 4 Prove both directions. Steps 2–4 alone: NP-hard.'),
    (12, 'Cook–Levin', 'CIRCUIT-SAT is NP-complete (Cook 1971, Levin 1973). Then SAT → 3-SAT → CLIQUE → VERTEX-COVER → HAM-CYCLE → TSP, and 3-SAT → SUBSET-SUM → PARTITION.'),
    (12, 'SAT → 3-SAT', 'L > 3 literals: L − 2 clauses and L − 3 new variables, e.g. (a∨b∨y₁)(¬y₁∨c∨y₂)(¬y₂∨d∨e). (a ∨ b) → (a ∨ b ∨ b); (a) → (a ∨ a ∨ a). y’s before the true literal T, after it F.'),
    (12, '3-SAT → Vertex Cover', 'Edge x — ¬x per variable; triangle per clause; link each corner to its literal; k = n + 2m. For (x∨y∨¬z)(¬x∨¬y∨z): 12 vertices, 15 edges, k = 7; cover {x, ¬y, ¬z, …} means x = T, y = F, z = F.'),
    (12, 'CLIQUE → Vertex Cover', 'S clique in G ⇔ S independent in Ḡ ⇔ V − S is a vertex cover of Ḡ. Clique of size m ↔ cover of size |V| − m.'),
]


def rebalance(qs):
    """Rotate options so correct answers spread over a–d. Keeps 'None of these' last, skips fixed-order items."""
    i = 0
    for d in qs:
        c = d['c']
        if d.get('keep_order') or len(c) <= 2 or any(re.search(r'\([a-e]\)', o) for o in c):
            continue
        k = len(c) - 1 if c[-1] in (NONE, 'All of these') else len(c)
        if d['a'] >= k:
            continue
        target = i % k
        i += 1
        core = c[:k]
        correct = core[d['a']]
        others = [o for j, o in enumerate(core) if j != d['a']]
        core = others[:target] + [correct] + others[target:]
        d['c'] = core + c[k:]
        d['a'] = target
    return qs


def check(qs):
    ids = set()
    pos = {}
    longest = []
    for d in qs:
        assert d['id'] not in ids, d['id']
        ids.add(d['id'])
        assert 0 <= d['a'] < len(d['c']), d['id']
        assert d['t'] in TOPICS, d['id']
        if 'g' in d:
            assert d['g'] in GROUPS, d['id']
        pos[d['a']] = pos.get(d['a'], 0) + 1
        L = [len(o) for o in d['c']]
        if len(d['c']) > 2 and L[d['a']] == max(L) and L.count(max(L)) == 1 and max(L) > 1.25 * sorted(L)[-2]:
            longest.append(d['id'])
    return pos, longest


def main():
    qs = rebalance(Q)
    pos, longest = check(qs)
    for d in qs:
        d.pop('keep_order', None)
        d['fmt'] = 'prof'
        d['keep'] = True
        d['unit'] = 'f'
    topics = {k: {'name': v[0], 'short': v[1], 'sections': v[2]} for k, v in TOPICS.items()}
    cards = [{'t': t, 'f': f, 'b': b, 'src': 'final'} for t, f, b in CARDS]
    js = '/* CIS*3150 Final: merges the Midterm 1 and Midterm 2 banks into one course map and adds the new\n' \
         '   material (review lecture Dec 1, L21 logical theories, L25 NP reductions).\n' \
         '   GENERATED by tools/build_final.py; edit that file, not this one. */\n(function () {\n'
    js += '  var TOPICS = ' + json.dumps(topics, ensure_ascii=False) + ';\n'
    js += '  var MAP = ' + json.dumps(MAP) + ';\n'
    js += '  var NEW_GROUPS = ' + json.dumps(GROUPS, ensure_ascii=False) + ';\n'
    js += '  var NEW_Q = ' + json.dumps(qs, ensure_ascii=False, indent=0) + ';\n'
    js += '  var NEW_CARDS = ' + json.dumps(cards, ensure_ascii=False, indent=0) + ';\n'
    js += '''  var QB = [], GROUPS = {}, CARDS = [];
  (window.__STASH || []).forEach(function (u) {
    var map = MAP[u.id] || {};
    Object.keys(u.GROUPS || {}).forEach(function (k) { GROUPS[u.id + ':' + k] = u.GROUPS[k]; });
    (u.QB || []).forEach(function (q) {
      if (!map[q.t]) return;
      var c = {}; Object.keys(q).forEach(function (k) { c[k] = q[k]; });
      c.c = q.c.slice(); c.id = u.id + '-' + q.id; c.t = map[q.t]; c.unit = u.id;
      if (q.g) c.g = u.id + ':' + q.g;
      QB.push(c);
    });
    (u.CARDS || []).forEach(function (card) {
      if (!map[card.t]) return;
      var c = {}; Object.keys(card).forEach(function (k) { c[k] = card[k]; }); c.t = map[card.t]; CARDS.push(c);
    });
  });
  Object.keys(NEW_GROUPS).forEach(function (k) { GROUPS[k] = NEW_GROUPS[k]; });
  window.QB = QB.concat(NEW_Q);
  window.GROUPS = GROUPS;
  window.CARDS = CARDS.concat(NEW_CARDS);
  window.TOPICS = TOPICS;
'''
    js += '  window.EXAM_CONFIG = ' + json.dumps(EXAM) + ';\n})();\n'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(js)
    print('questions', len(qs), 'cards', len(cards), 'answer positions', dict(sorted(pos.items())))
    print('correct option clearly longest:', longest)


if __name__ == '__main__':
    main()
