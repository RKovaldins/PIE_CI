"""Run the durable thought gremlin and its explicitly configured packet bridge."""
import argparse
from pathlib import Path
import sys
import json
from urllib.request import Request, urlopen
from urllib.error import URLError

FIN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(FIN))
from pie_runtime.thought_gremlin.server import serve

def migrate_packets(directory, source_root, parent_manifest, *, authorization):
    """Change only verified implementation pins and the packet protocol marker."""
    import base64
    import os
    import sqlite3
    import time
    from pie_runtime.thought_gremlin.runtime import Gremlin, digest, encoded
    from pie_runtime.thought_gremlin.packets import STATE_SCHEMA
    if (not isinstance(authorization,dict) or authorization.get("source")!="CURRENT_REQUEST"
            or authorization.get("operation")!="migrate-packets"
            or not isinstance(authorization.get("grant_id"),str) or not authorization["grant_id"]):
        raise ValueError("current explicit migrate-packets authorization required")
    parent_bytes=Path(parent_manifest).read_bytes()
    parent=json.loads(parent_bytes)
    if parent.get("schema")!="pie-gremlin-packet-migration-parent-v0.1":
        raise ValueError("frozen packet migration parent manifest required")
    expected={}
    for name,record in parent["parent_sources"].items():
        raw=base64.b64decode(record["bytes_base64"],validate=True)
        if digest(raw)!=record["sha256"]:
            raise ValueError("frozen parent bytes mismatch: "+name)
        expected[name]=record["sha256"]
    if set(expected)!={"runtime.py","field.py","server.py","recovery.py","context.py"}:
        raise ValueError("this migration requires the exact five-module parent")
    modules=FIN/"pie_runtime/thought_gremlin"
    current={name:digest((modules/name).read_bytes()) for name in (*expected,"packets.py")}
    if any(current[name]!=expected[name] for name in ("field.py","recovery.py","context.py")):
        raise ValueError("field and recovery code changes are outside this pin migration")
    directory=Path(directory).resolve()
    # The same OS-held owner lock used by serve proves this directory is stopped,
    # including a process that has not yet bound its HTTP socket.
    lock_file=(directory/"resident.lock").open("a+b")
    try:
        lock_file.seek(0)
        if os.name=="nt":
            import msvcrt
            if lock_file.read(1)==b"":lock_file.write(b"0");lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock_file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        db=sqlite3.connect(directory/"state.sqlite3")
        try:
            row=db.execute("SELECT payload,sha FROM checkpoint WHERE id=1").fetchone()
            if not row or digest(row[0].encode())!=row[1]:
                raise ValueError("checkpoint integrity mismatch")
            payload,old_sha=row
            state=json.loads(payload)
            if (old_sha!=parent["checkpoint_sha256"] or state["implementation"]!=expected
                    or state["identity"]!=parent["identity"] or state["generation"]!=parent["generation"]
                    or state["version"]!=parent["version"] or state["version"]!=Gremlin.VERSION
                    or state["source_root"]!=parent["source_root"]
                    or state["source_root"]!=str(Path(source_root).resolve())):
                raise ValueError("checkpoint is not the exact frozen parent; recover a new parent instead")
            backup=directory/("state-before-packets-"+old_sha[:16]+".sqlite3")
            frozen=backup.with_suffix(".sources.json")
            if backup.exists() or frozen.exists():
                raise ValueError("migration backup already exists; preserve it")
            target=sqlite3.connect(backup)
            try:
                db.backup(target)
                backed=target.execute("SELECT payload,sha FROM checkpoint WHERE id=1").fetchone()
                if backed!=(payload,old_sha):raise ValueError("consistent backup checkpoint mismatch")
            finally:target.close()
            with frozen.open("xb") as output:output.write(parent_bytes)
            preserved={key:encoded(value) for key,value in state.items() if key not in ("implementation","packet_protocol")}
            state["implementation"]=current
            state["packet_protocol"]=STATE_SCHEMA
            if any(encoded(state[key])!=value for key,value in preserved.items()):
                raise ValueError("packet migration changed continuing state")
            body=encoded(state)
            receipt={"passed":True,"operation":"migrate-packets","identity":state["identity"],
                "generation_preserved":state["generation"],"schema_preserved":state["version"],
                "backup":str(backup),"backup_sha256":digest(backup.read_bytes()),
                "frozen_parent":str(frozen),"frozen_parent_sha256":digest(parent_bytes),
                "old_checkpoint_sha256":old_sha,"new_checkpoint_sha256":digest(body.encode()),
                "old_implementation":expected,"new_implementation":current,
                "preserved_hashes":{key:digest(value.encode()) for key,value in preserved.items()},
                "packet_protocol":STATE_SCHEMA,"authorization_role":"CALLER_BOUND_CURRENT_REQUEST",
                "grant_id":authorization["grant_id"]}
            db.execute("UPDATE checkpoint SET payload=?,sha=? WHERE id=1",(body,digest(body.encode())))
            db.execute("INSERT INTO events(at,kind,payload) VALUES(?,?,?)",(time.time(),"explicit_packet_pin_migration",encoded(receipt)))
            db.commit()
            return receipt
        finally:db.close()
    finally:lock_file.close()

