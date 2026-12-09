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


APP_CSS = """
body, gradio-app {background: #0b1220 !important;}
.gradio-container {max-width: 1240px !important; margin: auto;
                   background: #0b1220 !important;
                   padding: 24px 28px !important; font-family: Arial, sans-serif !important;}
.gradio-container > .main {max-width: none !important; width: 100% !important;}
#hero {padding: 16px 22px; border: 1px solid #23475b; border-radius: 14px;
       background: linear-gradient(110deg, #102a43, #145e75);}
#hero h1 {color: #f1f5f9; font-size: 26px; font-weight: 700; margin: 4px 0; letter-spacing: -.7px;}
#hero p {color: #a8b8cc; font-size: 14px; margin: 4px 0;}
#hero .eyebrow {color: #14b8a6; font-size: 10px; letter-spacing: 1.6px; font-weight: 700;}
#trip-card, #results-card {background: #152238 !important; border: 1px solid #2a3b52;
                         box-shadow: 0 4px 18px #00000026;
                         border-radius: 12px; padding: 16px; gap: 10px;}
#trip-card .block {background: transparent !important; border: none !important;
                   box-shadow: none !important; padding: 0 !important;}
#trip-card .form, #trip-card .row {background: transparent !important;
    border: none !important; box-shadow: none !important; gap: 16px !important;}
#trip-card .form {padding: 0 !important; border-radius: 0 !important;}
#trip-card .block > label {display: block; margin-bottom: 6px;}
#trip-card label, #trip-card label span {background: transparent !important;
    color: #cbd5e1 !important; font-size: 12px !important; font-weight: 500 !important;
    padding: 0 !important; border: none !important; margin-bottom: 5px; line-height: 1.5;}
#trip-card input, #trip-card textarea {background: #0f1b2d !important; color: #e2e8f0 !important;
    border: 1px solid #34465f !important; border-radius: 7px !important;
    font-family: Arial, sans-serif !important; font-size: 14px !important;
    padding: 10px 12px !important; box-shadow: none !important;}
#trip-card input:focus, #trip-card textarea:focus {border-color: #14b8a6 !important;
    outline: 2px solid #14b8a633 !important;}
#trip-card .prose p {color: #a8b8cc; font-size: 11px; margin: 0;}
#trip-card h3, #results-card h3 {color: #f1f5f9; font-size: 16px; margin: 0 0 4px;}
#plan-button {background: #14b8a6 !important; color: #062723 !important;
    border: none !important; border-radius: 7px; font-weight: 600;
    min-height: 42px; align-self: end; box-shadow: none !important;}
#plan-button:hover {background: #2dd4bf !important;}
#simulation-note {color: #a8b8cc; padding: 0; font-size: 12px;}
#simulation-note p {font-size: 12px; margin: 0;}
#results-card {overflow: visible;}
#results-card .tab-nav {gap: 8px; flex-wrap: wrap;}
#results-card table {font-size: 13px;}
#results-card .prose {overflow-x: auto;}
.gradio-container {color-scheme: dark; --body-background-fill: #0b1220;
 --body-text-color: #e2e8f0; --block-background-fill: #152238;
 --input-background-fill: #0f1b2d; --input-border-color: #34465f;
 --body-text-color-subdued: #a8b8cc; --border-color-primary: #2a3b52;}
.gradio-container .prose, .gradio-container label {color: #e2e8f0 !important;}
#results-card .block {background: transparent !important;}
#results-card .tab-nav {border-color: #2a3b52 !important;}
#results-card .tab-nav button {color: #a8b8cc !important; background: transparent !important;}
#results-card .tab-nav button.selected {color: #5eead4 !important; border-color: #14b8a6 !important;}
#results-card .prose :is(h1,h2,h3,h4,strong,th) {color: #f1f5f9 !important;}
#results-card .prose a {color: #5eead4 !important;}
#results-card :is(th,td) {border-color: #34465f !important;}
#results-card th {background: #1c3049 !important;}
#results-card td {background: #152238 !important; color: #e2e8f0 !important;}
#results-card blockquote {border-color: #14b8a6 !important; color: #a8b8cc !important;}
#trip-card :is(input,textarea)::placeholder {color: #91a4bb !important; opacity: 1;}
footer {display: none !important;}
@media (max-width: 700px) {
 .gradio-container {padding: 12px !important;}
 #hero h1 {font-size: 23px;}
 #results-card {max-height: none; overflow-y: visible;}
}
"""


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
    with gr.Blocks(title="CrewAI Travel Assistant", analytics_enabled=False, fill_width=True) as interface:
        gr.HTML("<div id='hero'><div class='eyebrow'>YOUR NEXT JOURNEY, THOUGHTFULLY PLANNED</div>"
                "<h1>CrewAI Travel Assistant</h1>"
                "<p>Discover your options. Explore each day. Travel with a clearer plan.</p></div>")
        gr.Markdown(
            "Flights and hotels are simulated. Activities are suggestions; no bookings are made.",
            elem_id="simulation-note",
        )
        focus = gr.Checkbox(label="Focus on results", value=False,
                            info="Hide trip settings for a clearer view or screenshot.")
        with gr.Column(elem_id="trip-card") as trip_settings:
            gr.Markdown("### Your trip")
            with gr.Row(equal_height=True):
                origin = gr.Textbox(label="Departure city", value="Istanbul", min_width=160)
                destination = gr.Textbox(label="Destination city", value="Rome", min_width=160)
                country = gr.Textbox(label="Destination country", value="Italy", min_width=160)
                nationality = gr.Textbox(label="Nationality (optional)", min_width=160)
            with gr.Row(equal_height=True):
                start = gr.Textbox(label="Departure date (YYYY-MM-DD)", value=departure.isoformat(), min_width=160)
                end = gr.Textbox(label="Return date (YYYY-MM-DD)",
                                 value=(departure + timedelta(days=4)).isoformat(), min_width=160)
                travelers = gr.Number(label="Number of travelers", value=2, minimum=1, step=1, min_width=160)
                budget = gr.Number(label="Accommodation budget (USD, whole stay)", value=800,
                                   minimum=0.01, step=0.01, min_width=240)
            with gr.Row(equal_height=True):
                interests = gr.Textbox(label="Travel interests", value="History, local food, art",
                                      placeholder="Separate interests with commas", lines=1, scale=3, min_width=240)
                submit = gr.Button("Plan my trip", variant="primary", elem_id="plan-button", scale=1)
            gr.Markdown("Budget covers all rooms and nights; excludes flights and daily spending.")
        with gr.Column(elem_id="results-card"):
            gr.Markdown("### Your travel plan")
            with gr.Tabs():
                with gr.Tab("Flights"):
                    flights = gr.Markdown("### Explore your flight options\nComplete your trip details and select **Plan my trip** to see simulated round-trip flights.")
                with gr.Tab("Hotels"):
                    hotels = gr.Markdown("### Find a place to unwind\nYour fictional hotel options and whole-stay costs will appear here.")
                with gr.Tab("Itinerary"):
                    itinerary = gr.Markdown("### Make each day count\nYour daily activities and indoor alternatives will appear here.")
                with gr.Tab("Travel advice and budget"):
                    advice = gr.Markdown("### Prepare with confidence\nYour budget breakdown and practical travel advice will appear here.")
                with gr.Tab("Structured JSON"):
                    structured = gr.JSON(label="Complete validated travel result")
        focus.change(fn=lambda enabled: gr.update(visible=not enabled),
                     inputs=focus, outputs=trip_settings, queue=False, api_name=False)
        submit.click(
            fn=plan_trip_ui,
            inputs=[origin, destination, country, start, end, travelers, budget, interests, nationality],
            outputs=[flights, hotels, itinerary, advice, structured],
            api_name="plan_trip", concurrency_limit=1,
        )
    return interface


def main():
    build_interface().launch(server_name="127.0.0.1", share=False,
                             theme=gr.themes.Default(primary_hue="teal", secondary_hue="slate",
                                                     font=["Arial", "sans-serif"]),
                             css=APP_CSS)


if __name__ == "__main__":
    main()
