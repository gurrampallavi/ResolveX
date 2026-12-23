from django.test import TestCase
from django.contrib.auth import get_user_model


class SecurityTests(TestCase):

    def setUp(self):
        self.customer = get_user_model().objects.create_user(
            username="testcustomer",
            password="TestPassword123!"
        )

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_dashboard_requires_login(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 302)

    def test_customer_cannot_access_agent_dashboard(self):
        self.client.force_login(self.customer)
        response = self.client.get("/agent-dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_customer_cannot_download_pdf(self):
        self.client.force_login(self.customer)
        response = self.client.get("/download-pdf-report/")
        self.assertEqual(response.status_code, 403)

    def test_customer_cannot_download_excel(self):
        self.client.force_login(self.customer)
        response = self.client.get("/download-excel-report/")
        self.assertEqual(response.status_code, 403)