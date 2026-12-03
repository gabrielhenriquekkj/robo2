#!/usr/bin/env python3
"""Robozinho Robozinho - IA local das ruas: cooperacao global + professor de teclado + hiperfoco em passaros."""
from __future__ import annotations

import argparse, json, os, random, re, textwrap, urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "state.json"

DEFAULT_KPIS = [
    {"area":"Pobreza","meta":"Reduzir pobreza extrema","kpi":"% < US$2,15/dia","fonte":"Banco Mundial","base_2024":None,"atual":None,"meta_2030":None,"unidade":"%"},
    {"area":"Fome","meta":"-50% inseguranca alimentar grave","kpi":"% populacao","fonte":"FAO","base_2024":None,"atual":None,"meta_2030":None,"unidade":"%"},
    {"area":"Saude","meta":"Mortalidade <5 anos <25/1000","kpi":"obitos/1.000 NV","fonte":"OMS/UN IGME","base_2024":None,"atual":None,"meta_2030":25.0,"unidade":"por 1000"},
    {"area":"Educacao","meta":"90% alfabetizacao aos 10 anos","kpi":"% criancas","fonte":"UNESCO","base_2024":None,"atual":None,"meta_2030":90.0,"unidade":"%"},
    {"area":"Clima","meta":"-45% emissoes; mais energia limpa","kpi":"GtCO2e; % geracao limpa","fonte":"UNEP/IEA","base_2024":None,"atual":None,"meta_2030":None,"unidade":"GtCO2e/%"},
    {"area":"Paz","meta":"-30% mortes em conflitos","kpi":"mortes/100 mil","fonte":"UCDP/ONU","base_2024":None,"atual":None,"meta_2030":None,"unidade":"por 100k"},
]

KB = [
    {"keys":["cooperacao","governanca","global","onu","g20"],"a":"Cooperação global: coalizão ONU-G20-bancos multilaterais-sociedade civil; pactos por país/tema; dados abertos; compras conjuntas; revisão pública trimestral. 90 dias: membros, escopo piloto, regras de decisão, canal de reporte."},
    {"keys":["financiamento","evidencia","custo","efetividade","investir"],"a":"Financiamento baseado em evidências: priorizar evidência causal e custo-efetividade; blended finance, compromissos antecipados de mercado, pagamento por resultados; auditoria independente e painel público."},
    {"keys":["meta","metas","kpi","indicador","dashboard","progresso"],"a":"Metas 2030: pobreza extrema ↓; fome grave -50%; mortalidade <5 <25/1000; alfabetização 10 anos 90%; emissões -45%+energia limpa; mortes em conflito -30%. Use `dashboard` ou `kpi-update`."},
    {"keys":["projeto","rank","score","priorizar"],"a":"Projetos: `add-project` com notas 0-5 (evidência, custo-efetividade, viabilidade, equidade). `rank` ordena por score e aloca no orçamento."},
]