def migrate_habitat(directory, source_root, parent_spec):
    """Explicit schema 2 -> current migration; caller must stop the owned resident."""
    import sqlite3
    from pie_runtime.thought_gremlin.runtime import Gremlin, digest, encoded
    directory=Path(directory).resolve()
    expected=json.loads(Path(parent_spec).read_text(encoding="utf-8"))["parent_implementation"]
    modules=FIN/"pie_runtime/thought_gremlin"
    current={name:digest((modules/name).read_bytes()) for name in ("runtime.py","field.py","server.py","recovery.py","context.py")}
    if current["field.py"]!=expected["field.py"]:
        raise ValueError("field-equation change is not admitted by this migration")
    db=sqlite3.connect(directory/"state.sqlite3")
    try:
        payload,old_sha=db.execute("SELECT payload,sha FROM checkpoint WHERE id=1").fetchone()
        if digest(payload.encode())!=old_sha: raise ValueError("parent checkpoint integrity mismatch")
        state=json.loads(payload)
        if state["version"]!=2 or state["implementation"]!=expected:
            raise ValueError("schema/implementation is not the frozen parent")
        if state["source_root"]!=str(Path(source_root).resolve()): raise ValueError("source root mismatch")
        backup=directory/("state-schema2-before-habitat-"+old_sha[:12]+".sqlite3")
        if backup.exists(): raise ValueError("migration backup exists; preserve it")
        target=sqlite3.connect(backup)
        try: db.backup(target)
        finally: target.close()
        preserved={k:encoded(state[k]) for k in ("identity","field","tasks","observations","history","feedback","last_selection")}
        state.update(version=Gremlin.VERSION,implementation=current,habitat=None,recovery=None)
        for key,value in preserved.items(): assert encoded(state[key])==value
        body=encoded(state)
        receipt={"from_schema":2,"to_schema":Gremlin.VERSION,"backup":str(backup),
                 "old_checkpoint_sha256":old_sha,"new_checkpoint_sha256":digest(body.encode()),
                 "preserved":list(preserved),"identity":state["identity"],
                 "old_implementation":expected,"new_implementation":current,"field_unchanged":True}
        db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?,?)",(body,digest(body.encode())))
        import time
        db.execute("INSERT INTO events(at,kind,payload) VALUES(?,?,?)",(time.time(),"explicit_habitat_migration",encoded(receipt)))
        db.commit()
        return receipt
    finally: db.close()

