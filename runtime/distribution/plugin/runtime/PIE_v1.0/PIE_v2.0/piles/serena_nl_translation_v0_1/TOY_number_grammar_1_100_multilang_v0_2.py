"""
Multi-language toy for DAG_SPEC_serena_nl_from_number_primitives.
Domain 1..100 in: English, Latin, French, German, Spanish, Latvian.

Claim under test: ALL languages certify against the SAME invariant (N, the count
= gamma*), while their base structure, composition order, and I_X residue DIFFER.
PIE reads each surface, parses it back to the count (targeted inversion), and
reports base (Hessian comb period), composition order, and residue.
"""
import sys, re
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

def toks(s): return [t for t in re.split(r"[ -]", s) if t]

# ================= ENGLISH =================
en_u="one two three four five six seven eight nine".split()
en_t="ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
en_x="twenty thirty forty fifty sixty seventy eighty ninety".split()
def en_gen(n):
    if n==100: return "one hundred"
    if n<10: return en_u[n-1]
    if n<20: return en_t[n-10]
    a,b=divmod(n,10)
    return en_x[a-2] if b==0 else en_x[a-2]+"-"+en_u[b-1]
en_v={w:i+1 for i,w in enumerate(en_u)}; en_v.update({w:10+i for i,w in enumerate(en_t)})
en_v.update({w:20+10*i for i,w in enumerate(en_x)}); en_v["hundred"]=100
def en_parse(ms):
    v=0
    for m in ms: v=(v or 1)*100 if en_v[m]==100 else v+en_v[m]
    return v

# ================= LATIN =================
la_u="unus duo tres quattuor quinque sex septem octo novem".split()
la_te={10:"decem",11:"undecim",12:"duodecim",13:"tredecim",14:"quattuordecim",15:"quindecim",16:"sedecim",17:"septendecim"}
la_x={2:"viginti",3:"triginta",4:"quadraginta",5:"quinquaginta",6:"sexaginta",7:"septuaginta",8:"octoginta",9:"nonaginta"}
def la_gen(n):
    if n==100: return "centum"
    if n<=9: return la_u[n-1]
    if n in la_te: return la_te[n]
    a,b=divmod(n,10)
    if b in (8,9): return ("duode" if b==8 else "unde")+(la_x[a+1] if a+1 in la_x else "centum")
    if b==0: return la_x[a]
    return la_x[a]+" "+la_u[b-1]
la_v={w:i+1 for i,w in enumerate(la_u)}
for k,w in la_te.items(): la_v[w]=k
for a,w in la_x.items(): la_v[w]=a*10
la_v["centum"]=100
for n in range(18,100):
    a,b=divmod(n,10)
    if b in (8,9): la_v[la_gen(n)]=n
def la_parse(ms):
    v=0
    for m in ms: v=(v or 1)*100 if la_v[m]==100 else v+la_v[m]
    return v

# ================= FRENCH (vigesimal) =================
fr_u="un deux trois quatre cinq six sept huit neuf".split()
fr_te={10:"dix",11:"onze",12:"douze",13:"treize",14:"quatorze",15:"quinze",16:"seize"}
fr_x={2:"vingt",3:"trente",4:"quarante",5:"cinquante",6:"soixante"}
def fr_gen(n):
    if n==100: return "cent"
    if n<=9: return fr_u[n-1]
    if n in fr_te: return fr_te[n]
    if 17<=n<=19: return "dix-"+fr_u[n-11]
    if n<=69:
        a,b=divmod(n,10); base=fr_x[a]
        if b==0: return base
        if b==1: return base+"-et-un"
        return base+"-"+fr_u[b-1]
    if 70<=n<=79:
        r=n-60
        return "soixante-et-onze" if r==11 else "soixante-"+fr_gen(r)
    if 80<=n<=89:
        b=n-80
        return "quatre-vingts" if b==0 else "quatre-vingt-"+fr_u[b-1]
    return "quatre-vingt-"+fr_gen(n-80)   # 90-99 -> quatre-vingt-(dix..dix-neuf)