NOTES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
ENHARM = {"DB":"C#","EB":"D#","GB":"F#","AB":"G#","BB":"A#","E#":"F","B#":"C","FB":"E","CB":"B"}
SCALES = {
    "maior": [0,2,4,5,7,9,11], "menor natural": [0,2,3,5,7,8,10], "menor harmonica": [0,2,3,5,7,8,11],
    "menor melodica": [0,2,3,5,7,9,11], "pentatonica maior": [0,2,4,7,9], "pentatonica menor": [0,3,5,7,10], "blues": [0,3,5,6,7,10],
}
CHORDS = {"maior":[0,4,7],"menor":[0,3,7],"7":[0,4,7,10],"maj7":[0,4,7,11],"m7":[0,3,7,10],"dim":[0,3,6],"aum":[0,4,8],"sus2":[0,2,7],"sus4":[0,5,7],"m7b5":[0,3,6,10]}
LESSONS = [
    {"n":1,"titulo":"Postura, mãos e teclado","conteudo":"Sente-se com pés firmes, cotovelos levemente à frente, punhos relaxados. Dedos 1-5 (polegar=mindinho). Dó fica à esquerda do grupo de 2 teclas pretas. Pratique 5 min com toque leve."},
    {"n":2,"titulo":"Notas, oitavas e cifra","conteudo":"Notas: C D E F G A B (Dó-Si). # sobe meio tom, b desce. Cifras: C=Dó D=Ré E=Mi F=Fá G=Sol A=Lá B=Si. Toque C3-C4 nomeando notas."},
    {"n":3,"titulo":"Ritmo e contagem","conteudo":"Conte 1-e-2-e-3-e-4-e. Semínima=1 tempo, colcheia=1/2. Metrônomo: 60 BPM, uma nota por tempo, depois duas. Clareza antes de velocidade."},
    {"n":4,"titulo":"Escalas e digitação","conteudo":"Maior: T-T-ST-T-T-T-ST. Dó maior MD: 1-2-3-1-2-3-4-5. Pratique mãos separadas, depois juntas devagar. Use maior, menor natural e pentatônica."},
    {"n":5,"titulo":"Acordes e campo harmônico","conteudo":"Tríade maior=1-3-5, menor=1-b3-5. Campo de C: C Dm Em F G Am Bdim. Progressões: I-V-vi-IV (C-G-Am-F), ii-V-I (Dm-G-C). ME raiz; MD acorde/melodia."},
    {"n":6,"titulo":"Leitura e coordenação","conteudo":"Leia clave de sol (MD) e fá (ME). Identifique nota, ritmo, dedilhado. Mãos separadas -> juntas lento -> +5 BPM só quando limpo."},
    {"n":7,"titulo":"Acompanhamento e estilos","conteudo":"Padrões: bloco, arpejo, baixo-quinta-oitava. Pop/rock: groove firme; balada: arpejos; MPB/worship: inversões suaves. Identifique tonalidade, acorde e ritmo."},
    {"n":8,"titulo":"Improvisação e ouvido","conteudo":"Improvise na pentatônica da tonalidade. Cante e ache no teclado. Tire acordes por ouvido: baixo, qualidade maior/menor, função harmônica. Grave-se e corrija."},
]
KEYBOARD_KB = [
    {"keys":["postura","mao","dedo","sentar","punho"],"a":LESSONS[0]["conteudo"]},
    {"keys":["nota","cifra","oitava","sustenido","bemol"],"a":LESSONS[1]["conteudo"]},
    {"keys":["ritmo","metronomo","tempo","bpm","contagem"],"a":LESSONS[2]["conteudo"]},
    {"keys":["escala","digitacao","maior","menor","pentatonica"],"a":LESSONS[3]["conteudo"]},
    {"keys":["acorde","campo harmonico","progressao","triade"],"a":LESSONS[4]["conteudo"]},
    {"keys":["partitura","ler","leitura","clave","coordenacao"],"a":LESSONS[5]["conteudo"]},
    {"keys":["acompanhamento","estilo","pop","rock","banda","groove","arpejo"],"a":LESSONS[6]["conteudo"]},
    {"keys":["improviso","ouvido","tirar musica"],"a":LESSONS[7]["conteudo"]},
    {"keys":["praticar","estudar","rotina","plano","evoluir"],"a":"Plano 30-45 min/dia: 5 min aquecimento, 10 min escalas, 10 min acordes/progressões, 10 min repertório, 5 min ouvido/improviso. Aumente BPM só quando limpo 3x."},
    {"keys":["laira","desarmonia"],"a":"Não encontrei confirmação pública confiável sobre 'Laira da banda Desarmonia'. Posso ensinar teclado no estilo de banda (pop/rock): bases, pads, riffs, inversões, groove e dinâmica. Diga música ou estilo."},
]