def migrate_recovery(directory, source_root, parent_manifest):
    """Schema 3 -> 4, preserving the body and any legacy in-flight action.

    New hypotheses start empty. Old oracle returns are not training evidence.
    This function requires the resident to be stopped; CLI checks its port.
    """
    import sqlite3
    import time
    import base64
    from pie_runtime.thought_gremlin.runtime import Gremlin, digest, encoded
    from pie_runtime.thought_gremlin.recovery import InteractionRecovery
    directory=Path(directory).resolve()
    records=json.loads(Path(parent_manifest).read_text(encoding="utf-8"))
    expected={Path(r["path"]).name:r["sha256"] for r in records
              if Path(r["path"]).name in ("runtime.py","field.py","server.py")}
    if set(expected)!={"runtime.py","field.py","server.py"}:
        raise ValueError("complete frozen schema-3 parent required")
    modules=FIN/"pie_runtime/thought_gremlin"
    current={name:digest((modules/name).read_bytes()) for name in ("runtime.py","field.py","server.py","recovery.py","context.py")}
    if current["field.py"]!=expected["field.py"]:
        raise ValueError("field-equation change is not admitted")
    db=sqlite3.connect(directory/"state.sqlite3")
    try:
        payload,old_sha=db.execute("SELECT payload,sha FROM checkpoint WHERE id=1").fetchone()
        if digest(payload.encode())!=old_sha: raise ValueError("checkpoint integrity mismatch")
        state=json.loads(payload)
        if state["version"]!=3 or state["implementation"]!=expected:
            raise ValueError("state is not the bound schema-3 parent")
        if state["source_root"]!=str(Path(source_root).resolve()): raise ValueError("source root mismatch")
        backup=directory/("state-schema3-before-interaction-recovery-"+old_sha[:12]+".sqlite3")
        if backup.exists(): raise ValueError("migration backup exists; preserve it")
        target=sqlite3.connect(backup)
        try: db.backup(target)
        finally: target.close()
        preserved={k:encoded(v) for k,v in state.items() if k not in ("version","implementation")}
        state.update(version=Gremlin.VERSION,implementation=current,
                     recovery=InteractionRecovery().state() if state.get("habitat") else None)
        for key,value in preserved.items():
            if encoded(state[key])!=value: raise ValueError("migration changed preserved "+key)
        body=encoded(state)
        receipt={"from_schema":3,"to_schema":Gremlin.VERSION,"backup":str(backup),
                 "old_checkpoint_sha256":old_sha,"new_checkpoint_sha256":digest(body.encode()),
                 "identity":state["identity"],"preserved":list(preserved),
                 "preserved_hashes":{k:digest(v.encode()) for k,v in preserved.items()},
                 "old_implementation":expected,"new_implementation":current,"field_unchanged":True,
                 "learner_initial_samples":0,"legacy_returns_admitted_as_learning":False}
        db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?,?)",(body,digest(body.encode())))
        db.execute("INSERT INTO events(at,kind,payload) VALUES(?,?,?)",(time.time(),"explicit_interaction_recovery_migration",encoded(receipt)))
        db.commit()
        return receipt
    finally: db.close()


def verify_recovery():
    import io
    import unittest
    stream=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(FIN/"tests"),pattern="test_gremlin_interaction_recovery.py")
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    module=sys.modules["test_gremlin_interaction_recovery"]
    return {"passed":result.wasSuccessful(),"tests_run":result.testsRun,"failures":len(result.failures),
            "errors":len(result.errors),"log":stream.getvalue(),
            "held_out_prediction":getattr(module.RecoveryControls,"prediction_result",None),
            "habitat_prediction":getattr(module.RuntimeRecoveryControls,"habitat_prediction_result",None),
            "closed_loop":getattr(module.RuntimeRecoveryControls,"closed_loop_result",None),
            "native_transport_witness":getattr(module.RecoveryControls,"native_witness",None)}


