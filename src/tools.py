"""Simulated CrewAI searches and shared Markdown formatting for the UI and CLI."""

import json
from decimal import Decimal
from html import escape
from random import Random

from .schemas import TravelRequest, TravelResult


def create_tools(request: TravelRequest, seed=42, usage=None, results=None):
    """Create two tools bound to one request, with stable sample data.

    Counters and captured responses belong to this request only. A response is
    recorded when its tool executes, so planning cannot pretend a search ran.
    """
    from crewai.tools import tool

    random = Random(seed)
    usage = usage if usage is not None else {}
    flights, hotels = [], []
    for number, (airline, low, high) in enumerate([
        ("Demo Budget Air", 180, 320),
        ("Demo Horizon Air", 330, 480),
        ("Demo Comfort Air", 500, 700),
    ], 1):
        price = round(random.uniform(low, high), 2)
        flights.append({
            "id": f"FLIGHT-{number}", "simulated": True, "airline": airline,
            "departure_city": request.departure_city,
            "destination_city": request.destination_city,
            "destination_country": request.destination_country,
            "departure_date": request.departure_date.isoformat(),
            "return_date": request.return_date.isoformat(),
            "outbound_departure_time": random.choice(["07:30", "10:00", "14:30"]),
            "return_departure_time": random.choice(["09:00", "12:30", "18:00"]),
            "duration_hours_each_way": round(random.uniform(2, 10), 1),
            "roundtrip_price_per_traveler_usd": price,
            "total_price_usd": float(Decimal(str(price)) * request.travelers),
            "travelers": request.travelers,
        })
    room_budget = float(request.accommodation_budget_usd) / request.nights / request.rooms
    for number, (name, ratio, review_score, description) in enumerate([
        ("Demo Value Inn", .65, 3.7, "Fictional simple rooms with Wi-Fi."),
        ("Demo City Stay", .90, 4.3, "Fictional comfortable rooms with breakfast."),
        ("Demo Grand Hotel", 1.20, 4.8, "Fictional premium rooms with a gym and pool."),
    ], 1):
        rate = max(35.0, round(room_budget * ratio * random.uniform(.94, 1.06), 2))
        total = Decimal(str(rate)) * request.nights * request.rooms
        hotels.append({
            "id": f"HOTEL-{number}", "simulated": True,
            "name": f"{name} - {request.destination_city}",
            "destination_city": request.destination_city,
            "nightly_price_per_room_usd": rate,
            "review_score": review_score, "review_score_scale": 5,
            "description": description, "nights": request.nights, "rooms": request.rooms,
            "total_price_usd": float(total),
            "within_accommodation_budget": total <= request.accommodation_budget_usd,
        })
    flight_json = json.dumps(flights, ensure_ascii=False, allow_nan=False)
    hotel_json = json.dumps(hotels, ensure_ascii=False, allow_nan=False)

    @tool("search_flights", result_as_answer=True)
    def search_flights() -> str:
        """Return three SIMULATED round-trip flights for this request; no arguments."""
        usage["flights"] = usage.get("flights", 0) + 1
        if results is not None:
            results["flights"] = flight_json
        return flight_json

    @tool("search_hotels", result_as_answer=True)
    def search_hotels() -> str:
        """Return three FICTIONAL hotel offers for all rooms and nights; no arguments."""
        usage["hotels"] = usage.get("hotels", 0) + 1
        if results is not None:
            results["hotels"] = hotel_json
        return hotel_json

    return search_flights, search_hotels


def _text(value):
    """Keep values from changing the surrounding Markdown layout."""
    text = escape(str(value), quote=False).replace("\r", " ").replace("\n", " ")
    for character in ("\\", "|", "`", "*", "_", "[", "]", "#"):
        text = text.replace(character, "\\" + character)
    return text


def _money(value):
    return f"${value:,.2f}"


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(_text(value) for value in row) + " |")
    return "\n".join(lines)


def format_flights(result: TravelResult):
    """Display every actual tool option, with canonical prices and dates."""
    rows = []
    for flight in result.flights:
        rows.append([
            flight.id, flight.airline, f"{flight.departure_city} to {flight.destination_city}",
            f"{flight.departure_date} / {flight.return_date}",
            f"{flight.outbound_departure_time} / {flight.return_departure_time}",
            flight.duration_hours_each_way, _money(flight.roundtrip_price_per_traveler_usd),
            _money(flight.total_price_usd),
        ])
    table = _table(
        ["ID", "Fictional airline", "Route", "Departure / return dates", "Outbound / return times",
         "Hours each way", "Round-trip / traveler (USD)", "Party total (USD)"], rows,
    )
    return ("## Simulated flight options\n\n"
            "> All offers are fictional sample data. Nothing is booked.\n\n"
            "Times are illustrative local clock times; time zones and exact arrivals are not modeled.\n\n"
            f"{table}\n\n"
            f"Recommended flight: **{result.selection.selected_flight_id}**. "
            f"{_text(result.selection.flight_reason)}\n")


