"""Run with python3 -B /path/to/probes.py from strategist root. No live services."""
from pathlib import Path
import sys, tempfile, contextlib, io, json
from datetime import timedelta
sys.path.insert(0,str(Path.cwd()))
from review.test_registry import Registry, START, END
from review.test_outcomes import Outcomes
from review.test_scenario import Scenario
from review.test_market import option, market, path
from examples.improvement import compare, fixtures, propose, warnings
from review.test_finance import run,at
import strategist

@contextlib.contextmanager
def fresh(cls=Registry):
    r=cls()
    try:
        r.setUp()
        yield r
    finally:
        r.doCleanups()

def emit(tag, **kw):
    print(tag, json.dumps(kw,ensure_ascii=False,sort_keys=True))

with tempfile.TemporaryDirectory() as t:
    home=Path(t)/"test"
    with contextlib.redirect_stdout(io.StringIO()):
        strategist.initialize(home)
    (home/"config.yaml").write_text("edited")
    (home/strategist.MARKER).write_text("{}")
    s=strategist.profile_status(home)
    emit("A01",complete=s["complete"],baseline_known=s["baseline_known"],config=s["files"]["config.yaml"])
with fresh(Outcomes) as r:
    other=r.create()
    n=r.call(op="record",if_version=1,case_id=r.case,save_local=True,kind="observation",source="demo",mechanism="demo",body="synthetic",share_until=r.at(1))
    def size():
        return len(r.call(op="recall",case_id=other,mechanisms=["demo"])["notes"])
    early=size()
    r.now+=timedelta(days=2)
    expired=size()
    r.now-=timedelta(days=1,hours=12)
    emit("A02",before=early,expired=expired,after_rollback=size())
with fresh(Outcomes) as r:
    other=r.create()
    r.now+=timedelta(days=1)
    n=r.call(op="record",case_id=r.case,if_version=1,kind="observation",mechanism="price",body="ten",source="manual",save_local=True)
    r.now-=timedelta(hours=12)
    r.call(op="revise",case_id=r.case,if_version=2,note_id=n["note_id"],kind="observation",mechanism="price",body="twenty",source="manual",save_local=True)
    emit("A03",original_time=n["recorded"],visible=[x["body"] for x in r.call(op="view",case_id=r.case)["notes"]])
with fresh(Outcomes) as r:
    r.freeze()
    r.now+=timedelta(days=1)
    r.act()
    r.forecast("resolve",event="buyer",if_revision=1,source="register",occurred=True,at=r.at())
    previous=r.forecast("report")
    r.now+=timedelta(days=1)
    r.act(chosen="other",actual="other",if_revision=2,correction="changed",at=r.at(-1))
    emit("A04",before=previous["eligible"],after=r.forecast("report")["eligible"],state=r.forecast("status",event="buyer")["state"])
with fresh(Outcomes) as r:
    r.freeze()
    r.now+=timedelta(days=1)
    r.act()
    r.forecast("resolve",event="buyer",if_revision=1,source="register",occurred=True,at=r.at())
    r.now+=timedelta(days=1)
    r.forecast("withdraw",event="buyer",if_revision=2,reason="withdrawn")
    s=r.forecast("status",event="buyer")
    emit("A05",state=s["state"],occurred=s["occurred"],historical_eligible=r.forecast("report",known_at=r.at(-1))["eligible"])
with fresh(Scenario) as r:
    r.plan.update(objective="retention",options=dict(hold=option(capacity=100,orders=[10]*4),cut=option(capacity=0,orders=[99]*4,wait=False)))
    r.prepare()
    report=r.send("run",if_turn=0)
    row=report["paths"]["control"]["cut"]
    emit("A06",choices=report["comparison"]["choices"],retained=row["retained"],delivered=sum(t["allocated"]["p0"] for t in row["turns"]),lost=sum(t["lost"]["p0"] for t in row["turns"]))
with fresh(Scenario) as r:
    result=[]
    for sellers in (0,100):
        r.plan["worlds"]["control"]["platform"]=dict(sellers=sellers,orders=100,capacity=10,fixed=False)
        r.prepare()
        report=r.send("run",if_turn=0)
        row=report["paths"]["control"]["cut"]
        result.append([row["platform"][-1]["backlog"],row["payoff"],report["comparison"]["choices"]])
    emit("A07",backlog_payoff_choice=result)
row=path(market(stock=5,actors={},events=[dict(turn=2,returns=5)]),option(orders=[5,5]),2)
emit("A08",stock=5,returns=5,deliveries=sum(t["delivered"] for t in row["turns"]),contribution=row["contribution"])
with fresh() as r:
    r.grant("feed")
    item=dict(action="check",available=True,source="port",origin="notice",stage="settlement",occurred=END,published=START,known=START,value=1)
    emit("A09",now=START,occurred=END,result=r.send(**item)["result"])
with fresh() as r:
    r.grant("feed")
    item=dict(action="check",available=True,source="port",origin="notice",stage="implementation",occurred=START,published=START,known=START,value=1)
    r.send(**item)
    second=r.send(**dict(item,value=2))
    state=r.send(action="status")
    emit("A10",result=second["result"],conflict_retained="conflict" in str(state),history=state["history"][-1])
