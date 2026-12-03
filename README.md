# Robozinho Robozinho

IA local (CLI) para **cooperação global**, **financiamento baseado em evidências** e **metas/KPIs**. Funciona offline com base local; opcionalmente usa LLM via API compatível OpenAI/Ollama.

## Rodar

```bash
cd /home/ifmt-aluno/robozinho_global
python3 robozinho_robozinho.py chat
```

Ou pergunta única:

```bash
python3 robozinho_robozinho.py ask "como priorizar projetos com orçamento limitado?"
```

## Comandos

```bash
python3 robozinho_robozinho.py init --region "Global" --budget 1000000000 --priorities "saude,educacao,clima"
python3 robozinho_robozinho.py plan
python3 robozinho_robozinho.py add-project --name "Vacinação comunitária" --area Saude --cost 50000000 --evidence 5 --cost-effectiveness 5 --feasibility 4 --equity 5
python3 robozinho_robozinho.py rank
python3 robozinho_robozinho.py kpi-update --area Saude --base 37 --atual 35 --meta-2030 25
python3 robozinho_robozinho.py dashboard
python3 robozinho_robozinho.py report --out data/report.json
```

## LLM opcional

Se quiser respostas geradas por modelo externo/local, defina:

```bash
export ROBOZINHO_LLM_URL="http://localhost:11434/v1/chat/completions"
export ROBOZINHO_LLM_MODEL="llama3.1"
python3 robozinho_robozinho.py chat
```

Sem essas variáveis, o Robozinho Robozinho responde com motor local baseado em regras + estado em `data/state.json`.
