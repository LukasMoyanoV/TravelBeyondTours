import os
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
import subprocess
import sys

from sqlalchemy import text
from sqlalchemy.engine import make_url
from pydantic import ValidationError

_test_database_url = os.getenv("TEST_DATABASE_URL")
_database_file = None

if _test_database_url:
    test_url = make_url(_test_database_url)

    if (
        test_url.get_backend_name() != "postgresql"
        or test_url.database != "travel_beyond_test"
        or test_url.host not in ("localhost", "127.0.0.1", "::1")
        or test_url.query
    ):
        raise RuntimeError("Conexion de pruebas no permitida.")

    os.environ["DATABASE_URL"] = _test_database_url
else:
    _database_file = tempfile.NamedTemporaryFile(
        suffix=".db", delete=False
    )
    _database_file.close()

    os.environ["DATABASE_URL"] = (
        f"sqlite:///{Path(_database_file.name).as_posix()}"
    )

os.environ["APP_ENV"] = "test"
os.environ["OPERATOR_USERNAME"] = "test-operator"
os.environ["OPERATOR_PASSWORD"] = "test-password"
os.environ["OPERATOR_SESSION_SECRET"] = "test-session-secret-that-is-at-least-32-chars"
os.environ["CORS_ORIGINS"] = "http://testserver,http://127.0.0.1:8000"
os.environ["PIPEDRIVE_API_TOKEN"] = ""
os.environ["PIPEDRIVE_API_BASE_URL"] = ""
os.environ["PIPEDRIVE_SOURCE_LABEL_ID"] = ""

from fastapi.testclient import TestClient

from backend.database import Base, SessionLocal, engine
from backend.main import app
from backend.integrations import sync_journey_to_pipedrive, sync_quote_status_to_pipedrive
from backend.money import money
from backend.models import (
    Customer,
    Payment,
    Quote,
    TariffCard,
    Tour,
    TourInquiry,
    TravelRequest,
)
from backend.seed_demo_data import seed_demo_data
from backend.schemas import JourneyRequest, PaymentRequest, QuotePriceUpdate
from backend.services import NoTariffAvailable, calculate_quote


class ProjectWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):

        if _test_database_url:
            if engine.url != make_url(_test_database_url):
                raise RuntimeError("Conexion de pruebas incorrecta.")

            with engine.connect() as connection:
                database = connection.execute(
                    text("SELECT current_database()")
                ).scalar_one()

                if database != "travel_beyond_test":
                    raise RuntimeError("Base de pruebas incorrecta.")

            subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                cwd=Path(__file__).resolve().parents[1],
                check=True,
            )

        else:
            if (
                engine.dialect.name != "sqlite"
                or Path(engine.url.database).resolve()
                != Path(_database_file.name).resolve()
            ):
                raise RuntimeError("SQLite no es temporal.")

        print("Motor de pruebas:", engine.dialect.name)

        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        try:
            cls.client.__exit__(None, None, None)
        finally:
            engine.dispose()

            if _database_file is not None:
                Path(_database_file.name).unlink(missing_ok=True)

    def setUp(self):
        self.client.cookies.clear()
        os.environ["PIPEDRIVE_API_TOKEN"] = ""
        os.environ["PIPEDRIVE_API_BASE_URL"] = ""
        os.environ["PIPEDRIVE_SOURCE_LABEL_ID"] = ""
        if engine.dialect.name == "postgresql":

            with engine.begin() as connection:

                database = connection.execute(
                    text("SELECT current_database()")
                ).scalar_one()

                if database != "travel_beyond_test":
                    raise RuntimeError("Limpieza bloqueada.")

                preparer = engine.dialect.identifier_preparer

                tables = ", ".join(
                    preparer.quote(table.name)
                    for table in Base.metadata.sorted_tables
                )

                connection.execute(
                    text(f"TRUNCATE TABLE {tables} RESTART IDENTITY")
                )

        else:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.tariff = TariffCard(
            destination="Patagonia",
            travel_style="Luxury",
            season_name="Todo el año",
            net_rate=800,
            public_rate=1000,
            tax_rate=0.1,
            currency="USD",
            rule_version="test-1",
            is_demo=True,
            active=True,
        )
        self.db.add(self.tariff)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _create_quote(self):
        customer = Customer(
            name="Ada Test",
            email="ada@example.com",
            language="es",
        )
        self.db.add(customer)
        self.db.flush()
        request = TravelRequest(
            customer_id=customer.id,
            destination="Patagonia",
            travel_style="Luxury",
            start_date="Verano 2027",
            travel_period="Verano 2027",
            travelers=2,
            language="es",
            consent=True,
            consent_version="test",
            status="QUOTE_PENDING_HITL",
            integration_sync_status="pending",
        )
        self.db.add(request)
        self.db.flush()
        price = calculate_quote(
            self.db,
            travelers=2,
            style="Luxury",
            destination="Patagonia",
            travel_period="Verano 2027",
        )
        quote = Quote(
            request_id=request.id,
            **price,
            status="PENDING_HITL",
        )
        self.db.add(quote)
        self.db.commit()
        self.db.refresh(quote)
        return quote.id

    def _login(self):
        response = self.client.post(
            "/api/operator/auth/login",
            json={"username": "test-operator", "password": "test-password"},
        )
        self.assertEqual(response.status_code, 200, response.text)

    def test_catalog_avoids_n_plus_one_queries(self):
        from sqlalchemy import event

        for number in range(5):
            self.db.add(
                Tour(
                    name=f"Tour Test {number}",
                    destination="Patagonia",
                    category="Adventure",
                    base_price=1000,
                    duration_days=5,
                )
            )
        self.db.commit()

        queries = []

        def count_queries(
            conn,
            cursor,
            statement,
            parameters,
            context,
            executemany,
        ):
            if statement.lstrip().upper().startswith("SELECT"):
                queries.append(statement)

        event.listen(engine, "before_cursor_execute", count_queries)
        try:
            response = self.client.get("/api/tours")
        finally:
            event.remove(engine, "before_cursor_execute", count_queries)

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(len(response.json()), 5)
        self.assertEqual(len(queries), 2)

    def test_tour_detail_price_matches_catalog(self):
        self.tariff.travel_style = "*"
        tour = Tour(
            name="Patagonia Test",
            destination="Patagonia",
            category="Adventure",
            base_price=1000,
            duration_days=5,
        )
        self.db.add(tour)
        self.db.commit()

        catalog = self.client.get("/api/tours")
        detail = self.client.get(f"/api/tours/{tour.id}")

        self.assertEqual(catalog.status_code, 200)
        self.assertEqual(detail.status_code, 200)
        item = next(
            item for item in catalog.json()
            if item["id"] == tour.id
        )
        self.assertIsNotNone(detail.json()["base_price"])
        for key in ("base_price", "price_is_demo", "currency"):
            self.assertEqual(detail.json()[key], item[key])

    def test_operator_username_change_invalidates_existing_session(self):
        self._login()
        os.environ["OPERATOR_USERNAME"] = "new-operator"
        try:
            session = self.client.get("/api/operator/auth/me")
            self.assertEqual(session.status_code, 401)

            old_login = self.client.post(
                "/api/operator/auth/login",
                json={"username": "test-operator", "password": "test-password"},
            )
            self.assertEqual(old_login.status_code, 401)

            new_login = self.client.post(
                "/api/operator/auth/login",
                json={"username": "new-operator", "password": "test-password"},
            )
            self.assertEqual(new_login.status_code, 200, new_login.text)
        finally:
            os.environ["OPERATOR_USERNAME"] = "test-operator"

    def test_journey_requires_consent_and_valid_data(self):
        future_date = (date.today() + timedelta(days=30)).isoformat()
        response = self.client.post(
            "/api/journey",
            json={
                "name": "Ada Test",
                "email": "ada@example.com",
                "destination": "Patagonia",
                "travel_style": "Luxury",
                "travel_period": future_date,
                "travelers": 2,
                "special_requirements": "<script>alert(1)</script> Vegan",
                "language": "es",
                "consent": True,
            },
        )
        self.assertEqual(response.status_code, 201, response.text)

        self.assertNotIn("pipedrive_sync", response.json())

        request = self.db.query(TravelRequest).one()

        self.assertEqual(request.integration_sync_status, "pending")

        self.assertTrue(request.consent)
        self.assertIsNotNone(request.consent_at)
        self.assertNotIn("<script>", request.special_requirements)

        rejected = self.client.post(
            "/api/journey",
            json={
                "name": "Ada Test",
                "email": "not-an-email",
                "destination": "Patagonia",
                "travel_style": "Luxury",
                "travel_period": future_date,
                "travelers": 0,
                "consent": False,
            },
        )
        self.assertEqual(rejected.status_code, 422)

    def test_tour_inquiries_are_saved_and_operator_protected(self):
        response = self.client.post(
            "/api/tour-inquiries",
            json={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "email": "ada@example.com",
                "tour_name": "Santiago Unveiled",
                "message": "<script>alert(1)</script> I am interested.",
                "language": "en",
                "consent": True,
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        inquiry = self.db.query(TourInquiry).one()
        self.assertIsNotNone(inquiry.consent_at)
        self.assertNotIn("<script>", inquiry.message)

        unauthorized = self.client.get("/api/operator/tour-inquiries")
        self.assertEqual(unauthorized.status_code, 401)

        self._login()
        listed = self.client.get("/api/operator/tour-inquiries")
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()[0]["tour_name"], "Santiago Unveiled")
        self.assertEqual(listed.json()[0]["message"], "alert(1)  I am interested.")

        rejected = self.client.post(
            "/api/tour-inquiries",
            json={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "email": "ada@example.com",
                "tour_name": "Santiago Unveiled",
                "message": "Please contact me.",
                "consent": False,
            },
        )
        self.assertEqual(rejected.status_code, 422)

        blank_message = self.client.post(
            "/api/tour-inquiries",
            json={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "email": "ada@example.com",
                "tour_name": "Santiago Unveiled",
                "message": "   ",
                "consent": True,
            },
        )
        self.assertEqual(blank_message.status_code, 422)

    def test_journey_saves_multi_destination_preferences_and_duration(self):
        self.db.add(
            TariffCard(
                destination="Santiago",
                travel_style="*",
                season_name="Demo anual",
                net_rate=620,
                public_rate=775,
                tax_rate=0.19,
                currency="USD",
                rule_version="test-1",
                is_demo=True,
                active=True,
            )
        )
        self.db.add(
            TariffCard(
                destination="Patagonia",
                travel_style="*",
                season_name="Demo anual",
                net_rate=800,
                public_rate=1000,
                tax_rate=0.1,
                currency="USD",
                rule_version="test-1",
                is_demo=True,
                active=True,
            )
        )
        self.db.commit()
        response = self.client.post(
            "/api/journey",
            json={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "email": "ada@example.com",
                "origin": "United Kingdom",
                "language": "en",
                "destinations": ["Patagonia", "Santiago"],
                "travel_motives": ["Photography", "Nature"],
                "travel_period": "Summer 2027",
                "duration_days": 5,
                "travelers": 3,
                "include_accommodation": True,
                "accommodation_preferences": "Eco-lodge",
                "message": "<script>alert(1)</script> Vegetarian",
                "consent": True,
            },
        )

        self.assertEqual(response.status_code, 201, response.text)

        payload = response.json()

        self.assertIn("request_id", payload)
        self.assertNotIn("quote", payload)
        self.assertNotIn("quote_id", payload)
        self.assertNotIn("breakdown", payload)
        self.assertNotIn("total", payload)

        self.assertNotIn("pipedrive_sync", payload)
        request = self.db.query(TravelRequest).one()
        self.assertEqual(request.destinations, ["Patagonia", "Santiago"])
        self.assertEqual(request.travel_motives, ["Photography", "Nature"])
        self.assertEqual(request.duration_days, 5)
        self.assertEqual(request.travelers, 3)
        self.assertTrue(request.include_accommodation)
        self.assertEqual(request.accommodation_preferences, "Eco-lodge")
        self.assertNotIn("<script>", request.special_requirements)
        quote = self.db.query(Quote).one()
        self.assertEqual(quote.breakdown["duration_days"], 5)
        self.assertEqual(
            quote.breakdown["destinations"], ["Patagonia", "Santiago"]
        )
        self.assertTrue(quote.breakdown["accommodation_requested"])
        self.assertFalse(quote.breakdown["accommodation_included_in_estimate"])

    def test_operator_routes_require_authentication(self):
        response = self.client.get("/api/operator/quotes")
        self.assertEqual(response.status_code, 401)


    def test_price_adjustment_is_audited_and_payment_is_single_and_gated(self):
        quote_id = self._create_quote()

        # 1. Impedir pagos sin autenticación.
        unauthorized = self.client.post(
            "/api/operator/payments",
            json={"quote_id": quote_id, "amount": 100},
        )
        self.assertEqual(
            unauthorized.status_code, 401, unauthorized.text
        )

        # 2. Autenticar al operador.
        self._login()

        # 3. Impedir pagos de cotizaciones pendientes.
        pending = self.client.post(
            "/api/operator/payments",
            json={"quote_id": quote_id, "amount": 100},
        )
        self.assertEqual(
            pending.status_code, 409, pending.text
        )

        # 4. Ajustar el precio.
        adjustment = self.client.patch(
            f"/api/operator/quotes/{quote_id}/price",
            json={
                "total": "2500.00",
                "reason": "Ajuste por temporada",
            },
        )
        self.assertEqual(
            adjustment.status_code, 200, adjustment.text
        )
        self.assertEqual(adjustment.json()["total"], "2500.00")

        # 5. Aprobar la cotización.
        approved = self.client.post(
            f"/api/operator/quotes/{quote_id}/approval",
            json={"approved": True},
        )
        self.assertEqual(
            approved.status_code, 200, approved.text
        )
        self.assertEqual(approved.json()["total"], "2500.00")

        quote = self.db.query(Quote).filter_by(id=quote_id).one()

        self.assertEqual(quote.approved_by, "test-operator")
        self.assertIsNotNone(quote.approved_at)
        self.assertIsNone(quote.pipedrive_deal_id)

        # 6. Impedir montos superiores al total aprobado.
        over_limit = self.client.post(
            "/api/operator/payments",
            json={"quote_id": quote_id, "amount": 999999},
        )
        self.assertEqual(
            over_limit.status_code, 422, over_limit.text
        )

        # 7. Registrar un pago DEMO válido.
        paid = self.client.post(
            "/api/operator/payments",
            json={"quote_id": quote_id, "amount": "1000.00"},
        )
        self.assertEqual(
            paid.status_code, 201, paid.text
        )
        self.assertEqual(
            self.db.query(Payment).one().amount,
            Decimal("1000.00"),
        )

        # 8. Impedir pagos duplicados.
        duplicate = self.client.post(
            "/api/operator/payments",
            json={"quote_id": quote_id, "amount": 1000},
        )
        self.assertEqual(
            duplicate.status_code, 409, duplicate.text
        )


    def test_pipedrive_person_deal_label_and_approval_sync(self):
        os.environ["PIPEDRIVE_API_TOKEN"] = "server-only-token"
        os.environ["PIPEDRIVE_API_BASE_URL"] = "https://sandbox.example/api/v2"
        os.environ["PIPEDRIVE_SOURCE_LABEL_ID"] = "17"
        quote_id = self._create_quote()
        quote = self.db.query(Quote).filter_by(id=quote_id).one()

        class FakeResponse:
            def __init__(self, entity_id):
                self.entity_id = entity_id

            def raise_for_status(self):
                return None

            def json(self):
                return {"success": True, "data": {"id": self.entity_id}}

        with patch(
            "backend.integrations.httpx.request",
            side_effect=[FakeResponse(31), FakeResponse(41)],
        ) as request:
            self.assertTrue(sync_journey_to_pipedrive(self.db, quote.request, quote))
        self.assertEqual(quote.request.pipedrive_person_id, 31)
        self.assertEqual(quote.pipedrive_deal_id, 41)
        deal_payload = request.call_args_list[1].kwargs["json"]
        self.assertEqual(deal_payload["label_ids"], [17])
        self.assertEqual(quote.request.integration_sync_status, "synced")

        quote.status = "APPROVED"
        self.db.commit()
        with patch(
            "backend.integrations.httpx.request",
            return_value=FakeResponse(41),
        ) as request:
            self.assertTrue(sync_quote_status_to_pipedrive(self.db, quote))
        self.assertEqual(request.call_args.kwargs["json"]["status"], "open")

        quote.status = "PENDING_HITL"
        quote.total = 2500.0
        self.db.commit()

        with patch(
            "backend.integrations.httpx.request",
            return_value=FakeResponse(41),
        ) as request:

            self.assertTrue(
                sync_quote_status_to_pipedrive(
                    self.db,
                    quote,
                )
            )

        payload = request.call_args.kwargs["json"]

        self.assertEqual(payload["status"], "open")
        self.assertEqual(payload["value"], 2500.0)

        quote.status = "REJECTED"
        self.db.commit()

        with patch(
            "backend.integrations.httpx.request",
            return_value=FakeResponse(41),
        ) as request:

            self.assertTrue(
                sync_quote_status_to_pipedrive(
                    self.db,
                    quote,
                )
            )

        self.assertEqual(
            request.call_args.kwargs["json"]["status"],
            "lost",
        )


    def test_rejection_requires_a_reason_and_is_in_history(self):
        quote_id = self._create_quote()
        self._login()

        missing_reason = self.client.post(
            f"/api/operator/quotes/{quote_id}/approval",
            json={"approved": False},
        )
        self.assertEqual(missing_reason.status_code, 422)

        rejected = self.client.post(
            f"/api/operator/quotes/{quote_id}/approval",
            json={"approved": False, "rejection_reason": "Fuera de temporada"},
        )
        self.assertEqual(rejected.status_code, 200, rejected.text)
        quote = self.db.query(Quote).filter_by(id=quote_id).one()
        self.assertEqual(quote.rejected_by, "test-operator")
        self.assertIsNotNone(quote.rejected_at)
        self.assertEqual(quote.rejection_reason, "Fuera de temporada")
        history = self.client.get("/api/operator/quotes/history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()[0]["status"], "REJECTED")
        self.assertEqual(history.json()[0]["total"], "2200.00")

    def test_tariff_snapshot_uses_database_rule_and_season(self):
        quote = calculate_quote(
            self.db,
            travelers=2,
            style="Luxury",
            destination="Patagonia",
            travel_period="Verano 2027",
        )
        self.assertEqual(quote["breakdown"]["net_amount"], "1600.00")
        self.assertEqual(quote["breakdown"]["margin"], "400.00")
        self.assertEqual(quote["breakdown"]["taxes"], "200.00")
        self.assertEqual(quote["rule_version"], "test-1")

        with self.assertRaises(NoTariffAvailable):
            calculate_quote(
                self.db,
                travelers=2,
                style="Luxury",
                destination="Atacama",
                travel_period="Verano 2027",
            )

    def test_money_decimal_precision(self):
        self.assertEqual(money(Decimal("0.1") + Decimal("0.2")), Decimal("0.30"))
        self.assertEqual(money("10.005"), Decimal("10.01"))
        self.assertEqual(money("10.004"), Decimal("10.00"))
        for invalid_amount in ("-1.00", "10.001", "1234567890123.00", "NaN", "Infinity"):
            with self.subTest(amount=invalid_amount):
                with self.assertRaises(ValidationError):
                    QuotePriceUpdate.model_validate(
                        {"total": invalid_amount, "reason": "Ajuste autorizado"}
                    )
                with self.assertRaises(ValidationError):
                    PaymentRequest.model_validate(
                        {"quote_id": 1, "amount": invalid_amount}
                    )

    def test_quote_uses_decimal_rounding(self):
        self.tariff.net_rate = Decimal("8.00")
        self.tariff.public_rate = Decimal("10.05")
        self.tariff.tax_rate = Decimal("0.10")
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.tariff.net_rate, Decimal("8.00"))
        self.assertEqual(self.tariff.public_rate, Decimal("10.05"))
        self.assertEqual(self.tariff.tax_rate, Decimal("0.100000"))

        quote = calculate_quote(
            self.db,
            travelers=1,
            style="Luxury",
            destination="Patagonia",
            travel_period="Verano 2027",
        )
        self.assertEqual(quote["taxes"], Decimal("1.01"))
        self.assertEqual(quote["total"], Decimal("11.06"))
        self.assertEqual(quote["breakdown"]["tax_rate"], "0.100000")
        self.assertEqual(quote["breakdown"]["taxes"], "1.01")
        self.assertEqual(quote["breakdown"]["total"], "11.06")

    def test_demo_seed_contains_only_south_american_destinations_and_demo_rates(self):
        seed_demo_data()
        tours = self.db.query(Tour).all()
        destinations = {tour.destination for tour in tours}
        self.assertIn("Patagonia", destinations)
        self.assertIn("Uyuni", destinations)
        self.assertNotIn("Thailand", destinations)
        tariffs = self.db.query(TariffCard).all()
        self.assertTrue(tariffs)
        self.assertTrue(all(tariff.is_demo for tariff in tariffs))
        self.assertIn(
            "Rio de Janeiro", {tariff.destination for tariff in tariffs}
        )

    def test_schema_rejects_dates_in_the_past(self):
        with self.assertRaises(ValueError):
            JourneyRequest(
                name="Ada Test",
                email="ada@example.com",
                destination="Patagonia",
                travel_style="Luxury",
                travel_period="2000-01-01",
                travelers=2,
                consent=True,
            )


    def test_journey_without_tariff_is_preserved(self):
        self.tariff.active = False
        self.db.commit()

        future_date = (
            date.today() + timedelta(days=30)
        ).isoformat()

        response = self.client.post(
            "/api/journey",
            json={
                "first_name": "Test",
                "last_name": "Customer",
                "email": "test@example.com",
                "destinations": ["Patagonia"],
                "travel_motives": ["Luxury"],
                "travel_period": future_date,
                "duration_days": 5,
                "travelers": 2,
                "consent": True,
            },
        )

        self.assertEqual(
            response.status_code, 201, response.text
        )

        payload = response.json()

        self.assertEqual(
            payload["status"],
            "PENDING_MANUAL_QUOTE",
        )

        self.assertNotIn("quote", payload)

        request = self.db.query(TravelRequest).one()

        self.assertEqual(
            request.status,
            "PENDING_MANUAL_QUOTE",
        )

        self.assertEqual(
            self.db.query(Customer).count(), 1
        )

        self.assertEqual(
            self.db.query(Quote).count(), 0
        )

        unauthorized = self.client.get(
            "/api/operator/requests/manual"
        )

        self.assertEqual(
            unauthorized.status_code, 401
        )

        self._login()

        authorized = self.client.get(
            "/api/operator/requests/manual"
        )

        self.assertEqual(
            authorized.status_code, 200
        )

        self.assertEqual(
            authorized.json()[0]["request_id"],
            request.id,
        )

    def test_journey_accepts_extended_field_lengths(self):
        response = self.client.post(
            "/api/journey",
            json={
                "first_name": "A" * 100,
                "last_name": "B" * 100,
                "email": "compatibility@example.com",
                "origin": "C" * 150,
                "destinations": ["D" * 100, "E" * 100],
                "travel_motives": ["F" * 60, "G" * 60],
                "travel_period": "Verano 2027",
                "duration_days": 5,
                "travelers": 2,
                "language": "es",
                "consent": True,
            },
        )
        self.assertEqual(response.status_code, 201, response.text)

        request = self.db.query(TravelRequest).filter_by(
            id=response.json()["request_id"]
        ).one()
        self.assertEqual(request.status, "PENDING_MANUAL_QUOTE")
        self.assertEqual(request.destination, f"{'D' * 100}, {'E' * 100}")
        self.assertEqual(request.travel_style, f"{'F' * 60}, {'G' * 60}")
        self.assertEqual(len(request.customer.name), 201)
        self.assertEqual(request.customer.country, "C" * 150)


    def test_domain_exception_mapping(self):
        from backend.exceptions import NotFoundError
        from backend.services.payment_service import (
            prepare_demo_payment,
        )

        data = PaymentRequest(
            quote_id=999999,
            amount="100.00",
        )

        with self.assertRaises(NotFoundError):
            prepare_demo_payment(
                data,
                self.db,
                "test-operator",
            )

        self._login()

        response = self.client.post(
            "/api/operator/payments",
            json={
                "quote_id": 999999,
                "amount": "100.00",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            response.json(),
            {"detail": "Cotización no encontrada."},
        )




    # Final release coverage: management, catalog and input validation.
    def test_manual_quote_creation_is_protected_and_single(self):
        customer = Customer(name="Cliente prueba", email="manual@example.com", language="es")
        self.db.add(customer)
        self.db.flush()
        request = TravelRequest(customer_id=customer.id, destination="Atacama", destinations=["Atacama"],
                                travel_style="Nature", travel_motives=["Nature"],
                                start_date="Verano 2027", travel_period="Verano 2027",
                                duration_days=5, travelers=2, language="es", consent=True,
                                status="PENDING_MANUAL_QUOTE", integration_sync_status="pending")
        self.db.add(request)
        self.db.commit()
        rid = request.id
        url = f"/api/operator/requests/{rid}/manual-quote"
        payload = {"net_amount": "1000.00", "margin": "200.00", "taxes": "120.00", "currency": "USD", "reason": "Cotización de prueba"}
        self.assertEqual(self.client.post(url, json=payload).status_code, 401)
        self._login()
        result = self.client.post(url, json=payload)
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(result.json()["total"], "1320.00")
        self.assertTrue(result.json()["is_demo"])
        self.assertEqual(result.json()["status"], "PENDING_HITL")
        qid = result.json()["quote_id"]
        self.assertEqual(self.client.post(url, json=payload).status_code, 409)
        self.db.expire_all()
        quote = self.db.query(Quote).filter_by(id=qid).one()
        self.assertIsNone(quote.tariff_id)
        self.assertEqual(quote.total, Decimal("1320.00"))
        self.assertEqual(quote.breakdown["manual_created_by"], "test-operator")
        self.assertEqual(self.client.post("/api/operator/payments", json={"quote_id": qid, "amount": "100.00"}).status_code, 409)
        approved = self.client.post(f"/api/operator/quotes/{qid}/approval", json={"approved": True})
        self.assertEqual(approved.status_code, 200, approved.text)
        payment = self.client.post("/api/operator/payments", json={"quote_id": qid, "amount": "100.00"})
        self.assertEqual(payment.status_code, 201, payment.text)
        self.assertEqual(self.client.post("/api/operator/payments", json={"quote_id": qid, "amount": "100.00"}).status_code, 409)
        self.assertEqual(self.client.get("/api/operator/payments").json()[0]["provider"], "DEMO")

    def test_catalog_operator_publish_edit_archive(self):
        url = "/api/operator/catalog"
        payload = {"name": "Tour de prueba", "destination": "Atacama", "category": "Nature", "description": "Prueba",
                   "duration_days": 2, "is_active": True, "translations": {"en": {"name": "Test tour", "description": "Test"}},
                   "itinerary": [{"day": 1, "title": "Llegada", "description": "Prueba"}]}
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.post(url, json=payload).status_code, 401)
        self._login()
        created = self.client.post(url, json=payload)
        self.assertEqual(created.status_code, 201, created.text)
        tid = created.json()["id"]
        public = self.client.get(f"/api/tours/{tid}")
        self.assertEqual(public.status_code, 200)
        self.assertEqual(public.json()["translations"]["en"]["name"], "Test tour")
        self.assertEqual(len(public.json()["itinerary"]), 1)
        invalid = {**payload, "itinerary": [{"day": 3, "title": "Invalid"}]}
        self.assertEqual(self.client.patch(f"{url}/{tid}", json=invalid).status_code, 422)
        archived = self.client.patch(f"{url}/{tid}", json={**payload, "is_active": False})
        self.assertEqual(archived.status_code, 200, archived.text)
        self.assertEqual(self.client.get(f"/api/tours/{tid}").status_code, 404)
        self.assertNotIn(tid, [tour["id"] for tour in self.client.get("/api/tours").json()])
        self.assertIn(tid, [tour["id"] for tour in self.client.get(url).json()])

    def test_form_rejects_blank_duplicate_and_inconsistent_period(self):
        start = date.today() + timedelta(days=30)
        end = start + timedelta(days=2)
        payload = {"first_name": "Cliente", "last_name": "Prueba", "email": "test@example.com",
                   "destinations": ["Patagonia"], "travel_motives": ["Nature"], "travelers": 2,
                   "duration_days": 3, "travel_period": f"{start.isoformat()} to {end.isoformat()}", "consent": True}
        for invalid in [{"first_name": "   "}, {"destinations": ["   "]},
                        {"destinations": ["Patagonia", "patagonia"]}, {"duration_days": 4},
                        {"destinations": [123]}, {"travel_motives": ["  "]}]:
            with self.subTest(invalid=invalid):
                result = self.client.post("/api/journey", json={**payload, **invalid})
                self.assertEqual(result.status_code, 422, result.text)
        self.assertEqual(self.db.query(TravelRequest).count(), 0)


if __name__ == "__main__":
    unittest.main()
