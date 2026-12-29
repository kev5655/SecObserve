from datetime import date
from unittest.mock import patch

from django.core.management import call_command
from rest_framework.test import APIClient

from application.access_control.models import User
from application.authorization.services.roles_permissions import Roles
from application.core.models import Observation, Observation_Log, Product, Product_Member
from application.core.types import Assessment_Status, Status
from unittests.base_test_case import BaseTestCase

EXPIRY_DATE = date(2027, 1, 28)


@patch("application.core.services.assessment.push_observation_to_issue_tracker")
class TestAssessmentRiskAcceptanceExpiryDate(BaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        with patch("application.core.signals.get_current_user", return_value=None):
            call_command("loaddata", "unittests/fixtures/unittests_fixtures.json", verbosity=0)

        self.product = Product.objects.get(pk=1)
        self.product.assessments_need_approval = True
        self.product.save()

        self.observation = Observation.objects.get(pk=4)
        self.observation.assessment_status = Status.STATUS_RISK_ACCEPTED
        self.observation.current_status = Status.STATUS_RISK_ACCEPTED
        self.observation.risk_acceptance_expiry_date = EXPIRY_DATE
        self.observation.save()

        service_account = User.objects.create_user(
            username="sa_auto_approved", is_service_account=True, assessments_auto_approved=True
        )
        Product_Member.objects.create(product=self.product, user=service_account, role=Roles.Writer)
        self.client = APIClient()
        self.client.force_authenticate(user=service_account)

    def _assert_expiry_date(self, expected: date | None) -> None:
        self.observation.refresh_from_db()
        self.assertEqual(Status.STATUS_RISK_ACCEPTED, self.observation.current_status)
        self.assertEqual(expected, self.observation.risk_acceptance_expiry_date)
        observation_log = Observation_Log.objects.filter(observation=self.observation).latest("id")
        self.assertEqual(Assessment_Status.ASSESSMENT_STATUS_AUTO_APPROVED, observation_log.assessment_status)

    def test_assessment_without_expiry_date_keeps_it(self, _mock_push) -> None:
        response = self.client.patch(
            f"/api/observations/{self.observation.pk}/assessment/", {"comment": "only a comment"}, "json"
        )

        self.assertEqual(200, response.status_code)
        self._assert_expiry_date(EXPIRY_DATE)

    def test_assessment_with_empty_expiry_date_removes_it(self, _mock_push) -> None:
        response = self.client.patch(
            f"/api/observations/{self.observation.pk}/assessment/",
            {"comment": "unlimited", "risk_acceptance_expiry_date": None},
            "json",
        )

        self.assertEqual(200, response.status_code)
        self._assert_expiry_date(None)

    def test_bulk_assessment_without_expiry_date_keeps_it(self, _mock_push) -> None:
        response = self.client.post(
            "/api/observations/bulk_assessment/",
            {"comment": "only a comment", "observations": [self.observation.pk]},
            "json",
        )

        self.assertEqual(204, response.status_code)
        self._assert_expiry_date(EXPIRY_DATE)

    def test_product_bulk_assessment_without_expiry_date_keeps_it(self, _mock_push) -> None:
        response = self.client.post(
            f"/api/products/{self.product.pk}/observations_bulk_assessment/",
            {"comment": "only a comment", "observations": [self.observation.pk]},
            "json",
        )

        self.assertEqual(204, response.status_code)
        self._assert_expiry_date(EXPIRY_DATE)
