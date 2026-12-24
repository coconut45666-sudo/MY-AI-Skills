// Independent client for the stdio bridge. Uses only the Node standard library.
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { setTimeout as delay } from 'node:timers/promises';
const bridge=fileURLToPath(new URL('../scripts/mcp_bridge.py',import.meta.url));
const exe=process.argv[2] || (process.platform==='win32'?'python':'python3');
const proc=spawn(exe,['-B',bridge],{stdio:['pipe','pipe','inherit']});
const messages=[];
const rx=createInterface({input:proc.stdout});
rx.on('line',line=>messages.push(JSON.parse(line)));
const send=packet=>proc.stdin.write(JSON.stringify({jsonrpc:'2.0',...packet})+'\n');
async function read() {
  for(let i=0;i<250 && messages.length===0;i++) await delay(10);
  assert.ok(messages.length>0,'Timed out');
  return messages.shift();
}
const done=new Promise(resolve=>proc.on('exit',resolve));
try {
  send({id:1,method:'initialize',params:{protocolVersion:'2025-11-25',capabilities:{elicitation:{form:{}}}}});
  assert.equal((await read()).result.serverInfo.name,'timestop-native');
  send({method:'notifications/initialized'});
  send({id:2,method:'tools/list'});
  const name=(await read()).result.tools[0].name;
  assert.equal(name,'timestop_ask_all');
  for(const lang of ['en','zh-CN']) {
    const english=lang==='en';
    const options=english?['Red','Blue']:['红','蓝'];
    const questions=[{text:english?'Color?':'颜色？',options},{text:english?'Title?':'标题？'}];
    const ident=english?3:4;
    send({id:ident,method:'tools/call',params:{name,arguments:{questions,language:lang}}});
    const first=await read();
    assert.equal(first.method,'elicitation/create');
    assert.deepEqual(first.params.requestedSchema.properties.q01.enum,options);
    assert.equal(first.params.message.includes('还需填写'),!english);
    await delay(160);
    assert.equal(messages.length,0,'A reply was emitted before any answers');
    send({id:first.id,result:{action:'accept',content:{q01:options[1]}}});
    const second=await read();
    assert.notEqual(second.id,first.id);
    assert.deepEqual(second.params.requestedSchema.required,['q02']);
    send({id:first.id,result:{action:'accept',content:{q02:'stale'}}});
    send({id:second.id,result:{action:'accept',content:{q02:'A & B'}}});
    const result=await read();
    assert.equal(result.id,ident);
    const data=JSON.parse(result.result.content[0].text);
    assert.equal(data.state,'answered');
    assert.deepEqual(data.responses.map(x=>x.answer),[options[1],'A & B']);
  }
  console.log('PASS   independent Node client / synchronous MCP / two locales / choice + free text / stale answer');
} finally {
  proc.stdin.end();
  assert.equal(await done,0);
}
