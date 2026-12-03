#!/usr/bin/env python3
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import robozinho_robozinho as rr

def read_json(handler):
    n = int(handler.headers.get('Content-Length', 0) or 0)
    raw = handler.rfile.read(n) if n else b'{}'
    try: return json.loads(raw.decode('utf-8'))
    except Exception: return {}

def send_json(handler, status, obj):
    data = json.dumps(obj, ensure_ascii=False).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Content-Length', str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)

def send_file(handler, path):
    if not path.exists() or not path.is_file():
        handler.send_error(404); return
    ctype = 'text/plain; charset=utf-8'
    if path.suffix == '.html': ctype = 'text/html; charset=utf-8'
    elif path.suffix == '.css': ctype = 'text/css; charset=utf-8'
    elif path.suffix == '.js': ctype = 'application/javascript; charset=utf-8'
    data = path.read_bytes()
    handler.send_response(200)
    handler.send_header('Content-Type', ctype)
    handler.send_header('Content-Length', str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write(f"[web] {self.address_string()} {fmt % args}\n")

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        if p == '/' or p == '/index.html':
            return send_file(self, BASE / 'index.html')
        if p == '/style.css':
            return send_file(self, BASE / 'style.css')
        if p == '/api/state':
            return send_json(self, 200, rr.load_state())
        if p == '/api/plan':
            plan = {"governanca":{"coalizao":["ONU","G20","Bancos multilaterais","Sociedade civil"],"mecanismos":["pactos por pais/tema","dados abertos","compras conjuntas","revisao publica trimestral"],"primeiros_90_dias":["definir membros","escopo piloto","regras de decisao","canal de reporte"]},"principios":["direitos humanos","transparencia","subsidiariedade","responsabilidade"]}
            return send_json(self, 200, plan)
        if p == '/api/dashboard':
            s = rr.load_state(); rows=[]
            for k in s["kpis"]:
                base,atual,meta=k.get("base_2024"),k.get("atual"),k.get("meta_2030"); progress=None
                if base is not None and atual is not None and meta is not None and base!=meta:
                    progress=round((base-atual)/(base-meta)*100,1) if base>meta else round((atual-base)/(meta-base)*100,1)
                rows.append({**k,"progresso_%":progress})
            return send_json(self, 200, {"region":s.get("region"),"kpis":rows})
        if p == '/api/rank':
            s=rr.load_state(); ranked=sorted(s.get("projects",[]), key=lambda p:p.get("score",0), reverse=True)
            budget=s.get("budget_usd"); allocated=0.0
            for proj in ranked:
                cost=float(proj.get("cost_usd") or 0)
                if budget is None: proj["funding_decision"]="revisar"
                elif allocated+cost <= float(budget): proj["funding_decision"]="aprovado"; allocated+=cost
                else: proj["funding_decision"]="fila"
                proj["allocated_cumulative_usd"]=round(allocated,2)
            rr.save_state(s)
            return send_json(self, 200, {"budget_usd":budget,"allocated_usd":round(allocated,2),"ranked":ranked})
        if p == '/api/report':
            s=rr.load_state(); ranked=sorted(s.get("projects",[]), key=lambda p:p.get("score",0), reverse=True)
            report={"gerado_em":__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),"region":s.get("region"),"budget_usd":s.get("budget_usd"),"priorities":s.get("priorities",[]),"top_projetos":ranked[:10],"kpis":s.get("kpis",[])}
            out=rr.BASE/"data"/"report.json"; out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            return send_json(self, 200, {"ok":True,"file":str(out),"report":report})
        if p == '/api/plano':
            return send_json(self, 200, {"plano":"Plano 30-45 min/dia: 5 min aquecimento; 10 min escalas; 10 min acordes/progressões; 10 min repertório; 5 min ouvido/improviso. Aumente BPM só quando limpo 3x."})
        if p == '/api/passaro':
            return send_json(self, 200, {"fato": __import__('random').choice(rr.BIRD_FACTS)})
        if p == '/api/aulas':
            return send_json(self, 200, {"aulas": rr.LESSONS})
        if p == '/api/config':
            cfg=rr.load_config()
            key=cfg.get("ROBOZINHO_GROQ_API_KEY") or cfg.get("GROQ_API_KEY")
            if key: cfg["ROBOZINHO_GROQ_API_KEY"]=key[:8]+"..."+key[-4:] if len(key)>12 else "***"
            cfg.pop("GROQ_API_KEY", None)
            return send_json(self, 200, {"config_file":str(rr.CONFIG),"effective":cfg})
        return send_json(self, 404, {"error":"not found"})

    def do_POST(self):
        u = urlparse(self.path); p=u.path; body=read_json(self)
        try:
            if p == '/api/ask':
                q = str(body.get('question','')).strip()
                if not q: return send_json(self, 400, {"error":"question vazia"})
                ans = rr.answer(q)
                return send_json(self, 200, {"question":q, "answer": rr.estilizar_resposta(ans)})
            if p == '/api/init':
                s=rr.load_state()
                if body.get('region'): s['region']=body['region']
                if body.get('budget_usd') is not None and body.get('budget_usd')!='': s['budget_usd']=float(body['budget_usd'])
                if body.get('priorities'):
                    pr=body['priorities']
                    s['priorities']=[x.strip() for x in (pr.split(',') if isinstance(pr,str) else pr) if str(x).strip()]
                rr.save_state(s)
                return send_json(self, 200, {"ok":True,"region":s['region'],"budget_usd":s['budget_usd'],"priorities":s['priorities']})
            if p == '/api/add-project':
                s=rr.load_state()
                proj={"id":f"P{len(s['projects'])+1:03d}","name":body['name'],"area":body['area'],"region":body.get('region') or s.get('region','global'),"cost_usd":float(body['cost_usd']),"evidence":float(body.get('evidence',0)),"cost_effectiveness":float(body.get('cost_effectiveness',0)),"feasibility":float(body.get('feasibility',0)),"equity":float(body.get('equity',0)),"status":"proposto","owner":body.get('owner') or 'nao definido'}
                proj['score']=rr.score_project(proj); s['projects'].append(proj); rr.save_state(s)
                return send_json(self, 200, {"ok":True,"project":proj})
            if p == '/api/kpi-update':
                s=rr.load_state(); area=str(body.get('area','')).lower()
                for k in s['kpis']:
                    if k['area'].lower()==area:
                        for src,dst in [('base','base_2024'),('atual','atual'),('meta_2030','meta_2030')]:
                            if body.get(src) is not None and body.get(src)!='': k[dst]=float(body[src])
                        rr.save_state(s); return send_json(self, 200, {"ok":True,"kpi":k})
                return send_json(self, 404, {"error":"Area nao encontrada"})
            if p == '/api/aula':
                n=int(body.get('numero',0))
                for l in rr.LESSONS:
                    if l['n']==n: return send_json(self, 200, {"ok":True,"aula":l})
                return send_json(self, 404, {"error":"Aula não encontrada","aulas":[{"n":l['n'],"titulo":l['titulo']} for l in rr.LESSONS]})
            if p == '/api/exercicio':
                nivel=rr.normalize(str(body.get('nivel','iniciante')))
                ex={"iniciante":["C-D-E-F-G com 1-2-3-4-5, 60 BPM.","Acordes C,F,G,Am em bloco, 2 tempos.","Escala C maior MD, 1 oitava."],
                    "intermediario":["Progressão C-G-Am-F: ME raiz, MD acordes.","Escala Am harmônica, 2 oitavas, 80 BPM.","Arpejo C-E-G-C na MD com C2 na ME."],
                    "avancado":["ii-V-I em C (Dm7-G7-Cmaj7) com inversões.","Improvise 8 compassos em Am pentatônica.","Tire melodia de ouvido e harmonize."]}
                key="iniciante" if "inic" in nivel else "avancado" if "avanc" in nivel else "intermediario"
                return send_json(self, 200, {"nivel":key,"exercicios":ex[key]})
            if p == '/api/escala':
                return send_json(self, 200, {"resultado": rr.build_scale(str(body.get('nota','C')), str(body.get('tipo','maior')))})
            if p == '/api/acorde':
                return send_json(self, 200, {"resultado": rr.build_chord(str(body.get('nota','C')), str(body.get('tipo','maior')))})
            if p == '/api/desenhar':
                obj=rr.normalize(str(body.get('objeto','')))
                fn=rr.DESENHOS.get(obj)
                if not fn: return send_json(self, 400, {"error":f"Não sei desenhar '{body.get('objeto','')}'","disponiveis":sorted(rr.DESENHOS.keys())})
                return send_json(self, 200, {"objeto":obj,"arte":fn()})
            if p == '/api/config-groq':
                cfg=rr.load_config()
                cfg['ROBOZINHO_GROQ_API_KEY']=str(body.get('api_key','')).strip()
                cfg['ROBOZINHO_LLM_MODEL']=str(body.get('model') or rr.DEFAULT_GROQ_MODEL).strip()
                cfg['ROBOZINHO_LLM_URL']=str(body.get('url') or rr.DEFAULT_GROQ_URL).strip()
                rr.save_config(cfg)
                key=cfg['ROBOZINHO_GROQ_API_KEY']
                redacted=key[:8]+"..."+key[-4:] if len(key)>12 else "***"
                return send_json(self, 200, {"ok":True,"provider":"groq","model":cfg['ROBOZINHO_LLM_MODEL'],"url":cfg['ROBOZINHO_LLM_URL'],"api_key":redacted})
        except Exception as e:
            return send_json(self, 500, {"error":str(e)})
        return send_json(self, 404, {"error":"not found"})

if __name__ == '__main__':
    port = int(os.getenv('PORT','8080'))
    srv = HTTPServer(('0.0.0.0', port), Handler)
    print(f'Robozinho Robozinho web em http://localhost:{port}')
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