def migrate_context(directory,source_root,build_source):
    """Explicit schema4 ->5; retain all original state and rejoin measured contexts."""
    import sqlite3
    import time
    import base64
    from pie_runtime.thought_gremlin.runtime import Gremlin,digest,encoded
    from pie_runtime.thought_gremlin.context import ContextRecovery
    build=json.loads(Path(build_source).read_text(encoding="utf-8"))
    parents=build["parent_sources"]
    expected={name:parents[name]["sha256"] for name in ("runtime.py","field.py","server.py","recovery.py")}
    for name,record in parents.items():
        if not record.get("sha256") or not record.get("bytes_base64"):
            raise ValueError("frozen source parent missing: "+name)
        if digest(base64.b64decode(record["bytes_base64"],validate=True))!=record["sha256"]:
            raise ValueError("frozen parent byte binding mismatch: "+name)
    modules=FIN/"pie_runtime/thought_gremlin"
    current={name:digest((modules/name).read_bytes()) for name in ("runtime.py","field.py","server.py","recovery.py","context.py")}
    if any(current[n]!=expected[n] for n in ("field.py","recovery.py")):
        raise ValueError("original field/learner source change not admitted")
    directory=Path(directory).resolve()
    db=sqlite3.connect(directory/"state.sqlite3")
    try:
        payload,old_sha=db.execute("SELECT payload,sha FROM checkpoint WHERE id=1").fetchone()
        if digest(payload.encode())!=old_sha:raise ValueError("checkpoint integrity mismatch")
        state=json.loads(payload)
        if state["version"]!=4 or state["implementation"]!=expected:
            raise ValueError("checkpoint is not the bound schema4 parent")
        if state["source_root"]!=str(Path(source_root).resolve()):raise ValueError("source root mismatch")
        successor=ContextRecovery.from_legacy(state["recovery"]).state() if state.get("recovery") else None
        backup=directory/("state-schema4-before-context-"+old_sha[:12]+".sqlite3")
        if backup.exists():raise ValueError("migration backup exists; preserve it")
        target=sqlite3.connect(backup)
        try:db.backup(target)
        finally:target.close()
        preserved={k:encoded(v) for k,v in state.items() if k not in ("version","implementation","recovery")}
        state.update(version=Gremlin.VERSION,implementation=current,recovery=successor)
        for key,value in preserved.items():
            if encoded(state[key])!=value:raise ValueError("migration changed "+key)
        body=encoded(state)
        receipt={"from_schema":4,"to_schema":Gremlin.VERSION,"backup":str(backup),"identity":state["identity"],
            "old_checkpoint_sha256":old_sha,"new_checkpoint_sha256":digest(body.encode()),
            "old_implementation":expected,"new_implementation":current,
            "preserved_hashes":{k:digest(v.encode()) for k,v in preserved.items()},
            "recovery_import":successor["import_record"] if successor else None,
            "field_equation_unchanged":True,"oracle_observations_imported":False}
        db.execute("UPDATE checkpoint SET payload=?,sha=? WHERE id=1",(body,digest(body.encode())))
        db.execute("INSERT INTO events(at,kind,payload) VALUES(?,?,?)",(time.time(),"explicit_context_recovery_migration",encoded(receipt)))
        db.commit()
        return receipt
    finally:db.close()


def verify_context():
    import io
    import unittest
    stream=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(FIN/"tests"),pattern="test_gremlin_context_recovery.py")
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    module=sys.modules["test_gremlin_context_recovery"]
    return {"passed":result.wasSuccessful(),"tests_run":result.testsRun,"failures":len(result.failures),
        "errors":len(result.errors),"log":stream.getvalue(),
        "sequence_control":getattr(module.ContextControls,"sequence_result",None),
        "incident_control":getattr(module,"INCIDENT_RESULT",None)}

