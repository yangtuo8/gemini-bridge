#!/usr/bin/env python3
"""
gemini_bridge.py v1 — Talk to Gemini via Safari automation (macOS)

基于 grok-bridge 架构，适配 Gemini 网页版 (gemini.google.com)

前置条件:
  Safari > 设置 > 高级 > 显示网页开发者功能 ✓
  Safari > 开发 > 允许来自 Apple Events 的 JavaScript ✓
  已登录 gemini.google.com (Gemini Pro 推荐)

用法:
  python3 gemini_bridge.py --port 19999
  curl -X POST http://localhost:19999/chat -d '{"prompt":"hello"}'
"""
import json,time,threading,re,argparse,subprocess
from http.server import HTTPServer,BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

GEMINI_URL='https://gemini.google.com'
VERSION='v1'
# Gemini 输入框选择器
INPUT_SELECTORS=['div[contenteditable="true"]','[role="textbox"]','textarea']
# Gemini 发送按钮选择器
SEND_SELECTORS=['button[aria-label="Send message"]','button[aria-label*="Send"]']

class GeminiBridge:
    def __init__(s):s.lock=threading.Lock()
    def _osa(s,script,timeout=30):
        r=subprocess.run(['osascript','-e',script],capture_output=True,text=True,timeout=timeout)
        if r.returncode!=0:raise RuntimeError(f'osascript: {r.stderr.strip()[:200]}')
        return r.stdout.strip()
    def _js(s,js,timeout=30):
        """Execute JS in Safari front tab"""
        esc=js.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')
        return s._osa(f'tell application "Safari" to do JavaScript "{esc}" in current tab of front window',timeout)
    def _ensure_gemini(s):
        """Navigate to gemini.google.com if not already there"""
        try:
            url=s._osa('tell application "Safari" to get URL of current tab of front window')
        except:url=''
        if 'gemini.google.com' not in url:
            s._osa(f'tell application "Safari" to set URL of current tab of front window to "{GEMINI_URL}"')
            time.sleep(5)
    def _find_input(s):
        """Find the input element using multiple selectors"""
        for sel in INPUT_SELECTORS:
            r=s._js(f"!!document.querySelector('{sel}')")
            if r=='true':return sel
        return None
    def _wait_ready(s,timeout=20):
        start=time.time()
        while time.time()-start<timeout:
            sel=s._find_input()
            if sel:return sel
            time.sleep(0.5)
        return None
    def _type_and_send(s,text,input_sel):
        """Type text via JS insertText + click Send"""
        # Activate Safari
        s._osa('tell application "Safari" to activate')
        time.sleep(0.3)
        # Focus input and insert text
        safe=text.replace('\\','\\\\').replace("'","\\'").replace('\n','\\n').replace('\r','')
        s._js(f"""(()=>{{
            const el=document.querySelector('{input_sel}');
            if(!el)return'NO';
            el.focus();
            el.textContent='';
            document.execCommand('insertText',false,'{safe}');
            return'OK';
        }})()""")
        time.sleep(0.5)
        # Click Send button
        for btn_sel in SEND_SELECTORS:
            r=s._js(f"(()=>{{const b=document.querySelector('{btn_sel}');if(b&&!b.disabled){{b.click();return'OK'}};return'NO'}})()")
            if 'OK' in str(r):return True
        # Fallback: find button with Send text
        r=s._js("""(()=>{const bs=[...document.querySelectorAll('button')];const b=bs.find(x=>/send|发送|submit/i.test(x.textContent||x.ariaLabel||''));if(b&&!b.disabled){b.click();return'OK'}return'NO'})()""")
        if 'OK' in str(r):return True
        return False
    def _get_body(s):
        return s._js('document.body.innerText',timeout=15)
    def _clean(s,text):
        """Clean Gemini UI artifacts from response"""
        # 移除 Gemini 特有的 UI 元素
        for m in['\nUpgrade to','\nShow thinking','\nGemini said','\nYou said','\nTools\n','\nPro\n','\nGemini is AI','\nConversation with Gemini']:
            i=text.rfind(m)
            if i>0:text=text[:i]
        text=re.sub(r'\n{3,}','\n\n',text)
        return text.strip()
    def _extract(s,body,prompt):
        """提取 Gemini 的回复内容"""
        # 查找用户问题的标记
        marker=prompt[:60]
        parts=body.split(marker)
        if len(parts)>=2:
            after=parts[-1]
            # 查找 "Gemini said" 后的内容
            gemini_marker='Gemini said'
            if gemini_marker in after:
                after=after.split(gemini_marker,1)[1]
            return s._clean(after)
        return s._clean(body)
    def chat(s,prompt,timeout=120):
        with s.lock:return s._chat(prompt,timeout)
    def _chat(s,prompt,timeout):
        try:
            s._ensure_gemini()
            sel=s._wait_ready()
            if not sel:return{'status':'error','error':'input not found'}
            # 获取提交前的基线长度（关键：避免时序问题）
            body_before_len=len(s._get_body())
            s._type_and_send(prompt,sel)
            # Poll for response: 检测到内容变化后，等待稳定
            start=time.time();last='';stable=0;response_started=False
            time.sleep(3)  # 初始等待
            while time.time()-start<timeout:
                time.sleep(2)
                body=s._get_body()
                body_len=len(body)
                # 检测响应是否已开始（内容增长超过 20 字符）
                if not response_started and body_len>body_before_len+20:
                    response_started=True
                # 响应已开始，检测稳定性（连续2次相同）
                if response_started:
                    if body==last:
                        stable+=1
                        if stable>=2:
                            resp=s._extract(body,prompt)
                            # 验证提取到有效内容（至少10个字符）
                            if len(resp.strip())>=10:
                                return{'status':'ok','response':resp,'elapsed':round(time.time()-start,1)}
                    else:
                        stable=0
                last=body
            # Timeout：尝试返回最后提取的内容
            resp=s._extract(last,prompt) if last else ''
            return{'status':'timeout','response':resp,'elapsed':round(time.time()-start,1)}
        except Exception as e:
            return{'status':'error','error':str(e)}
    def history(s):
        try:
            body=s._get_body()
            return{'status':'ok','content':s._clean(body),'raw_length':len(body)}
        except Exception as e:
            return{'status':'error','error':str(e)}
    def health(s):
        try:
            url=s._osa('tell application "Safari" to get URL of current tab of front window')
            return{'status':'ok','url':url,'on_gemini':'gemini.google.com' in url,'version':VERSION}
        except:
            return{'status':'error','error':'safari not reachable','version':VERSION}