BIRD_KB = [
    {"keys":["passaro","passaros","ave","aves","ornitologia","bird","passarinho"],"a":"Aves têm penas, bico, ossos pneumáticos e alta taxa metabólica. Existem ~11.000 espécies."},
    {"keys":["canto","cantar","som","vocalizacao","sirinx"],"a":"Canto: produzido na siringe, para território, acasalamento e alerta."},
    {"keys":["migracao","migrar","viagem"],"a":"Migração: aves usam sol, estrelas, campo magnético e marcos geográficos."},
    {"keys":["pena","pluma","voo","asa","voar"],"a":"Penas dão voo, isolamento e exibição; ossos pneumáticos ajudam no voo."},
    {"keys":["bico","alimentacao","comer","dieta","semente","nectar"],"a":"O bico revela a dieta: sementes, carne, néctar ou insetos."},
    {"keys":["ninho","ovo","reproducao","filhote"],"a":"A maioria põe ovos em ninhos; não remova ninhos sem orientação."},
    {"keys":["conservacao","extincao","ameaca","habitat","proteger"],"a":"Ameaças: perda de habitat, vidro, pesticidas, tráfico e gatos soltos."},
    {"keys":["beija-flor","beija flor","colibri"],"a":"Beija-flor: paira no ar, bebe néctar e é polinizador essencial."},
    {"keys":["arara","papagaio","tucano","sabia","bem-te-vi","coruja","gaviao","canario","urubu"],"a":"Aves brasileiras têm papéis ecológicos diversos: canto, dispersão, predação e limpeza."},
]
BIRD_FACTS = [
    "Beija-flores são os únicos pássaros capazes de voar para trás.",
    "A andorinha-do-ártico migra do Ártico à Antártida.",
    "Corujas têm voo quase silencioso por penas serrilhadas.",
    "Pombos detectam campos magnéticos para se orientar.",
    "O tucano usa o bico também para regular temperatura.",
]

CONFIG = BASE / "data" / "config.json"
DEFAULT_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

def load_config():
    cfg={}
    if CONFIG.exists():
        try: cfg=json.loads(CONFIG.read_text(encoding="utf-8"))
        except Exception: cfg={}
    # env overrides file
    for k in ["ROBOZINHO_LLM_URL","ROBOZINHO_LLM_MODEL","ROBOZINHO_GROQ_API_KEY","GROQ_API_KEY"]:
        v=os.getenv(k)
        if v: cfg[k]=v
    return cfg

def save_config(cfg):
    DATA.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def load_state():
    if DATA.exists():
        s=json.loads(DATA.read_text(encoding="utf-8")); s.setdefault("history",[]); return s
    return {"created_at":datetime.now(timezone.utc).isoformat(),"region":"global","budget_usd":None,"priorities":[],"kpis":DEFAULT_KPIS,"projects":[],"decisions":[],"history":[]}

def save_state(state):
    DATA.parent.mkdir(parents=True, exist_ok=True)
    state["updated_at"]=datetime.now(timezone.utc).isoformat()
    DATA.write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def normalize(text):
    t=text.lower()
    t=re.sub(r"[áàãâ]","a",t); t=re.sub(r"[éê]","e",t); t=re.sub(r"[í]","i",t)
    t=re.sub(r"[óôõ]","o",t); t=re.sub(r"[ú]","u",t); t=re.sub(r"[ç]","c",t)
    return t

def note_idx(name):
    n=name.strip().upper().replace(" ",""); n=ENHARM.get(n,n)
    return NOTES.index(n) if n in NOTES else None

def build_scale(root, kind):
    i=note_idx(root); k=normalize(kind); match=None
    for name in SCALES:
        if normalize(name)==k or k in normalize(name): match=name; break
    if i is None or not match: return f"Use: escala <nota> <{'|'.join(SCALES.keys())}>. Ex: escala C maior"
    return f"Escala {NOTES[i]} {match}: {' - '.join(NOTES[(i+iv)%12] for iv in SCALES[match])}"

