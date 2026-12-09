"""Console entry point using the same backend and formatting as Gradio."""

import argparse
import json
from pathlib import Path
import sys

from .schemas import TravelRequest
from .tools import create_tools, render_report
from .crew import PlanningError, build_and_run_crew


def collect_request():
    print("Travel Assistant: all flight and hotel offers are simulated, in USD.")
    return TravelRequest(
        departure_city=input("Departure city: "),
        destination_city=input("Destination city: "),
        destination_country=input("Destination country: "),
        departure_date=input("Departure date (YYYY-MM-DD): "),
        return_date=input("Return date (YYYY-MM-DD): "),
        travelers=input("Number of travelers [1]: ") or "1",
        accommodation_budget_usd=input("Accommodation budget for the whole party/stay (USD): "),
        interests=input("Interests [culture, food]: ") or "culture, food",
        nationality=input("Nationality (optional): ") or None,
    )


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Plan a trip with CrewAI and Gemini.")
    parser.add_argument("--request", type=Path, help="Read trip details from JSON instead of prompting.")
    parser.add_argument("--output", type=Path, default=Path("output/travel_plan.md"))
    parser.add_argument("--seed", type=int, default=42, help="Seed for simulated offers.")
    parser.add_argument("--verbose", action="store_true", help="Show CrewAI progress.")
    parser.add_argument("--preview", action="store_true", help="Print simulated offers without an LLM call.")
    args = parser.parse_args(argv)
    try:
        request = (TravelRequest.model_validate_json(args.request.read_text(encoding="utf-8-sig"))
                   if args.request else collect_request())
    except (ValueError, OSError) as error:
        print(f"Invalid request: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        return 1

    try:
        if args.preview:
            flights, hotels = create_tools(request, seed=args.seed)
            print(json.dumps({"simulated": True, "flights": json.loads(flights.run()),
                              "hotels": json.loads(hotels.run())}, indent=2, ensure_ascii=False))
            return 0
        print("Planning with CrewAI...")
        result = build_and_run_crew(request, seed=args.seed, verbose=args.verbose)
        plan = render_report(result)
    except (KeyboardInterrupt, EOFError):
        print("Planning cancelled.", file=sys.stderr)
        return 1
    except PlanningError as error:
        print(f"{error} No new report was saved.", file=sys.stderr)
        return 1
    except Exception as error:
        print(f"Planning failed ({type(error).__name__}); no new report was saved.", file=sys.stderr)
        return 1
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(plan, encoding="utf-8")
    except OSError as error:
        print(f"Could not save the report: {error}", file=sys.stderr)
        return 1
    print(f"\n{plan}\nSaved: {args.output.resolve()}")
    return 0


def run():
    raise SystemExit(main())


if __name__ == "__main__":
    run()