def format_hotels(result: TravelResult):
    rows = []
    for hotel in result.hotels:
        rows.append([
            hotel.id, hotel.name, _money(hotel.nightly_price_per_room_usd),
            f"{hotel.review_score} / {hotel.review_score_scale}", hotel.description,
            hotel.nights, hotel.rooms, _money(hotel.total_price_usd),
            "Yes" if hotel.within_accommodation_budget else "No",
        ])
    table = _table(
        ["ID", "Fictional hotel", "Nightly / room (USD)", "Review score", "Description",
         "Nights", "Rooms", "Stay total (USD)", "Fits accommodation budget"], rows,
    )
    return ("## Simulated hotel options\n\n"
            "> These are fictional properties, not real available rooms.\n\n"
            "Review scores are simulated scores out of five; hotel star classifications are not supplied.\n\n"
            f"{table}\n\n"
            f"Recommended hotel: **{result.selection.selected_hotel_id}**. "
            f"{_text(result.selection.hotel_reason)}\n")


def format_itinerary(result: TravelResult):
    lines = ["## Suggested itinerary", "",
             "Activities are suggestions, not reservations. Check access and operating details before making arrangements."]
    for number, day in enumerate(result.itinerary.days, 1):
        lines += ["", f"### Day {number}: {day.date.isoformat()}"]
        for field, label in (("morning", "Morning"), ("afternoon", "Afternoon"),
                             ("evening", "Evening"), ("indoor_alternative", "Indoor alternative")):
            lines.append(f"- **{label}:** {_text(getattr(day, field))}")
    return "\n".join(lines) + "\n"


def format_advice_and_budget(result: TravelResult):
    request = result.request
    budget = result.budget
    rows = [
        ["Round-trip flights for the party", _money(budget.flight_total_usd)],
        ["Accommodation for all nights and rooms", _money(budget.hotel_total_usd)],
        ["Flight-plus-hotel cost only", _money(budget.flight_plus_hotel_total_usd)],
        ["Accommodation budget", _money(budget.accommodation_budget_usd)],
    ]
    if budget.accommodation_shortfall_usd:
        rows.append(["Accommodation budget shortfall", _money(budget.accommodation_shortfall_usd)])
        budget_note = "No offered hotel fits the accommodation budget; the cheapest option is selected."
    else:
        rows.append(["Accommodation budget remaining", _money(budget.accommodation_remaining_usd)])
        budget_note = "The selected hotel fits the accommodation budget."
    lines = ["## Travel advice and budget", "", _table(["Item", "Cost (USD)"], rows), "", budget_note,
             "", "The accommodation budget covers the entire party's stay, not flights or daily expenses.",
             "Meals, local transport, attractions, insurance, visas and extra fees are excluded from the subtotal. No currency conversion is performed."]
    for field, heading in (("transport", "Transport"), ("budgeting", "Budgeting"),
                           ("customs", "Local customs"), ("safety", "Safety"),
                           ("preparation", "Preparation checklist")):
        lines += ["", f"### {heading}"]
        prefix = "- [ ] " if field == "preparation" else "- "
        lines += [prefix + _text(item) for item in getattr(result.advice, field)]
    lines += ["", "### Official checks before departure",
              f"- Nationality supplied: {_text(request.nationality)}." if request.nationality
              else "- Nationality was not provided; entry eligibility cannot be determined.",
              "- Entry eligibility and current requirements remain unverified. Check destination and transit government immigration or consular sources for your nationality, passport and route.",
              "- Obtain a visa or entry authorization only if required after those official checks. Verify passport-validity requirements with those sources; no validity period is asserted here.",
              "- Check current official health and safety guidance, including relevant public-health and government travel advisories.",
              "- Confirm actual flights, real accommodation, attraction access and transport schedules independently; this exercise makes no bookings."]
    return "\n".join(lines) + "\n"


def render_report(result: TravelResult):
    """Use the same validated sections for the complete CLI report and Gradio tabs."""
    request = result.request
    overview = (
        f"# Travel Plan: {_text(request.departure_city)} to {_text(request.destination_city)}\n\n"
        "> Exercise demo: all flight and hotel offers are SIMULATED. Nothing is booked.\n"
        "> General travel recommendations use no live research.\n\n"
        "## Trip overview\n"
        f"- Destination: {_text(request.destination_city)}, {_text(request.destination_country)}\n"
        f"- Dates: {request.departure_date.isoformat()} to {request.return_date.isoformat()}\n"
        f"- Travelers: {request.travelers}; nights: {request.nights}; rooms: {request.rooms} (up to two travelers per room).\n"
        f"- Interests: {_text(', '.join(request.interests))}\n"
    )
    sections = (format_flights(result), format_hotels(result), format_itinerary(result),
                format_advice_and_budget(result))
    return overview + "\n" + "\n".join(sections)