fr_v={w:i+1 for i,w in enumerate(fr_u)}
for k,w in fr_te.items(): fr_v[w]=k
for a,w in fr_x.items(): fr_v[w]=a*10
fr_v["cent"]=100; fr_v["et"]=0; fr_v["vingts"]=20   # plural form in 'quatre-vingts' (80)
def fr_parse(ms):
    v=0; i=0
    while i<len(ms):
        x=fr_v[ms[i]]
        if x==4 and i+1<len(ms) and fr_v[ms[i+1]]==20: v+=80; i+=2
        elif x==100: v=(v or 1)*100; i+=1
        else: v+=x; i+=1
    return v

# ================= GERMAN (units-first, fused) =================
de_u="ein zwei drei vier fünf sechs sieben acht neun".split()
de_te={10:"zehn",11:"elf",12:"zwölf",13:"dreizehn",14:"vierzehn",15:"fünfzehn",16:"sechzehn",17:"siebzehn",18:"achtzehn",19:"neunzehn"}
de_x={2:"zwanzig",3:"dreißig",4:"vierzig",5:"fünfzig",6:"sechzig",7:"siebzig",8:"achtzig",9:"neunzig"}
def de_gen(n):
    if n==100: return "hundert"
    if n==1: return "eins"
    if n<10: return de_u[n-1]
    if n in de_te: return de_te[n]
    a,b=divmod(n,10)
    if b==0: return de_x[a]
    return de_u[b-1]+"und"+de_x[a]        # ein-und-zwanzig
# morpheme segmenter (German fuses; the cut must go sub-word)
de_v={"und":0,"eins":1,"hundert":100}
for i,w in enumerate(de_u): de_v[w]=i+1
for k,w in de_te.items(): de_v[w]=k
for a,w in de_x.items(): de_v[w]=a*10
de_keys=sorted(de_v, key=len, reverse=True)
def de_seg(s):
    out=[]; i=0
    while i<len(s):
        for k in de_keys:
            if s.startswith(k,i): out.append(k); i+=len(k); break
        else: i+=1
    return out
def de_parse(ms): return sum(de_v[m] for m in ms) if 100 not in [de_v[m] for m in ms] else 100

# ================= SPANISH (fused 20s) =================
es_u="uno dos tres cuatro cinco seis siete ocho nueve".split()
es_te={10:"diez",11:"once",12:"doce",13:"trece",14:"catorce",15:"quince",16:"dieciséis",17:"diecisiete",18:"dieciocho",19:"diecinueve"}
es_x={2:"veinte",3:"treinta",4:"cuarenta",5:"cincuenta",6:"sesenta",7:"setenta",8:"ochenta",9:"noventa"}
es_veinti=["veintiuno","veintidós","veintitrés","veinticuatro","veinticinco","veintiséis","veintisiete","veintiocho","veintinueve"]
def es_gen(n):
    if n==100: return "cien"
    if n<=9: return es_u[n-1]
    if n in es_te: return es_te[n]
    a,b=divmod(n,10)
    if a==2: return "veinte" if b==0 else es_veinti[b-1]
    if b==0: return es_x[a]
    return es_x[a]+" y "+es_u[b-1]
es_v={w:i+1 for i,w in enumerate(es_u)}
for k,w in es_te.items(): es_v[w]=k
for a,w in es_x.items(): es_v[w]=a*10
for i,w in enumerate(es_veinti): es_v[w]=21+i
es_v["cien"]=100; es_v["y"]=0
def es_parse(ms):
    v=0
    for m in ms: v=(v or 1)*100 if es_v[m]==100 else v+es_v[m]
    return v

# ================= LATVIAN (transparent) =================
lv_u="viens divi trīs četri pieci seši septiņi astoņi deviņi".split()
lv_stem=["vien","div","trīs","četr","piec","seš","septiņ","astoņ","deviņ"]
def lv_gen(n):
    if n==100: return "simts"
    if n<=9: return lv_u[n-1]
    if n==10: return "desmit"
    if n<20: return lv_stem[n-11]+"padsmit"
    a,b=divmod(n,10)
    tens=lv_stem[a-1]+"desmit"
    return tens if b==0 else tens+" "+lv_u[b-1]
