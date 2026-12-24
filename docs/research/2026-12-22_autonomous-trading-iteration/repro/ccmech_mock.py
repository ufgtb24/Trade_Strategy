#!/usr/bin/env python3
"""假的 Anthropic 接口，只在本机给自己起的测试进程用（配假凭证、独立的 CLAUDE_CONFIG_DIR）。
用法: mock.py <端口> <控制目录>；控制目录里 mode 文件决定怎么答:
 ok | limit <窗口> <重置的Unix秒> | auth | overload ；sub_limit <窗口> <重置> 表示只对子代理撞额度"""
import json,sys,time,pathlib,http.server,socketserver
PORT,D=int(sys.argv[1]),pathlib.Path(sys.argv[2])
def sse(h,blocks,stop):
    h.send_response(200); h.send_header('content-type','text/event-stream'); h.end_headers()
    def ev(t,d): h.wfile.write(f'event: {t}\ndata: {json.dumps(dict(type=t,**d))}\n\n'.encode())
    ev('message_start',{'message':{'id':'msg_%d'%time.time_ns(),'type':'message','role':'assistant','model':'claude-haiku-5-5','content':[],'stop_reason':None,'stop_sequence':None,'usage':{'input_tokens':10,'output_tokens':1}}})
    for i,b in enumerate(blocks):
        if b['type']=='text':
            ev('content_block_start',{'index':i,'content_block':{'type':'text','text':''}}); ev('content_block_delta',{'index':i,'delta':{'type':'text_delta','text':b['text']}})
        else:
            ev('content_block_start',{'index':i,'content_block':{'type':'tool_use','id':'toolu_%d'%time.time_ns(),'name':b['name'],'input':{}}}); ev('content_block_delta',{'index':i,'delta':{'type':'input_json_delta','partial_json':json.dumps(b['input'])}})
        ev('content_block_stop',{'index':i})
    ev('message_delta',{'delta':{'stop_reason':stop,'stop_sequence':None},'usage':{'output_tokens':5}}); ev('message_stop',{})
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    def log_message(self,*a): pass
    def err(self,code,typ,msg,hd={}):
        b=json.dumps({'type':'error','error':{'type':typ,'message':msg}}).encode()
        self.send_response(code); self.send_header('content-type','application/json')
        for k,v in hd.items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.err(404,'not_found_error','mock')
    def do_POST(self):
        body=self.rfile.read(int(self.headers.get('content-length') or 0))
        if '/v1/messages' not in self.path or 'count_tokens' in self.path: return self.err(404,'not_found_error','mock')
        d=json.loads(body); txt=json.dumps(d.get('messages',[]),ensure_ascii=False)
        last=json.dumps(d['messages'][-1],ensure_ascii=False); sub='SUBTASK' in json.dumps(d['messages'][0],ensure_ascii=False) and 'MAIN' not in txt
        tools=[t.get('name') for t in d.get('tools',[])]; mode=(D/'mode').read_text().split()
        kind='sub' if sub else ('main' if tools else 'small')
        with open(D/'req.log','a') as f: f.write(f"{time.strftime('%T')} {kind} mode={mode[0]} tools={len(tools)}\n")
        m=mode[0]
        if m=='sub_limit': m='limit' if sub else 'ok'
        if m=='cycle':   # 放行一次、再撞一次，循环；裁判永远说没到
            if kind=='small': return sse(self,[{'type':'text','text':'{"ok": false, "reason": "not yet"}'}],'end_turn')
            r=D/'reset'; now=int(time.time()); reset=int(r.read_text()) if r.exists() else 0
            if reset and now>=reset: r.write_text('0'); return sse(self,[{'type':'text','text':'STEP %d'%now}],'end_turn')
            if not reset: reset=now+int(mode[1]); r.write_text(str(reset))
            m='limit'; mode=['limit','five_hour',str(reset)]
        if m=='limit':
            w,reset=mode[1],mode[2]; ab={'five_hour':'5h','seven_day':'7d'}[w]
            return self.err(429,'rate_limit_error','This request would exceed your account\'s rate limit. Please try again later.',{'anthropic-ratelimit-unified-status':'rejected','anthropic-ratelimit-unified-representative-claim':w,'anthropic-ratelimit-unified-reset':reset,f'anthropic-ratelimit-unified-{ab}-status':'rejected',f'anthropic-ratelimit-unified-{ab}-utilization':'1.0',f'anthropic-ratelimit-unified-{ab}-reset':reset,'anthropic-ratelimit-unified-overage-status':'rejected','anthropic-ratelimit-unified-overage-disabled-reason':'org_level_disabled','retry-after':str(max(1,int(reset)-int(time.time())))})
        if m=='auth': return self.err(401,'authentication_error','OAuth token has expired. Please obtain a new token or refresh your existing token.')
        if m=='overload': return self.err(529,'overloaded_error','Overloaded')
        if kind=='small': return sse(self,[{'type':'text','text':'{"ok": true, "reason": "mock"}'}],'end_turn')
        if sub: return sse(self,[{'type':'text','text':'SUB DONE'}],'end_turn')
        if 'USE_AGENT' in txt and 'tool_result' not in txt: return sse(self,[{'type':'tool_use','name':'Agent','input':{'description':'t','prompt':'SUBTASK do it','subagent_type':'general-purpose','run_in_background':False}}],'tool_use')
        if 'USE_WF' in txt and 'tool_result' not in txt: return sse(self,[{'type':'tool_use','name':'Workflow','input':{'script':"export const meta = {name:'t', description:'t', phases:[{title:'A'}]}\nphase('A')\nconst r = await agent('SUBTASK do it')\nreturn {r}"}}],'tool_use')
        return sse(self,[{'type':'text','text':'MAIN DONE'}],'end_turn')
class S(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True
S(('127.0.0.1',PORT),H).serve_forever()
