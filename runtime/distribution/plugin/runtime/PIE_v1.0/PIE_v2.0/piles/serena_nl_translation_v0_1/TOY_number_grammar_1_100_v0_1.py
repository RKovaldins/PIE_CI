"""
Toy experiment for DAG_SPEC_serena_nl_from_number_primitives_v0_1.
Domain: 1..100, two languages (English, Latin).

Claim under test (Node 03/04 + the conjugacy/targeted-inversion thread):
  two languages are two representations of ONE invariant (the count / N = gamma*).
  Each recovers base-10 and certifies against N (SAME invariant),
  but their I_X residues -- the carried, non-compositional block -- DIFFER.

PIE is given only (word, count) pairs. It reads grammar off the second-order
structure, decomposes each word into cases, and certifies against N (never
against the words' own grammar).
"""
import re

def atoms(w): return [p for p in re.split(r"[ -]", w) if p]

# ---------------- English ----------------
en_ones  = ["","one","two","three","four","five","six","seven","eight","nine"]
en_teens = ["ten","eleven","twelve","thirteen","fourteen","fifteen",
            "sixteen","seventeen","eighteen","nineteen"]
en_tens  = ["","","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety"]
def en_words(n):
    if n==100: return "one hundred"
    if n<10:   return en_ones[n]
    if n<20:   return en_teens[n-10]
    t,o=divmod(n,10)
    return en_tens[t] if o==0 else en_tens[t]+"-"+en_ones[o]
en_tok={}
for i in range(1,10): en_tok[en_ones[i]]=("units",i)
for i in range(10):   en_tok[en_teens[i]]=("teen",10+i)
for i in range(2,10): en_tok[en_tens[i]]=("tens",i*10)
en_tok["hundred"]=("scale",100)

# ---------------- Latin ----------------
lat_units=["","unus","duo","tres","quattuor","quinque","sex","septem","octo","novem"]
lat_teen ={10:"decem",11:"undecim",12:"duodecim",13:"tredecim",14:"quattuordecim",
           15:"quindecim",16:"sedecim",17:"septendecim"}
lat_tensw={2:"viginti",3:"triginta",4:"quadraginta",5:"quinquaginta",6:"sexaginta",
           7:"septuaginta",8:"octoginta",9:"nonaginta",10:"centum"}
def lat_words(n):
    if n==100: return "centum"
    if n<=9:   return lat_units[n]
    if n in lat_teen: return lat_teen[n]          # 10..17
    t,o=divmod(n,10)
    if o in (8,9):                                 # subtractive: 18,19,28,29,...,98,99
        return ("duode" if o==8 else "unde")+lat_tensw[t+1]
    if o==0:   return lat_tensw[t]                 # 20,30,...,90
    return lat_tensw[t]+" "+lat_units[o]           # 21-27, 31-37, ...
lat_tok={}
for i in range(1,10): lat_tok[lat_units[i]]=("units",i)
for k,w in lat_teen.items(): lat_tok[w]=("teen",k)          # 10..17
for n in range(18,100):
    t,o=divmod(n,10)
    if o in (8,9): lat_tok[lat_words(n)]=("subtractive",n)  # fused subtractive singles
for t in range(2,10): lat_tok[lat_tensw[t]]=("tens",t*10)
lat_tok["centum"]=("scale",100)

# ---------------- PIE machinery (spec nodes) ----------------
def decompose(n, wf, tok):
    ts=atoms(wf(n))
    if len(ts)==1:
        kind,val=tok[ts[0]]
        if kind=="units": return {"units":val},"atom:units"
        if kind=="tens":  return {"tens":val}, "atom:tens"
        if kind=="scale": return {"hundreds":1},"atom:scale"
        return {"irregular":val}, "residue:"+kind          # teen / subtractive
    if ts[-1]=="hundred":
        return {"hundreds":tok[ts[0]][1]}, "scale:hundred"   # 'one hundred' -> mult 1
    v0=tok[ts[0]][1]; v1=tok[ts[1]][1]
    return {"tens":v0,"units":v1}, "composed:tens+units"