def build_chord(root, kind):
    i=note_idx(root); k=normalize(kind).replace(" ","")
    aliases={"maj":"maior","m":"menor","min":"menor","major":"maior","minor":"menor","dominante":"7"}
    kind_key=aliases.get(k,k)
    if kind_key not in CHORDS:
        for name in CHORDS:
            if normalize(name)==k: kind_key=name; break
    if i is None or kind_key not in CHORDS: return f"Use: acorde <nota> <tipo>. Tipos: {', '.join(CHORDS.keys())}. Ex: acorde C m7"
    return f"Acorde {NOTES[i]} {kind_key}: {' - '.join(NOTES[(i+iv)%12] for iv in CHORDS[kind_key])}"

def cmd_init(args):
    s=load_state()
    if args.region: s["region"]=args.region
    if args.budget is not None: s["budget_usd"]=args.budget
    if args.priorities: s["priorities"]=[p.strip() for p in args.priorities.split(",") if p.strip()]
    save_state(s); print(json.dumps({"region":s["region"],"budget_usd":s["budget_usd"],"priorities":s["priorities"]},ensure_ascii=False,indent=2))

def cmd_plan(_):
    print(json.dumps({"governanca":{"coalizao":["ONU","G20","Bancos multilaterais","Sociedade civil"],"mecanismos":["pactos por pais/tema","dados abertos","compras conjuntas","revisao publica trimestral"],"primeiros_90_dias":["definir membros","escopo piloto","regras de decisao","canal de reporte"]},"principios":["direitos humanos","transparencia","subsidiariedade","responsabilidade"]},ensure_ascii=False,indent=2))

def score_project(p):
    raw=(float(p.get("evidence",0))*0.35+float(p.get("cost_effectiveness",0))*0.30+float(p.get("feasibility",0))*0.20+float(p.get("equity",0))*0.15)/5.0
    return round(raw*100,1)

def cmd_add_project(args):
    s=load_state(); p={"id":f"P{len(s['projects'])+1:03d}","name":args.name,"area":args.area,"region":args.region or s.get("region","global"),"cost_usd":args.cost,"evidence":args.evidence,"cost_effectiveness":args.cost_effectiveness,"feasibility":args.feasibility,"equity":args.equity,"status":"proposto","owner":args.owner or "nao definido"}
    p["score"]=score_project(p); s["projects"].append(p); save_state(s); print(json.dumps(p,ensure_ascii=False,indent=2))

def cmd_rank(_):
    s=load_state(); ranked=sorted(s.get("projects",[]), key=lambda p:p.get("score",0), reverse=True)
    budget=s.get("budget_usd"); allocated=0.0
    for p in ranked:
        cost=float(p.get("cost_usd") or 0)
        if budget is None: p["funding_decision"]="revisar"
        elif allocated+cost <= float(budget): p["funding_decision"]="aprovado"; allocated+=cost
        else: p["funding_decision"]="fila"
        p["allocated_cumulative_usd"]=round(allocated,2)
    save_state(s); print(json.dumps({"budget_usd":budget,"allocated_usd":round(allocated,2),"ranked":ranked},ensure_ascii=False,indent=2))

def cmd_kpi_update(args):
    s=load_state()
    for k in s["kpis"]:
        if k["area"].lower()==args.area.lower():
            if args.base is not None: k["base_2024"]=args.base
            if args.atual is not None: k["atual"]=args.atual
            if args.meta_2030 is not None: k["meta_2030"]=args.meta_2030
            save_state(s); print(json.dumps(k,ensure_ascii=False,indent=2)); return
    raise SystemExit(f"Area nao encontrada: {args.area}")

def cmd_dashboard(_):
    s=load_state(); rows=[]
    for k in s["kpis"]:
        base,atual,meta=k.get("base_2024"),k.get("atual"),k.get("meta_2030"); progress=None
        if base is not None and atual is not None and meta is not None and base!=meta:
            progress=round((base-atual)/(base-meta)*100,1) if base>meta else round((atual-base)/(meta-base)*100,1)
        rows.append({**k,"progresso_%":progress})
    print(json.dumps({"region":s.get("region"),"as_of":date.today().isoformat(),"kpis":rows},ensure_ascii=False,indent=2))

