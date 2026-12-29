from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Complaint, TicketActivity


@override_settings(SECURE_SSL_REDIRECT=False)
class DuplicateSubmissionTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='duplicate_test',
            email='test@example.com'
        )
        self.client.force_login(self.user)
        self.url = reverse('submit_complaint')

    def complaint_data(self):
        response = self.client.get(self.url)
        token = str(response.context['submission_token'])

        return {
            'subject': 'Duplicate Test',
            'description': 'Testing duplicate prevention',
            'category': 'Other',
            'priority': 'Medium',
            'submission_token': token
        }

    @patch('tickets.views.send_ticket_email')
    def test_same_token_creates_one_ticket(self, mock_email):
        data = self.complaint_data()

        for _ in range(2):
            response = self.client.post(self.url, data)
            self.assertEqual(response.status_code, 302)

        self.assertEqual(Complaint.objects.count(), 1)
        self.assertEqual(TicketActivity.objects.count(), 1)
        mock_email.assert_called_once()

    @patch('tickets.views.send_ticket_email')
    def test_new_token_allows_new_ticket(self, mock_email):
        first = self.complaint_data()
        second = self.complaint_data()

        self.assertNotEqual(
            first['submission_token'],
            second['submission_token']
        )

        self.assertEqual(self.client.post(self.url, first).status_code, 302)
        self.assertEqual(self.client.post(self.url, second).status_code, 302)
        self.assertEqual(Complaint.objects.count(), 2)
        self.assertEqual(mock_email.call_count, 2)

    @patch('tickets.views.send_ticket_email')
    def test_invalid_token_rejected(self, mock_email):
        data = self.complaint_data()
        data['submission_token'] = 'invalid'

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Complaint.objects.count(), 0)
        mock_email.assert_not_called()

    @patch('tickets.views.send_ticket_email')
    def test_other_customer_cannot_reuse_token(self, mock_email):
        data = self.complaint_data()
        self.client.post(self.url, data)

        other = get_user_model().objects.create_user(
            username='other_customer'
        )
        self.client.force_login(other)

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Complaint.objects.count(), 1)
        mock_email.assert_called_once()

    @patch('tickets.views.send_ticket_email')
    def test_attachment_not_duplicated(self, mock_email):
        png = b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwC'
            'AAAAC0lEQVR42mP8/x8AAwMCAO+aORsAAAAASUVORK5CYII='
        )

        with TemporaryDirectory() as folder:
            with self.settings(MEDIA_ROOT=folder):
                data = self.complaint_data()

                for _ in range(2):
                    data['attachment'] = SimpleUploadedFile(
                        'proof.png', png, content_type='image/png'
                    )
                    response = self.client.post(self.url, data)
                    self.assertEqual(response.status_code, 302)

                self.assertEqual(Complaint.objects.count(), 1)
                self.assertEqual(len(list(Path(folder).rglob('*.png'))), 1)
                mock_email.assert_called_once()