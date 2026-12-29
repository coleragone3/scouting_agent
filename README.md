<div align="center">

# ⚾ Baseball Scouting Agent

**An AI-powered assistant for MLB player statistics and scouting insights**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776ab.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991.svg?style=for-the-badge&logo=openai&logoColor=white)](https://openai.com)
[![DuckDB](https://img.shields.io/badge/DuckDB-Embedded-FFF000.svg?style=for-the-badge&logo=duckdb&logoColor=black)](https://duckdb.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

<br/>

<img src="assets/demo.svg" alt="Demo" width="700"/>

<br/>

*Ask questions in plain English. Get stats with citations.*

[Getting Started](#-getting-started) •
[Features](#-features) •
[How It Works](#-how-it-works) •
[Examples](#-examples)

</div>

---

## ✨ Features

<table>
<tr>
<td width="50%">

### 🗣️ Natural Language Queries
Ask questions like you would to a baseball expert. No SQL knowledge required.

```
"Who had more WAR, Judge or Ohtani?"
"List the top 5 pitchers by strikeouts"
"Compare Mookie Betts and Trea Turner"
```

</td>
<td width="50%">

### 📊 Cited Responses
Every answer includes specific numbers from the data, so you can trust the results.

```
Aaron Judge hit .322 with 58 HR in 2024,
posting an OPS of 1.159 and 10.6 WAR.
```

</td>
</tr>
<tr>
<td width="50%">

### 🔧 Flexible Tools
The agent uses three tools to answer any question:
- **fetch_player_stats** - Look up a specific player
- **run_sql** - Complex queries and leaderboards
- **compare_players** - Side-by-side comparisons

</td>
<td width="50%">

### ⚡ Fast Local Database
Data is cached in DuckDB after first download. Subsequent queries are instant.

```
First run:  ~60s (downloading)
After:      <1s  (cached locally)
```

</td>
</tr>
</table>

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- OpenAI API key

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/scouting_agent.git
cd scouting_agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up your API key
cp .env.example .env
# Edit .env and add: OPENAI_API_KEY=sk-...
```

### First Run

```bash
# Initialize database (downloads 2024 MLB stats)
python main.py --init-only

# Start the agent
python main.py
```

---

## 💬 Examples

<details>
<summary><b>🔍 Player Lookup</b></summary>

```
You: What was Shohei Ohtani's batting average in 2024?

Agent: Shohei Ohtani hit .310 in 2024. He had an outstanding season with:
• 54 home runs (most in NL)
• 130 RBI
• .390 OBP / .646 SLG / 1.036 OPS
• 9.2 WAR

This was his first season as a full-time DH after Tommy John surgery.
```

</details>

<details>
<summary><b>⚔️ Player Comparison</b></summary>

```
You: Compare Aaron Judge and Shohei Ohtani in 2024

Agent: Here's how the two MVP candidates compared in 2024:

                Judge       Ohtani
AVG             .322        .310
HR              58          54
RBI             144         130
OPS             1.159       1.036
WAR             10.6        9.2

Judge had the edge in power numbers and overall value, while both
had historically great seasons. Judge won AL MVP; Ohtani won NL MVP.
```

</details>

<details>
<summary><b>📈 Leaderboards</b></summary>

```
You: Who were the top 5 players by WAR in 2024?

Agent: The top 5 position players by WAR in 2024:

1. Aaron Judge (NYY) - 10.6 WAR
2. Shohei Ohtani (LAD) - 9.2 WAR
3. Bobby Witt Jr. (KC) - 8.4 WAR
4. Juan Soto (NYY) - 7.8 WAR
5. Mookie Betts (LAD) - 7.3 WAR
```

</details>

<details>
<summary><b>🚫 Handling Limitations</b></summary>

```
You: How did Mike Trout perform in college?

Agent: I don't have college baseball data - Mike Trout was actually
drafted out of high school in 2009 and never played college ball.
My database only contains 2024 MLB regular season statistics.
```

</details>

---

## 🏗️ How It Works

```
┌──────────────────────────────────────────────────────────────────┐
│                        YOUR QUESTION                              │
│            "Who led the AL in home runs in 2024?"                 │
└────────────────────────────┬─────────────────────────────────────┘
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│                     AGENT LOOP (agent.py)                         │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  while not done:                                            │  │
│  │    response = openai.chat(messages, tools)                  │  │
│  │    if tool_calls:                                           │  │
│  │      execute tools → append results                         │  │
│  │    else:                                                    │  │
│  │      return final answer ✓                                  │  │
│  └────────────────────────────────────────────────────────────┘  │
└────────────────────────────┬─────────────────────────────────────┘
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│                        TOOLS (tools.py)                           │
│                                                                   │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│   │ fetch_player │  │   run_sql    │  │   compare_players    │   │
│   │    _stats    │  │  (read-only) │  │                      │   │
│   └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘   │
└──────────┼─────────────────┼────────────────────┼────────────────┘
           └─────────────────┼────────────────────┘
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│                    DuckDB (data/scouting.db)                      │
│                                                                   │
│   📊 batting_stats    │   📊 pitching_stats                       │
│   Name, Team, AVG,    │   Name, Team, ERA,                        │
│   HR, RBI, WAR...     │   WHIP, K, WAR...                         │
└──────────────────────────────────────────────────────────────────┘
                             ▲
                             │ (cached after first download)
┌────────────────────────────┴─────────────────────────────────────┐
│                      pybaseball (data source)                     │
│                   batting_stats() • pitching_stats()              │
└──────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
scouting_agent/
├── 📄 main.py              # CLI entry point
├── 📄 requirements.txt     # Dependencies
├── 📄 .env.example         # API key template
│
├── 📁 src/
│   ├── agent.py            # LLM tool-calling loop
│   ├── tools.py            # Tool definitions & implementations
│   ├── db.py               # DuckDB setup & data loading
│   └── config.py           # Configuration
│
├── 📁 tests/
│   ├── questions.json      # 15 test questions
│   └── eval.py             # Scoring script
│
├── 📁 data/
│   └── scouting.db         # DuckDB database (gitignored)
│
└── 📁 assets/
    └── demo.svg            # Animated demo for README
```

---

## 🧪 Evaluation

Run the test suite against 15 curated questions:

```bash
# Full evaluation
python tests/eval.py

# Verbose mode (see full responses)
python tests/eval.py -v

# Run specific questions
python tests/eval.py -q 1 2 3

# Save results to JSON
python tests/eval.py -o results.json
```

**Question categories:**
| Category | Count | Tests |
|----------|-------|-------|
| Lookup | 5 | Basic player stat retrieval |
| Comparison | 4 | Head-to-head player comparisons |
| Aggregation | 4 | Leaderboards and rankings |
| Unanswerable | 2 | Graceful handling of data limitations |

---

## ⚠️ Limitations

| Limitation | Details |
|------------|---------|
| **Data Scope** | 2024 MLB regular season only |
| **No Historical** | Can't compare across years |
| **No Minor Leagues** | MLB data only |
| **No Playoffs** | Regular season stats |
| **Name Matching** | Use full names ("Aaron Judge" not "Judge") |
| **First Run** | ~60s to download data |

---

## 🛠️ Design Decisions

<details>
<summary><b>Why DuckDB instead of querying pybaseball directly?</b></summary>

- pybaseball makes HTTP requests on every call (slow, rate-limited)
- DuckDB is embedded—no server needed
- SQL gives the LLM flexible querying power
- Data persists across runs

</details>

<details>
<summary><b>Why a manual tool loop instead of LangChain?</b></summary>

- The loop is ~30 lines of code—easy to understand and debug
- No framework dependencies to manage
- Full control over error handling and retries
- Easier to explain in an interview setting

</details>

---

## 📜 License

MIT © 2024

---

<div align="center">

**Built with** ⚾ **by a baseball fan**

*Data provided by [pybaseball](https://github.com/jldbc/pybaseball) via Baseball Reference and Baseball Savant*

</div>
