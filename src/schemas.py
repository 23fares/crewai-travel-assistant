"""Trip inputs, agent outputs, and the validated result shared by UI and CLI."""

from datetime import date, timedelta
from decimal import Decimal
import re
from typing import Annotated, Literal

from pydantic import (
    AfterValidator, BaseModel, ConfigDict, Field, ValidationInfo,
    computed_field, field_validator, model_validator,
)


class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, revalidate_instances="always",
    )


class TravelRequest(StrictModel):
    departure_city: str = Field(min_length=1)
    destination_city: str = Field(min_length=1)
    destination_country: str = Field(min_length=1)
    departure_date: date
    return_date: date
    travelers: int = Field(default=1, gt=0)
    accommodation_budget_usd: Decimal = Field(gt=0, allow_inf_nan=False, decimal_places=2)
    interests: list[str] = Field(default_factory=lambda: ["culture", "food"])
    nationality: str | None = None

    @field_validator("travelers", "accommodation_budget_usd", mode="before")
    @classmethod
    def reject_booleans(cls, value):
        if isinstance(value, bool):
            raise ValueError("Enter a number, not a boolean.")
        return value

    @field_validator("interests", mode="before")
    @classmethod
    def parse_interests(cls, value):
        if isinstance(value, str):
            value = value.split(",")
        if not isinstance(value, list) or not value or any(
            not isinstance(item, str) or not item.strip() for item in value
        ):
            raise ValueError("Provide at least one nonempty interest.")
        return [item.strip() for item in value]

    @field_validator("nationality", mode="before")
    @classmethod
    def normalize_nationality(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_dates(self):
        if self.departure_date < date.today():
            raise ValueError("departure_date must be today or in the future.")
        if self.return_date <= self.departure_date:
            raise ValueError("return_date must be after departure_date.")
        return self

    @property
    def nights(self) -> int:
        return (self.return_date - self.departure_date).days

    @property
    def rooms(self) -> int:
        """Assume up to two travelers share each room."""
        return (self.travelers + 1) // 2


# Generated prose cannot override booking status, official entry rules, or prices.
# These conservative English checks do not prove arbitrary travel advice is true.
_CLAIMS = re.compile(
    r"\b(?:booked|confirmed|reserved|guaranteed|prepaid|purchased|ticketed|prebooked)\b|"
    r"\b(?:booking|reservation)\s+confirmation\b|"
    r"\b(?:booking|reservation|tickets?)\b.{0,32}\b(?:secured|issued)\b|"
    r"\b(?:secured|issued)\b.{0,32}\b(?:booking|reservation|tickets?)\b|"
    r"\b(?:e[ -]?visa\w*|visa\w*|passport\w*|immigration|nationality)\b|"
    r"\b(?:entry[ -](?:requirements?|permits?|authori[sz]ation)|"
    r"(?:electronic )?travel authori[sz]ation|ETA|ESTA|ETIAS)\b|"
    r"\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven)[\s-]*stars?\b|"
    r"\bstar[\s-]*(?:rating|classification)\b", re.I,
)
_CURRENCY = re.compile(r"[$\u20ac\u00a3\u00a5]|\b(?:USD|EUR|AED|dollars?|euros?|dirhams?)\b", re.I)
_NUMBERS = re.compile(
    r"\d|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|"
    r"forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million)\b", re.I,
)


def check_prose(text: str) -> str:
    if re.search(r"[<>\[\]`|\r\n]", text):
        raise ValueError("Use one line of plain text without links, HTML, tables or code fences.")
    if _CLAIMS.search(text):
        raise ValueError("Remove booking confirmations, hotel star classifications and entry-rule claims.")
    if _CURRENCY.search(text):
        raise ValueError("Do not supply currency amounts; Python supplies the validated prices.")
    return text


Prose = Annotated[str, Field(min_length=1), AfterValidator(check_prose)]
Money = Annotated[Decimal, Field(ge=0, allow_inf_nan=False, decimal_places=2)]
Count = Annotated[int, Field(gt=0, strict=True)]
Clock = Annotated[str, Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")]


class ItineraryDay(StrictModel):
    date: date
    morning: Prose
    afternoon: Prose
    evening: Prose
    indoor_alternative: Prose


class Itinerary(StrictModel):
    days: list[ItineraryDay] = Field(min_length=1)

    @model_validator(mode="after")
    def check_dates(self, info: ValidationInfo):
        dates = [day.date for day in self.days]
        if dates != sorted(set(dates)):
            raise ValueError("Itinerary dates must be chronological and unique.")
        if request := (info.context or {}).get("request"):
            self.check_trip_dates(request)
        return self

    def check_trip_dates(self, request: TravelRequest) -> None:
        expected = [request.departure_date + timedelta(days=i) for i in range(request.nights + 1)]
        if [day.date for day in self.days] != expected:
            raise ValueError("Itinerary must cover every trip date from departure through return, exactly once.")


class TravelAdvice(StrictModel):
    transport: list[Prose] = Field(min_length=1)
    budgeting: list[Prose] = Field(min_length=1)
    customs: list[Prose] = Field(min_length=1)
    safety: list[Prose] = Field(min_length=1)
    preparation: list[Prose] = Field(min_length=1)


class ReportSelection(StrictModel):
    selected_flight_id: str = Field(min_length=1)
    selected_hotel_id: str = Field(min_length=1)
    flight_reason: Prose
    hotel_reason: Prose

    @field_validator("flight_reason", "hotel_reason")
    @classmethod
    def qualitative_reasons(cls, text):
        if _NUMBERS.search(text):
            raise ValueError("Reasons must be qualitative; do not repeat prices, scores, dates or counts.")
        return text


class SimulatedOffer(StrictModel):
    simulated: Literal[True]

    @field_validator("simulated", mode="before")
    @classmethod
    def require_simulated_data(cls, value):
        if value is not True:
            raise ValueError("Offer must explicitly be marked simulated=true.")
        return value


class FlightOffer(SimulatedOffer):
    id: str = Field(pattern=r"^FLIGHT-[123]$")
    airline: str = Field(min_length=1)
    departure_city: str = Field(min_length=1)
    destination_city: str = Field(min_length=1)
    destination_country: str = Field(min_length=1)
    departure_date: date
    return_date: date
    outbound_departure_time: Clock
    return_departure_time: Clock
    duration_hours_each_way: Decimal = Field(gt=0, allow_inf_nan=False)
    roundtrip_price_per_traveler_usd: Money
    total_price_usd: Money
    travelers: Count


class HotelOffer(SimulatedOffer):
    id: str = Field(pattern=r"^HOTEL-[123]$")
    name: str = Field(min_length=1)
    destination_city: str = Field(min_length=1)
    nightly_price_per_room_usd: Money
    review_score: Decimal = Field(ge=0, le=5, allow_inf_nan=False)
    review_score_scale: Literal[5]
    description: Prose
    nights: Count
    rooms: Count
    total_price_usd: Money
    within_accommodation_budget: bool = Field(strict=True)


class BudgetSummary(StrictModel):
    currency: Literal["USD"] = "USD"
    flight_total_usd: Money
    hotel_total_usd: Money
    flight_plus_hotel_total_usd: Money
    accommodation_budget_usd: Money
    accommodation_remaining_usd: Decimal = Field(allow_inf_nan=False, decimal_places=2)
    accommodation_shortfall_usd: Money
    within_accommodation_budget: bool
    excluded_costs: list[str] = Field(default_factory=lambda: [
        "meals", "local transport", "attractions", "insurance", "visas", "extra fees",
    ])


def calculate_budget(request: TravelRequest, flight: FlightOffer, hotel: HotelOffer) -> BudgetSummary:
    """Calculate costs from the selected, validated whole-party offer totals."""
    flight_total = flight.total_price_usd
    hotel_total = hotel.total_price_usd
    remaining = request.accommodation_budget_usd - hotel_total
    shortfall = max(Decimal("0.00"), -remaining)
    return BudgetSummary(
        flight_total_usd=flight_total,
        hotel_total_usd=hotel_total,
        flight_plus_hotel_total_usd=flight_total + hotel_total,
        accommodation_budget_usd=request.accommodation_budget_usd,
        accommodation_remaining_usd=remaining,
        accommodation_shortfall_usd=shortfall,
        within_accommodation_budget=remaining >= 0,
    )


class TravelResult(StrictModel):
    request: TravelRequest
    flights: list[FlightOffer] = Field(min_length=3, max_length=3)
    hotels: list[HotelOffer] = Field(min_length=3, max_length=3)
    itinerary: Itinerary
    advice: TravelAdvice
    selection: ReportSelection

    @model_validator(mode="after")
    def check_consistency(self):
        request = self.request
        for offers, label in ((self.flights, "flight"), (self.hotels, "hotel")):
            if len({offer.id for offer in offers}) != len(offers):
                raise ValueError(f"Duplicate {label} IDs are not allowed.")
        for flight in self.flights:
            for field in ("departure_city", "destination_city", "destination_country",
                          "departure_date", "return_date", "travelers"):
                if getattr(flight, field) != getattr(request, field):
                    raise ValueError(f"{flight.id}.{field} does not match the request.")
            if flight.total_price_usd != flight.roundtrip_price_per_traveler_usd * request.travelers:
                raise ValueError(f"{flight.id}.total_price_usd must equal round-trip fare times travelers.")
        for hotel in self.hotels:
            if (hotel.destination_city, hotel.nights, hotel.rooms) != (
                request.destination_city, request.nights, request.rooms,
            ):
                raise ValueError(f"{hotel.id} destination, nights or rooms do not match the request.")
            if hotel.total_price_usd != hotel.nightly_price_per_room_usd * request.nights * request.rooms:
                raise ValueError(f"{hotel.id}.total_price_usd must equal nightly price times nights and rooms.")
            if hotel.within_accommodation_budget != (hotel.total_price_usd <= request.accommodation_budget_usd):
                raise ValueError(f"{hotel.id}.within_accommodation_budget is incorrect.")
        if self.selection.selected_flight_id not in {offer.id for offer in self.flights}:
            raise ValueError("Selected flight ID is absent from the actual tool output.")
        if self.selection.selected_hotel_id not in {offer.id for offer in self.hotels}:
            raise ValueError("Selected hotel ID is absent from the actual tool output.")
        affordable = [hotel for hotel in self.hotels if hotel.within_accommodation_budget]
        if affordable and not self.selected_hotel.within_accommodation_budget:
            raise ValueError("Select an affordable hotel when an affordable option exists.")
        if not affordable and self.selected_hotel.total_price_usd != min(hotel.total_price_usd for hotel in self.hotels):
            raise ValueError("All hotels exceed budget; select the cheapest and disclose its shortfall.")
        self.itinerary.check_trip_dates(request)
        return self

    @property
    def selected_flight(self) -> FlightOffer:
        return next(offer for offer in self.flights if offer.id == self.selection.selected_flight_id)

    @property
    def selected_hotel(self) -> HotelOffer:
        return next(offer for offer in self.hotels if offer.id == self.selection.selected_hotel_id)

    @computed_field
    @property
    def budget(self) -> BudgetSummary:
        """Expose the shared Python calculation in Markdown and structured JSON."""
        return calculate_budget(self.request, self.selected_flight, self.selected_hotel)


def build_result(request, flights, hotels, itinerary, advice, selection) -> TravelResult:
    """One result boundary: Pydantic validates all fields and cross-field checks."""
    return TravelResult(
        request=request, flights=flights, hotels=hotels,
        itinerary=itinerary, advice=advice, selection=selection,
    )
