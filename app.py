"""Gradio displays the same validated results used by the command-line app."""

from datetime import date, timedelta
import os

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr
from pydantic import ValidationError

from src.crew import PlanningError, build_and_run_crew
from src.schemas import TravelRequest
from src.tools import (
    format_advice_and_budget, format_flights, format_hotels, format_itinerary,
)


def plan_trip_ui(departure_city, destination_city, destination_country,
                 departure_date, return_date, travelers, accommodation_budget_usd,
                 interests, nationality=""):
    """Validate form inputs, run the shared backend, and populate every tab."""
    try:
        request = TravelRequest(
            departure_city=departure_city, destination_city=destination_city,
            destination_country=destination_country, departure_date=departure_date,
            return_date=return_date, travelers=travelers,
            accommodation_budget_usd=accommodation_budget_usd,
            interests=interests, nationality=nationality or None,
        )
        result = build_and_run_crew(request)
        return (format_flights(result), format_hotels(result), format_itinerary(result),
                format_advice_and_budget(result), result.model_dump(mode="json"))
    except ValidationError as error:
        details = [f"{'.'.join(map(str, item['loc']))}: {item['msg']}"
                   for item in error.errors(include_input=False, include_url=False)[:4]]
        message = "Please check your trip details. " + "; ".join(details)
    except PlanningError as error:
        message = str(error)
    except Exception as error:
        message = (f"Planning could not be completed ({type(error).__name__}). "
                   "Check your API configuration and try again.")
    gr.Warning(message)
    # Clear previous results so a failed request cannot display an older plan.
    return f"### Unable to plan this trip\n\n{message}", "", "", "", {}


def build_interface():
    """Create a small form and five result tabs without starting a server."""
    departure = date.today() + timedelta(days=30)
    with gr.Blocks(title="CrewAI Travel Assistant", analytics_enabled=False) as interface:
        gr.Markdown("# CrewAI Travel Assistant\nPlan your trip with Gemini-powered agents.")
        gr.Markdown(
            "> Flights and hotels are simulated. Activities are suggestions; no bookings are made."
        )
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### Your trip")
                origin = gr.Textbox(label="Departure city", value="Istanbul")
                destination = gr.Textbox(label="Destination city", value="Rome")
                country = gr.Textbox(label="Destination country", value="Italy")
                with gr.Row():
                    start = gr.Textbox(label="Departure date (YYYY-MM-DD)", value=departure.isoformat())
                    end = gr.Textbox(label="Return date (YYYY-MM-DD)",
                                     value=(departure + timedelta(days=4)).isoformat())
                travelers = gr.Number(label="Number of travelers", value=2, minimum=1, step=1)
                budget = gr.Number(label="Accommodation budget (USD, whole stay)", value=800,
                                   minimum=0.01, step=0.01,
                                   info="For all travelers and rooms; excludes flights and daily spending.")
                interests = gr.Textbox(label="Travel interests", value="History, local food, art",
                                      placeholder="Separate interests with commas", lines=2)
                nationality = gr.Textbox(label="Nationality (optional)",
                                         info="Used for entry-check reminders; eligibility is not verified.")
                submit = gr.Button("Plan my trip", variant="primary")
            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.Tab("Flights"):
                        flights = gr.Markdown()
                    with gr.Tab("Hotels"):
                        hotels = gr.Markdown()
                    with gr.Tab("Itinerary"):
                        itinerary = gr.Markdown()
                    with gr.Tab("Travel advice and budget"):
                        advice = gr.Markdown()
                    with gr.Tab("Structured JSON"):
                        structured = gr.JSON(label="Complete validated travel result")
        submit.click(
            fn=plan_trip_ui,
            inputs=[origin, destination, country, start, end, travelers, budget, interests, nationality],
            outputs=[flights, hotels, itinerary, advice, structured],
            api_name="plan_trip", concurrency_limit=1,
        )
    return interface


def main():
    build_interface().launch(server_name="127.0.0.1", share=False, theme=gr.themes.Soft())


if __name__ == "__main__":
    main()
