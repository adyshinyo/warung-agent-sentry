"""Warung Agent: tiny tool-using agent traced with Sentry Agent Tracing.
Model step is a deterministic local planner (no API key, fully reproducible);
every model/tool step is emitted as a gen_ai span to Sentry.
"""
import os, time, json
import sentry_sdk
from sentry_sdk import start_span

sentry_sdk.init(dsn=os.environ["SENTRY_DSN"], traces_sample_rate=1.0,
                environment="challenge", release="warung-agent-1.0")

MENU = {"nasi": 12000, "mie": 10000, "kopi": 5000, "teh": 4000}

def tool_price(item):
    with start_span(name="execute_tool price_lookup", attributes={"gen_ai.operation.name":"execute_tool"}) as s:
        s.set_attribute("gen_ai.tool.name", "price_lookup")
        s.set_attribute("gen_ai.tool.call.arguments", json.dumps({"item": item}))
        time.sleep(0.05)
        result = MENU.get(item)
        s.set_attribute("gen_ai.tool.call.result", json.dumps({"price": result}))
        return result

def model_plan(order):
    with start_span(name="chat local-planner", attributes={"gen_ai.operation.name":"chat"}) as s:
        s.set_attribute("gen_ai.request.model", "local-planner-v1")
        s.set_attribute("gen_ai.usage.input_tokens", 42)
        s.set_attribute("gen_ai.usage.output_tokens", 18)
        time.sleep(0.08)
        return [w for w in order.lower().split() if w in MENU or w == "sate"]

def run(order):
    with start_span(name="invoke_agent warung-agent", attributes={"gen_ai.operation.name":"invoke_agent"}) as s:
        s.set_attribute("gen_ai.agent.name", "warung-agent")
        items = model_plan(order)
        total, missing = 0, []
        for it in items:
            p = tool_price(it)
            if p is None: missing.append(it)
            else: total += p
        answer = {"order": order, "items": items, "total_idr": total, "unavailable": missing}
        s.set_attribute("gen_ai.agent.output", json.dumps(answer))
        return answer

if __name__ == "__main__":
    for o in ["nasi kopi", "mie teh sate", "nasi mie kopi teh"]:
        print(run(o))
    sentry_sdk.flush(timeout=10)
    print("traces sent")
