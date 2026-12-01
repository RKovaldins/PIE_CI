# PIE development sidecar v0.1

This launcher keeps the trained `Q_sys` and `Q_dom` adapters resident beside
the existing PIE v1 question/tool pipeline. It does not start Factorio and it
does not grant either Qwen evidence, grading, or world-write authority.

```text
question + bounded declared context
  -> PIE v1 demand translation
  -> FailureReintegrate action class
  -> obstruction/demand signature
  -> hex-dec lemma cache
       hit: return the certified route; do not regenerate faces or reopen proof
       miss: actuate one seated tool route
             -> Q_sys x Q_dom on one stable development cell
             -> deterministic warden
             -> admit the successful route lemma
  -> compact packet
```

Commands, from `Fin/`:

```powershell
python tools\run_pie_development_assistant_v0_1.py start
python tools\run_pie_development_assistant_v0_1.py status
python tools\run_pie_development_assistant_v0_1.py query --text "question"
python tools\run_pie_development_assistant_v0_1.py stop
```

`query` executes only the tool route derived by PIE for that question. Add
`--route-only` to inspect the route without executing its downstream tool.

The cache is deliberately narrow. It certifies that an obstruction/demand
class maps to a successfully actuated PIE tool route. It does **not** certify a
code change, runtime, or Factorio world. A change to any recorded authority or
tool script hash invalidates the lemma automatically.

Each admitted lemma is stored as exact twin artifacts under
`runs/pie_development_assistant_v0_1/lemma-cache/`:

- `<sha256>.dec.json`: canonical decoded certificate;
- `<sha256>.hex`: hexadecimal encoding of those exact bytes;
- `index.json`: obstruction/demand signature to certificate hash.

PRECOL11 is not used as a semantic lemma format. Its older exact-state dump is
only precedent for hash-verified recovery; a PRECOL11 recovery PASS does not
certify the contents as a development theorem.

The HTTP surface is local-only (`127.0.0.1:27631`): `GET /status` and
`POST /query`. Full Qwen decodes and residue are written as one file per
transaction under `runs/pie_development_assistant_v0_1/transactions/`; the
returned packet omits token arrays and failed raw decodes.