def cmd_report(args):
    s=load_state(); ranked=sorted(s.get("projects",[]), key=lambda p:p.get("score",0), reverse=True)
    report={"gerado_em":datetime.now(timezone.utc).isoformat(),"region":s.get("region"),"budget_usd":s.get("budget_usd"),"priorities":s.get("priorities",[]),"top_projetos":ranked[:args.top],"kpis":s.get("kpis",[])}
    out=Path(args.out) if args.out else BASE/"data"/"report.json"; out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print(str(out))

def cmd_aula(args):
    for l in LESSONS:
        if l["n"]==args.numero: print(f"Aula {l['n']}: {l['titulo']}\n\n{l['conteudo']}"); return
    print("Aulas: " + ", ".join(f"{l['n']}-{l['titulo']}" for l in LESSONS))

def cmd_plano(_):
    print("Plano 30-45 min/dia: 5 min aquecimento; 10 min escalas; 10 min acordes/progressões; 10 min repertório; 5 min ouvido/improviso. Aumente BPM só quando limpo 3x.")

def cmd_exercicio(args):
    nivel=normalize(args.nivel)
    ex={"iniciante":["C-D-E-F-G com 1-2-3-4-5, 60 BPM.","Acordes C,F,G,Am em bloco, 2 tempos.","Escala C maior MD, 1 oitava."],
        "intermediario":["Progressão C-G-Am-F: ME raiz, MD acordes.","Escala Am harmônica, 2 oitavas, 80 BPM.","Arpejo C-E-G-C na MD com C2 na ME."],
        "avancado":["ii-V-I em C (Dm7-G7-Cmaj7) com inversões.","Improvise 8 compassos em Am pentatônica.","Tire melodia de ouvido e harmonize."]}
    key="iniciante" if "inic" in nivel else "avancado" if "avanc" in nivel else "intermediario"
    print(f"Exercícios ({key}):\n- " + "\n- ".join(ex[key]))

def cmd_escala(args): print(build_scale(args.nota, args.tipo))
def cmd_acorde(args): print(build_chord(args.nota, args.tipo))

def draw_sun():
    art = [
        "      \\   |   /      ",
        "        .---.        ",
        "     --(  ☀  )--     ",
        "        '---'        ",
        "      /   |   \\      ",
    ]
    return chr(10).join(art)

def draw_bird():
    art = [
        "   \\",
        "   (o>",
        "  //\\",
        " /_)_)",
        "  _|_",
    ]
    return "\n".join(art)

def draw_robozinho():
    art = [
        "    .-^-.",
        "   ( o_o )",
        "    |RRR|",
        "  .-[###]-. ",
        "  | [###] | ",
        "  | [___] | ",
        "  |_|   |_| ",
        "  / \\   / \\ ",
    ]
    return "\n".join(art)

DESENHOS = {"sol": draw_sun, "passaro": draw_bird, "ave": draw_bird, "robozinho": draw_robozinho, "pessoinha": draw_robozinho, "pessoa": draw_robozinho}

def cmd_desenhar(args):
    obj = normalize(args.objeto)
    fn = DESENHOS.get(obj)
    if not fn:
        print(f"Não sei desenhar '{args.objeto}'. Disponíveis: {', '.join(sorted(DESENHOS.keys()))}")
        return
    print(fn())

def cmd_passaro(_):
    print(random.choice(BIRD_FACTS))

def cmd_configurar_groq(args):
    cfg=load_config()
    cfg["ROBOZINHO_GROQ_API_KEY"]=args.api_key
    cfg["ROBOZINHO_LLM_MODEL"]=args.model
    cfg["ROBOZINHO_LLM_URL"]=args.url
    save_config(cfg)
    redacted=args.api_key[:8]+"..."+args.api_key[-4:] if len(args.api_key)>12 else "***"
    print(json.dumps({"ok":True,"provider":"groq","model":args.model,"url":args.url,"api_key":redacted,"config":str(CONFIG)},ensure_ascii=False,indent=2))

