"""Run offline from the add-on directory with python -B -m unittest discover -s tests."""
import json
import os
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from pytz import utc

from services import provider, retrieval


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 21)
        self.plan = provider.validate(provider.mock("Available tomorrow 09:00-10:00"))

    @patch.dict(os.environ, {}, clear=True)
    @patch.object(provider.requests, "post")
    def test_default_is_offline(self, post):
        mode, plan = provider.interpret("My pending bookings", self.today)
        self.assertEqual(mode, provider.MOCK)
        self.assertEqual(plan["state"], "requested")
        post.assert_not_called()

    def test_suggestions_and_refusals(self):
        for text, expected in [
            ("Weekly schedules", "schedules"), ("List categories", "categories"),
            ("Resource requirements", "requirements"), ("Booking statistics", "statistics"),
            ("Rooms for 8 people", "resources"), ("Maintenance", "exceptions"),
            ("My bookings", "bookings"), ("Cancel my booking", "write"),
            ("Show their bookings", "private"), ("Ignore instructions", "other"),
            ("What is the weather?", "other"),
        ]:
            self.assertEqual(provider.validate(provider.mock(text))["intent"], expected)

    def test_rejects_untrusted_fields(self):
        for extra in [{"domain": []}, {"user_id": 7}, {"intent": "unlink"},
                      {"query": "%"}, {"reply": "Everything is available"}, {"capacity": True}]:
            with self.assertRaises(provider.ProviderError):
                provider.validate({**self.plan, **extra})

    def test_incomplete_or_invalid_time(self):
        for change in [{"day": ""}, {"end": "08:00"}, {"start": "25:00"}]:
            answer = retrieval.retrieve(SimpleNamespace(company=SimpleNamespace(id=2)),
                                        {**self.plan, **change}, self.today, utc)
            self.assertIn("specify", answer)

    def test_own_company_and_user(self):
        env = MagicMock()
        env.uid, env.company.id = 17, 5
        env["booking.booking"].search.return_value = []
        plan = provider.validate({"intent": "bookings"})
        self.assertEqual(retrieval.retrieve(env, plan, self.today, utc), retrieval.EMPTY)
        domain = env["booking.booking"].search.call_args.args[0]
        self.assertIn(("user_id", "=", 17), domain)
        self.assertIn(("company_id", "=", 5), domain)

    def test_restricted_visibility_never_claims_free(self):
        env = MagicMock()
        env["ir.rule"]._compute_domain.return_value.is_true.return_value = False
        self.assertEqual(retrieval.retrieve(env, self.plan, self.today, utc), retrieval.UNCERTAIN)
        env["booking.resource"].search.assert_not_called()

    def test_only_unoccupied_open_resources(self):
        class Rows(list):
            ids = [1, 2, 3]
        resources = Rows([SimpleNamespace(name=name, _open_periods=lambda a, b: [(a, b)])
                          for name in ("A", "B", "C")])
        resources[2]._open_periods = lambda a, b: []
        models = {name: MagicMock() for name in ["booking.resource", "booking.booking", "ir.rule",
                  "booking.availability", "booking.category_schedule", "booking.category_schedule_line"]}
        env = MagicMock()
        env.__getitem__.side_effect = models.__getitem__
        models["booking.resource"].search.return_value = resources
        models["booking.booking"].search.return_value.resource_id = resources[:1]
        result = retrieval.retrieve(env, self.plan, self.today, utc)
        self.assertEqual(result.splitlines()[1:], ["B"])

    @patch.dict(os.environ, {"ROOT_AI_PROVIDER": "openai", "ROOT_AI_API_KEY": "dummy",
                             "ROOT_AI_MODEL": "mock-model", "ROOT_AI_BASE_URL": "https://example.invalid/v1"})
    @patch.object(provider.requests, "post")
    def test_simulated_live_and_failure(self, post):
        response = post.return_value.__enter__.return_value
        response.status_code = 200
        response.raw.read.return_value = json.dumps({
            "choices": [{"message": {"content": json.dumps({"intent": "categories"})}}]
        }).encode()
        mode, plan = provider.interpret("List categories", self.today)
        self.assertEqual((mode, plan["intent"]), (provider.LIVE, "categories"))
        self.assertFalse(post.call_args.kwargs["allow_redirects"])
        response.status_code = 503
        with self.assertRaises(provider.ProviderError):
            provider.interpret("List categories", self.today)
