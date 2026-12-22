# Module 8 Cheat Sheet: Agentic Orchestration & MCP

[![An old telephone exchange. At the back, from left to right: a clerk with forms, a large switchboard with sockets and an operator, and two counters named bankdata and rates. In front: an adviser at a desk with a telephone, a table with a notepad and coin jars, a red letterbox, and a glass kitchen with a pan and a timer.](maps/module-08.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-08.html)

A model can talk about anything, but it doesn't know what is in account ACC-1002. ☎️ So you gave it a telephone. In this module you built the exchange: a list of numbers it may call, a clerk who checks every request, a notepad for the conversation, and one small kitchen where foreign code may cook. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-08.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The adviser with the phone | The model | It reads the question and writes down which tool it wants. It never walks into a department itself: it only asks. | Lab 73 |
| 2 | The switchboard | The agent gateway | It knows every approved number, connects the call and writes it in the logbook. It lets the model ask again, up to five rounds, until the answer is complete. | Labs 73 and 74 |
| 3 | The forms office | The contracts | Every request and every answer must fit its form. A wrong one comes back with a note, and the model may correct itself twice. | Lab 75 |
| 4 | Two departments, one kind of plug | The MCP servers | `bankdata` reads accounts and policies, and can't change a thing. `rates` converts money and knows the fees. The same plug, MCP, fits both. | Labs 71 and 72 |
| 5 | The test kitchen | The sandbox | Code that a model wrote runs here: no network, no files, no secrets, and the timer stops it after 5 seconds. | Lab 77 |
| 6 | The notepad and the coin jars | Redis | The notepad remembers a conversation for 30 quiet minutes. The jars hold each agent's budget, so a loud one can't use up everybody's turn. | Labs 76 and 79 |
| 7 | The letterbox with a seal check | The webhook gateway | A pull request opens, Gitea sends a sealed letter, and an agent starts reading by itself. A wrong seal goes in the bin. | Lab 78 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. Everything with `localhost:8080` needs the first line open in a second terminal. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl port-forward -n ai-agents svc/agent-gateway 8080:80` | The line to the gateway. Leave it open in a second terminal, and start it again after every rollout |
| `curl -s localhost:8080/healthz` | All well? You want `"circuit":"closed"` |
| `curl -s localhost:8080/tools \| jq -r '.[].name'` | Which tools may agents call? There should be six |
| `curl -s localhost:8080/ask -H "Content-Type: application/json" -d '{"question": "Convert the balance of account ACC-1002 to US dollars."}' \| jq` | Asks a question. The `trace` shows every step the model took |
| `curl -s localhost:8080/call -H "Content-Type: application/json" -d '{"tool": "rates__convert", "arguments": {"amount": 100, "from_currency": "GBP", "to_currency": "EUR"}}' \| jq` | Calls one tool yourself, without the model |
| `kubectl logs -n ai-agents deploy/agent-gateway \| grep AUDIT \| tail -3` | The logbook. Two copies are running, and this shows one of them |
| `curl -s localhost:8080/sessions/lena-chat \| jq` then `curl -s -X DELETE localhost:8080/sessions/lena-chat \| jq` | Reads the notepad of one chat / throws it away |
| `curl -s localhost:8080/budget/intern \| jq` | How many coins does this agent have left? |
| `uv run --with mcp==2.3.0 python apps/mcp-rates/try_stdio.py` | Talks to the rates desk on your own machine, without the cluster |
| `kubectl delete -k apps/swarm` then `kubectl apply -k apps/swarm` then `kubectl logs -n ai-agents job/swarm-run` | The rush hour: clears the last run, sends 40 requests, then reads the report |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| MCP | One standard plug between an AI and its tools |
| Host, client, server | The app that asks / one line / the program that answers |
| Tool, resource, prompt | Something to do / something to read / a ready-made question |
| stdio, Streamable HTTP | A private line on one machine / a web address for everyone |
| Tool call | The model asks for a tool. Your code decides and runs it |
| Agent loop | Ask, run the tool, look at the result, ask again. With a step limit |
| Allow-list | What is on it may be called. Everything else is refused |
| Session, TTL | One conversation / how long it is kept |
| Sandbox, canary | A room with locked doors / a test that tries each lock |
| Webhook, HMAC | A message when something happens / the seal that proves the sender |
| Token bucket, 429 | A jar that refills slowly / “too many requests, please wait” |
| Circuit breaker | After three failures, stop calling for 30 seconds |
| p50, p95 | Half of the requests were faster / 95 of 100 were faster |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `connection refused` on port 8080 | The gateway restarted, and your line still points to the old Pod | Start the `port-forward` again in the second terminal (Labs 73 to 80) |
| The number is made up, and no tool was called | vLLM runs without tool calling | `flux reconcile helmrelease vllm -n ai-serving`, then wait for the new Pod (Lab 73) |
| A tool is missing from the list | The gateway was up before that server | `kubectl rollout restart deployment agent-gateway -n ai-agents`, so both copies read it again (Labs 73 and 77) |
| “has no contract”, for every call | The name differs from the catalogue | It has two underscores: `bankdata__get_account` (Lab 75) |
| `503`, and the circuit says `open` | The model failed three times in a row | Wait 30 seconds. Still open? Look for the rule `allow-model-server` (Lab 79) |
| `429` after one single question | It was a long one, and the token jar is below zero | Look at `/budget/<agent>`, and give it a minute (Lab 79) |
| `bad signature`, but the letter is from Gitea | The two secrets are not the same | Put the same value in `gitea-webhook` and in the webhook's settings (Lab 78) |

## 💼 Interview questions

1. **"How does a language model use a tool?"** "It doesn't run anything itself. It gets a list of tools with descriptions and answers with a request: this tool, these arguments. My code checks the request, runs it and gives the result back, until the model answers in words." (Labs 73 and 74)
2. **"Why not give the model one tool that runs any SQL?"** "Because then it can read any table, and a trick question is enough. Each of my tools runs one fixed query with parameters, on a read-only connection." (Lab 72)
3. **"How do you protect an agent that reads text from strangers?"** "I take its tools away. Our pull request reviewer can read the change and write a comment, and nothing else. Whatever the text tells it to do, there is no tool to do it with." (Lab 78)
4. **"One client floods your AI platform. What happens to the others?"** "Nothing. Each agent has its own budget in requests and in model tokens, counted in Redis for all copies of the gateway. The loud one gets a 429 and the time to wait." (Labs 79 and 80)

## ☎️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 71 | The rates desk, your first MCP server |
| 72 | Bank data over MCP, read-only |
| 73 | The gateway, and the model's first tool call |
| 74 | Your own agent loop, next to LangChain |
| 75 | A form for every request and every answer |
| 76 | A notepad in Redis |
| 77 | A kitchen for code you can't trust |
| 78 | Letters from Gitea that wake an agent |
| 79 | Budgets, and a breaker for the model |
| 80 | Rush hour with 200 requests |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/agent-gateway/` | the loop, the contracts, the limits, the list of numbers |
| `apps/mcp-*/` | rates, bankdata, sandbox: the departments |
| `apps/` | webhook-gateway, stand-ins, swarm |

Fell behind, or something got tangled? No stress: [snapshot lab-80 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-80).

## 👉 Next: Module 9, Observability, Resilience & FinOps

The lines are busy and nobody has complained yet. But would you notice if something went wrong? In Module 9 you build the control room, and Lab 81 switches on the first screen 📺
