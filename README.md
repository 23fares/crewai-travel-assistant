# 🌍 CrewAI Multi-Agent Travel Assistant

![Python](https://img.shields.io/badge/Python-3.11--3.13-blue?logo=python&logoColor=white)
![CrewAI](https://img.shields.io/badge/Framework-CrewAI-FF4B4B)
![Gemini](https://img.shields.io/badge/LLM-Gemini-8E75B2)
![Pydantic](https://img.shields.io/badge/Validation-Pydantic_v2-E92063)
![Gradio](https://img.shields.io/badge/UI-Gradio-F97316)

A Python learning project where **five CrewAI agents** suggest flights and hotels,
build a daily itinerary, and provide practical advice through a Gradio interface or CLI.

**All flight and hotel offers are simulated. No bookings are made.**

## ✨ Features

- Real CrewAI tool calls with repeatable simulated flight and hotel data.
- Daily activities, indoor alternatives, and travel safety advice.
- Pydantic validation and exact Python budget calculations using `Decimal`.
- English results in five tabs: Flights, Hotels, Itinerary, Travel advice and budget, and Structured JSON.
- A local Gradio interface (`share=False`) and Markdown reports through the CLI.
- A navy and teal interface with **Focus on results** to hide trip settings for screenshots.

## 🚀 Setup and run

Use **Python 3.11-3.13**. From the project folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
Copy-Item .env.example .env
```

Get a key from [Google AI Studio](https://aistudio.google.com/apikey) and edit `.env`:

```dotenv
GOOGLE_API_KEY=your_api_key_here
MODEL=gemini/gemini-3.5-flash-lite
```

Keep `.env` private and use a model available to your account. Planning consumes API quota.

Start the interface and open the printed local URL:

```powershell
.\.venv\Scripts\python.exe app.py
```

Console: `.\.venv\Scripts\python.exe -m src.main` saves `output/travel_plan.md`.
Add `--preview` to print simulated offers without a Gemini call.

## 🤖 How it works

Inputs are validated, then five agents run sequentially:

**Flight specialist → Hotel specialist → Travel planner → Travel advisor → Report writer**

The first two agents call `search_flights` and `search_hotels`. Later tasks receive
the earlier results they need. The report writer selects offer IDs; Python validates
the complete result and `calculate_budget()` calculates costs for Gradio or the CLI.

The accommodation budget covers all rooms for the whole stay. Flight totals cover
all travelers. Hotel review scores are out of five, separate from star classifications.
Current entry requirements and travel conditions need official verification.

## 📁 Project structure

```text
crewai-travel-assistant/
├── app.py              # Gradio interface
├── pyproject.toml      # Dependencies and console commands
├── .env.example        # API configuration template
├── .gitignore
├── README.md
└── src/
    ├── __init__.py
    ├── crew.py         # Five agents, tasks, and output checks
    ├── tools.py        # Simulated searches and report formatting
    ├── schemas.py      # Pydantic models and budget calculations
    └── main.py         # Console input and Markdown output
```