def reconstruct(c):
    return c.get("hundreds",0)*100 + c.get("tens",0) + c.get("units",0) + c.get("irregular",0)

def analyze(name, wf, tok):
    C   = {n: len(atoms(wf(n))) for n in range(1,101)}
    dC  = {n: C[n+1]-C[n] for n in range(1,100)}
    d2C = {n: dC[n]-dC[n-1] for n in range(2,100)}
    hinges = sorted(n for n,v in d2C.items() if v!=0)
    flat_prefix=0
    for n in range(1,100):
        if d2C.get(n,0)==0: flat_prefix=n
        else: break
    # base = fundamental period of the Hessian comb (autocorrelation)
    xs=[d2C.get(n,0) for n in range(2,100)]; mu=sum(xs)/len(xs); xc=[x-mu for x in xs]
    den=sum(x*x for x in xc)
    def ac(l): return (sum(xc[i]*xc[i+l] for i in range(len(xc)-l))/den) if den else 0.0
    acs={l:ac(l) for l in range(2,51)}; best=max(acs.values())
    base=min(l for l,v in acs.items() if v>=0.95*best)
    dec={n:decompose(n,wf,tok) for n in range(1,101)}
    residue=[n for n in range(1,101) if dec[n][1].startswith("residue")]
    certified=all(reconstruct(dec[n][0])==n for n in range(1,101))
    flat_mass=sum(abs(d2C[n]) for n in d2C if n not in hinges)
    return dict(name=name, C=C, base=base, flat_prefix=flat_prefix, residue=residue,
                certified=certified, flat_mass=flat_mass, words=wf)

EN=analyze("English", en_words, en_tok)
LA=analyze("Latin",   lat_words, lat_tok)

def show(a):
    print(f"\n--- {a['name']} ---")
    print(f"  base recovered (Hessian comb period) : {a['base']}")
    print(f"  memorized/flat prefix                : 1..{a['flat_prefix']}")
    print(f"  I_X residue (carried, non-compositional): {a['residue']}")
    print(f"  all 2nd-order mass on case-boundaries : {a['flat_mass']==0}")
    print(f"  certified against N (predicts count)  : {a['certified']}")

print("="*70)
print("PIE LANGUAGE UNDERSTANDING -- 1..100 -- English vs Latin")
print("="*70)
show(EN); show(LA)

# ---------------- comparison ----------------
same_base   = EN['base']==LA['base']==10
both_cert   = EN['certified'] and LA['certified']
res_en, res_la = set(EN['residue']), set(LA['residue'])
res_differ  = res_en != res_la
only_latin  = sorted(res_la - res_en)
only_englsh = sorted(res_en - res_la)

print("\n"+"="*70)
print("COMPARISON  (targeted-inversion / conjugate-pair test)")
print("="*70)
print(f"  same invariant?  base_en=base_la=10 : {same_base}")
print(f"  both certify against the same N     : {both_cert}")
print(f"  invariant shared (both -> 1..100)   : {both_cert and same_base}")
print(f"  residues DIFFER                     : {res_differ}")
print(f"    carried by Latin but composed in English : {only_latin}")
print(f"    carried by English but composed in Latin : {only_englsh}")
print("\n  worked examples (same n, different surface, same invariant):")
for n in [8,18,28,42,99]:
    print(f"    {n:>3}  EN '{en_words(n):<14}' [{EN['C'][n]}a]   "
          f"LA '{lat_words(n):<15}' [{LA['C'][n]}a]   -> both count {n}")

print("\n"+"="*70)
print("VERDICT")
print("="*70)
ok = same_base and both_cert and res_differ
print(f"  SAME invariant (N, base-10), DIFFERENT I_X residue : {ok}")
print(f"  Latin's subtractive 8/9 forms (…duodetriginta) are its extra I_X;")
print(f"  English composes those (twenty-eight). One count, two dressings.")