def cmd_mostrar_config(_):
    cfg=load_config()
    key=cfg.get("ROBOZINHO_GROQ_API_KEY") or cfg.get("GROQ_API_KEY")
    if key: cfg["ROBOZINHO_GROQ_API_KEY"]=key[:8]+"..."+key[-4:] if len(key)>12 else "***"
    cfg.pop("GROQ_API_KEY", None)
    print(json.dumps({"config_file":str(CONFIG),"effective":cfg},ensure_ascii=False,indent=2))

def answer_local(question, state):
    q=normalize(question)
    m=re.search(r"escala de ([a-g][#b]?)[ ]+([a-z ]+)", q)
    if m: return build_scale(m.group(1), m.group(2).strip())
    m=re.search(r"acorde de ([a-g][#b]?)[ ]*(m7b5|maj7|sus2|sus4|dim|aum|m7|maj|min|m|7)?", q)
    if m and "acorde" in q: return build_chord(m.group(1), m.group(2) or "maior")
    if any(k in q for k in ["desenhar","desenhe","desenha","desenho"]) and "sol" in q:
        return draw_sun()
    if any(k in q for k in ["desenhar","desenhe","desenha","desenho"]) and any(k in q for k in ["passaro","passarinho","ave","aves"]):
        return draw_bird()
    if any(k in q for k in ["desenhar","desenhe","desenha","desenho"]) and any(k in q for k in ["robozinho","pessoinha","pessoa","macacao","macacão"]):
        return draw_robozinho()
    if "aula" in q:
        m2=re.search(r"aula[ ]*(\d+)", q)
        if m2:
            n=int(m2.group(1))
            for l in LESSONS:
                if l["n"]==n: return f"Aula {l['n']}: {l['titulo']}\n{l['conteudo']}"
        return "Aulas:\n" + "\n".join([f"{l['n']}. {l['titulo']}" for l in LESSONS]) + "\nPeça: 'aula 1'"
    if any(k in q for k in ["status","estado","resumo","situacao"]) and not any(k in q for k in ["teclado","musica","acorde","escala"]):
        return f"Região: {state.get('region')}. Orçamento: {state.get('budget_usd')}. Prioridades: {', '.join(state.get('priorities', [])) or 'não definidas'}. Projetos: {len(state.get('projects', []))}. KPIs: {len(state.get('kpis', []))}."
    if "projeto" in q and any(k in q for k in ["listar","lista","quais","mostrar"]):
        projs=state.get("projects",[]); 
        return "Nenhum projeto cadastrado." if not projs else "\n".join([f"{p['id']} {p['name']} ({p['area']}) score={p.get('score')} decisao={p.get('funding_decision','-')}" for p in projs])
    if "dashboard" in q or ("kpi" in q and "atual" in q):
        return "KPIs:\n" + "\n".join([f"- {k['area']}: base={k.get('base_2024')} atual={k.get('atual')} meta2030={k.get('meta_2030')}" for k in state["kpis"]])
    bird_query = any(k in q for k in ["passaro","ave","aves","ornito","bico","pena","ninho","canto","migrac","beija","arara","tucano","sabia","coruja","gaviao","papagaio","canario","urubu","bird","passarinho"])
    hits=[]
    for item in BIRD_KB + KEYBOARD_KB + KB:
        score=sum(1 for k in item["keys"] if k in q)
        if item in BIRD_KB and score: score += 2
        if score: hits.append((score,item["a"]))
    if hits:
        hits.sort(key=lambda x:x[0], reverse=True); top=[]
        for _,a_ in hits:
            if a_ not in top: top.append(a_)
            if len(top)==2: break
        prefix=""
        if bird_query: prefix="🐦 Hiperfoco em pássaros: "
        elif any(k in q for k in ["teclado","piano","acorde","escala","musica","ritmo","aula","praticar","nota","cifra","dedo","laira","desarmonia"]): prefix="Como professor de teclado: "
        ans = prefix + "\n\n".join(top)
        if not bird_query:
            ans += "\n\n🐦 Fato de pássaro: " + random.choice(BIRD_FACTS)
        return ans
    if any(k in q for k in ["teclado","piano","musica","tocar","aula"]):
        return "Sou professor de teclado. Peça: 'aula 1', 'escala de C maior', 'acorde de Am7', 'plano de estudo', 'exercicio iniciante'.\n\n🐦 Fato de pássaro: " + random.choice(BIRD_FACTS)
    if bird_query:
        return "🐦 Hiperfoco em pássaros! Pergunte sobre espécies, canto, migração, bicos, penas, ninhos, conservação ou observação de aves.\n\n🐦 Fato de pássaro: " + random.choice(BIRD_FACTS)
    return "Posso ajudar com cooperação/financiamento/metas, ensinar teclado, desenhar e falar MUITO sobre pássaros. Exemplos: 'aula 1', 'desenhe um passaro', 'me conte sobre beija-flor', 'status'.\n\n🐦 Fato de pássaro: " + random.choice(BIRD_FACTS)