b=None
class H(BaseHTTPRequestHandler):
    def do_POST(s):
        d=json.loads(s.rfile.read(int(s.headers.get('Content-Length',0))) or b'{}')
        if s.path=='/chat':
            p=d.get('prompt','');to=d.get('timeout',120)
            ts=time.strftime('%H:%M:%S');print(f'[{ts}] >> {p[:80]}',flush=True)
            try:
                r=b.chat(p,to);s._j(200,r)
                print(f'[{ts}] << [{r.get("status")}] {str(r.get("response",r.get("error","")))[:80]}',flush=True)
            except Exception as e:s._j(500,{'error':str(e),'status':'error'})
        elif s.path=='/new':
            try:
                b._osa(f'tell application "Safari" to set URL of current tab of front window to "{GEMINI_URL}"')
                time.sleep(5);s._j(200,{'status':'ok'})
            except Exception as e:s._j(500,{'error':str(e),'status':'error'})
        else:s.send_response(404);s.end_headers()
    def do_GET(s):
        if s.path=='/health':s._j(200,b.health())
        elif s.path=='/history':
            try:s._j(200,b.history())
            except Exception as e:s._j(500,{'error':str(e),'status':'error'})
        else:s.send_response(404);s.end_headers()
    def _j(s,c,d):s.send_response(c);s.send_header('Content-Type','application/json');s.end_headers();s.wfile.write(json.dumps(d,ensure_ascii=False).encode())
    def log_message(s,*a):pass

class ThreadedHTTPServer(ThreadingMixIn,HTTPServer):daemon_threads=True
if __name__=='__main__':
    pa=argparse.ArgumentParser();pa.add_argument('--port',type=int,default=19999)
    a=pa.parse_args();b=GeminiBridge()
    print(f'Gemini Bridge {VERSION} :{a.port}',flush=True)
    print('前置: Safari > 开发 > 允许来自 Apple Events 的 JavaScript',flush=True)
    ThreadedHTTPServer(('0.0.0.0',a.port),H).serve_forever()