with fresh() as r:
    r.grant()
    r.now="2026-01-05T00:00Z"
    r.send(action="status")
    r.now="2026-01-02T00:00Z"
    emit("A11",remaining=r.send(action="check",available=True)["seconds_left"])
with fresh() as r:
    a=compare(r.send,END)
    other=lambda **kw:r.send(ref="other",**kw)
    b=compare(other,END)
    r.send(action="invalidate",family="reverse")
    emit("A12",sibling=other(action="approve",receipt=b["receipt"],confirm="synthetic-canary"))
with fresh() as r:
    data=warnings()
    def score(data):
        plan=r.send(action="register_warnings",observations=data,confirm="synthetic-only",expires=END)
        return r.send(action="score",registration=plan["registration"],observations=data)
    score(data)
    r.send(action="withdraw")
    for item in data:item["family"]="new-"+item["family"]
    r.common.update(ref="another")
    emit("A13",relabelled_completed=score(data)["completed"])
with fresh() as r:
    candidate=propose(r.send,END)["candidate"]
    reg=r.send(action="freeze",candidate=candidate,fixtures=fixtures(),reviewers=["r1","r2","judge"])
    r.send(action="evaluate",registration=reg["registration"],fixtures=fixtures())
    packets=r.send(action="ballot",reviewer="r1",fixtures=fixtures())["packets"]
    state=r.send(action="status")
    emit("A14",state=state["state"],mapped=all(p["token"] in state["allocation"] for p in packets),labels_visible="expected" in state["report"]["pairs"][0])
with fresh() as r:
    a=compare(r.send,END)
    r.send(action="approve",receipt=a["receipt"],confirm="synthetic-canary")
    r.send(action="open",session="live")
    notice=r.send(action="audit_outputs",language="fa",required=["term"],outputs=[["term"],["term"],[],[]])
    emit("A15",audit=notice,routing=r.send(action="open",session="live"))
from review.test_jobs import Jobs, bid
from review.test_handoff import HandoffTests
from review.test_simulation_trial import fixture,results,day,document
from review.simulation_trial import freeze, score
from review.benchmark import grade
from council.operations import calendar
from council.simulation.finance import project
from unittest.mock import patch
with fresh(Jobs) as r:
    job=r.enqueue()
    r.now+=timedelta(seconds=30)
    ticket=r.claim(job)
    r.now-=timedelta(seconds=20)
    auth=dict(worker="a",job_id=job,lease=ticket["lease"])
    r.job("dispatch",payload=bid(),**auth)
    r.job("deliver",payload=bid(),**auth)
    row=r.job("reconcile",job_id=job)
    emit("A16",state=row["state"],events=[[e["at"],e["state"]] for e in row["events"]])
with fresh() as r:
    report=compare(r.send,END)
    ref=r.common.pop("ref")
    week=r.send(op="weekly",action="open",authority="signed",minutes={"2026-01-05":840},limit_minutes=720,confirm="set-weekly-limit")
    r.common["ref"]=ref
    approved=r.send(action="approve",receipt=report["receipt"],confirm="synthetic-canary")
    emit("A17",weekly=week["state"],pilot=approved)
with fresh(HandoffTests) as r:
    import hmac
    original=hmac.compare_digest
    def interleave(left,right):
        r.invoke("case",dict(op="forget",case_id=r.case,if_version=2,confirm="delete-case"))
        return original(left,right)
    with patch("council.cli.hmac.compare_digest",side_effect=interleave):
        r.invoke("advise",r.approved)
    emit("A18",mock_submissions_after_delete=r.process.call_count)
emit("A19",grade=grade(dict(status="completed",critical=False,critical_failure=True,record="demo",evidence=2,mechanism=2,revision=2,usefulness=2)))
p=fixture()
p["launches"][2]["documents"].append(dict(document("bad",21),known=day(150)))
pin=freeze(p)
s=score(p,pin["digest"],results(),day(200))
emit("A20",invalidated=s["invalidated"],matched=s["matched"])
p=fixture()
p["launches"][2]["documents"][0].update(known=day(1),published=day(70))
emit("A21",known_before_publication=freeze(p)["origins"]["2"])
r=calendar(dict(op="calendar",required=[dict(start=START,end=END)]*2,protected=[]))
emit("A22",**r)
s=run(flows=[dict(id="r",kind="reserve",amount=80,at=at(2),committed=True,independent=True,included=False),
             dict(id="r2",kind="reserve",amount=80,at=at(2),committed=True,independent=True,included=False),
             dict(id="pay",kind="payment",at=at(3),amount=200)])
emit("A23",same_declared_terms_distinct_ids_closing=s["closing"],gap=s["shortfall"])
with fresh() as r:
    report=compare(r.send,END)
    r.send(action="approve",receipt=report["receipt"],confirm="synthetic-canary")
    r.send(action="open",session="live")
    r.send(action="rollback")
    r.send(action="open",session="after")
    emit("A24",same_rule=r.send(action="decide",session="after",packet=fixtures()[0]["packet"])["eligible"],expected=fixtures()[0]["expected"])