lv_v={w:i+1 for i,w in enumerate(lv_u)}
lv_v["desmit"]=10; lv_v["simts"]=100
for n in range(11,20): lv_v[lv_gen(n)]=n
for a in range(2,10): lv_v[lv_stem[a-1]+"desmit"]=a*10
def lv_parse(ms):
    v=0
    for m in ms: v=(v or 1)*100 if lv_v[m]==100 else v+lv_v[m]
    return v

LANGS=[("English",en_gen,toks,en_parse,en_v,"tens-first"),
       ("Latin",  la_gen,toks,la_parse,la_v,"tens-first (+subtractive 8/9)"),
       ("French", fr_gen,toks,fr_parse,fr_v,"tens-first (vigesimal 70/80/90)"),
       ("German", de_gen,de_seg,de_parse,de_v,"UNITS-first (fused)"),
       ("Spanish",es_gen,toks,es_parse,es_v,"tens-first (fused 20s)"),
       ("Latvian",lv_gen,toks,lv_parse,lv_v,"tens-first (transparent x10 / +10)")]

def hessian_base(C):
    dC={n:C[n+1]-C[n] for n in range(1,100)}
    d2={n:dC[n]-dC[n-1] for n in range(2,100)}
    xs=[d2.get(n,0) for n in range(2,100)]; mu=sum(xs)/len(xs); xc=[x-mu for x in xs]
    den=sum(x*x for x in xc)
    if den==0: return None
    ac=lambda l: sum(xc[i]*xc[i+l] for i in range(len(xc)-l))/den
    acs={l:ac(l) for l in range(2,51)}; best=max(acs.values())
    return min(l for l,v in acs.items() if v>=0.95*best)

def analyze(name,gen,seg,parse,val,order):
    C={n:len([m for m in seg(gen(n)) if val.get(m,1)!=0]) for n in range(1,101)}  # value-bearing pieces
    residue=[]
    for n in range(11,100):
        ms=[m for m in seg(gen(n)) if val.get(m,1)!=0]
        if len(ms)==1 and val[ms[0]] not in (20,30,40,50,60,70,80,90,100):
            residue.append(n)
    mism=[n for n in range(1,101) if parse(seg(gen(n)))!=n]
    return dict(name=name,base=hessian_base(C),residue=residue,cert=(not mism),mism=mism,order=order,C=C)

R=[analyze(*L) for L in LANGS]

print("="*76)
print("PIE LANGUAGE UNDERSTANDING  --  1..100  --  six languages")
print("="*76)
print(f"{'language':<9} {'base':>4}  {'cert':>4}  {'order':<34} residue(|.|)")
for a in R:
    print(f"{a['name']:<9} {str(a['base']):>4}  {str(a['cert']):>4}  {a['order']:<34} {len(a['residue'])}")

print("\ncertification (each surface parsed back to its count):")
for a in R:
    print(f"  {a['name']:<9}: certified={a['cert']}  mismatches={a['mism'][:6]}")

print("\nI_X residue per language (memorized, non-compositional):")
for a in R:
    print(f"  {a['name']:<9}: {a['residue']}")

# shared invariant + differing residue
allcert=all(a['cert'] for a in R)
bases={a['name']:a['base'] for a in R}
ressets={a['name']:set(a['residue']) for a in R}
distinct=len({frozenset(s) for s in ressets.values()})
print("\n"+"="*76); print("VERDICT"); print("="*76)
print(f"  every language certifies against the SAME N (1..100): {allcert}")
print(f"  bases recovered: {bases}")
print(f"  distinct residue-sets among {len(R)} languages: {distinct}")
print("  worked example -- 99, one invariant, six dressings:")
for a in R:
    g=dict(zip([x[0] for x in LANGS],[x[1] for x in LANGS]))[a['name']]
    print(f"    {a['name']:<9} '{g(99)}'  -> 99")
print(f"\n  SAME invariant, DIFFERENT grammar (base/order/residue): {allcert and distinct>1}")