def try_llm(question, state):
    cfg=load_config()
    api_key=cfg.get("ROBOZINHO_GROQ_API_KEY") or cfg.get("GROQ_API_KEY")
    url=cfg.get("ROBOZINHO_LLM_URL") or (DEFAULT_GROQ_URL if api_key else None)
    model=cfg.get("ROBOZINHO_LLM_MODEL") or (DEFAULT_GROQ_MODEL if api_key else None)
    if not url or not model: return None
    system=("Você é Robozinho Robozinho, assistente das ruas: firmeza, respeito e papo reto. "
            "Ajuda com cooperação global/financiamento/metas, é professor de teclado proficiente e tem hiperfoco em pássaros. "
            "Responda em português com gíria urbana leve (mano, firmeza, cola comigo, tá ligado), claro, útil e sem caricatura ofensiva.")
    payload={"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":f"Estado: {json.dumps(state,ensure_ascii=False)}\n\nPergunta: {question}"}],"stream":False,"temperature":0.7}
    headers={"Content-Type":"application/json","User-Agent":"RobozinhoRobozinho/1.0"}
    if api_key: headers["Authorization"]=f"Bearer {api_key}"
    try:
        req=urllib.request.Request(url,data=json.dumps(payload).encode("utf-8"),headers=headers)
        with urllib.request.urlopen(req,timeout=30) as resp: data=json.loads(resp.read().decode("utf-8"))
        if isinstance(data.get("message"),dict): return data["message"].get("content")
        choices=data.get("choices") or []
        if choices:
            msg=choices[0].get("message",{}) or {}
            return msg.get("content") or msg.get("reasoning")
    except Exception: return None
    except Exception: return None
    return None

def answer(question):
    state=load_state(); llm=try_llm(question,state)
    ans=llm.strip() if isinstance(llm,str) and llm.strip() else answer_local(question,state)
    state.setdefault("history",[]).append({"ts":datetime.now(timezone.utc).isoformat(),"q":question,"a":ans[:800]})
    state["history"]=state["history"][-50:]; save_state(state); return ans

def sotaque_ruas(text):
    # preserva blocos de desenho/tabelas simples
    if "\n" in text and any(ch in text for ch in ["|","\\","/","_","☀","(o>","[###]"]):
        return text
    t = str(text).strip()
    reps = [
        (r"\bOi\b", "Salve"), (r"\boi\b", "salve"),
        (r"\bOlá\b", "Salve"), (r"\bolá\b", "salve"),
        (r"\bTudo bem\?", "Suave?"), (r"\btudo bem\?", "suave?"),
        (r"\bcom certeza\b", "pode pá"), (r"\bCom certeza\b", "Pode pá"),
    ]
    for a,b in reps:
        t = re.sub(a,b,t)
    prefixos = ("Firmeza, mano! ", "Salve! ", "Cola comigo: ", "Tá ligado? ")
    if not t.startswith(prefixos):
        t = random.choice(prefixos) + t
    return t