with fresh() as r:
    r.grant("feed")
    item=dict(action="check",available=True,source="port",origin="notice",stage="enforcement",occurred=START,published=START,known=START,value=1)
    r.send(**item)
    changed=dict(item,origin="other",value=2)
    emit("A25",other_authority_same_scope=r.send(**changed)["result"])
with fresh() as r:
    report=compare(r.send,END)
    r.send(action="cancel")
    r.send(action="withdraw")
    r.common["ref"]="other"
    emit("A26",after_cancel_then_withdraw=compare(r.send,END)["state"])
with fresh() as r:
    report=compare(r.send,END)
    data=warnings()
    for row in data:row.update(family=row["family"]+"1")
    plan=r.send(ref="alpha",action="register_warnings",observations=data,confirm="synthetic-only",expires=END)
    other=r.send(ref="beta",action="register_warnings",observations=data,confirm="synthetic-only",expires=END)
    emit("A27",identical_registration=plan["registration"]==other["registration"])
from review.test_evidence import source,check
from council.partnership import partnership
from council.roles import calculate
from council.analysis import information
from review.transfer_trial import evaluate
from council.simulation.engine import validate,signals
from review.test_scenario import plan as make_plan
def test_offer(cost):
    return dict(name=str(cost),cost=cost,outcomes=[dict(paid=cost,probability=1)])
r=partnership(dict(op="partnership",unit="rial",owner_cost=5,owner_margin=1,partner_margin=1,fee=0,rebate=0,owner_outside=0,partner_outside=0,threshold=1,responses=[test_offer(10)]))
emit("A28",status=r["status"],indifferent=r["partner_indifferent"])
a=source(document="https://example.org/report?utm_source=a")
b=source("b",document="https://example.org/report?utm_source=b",family="second")
out=check(a,b)
emit("A29",families=out["families"],sensitive_to=out["sensitive_to"])
x=dict(bid(),loss_limit=1)
emit("A30",full=information(x)["now"],summary=calculate("decision",x),block=information(x)["blocked"])
u=evaluate([dict(family="a",language="en",relevant=[]),dict(family="b",language="en",relevant=[])],[])
emit("A31",independent_families=u["independent_families"],matched=u["languages"]["en"]["matched"])
with fresh() as r:
    report=compare(r.send,END)
    later=lambda **kw:r.send(ref="sibling",**kw)
    sibling=compare(later,END)
    r.send(action="cancel")
    r.send(action="withdraw")
    emit("A32",sibling=later(action="status")["state"])
with fresh() as r:
    data=fixtures()
    for i,f in enumerate(data):
        f["family"]=["variant","VARIANT","test","TEST"][i]
    candidate=propose(r.send,END)["candidate"]
    reg=r.send(action="freeze",candidate=candidate,fixtures=data)
    emit("A33",registered=len(r.send(action="status")["plan"]["families"]))
with fresh() as r:
    r.grant("feed")
    item=dict(action="check",available=True,source="port",origin="notice",stage="enforcement",occurred=START,published=START,known=START,value=1)
    first=r.send(**item)
    second=r.send(**dict(item,origin="NOTICE"))
    emit("A34",first=first["result"],case_variant=second["result"])
with fresh() as r:
    r.grant()
    r.now=END
    r.send(action="status")
    r.now="2026-02-02T00:00Z"
    emit("A35",invalid_action=r.send(action="not-a-command",unexpected=True))
p=make_plan()
p["signals"]=[dict(source_id="one",origin=f"source{i}",entity="p0",verified=True,event=START,known=START,visibility="private",slots=["p0"],kind="delivery",locator="line") for i in range(2)]
packets,audit=signals(p,validate(p),{"one":dict(recorded="2026-01-01T00:00:00.000000+00:00",body="10",version=3)})
emit("A36",same_root_received=len(packets[(1,"p0")]))
with fresh() as r:
    report=compare(r.send,END)
    r.send(action="approve",receipt=report["receipt"],confirm="synthetic-canary")
    r.send(action="open",session="live")
    facts=dict(language="fa",unit="EUR",fee=2,owner=5,owner_min=6,partner=30,partner_min=10,direction="partner_pays")
    emit("A37",outside_tested_currencies=r.send(action="decide",session="live",packet=facts)["arm"])
with fresh() as r:
    r.grant()
    r.send(action="check",available=True)
    r.send(action="ack",receipt=1)
    r.now=END
    emit("A38",after_expiry=r.send(action="status"))
with fresh(Outcomes) as r:
    r.freeze()
    r.now+=timedelta(days=1)
    r.act()
    r.forecast("resolve",event="buyer",if_revision=1,source="register",occurred=True,at=r.at())
    r.forecast("censor",event="buyer",if_revision=2,reason="unavailable",correction="withdraw")
    out=r.forecast("report")
    emit("A39",eligible=out["eligible"],censored=out["states"]["censored"],total=out["total"])
