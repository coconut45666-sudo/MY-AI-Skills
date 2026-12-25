"""Local-only, browser-operated Codex form sample. No credentials or live provider."""

import argparse
import json
import queue
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from local_provider import local, state


PAGE = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TimeStop local form sample</title>
<style>body{font:16px system-ui;background:#111923;color:#edf4f6;margin:0;padding:28px}main{max-width:650px;margin:auto}
header{font-size:13px;color:#9ec8ca;margin-bottom:38px}h1{font-size:30px}p{line-height:1.55}
form,.result{background:#24313a;border:1px solid #4d6670;border-radius:14px;padding:22px;margin:20px 0}
label{display:block;margin:16px 0}input,select{display:block;width:100%;box-sizing:border-box;padding:12px;margin-top:7px;font:inherit}
button{background:#7fe1cb;border:0;border-radius:8px;padding:12px 20px;font:inherit;font-weight:700;cursor:pointer}
#status{font-weight:700;color:#b9ecdd}small{color:#a9bbc4}</style><main><header>LOCAL TEST CLIENT · Codex app-server → TimeStop MCP form → scripted loopback provider</header>
<h1>Make a photo page</h1><p>Before the agent continues, answer both questions together.</p>
<div id="status">Starting the isolated test…</div><div id="count"></div><div id="mount"></div>
<small>This is a local test client, not Codex’s native UI or a public site. No live account or billing measurement.</small>
<script>
let last='';async function update(){try{let s=await (await fetch('/state')).json();document.querySelector('#status').textContent=s.status;
document.querySelector('#count').textContent='Scripted provider requests: '+s.requests;
if(s.phase==='form' && last!==s.key){last=s.key;let f=document.createElement('form');f.innerHTML='<strong>'+s.title+'</strong>';
for(let x of s.fields){let l=document.createElement('label');l.textContent=x.label;let i=document.createElement(x.options?'select':'input');i.name=x.id;
if(x.options){for(let v of ['',...x.options]){let o=document.createElement('option');o.value=v;o.textContent=v||'Choose…';i.append(o)}}
l.append(i);f.append(l)}let b=document.createElement('button');b.textContent='Send answers';f.append(b);f.onsubmit=async e=>{e.preventDefault();let data=Object.fromEntries(new FormData(f));await fetch('/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});f.remove()};
document.querySelector('#mount').replaceChildren(f)}
if(s.phase==='done'){document.querySelector('#mount').innerHTML='<div class="result">'+s.result+'</div>'}
if(s.phase==='error'){document.querySelector('#mount').textContent=s.result}
}catch(e){document.querySelector('#status').textContent='Local test unavailable'} }setInterval(update,400);update();
</script></main></html>'''


def run(shared, replies, lang):
    prompts = (["你希望采用哪种版式？", "页面标题是什么？"] if lang == "zh-CN"
               else ["Which layout?", "What title should appear?"])
    options = ["Full photo", "Grid"]
    try:
        with local() as (h, w):
            t = h.thread()
            def request(_data):
                target = next(x for x in _data["tools"] if x.get("name") == "mcp__timestop_native")
                assert target["tools"][0]["name"] == "timestop_ask_all"
                return dict(type="function_call", id="fc_"+uuid.uuid4().hex,
                            call_id="call_"+uuid.uuid4().hex, namespace=target["name"],
                            name="timestop_ask_all", arguments=json.dumps({"questions": [
                                {"text": prompts[0], "options": options}, prompts[1]]}, ensure_ascii=False),
                            status="completed")
            w.plan.extend([request, "The page can now use the chosen layout and title."])
            turn = h.ask("turn/start", {"threadId": t, "input": [
                {"type": "text", "text": "Confirm layout and title before making a page.", "text_elements": []}]})["turn"]["id"]
            count = 0
            accepted = {}
            while True:
                event = h.read(15)
                method = event.get("method")
                if "id" in event and method in ("item/tool/requestApproval", "mcpServer/tool/requestApproval"):
                    assert "timestop" in str(event).lower()
                    h.send({"id": event["id"], "result": {"decision": "accept"}})
                elif "id" in event:
                    assert method == "mcpServer/elicitation/request", method
                    schema = event["params"]["requestedSchema"]
                    assert event["params"]["threadId"] == t
                    fields = [dict(id=k, label=prompts[int(k[-2:])-1],
                                   options=schema["properties"][k].get("enum")) for k in schema["required"]]
                    count += 1
                    assert count <= 2 and w.count == 1
                    with shared["lock"]:
                        shared.update(phase="form", key=str(count),
                                      title="Answer both" if count == 1 else "Missing answer — still waiting",
                                      fields=fields, status="Waiting for your answer; no new provider request", requests=w.count)
                    answers = replies.get(timeout=300)
                    accepted.update({k: v for k, v in answers.items() if v.strip()})
                    assert set(answers) == set(schema["required"])
                    h.send({"id": event["id"], "result": {"action": "accept", "content": answers}})
                    with shared["lock"]:
                        shared.update(phase="waiting", status="Checking answers…")
                elif method == "turn/completed":
                    assert event["params"]["turn"]["id"] == turn
                    assert event["params"]["turn"]["status"] == "completed"
                    assert count == 2 and w.count == 2
                    assert state(h, t)["during"] == 0
                    assert all(v in str(w.requests[-1]["input"]) for v in accepted.values())
                    with shared["lock"]:
                        shared.update(phase="done", status="Complete answers received — agent continued",
                                      requests=w.count, result="Agent continued with: " + accepted["q01"] + " · " + accepted["q02"])
                    return
    except Exception as exc:
        with shared["lock"]:
            shared.update(phase="error", status="Test failed", result=str(exc))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--lang", choices=["en", "zh-CN"], default="en")
    args = parser.parse_args()
    replies = queue.Queue()
    shared = {"lock": threading.Lock(), "phase": "starting", "status": "Starting the isolated test…",
              "requests": 0, "key": "", "fields": [], "title": "", "result": ""}
    threading.Thread(target=run, args=(shared, replies, args.lang), daemon=True).start()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass
        def do_GET(self):
            if self.path == "/":
                data, mime = PAGE.encode(), "text/html; charset=utf-8"
            elif self.path == "/state":
                with shared["lock"]:
                    data = json.dumps({k: v for k,v in shared.items() if k != "lock"}).encode()
                mime = "application/json"
            else:
                self.send_error(404); return
            self.send_response(200); self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_POST(self):
            if self.path != "/answer" or shared["phase"] != "form":
                self.send_error(409); return
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length < 2048:
                self.send_error(400); return
            data = json.loads(self.rfile.read(length))
            if set(data) != {x["id"] for x in shared["fields"]} or not all(isinstance(v,str) for v in data.values()):
                self.send_error(400); return
            replies.put(data)
            self.send_response(204); self.end_headers()
    print(f"Open local test client: http://127.0.0.1:{args.port}/", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