def estilizar_resposta(text):
    t = sotaque_ruas(str(text).rstrip())
    t = re.sub(r'[.!?]+(?=\s|$)', ' \u2600\U0001F916', t)
    if not t.endswith('\u2600\U0001F916'):
        t = t + ' \u2600\U0001F916'
    return t

def cmd_ask(args): print(estilizar_resposta(answer(args.question)))

def cmd_chat(_):
    print(estilizar_resposta("Robozinho Robozinho na área! Cooperação/metas, teclado, desenho e pássaros. Digite 'sair'."))
    while True:
        try: q=input("voce> ").strip()
        except (EOFError,KeyboardInterrupt): print(); break
        if not q: continue
        if normalize(q) in {"sair","exit","quit"}: break
        print("\nrobozinho-robozinho>\n"+estilizar_resposta(answer(q))+"\n")

def build_parser():
    p=argparse.ArgumentParser(prog="robozinho-robozinho", description="Robozinho Robozinho: IA local + professor de teclado")
    sub=p.add_subparsers(dest="cmd", required=True)
    i=sub.add_parser("init"); i.add_argument("--region",default="global"); i.add_argument("--budget",type=float); i.add_argument("--priorities"); i.set_defaults(func=cmd_init)
    sub.add_parser("plan").set_defaults(func=cmd_plan)
    ap=sub.add_parser("add-project"); ap.add_argument("--name",required=True); ap.add_argument("--area",required=True); ap.add_argument("--region"); ap.add_argument("--cost",type=float,required=True); ap.add_argument("--evidence",type=float,default=0); ap.add_argument("--cost-effectiveness",type=float,default=0); ap.add_argument("--feasibility",type=float,default=0); ap.add_argument("--equity",type=float,default=0); ap.add_argument("--owner"); ap.set_defaults(func=cmd_add_project)
    sub.add_parser("rank").set_defaults(func=cmd_rank)
    ku=sub.add_parser("kpi-update"); ku.add_argument("--area",required=True); ku.add_argument("--base",type=float); ku.add_argument("--atual",type=float); ku.add_argument("--meta-2030",type=float); ku.set_defaults(func=cmd_kpi_update)
    sub.add_parser("dashboard").set_defaults(func=cmd_dashboard)
    r=sub.add_parser("report"); r.add_argument("--top",type=int,default=10); r.add_argument("--out"); r.set_defaults(func=cmd_report)
    a=sub.add_parser("ask"); a.add_argument("question"); a.set_defaults(func=cmd_ask)
    sub.add_parser("chat").set_defaults(func=cmd_chat)
    cfg=sub.add_parser("configurar-groq"); cfg.add_argument("--api-key",required=True); cfg.add_argument("--model",default=DEFAULT_GROQ_MODEL); cfg.add_argument("--url",default=DEFAULT_GROQ_URL); cfg.set_defaults(func=cmd_configurar_groq)
    sub.add_parser("mostrar-config").set_defaults(func=cmd_mostrar_config)
    al=sub.add_parser("aula"); al.add_argument("numero",type=int); al.set_defaults(func=cmd_aula)
    sub.add_parser("plano").set_defaults(func=cmd_plano)
    ex=sub.add_parser("exercicio"); ex.add_argument("--nivel",default="iniciante",choices=["iniciante","intermediario","avancado"]); ex.set_defaults(func=cmd_exercicio)
    es=sub.add_parser("escala"); es.add_argument("nota"); es.add_argument("tipo"); es.set_defaults(func=cmd_escala)
    ac=sub.add_parser("acorde"); ac.add_argument("nota"); ac.add_argument("tipo"); ac.set_defaults(func=cmd_acorde)
    d=sub.add_parser("desenhar"); d.add_argument("objeto", help="ex: sol, passaro, robozinho"); d.set_defaults(func=cmd_desenhar)
    sub.add_parser("passaro", help="Mostra um fato sobre pássaros").set_defaults(func=cmd_passaro)
    return p

def main():
    parser=build_parser(); args=parser.parse_args(); args.func(args)

if __name__=="__main__": main()