def verify_habitat():
    """Repeatable behavioral controls plus the existing source/field suite."""
    import io
    import sqlite3
    import tempfile
    import unittest
    import numpy as np
    from pie_runtime.thought_gremlin.runtime import Gremlin, Habitat, digest, encoded
    class HabitatControls(unittest.TestCase):
        def test_storage_accounting_and_actuator_costs(self):
            h=Habitat(); e,w=h.energy,h.water
            for action in h.ACTIONS:
                h.active=action; h.advance(3)
            self.assertAlmostEqual(h.energy,e+h.energy_harvested-h.energy_used-h.energy_spilled,places=8)
            self.assertAlmostEqual(h.water,w+h.water_pumped-h.water_lost-h.water_spilled,places=8)
            self.assertGreater(h.energy_used,10)
            self.assertGreater(h.water_pumped,0)
        def test_empty_battery_limits_actuation(self):
            h=Habitat(); h.energy=0; h.active="heat"; h.advance(.1)
            self.assertGreaterEqual(h.energy,0)
            self.assertLess(h.power_fraction,.1)
        def test_prediction_and_intervention_residue(self):
            h=Habitat(); h.begin([0,0,0,1,0,0],0); h.advance(3)
            r,_=h.finish(3)
            self.assertLess(max(map(abs,r["prediction_residual"])),1e-9)
            h.begin([0,1,0,0,0,0],3); h.disturb("cold"); h.advance(3)
            r,_=h.finish(6)
            self.assertGreater(abs(r["prediction_residual"][1]),.1)
        def test_selection_is_actual_field_argmax(self):
            h=Habitat(); h.begin([.1,-1,.2,.15,2,.3],12)
            self.assertEqual(h.active,"repair")
            self.assertEqual(h.pending["channel"],4)
        def test_feedback_changes_field_learning_and_choices(self):
            with tempfile.TemporaryDirectory() as tmp:
                a=Gremlin(Path(tmp)/"a",tmp); b=Gremlin(Path(tmp)/"b",tmp)
                try:
                    a.habitat_command("start"); b.habitat_command("start")
                    # Retain the original field-selector control independently
                    # of the new learner's initial coverage policy.
                    a.recovery=b.recovery=None
                    b.habitat.feedback_enabled=False
                    for _ in range(600): a.tick(.05); b.tick(.05)
                    self.assertGreater(float(np.max(np.abs(a.field.y[3]-b.field.y[3]))),1e-8)
                    self.assertNotEqual([r["action"] for r in a.habitat.returns],[r["action"] for r in b.habitat.returns])
                    self.assertGreater(len(a.habitat.returns),8)
                finally: a.close(); b.close()
        def test_world_and_pending_prediction_survive_restart(self):
            with tempfile.TemporaryDirectory() as tmp:
                a=Gremlin(Path(tmp)/"resident",tmp)
                a.habitat_command("start"); a.tick(2.3)
                before=a.snapshot(); a.close()
                a=Gremlin(Path(tmp)/"resident",tmp)
                try:
                    self.assertEqual(before["identity"],a.identity)
                    self.assertEqual(before["field"],a.field.state())
                    self.assertEqual(before["habitat"],a.habitat.view())
                    a.tick(.8)
                    self.assertEqual(len(a.habitat.returns),1)
                finally:a.close()
        def test_pause_and_invalid_intervention(self):
            with tempfile.TemporaryDirectory() as tmp:
                a=Gremlin(Path(tmp)/"resident",tmp)
                try:
                    a.habitat_command("start"); before=a.habitat.state()
                    with self.assertRaises(ValueError): a.habitat_command("delete_everything")
                    self.assertEqual(before,a.habitat.state())
                    a.habitat_command("pause"); a.tick(1)
                    self.assertEqual(a.habitat.t,0)
                    self.assertGreater(a.field.t,0)
                finally:a.close()
        def test_explicit_migration_preserves_parent_and_backup(self):
            with tempfile.TemporaryDirectory() as tmp:
                directory=Path(tmp)/"resident"; a=Gremlin(directory,tmp); a.tick(.3); a.close()
                db=sqlite3.connect(directory/"state.sqlite3")
                body=db.execute("SELECT payload FROM checkpoint WHERE id=1").fetchone()[0]
                state=json.loads(body); preserved=encoded(state["field"])
                state["version"]=2; state.pop("habitat")
                parent=dict(state["implementation"]); parent["runtime.py"]="a"*64; parent["server.py"]="b"*64
                state["implementation"]=parent; body=encoded(state)
                db.execute("UPDATE checkpoint SET payload=?,sha=? WHERE id=1",(body,digest(body.encode()))); db.commit(); db.close()
                spec=Path(tmp)/"parent.json"; spec.write_text(json.dumps({"parent_implementation":parent}))
                receipt=migrate_habitat(directory,tmp,spec)
                self.assertTrue(Path(receipt["backup"]).exists())
                a=Gremlin(directory,tmp)
                try:self.assertEqual(preserved,encoded(a.field.state()))
                finally:a.close()
    stream=io.StringIO(); suite=unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(HabitatControls))
    suite.addTests(unittest.defaultTestLoader.discover(str(FIN/"tests"),pattern="test_thought_gremlin.py"))
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    return {"passed":result.wasSuccessful(),"tests_run":result.testsRun,"failures":len(result.failures),
            "errors":len(result.errors),"log":stream.getvalue()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",nargs="?",choices=("run","status","stop","checkpoint","submit","pressure","observe","habitat","test-habitat","migrate-habitat","test-recovery","migrate-recovery","test-context","migrate-context","migrate-packets","packet-status","packet-generate","packet-continue"),default="run")
    parser.add_argument("--directory",type=Path,default=FIN.parent/"runs"/"thought_gremlin_v0_1")
    parser.add_argument("--source-root",type=Path,default=FIN.parents[1])
    parser.add_argument("--port",type=int,default=28741)
    parser.add_argument("--request-file",type=Path,help="Typed JSON request for submit/pressure/observe")
    parser.add_argument("--parent-spec",type=Path,help="Frozen parent specification for explicit habitat migration")
    parser.add_argument("--parent-manifest",type=Path,help="Frozen schema-3 implementation manifest for interaction-recovery migration")
    parser.add_argument("--report-file",type=Path,help="Save the actual test/migration return")
    parser.add_argument("--build-source",type=Path,help="Source-bound context build with frozen parent and appended evidence")
    parser.add_argument("--packet-worker-url",default="http://127.0.0.1:27632/packet-worker")
    parser.add_argument("--packet-worker-token-file",type=Path,help="Explicit capability file for the already owned backend")
    parser.add_argument("--migration-authorized",action="store_true",help="Current request authorizes this explicit pin migration")
    parser.add_argument("--request-id",help="Current migration request/grant identity")
    args=parser.parse_args()
    if args.command in ("test-habitat","migrate-habitat","test-recovery","migrate-recovery","test-context","migrate-context","migrate-packets"):
        if args.command=="test-habitat": value=verify_habitat()
        elif args.command=="test-recovery": value=verify_recovery()
        elif args.command=="test-context":value=verify_context()
        else:
            if args.command=="migrate-habitat" and not args.parent_spec: parser.error("migration requires --parent-spec")
            if args.command=="migrate-recovery" and not args.parent_manifest: parser.error("migration requires --parent-manifest")
            if args.command=="migrate-context" and not args.build_source:parser.error("migration requires --build-source")
            if args.command=="migrate-packets" and (not args.parent_manifest or not args.migration_authorized or not args.request_id):
                parser.error("migration requires --parent-manifest, --migration-authorized and current --request-id")
            try: urlopen(f"http://127.0.0.1:{args.port}/health",timeout=1)
            except URLError: pass
            else: parser.error("stop the owned resident before migration")
            if args.command=="migrate-packets":value=migrate_packets(args.directory,args.source_root,args.parent_manifest,
                authorization={"source":"CURRENT_REQUEST","operation":"migrate-packets","grant_id":args.request_id})
            elif args.command=="migrate-context":value=migrate_context(args.directory,args.source_root,args.build_source)
            else:value=migrate_habitat(args.directory,args.source_root,args.parent_spec) if args.command=="migrate-habitat" else migrate_recovery(args.directory,args.source_root,args.parent_manifest)
        if args.build_source:
            carrier=json.loads(args.build_source.read_text(encoding="utf-8"))
            carrier["evidence"][args.command]=value
            args.build_source.write_text(json.dumps(carrier,indent=2)+"\n",encoding="utf-8")
        if args.report_file:
            args.report_file.parent.mkdir(parents=True,exist_ok=True)
            args.report_file.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(value,indent=2))
        if value.get("passed") is False: raise SystemExit(1)
        return
    if args.command=="run":
        serve(args.directory,args.source_root,args.port,packet_bridge_url=args.packet_worker_url,
              packet_bridge_token_file=args.packet_worker_token_file)
        return
    path={"status":"state","submit":"task","observe":"observation","habitat":"habitat/command",
          "packet-status":"packets","packet-generate":"packets/generate","packet-continue":"packets/continue"}.get(args.command,args.command)
    headers={}
    data=None
    if args.command!="status":
        if args.command in ("submit","pressure","observe","habitat","packet-generate","packet-continue") and not args.request_file:
            parser.error("this command requires --request-file")
        value=json.loads(args.request_file.read_text(encoding="utf-8-sig")) if args.request_file else {}
        data=None if args.command=="packet-status" else json.dumps(value).encode()
        headers={"Content-Type":"application/json","Authorization":"Bearer "+(args.directory/"access_token.txt").read_text().strip()}
    request=Request(f"http://127.0.0.1:{args.port}/{path}",data=data,headers=headers)
    with urlopen(request,timeout=10) as response:
        print(json.dumps(json.load(response),indent=2))

if __name__=="__main__":
    main()
