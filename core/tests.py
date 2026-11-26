from django.test import TestCase, Client
from unittest.mock import patch
import requests

class HubErrorHandlingTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_random_link_returns_custom_404_page(self):
        """Random unmapped link should gracefully return custom 404 without crashing."""
        response = self.client.get("/random-unmapped-link/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertIn("Sector Not Found", response.content.decode("utf-8"))
        self.assertIn("404", response.content.decode("utf-8"))

    def test_api_view_no_api_key(self):
        """When TMDB_API_KEY is missing, gracefully displays styled advisory without crashing."""
        with self.settings(TMDB_API_KEY=None):
            response = self.client.get("/api/")
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "core/api_movies.html")
            self.assertIn("Missing Security Clearance", response.content.decode("utf-8"))

    @patch("requests.get")
    def test_api_view_network_connection_crash(self, mock_get):
        """When internet/connection crashes or times out, gracefully displays error without 500 crash."""
        mock_get.side_effect = requests.RequestException("Connection refused / Network down")
        with self.settings(TMDB_API_KEY="test_dummy_key_123"):
            response = self.client.get("/api/")
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "core/api_movies.html")
            self.assertIn("Bureau Network Failure", response.content.decode("utf-8"))

    @patch("requests.get")
    def test_api_view_upstream_api_failure(self, mock_get):
        """When TMDB API returns an upstream error status, renders styled advisory."""
        mock_get.return_value.status_code = 401
        mock_get.return_value.text = "Invalid API key"
        with self.settings(TMDB_API_KEY="invalid_key"):
            response = self.client.get("/api/")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Bureau Error 401", response.content.decode("utf-8"))

    def test_embedded_view_renders_wokwi_link(self):
        """The /embedded/ route should return 200 and include the Wokwi project link."""
        response = self.client.get("/embedded/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/embedded.html")
        self.assertIn("https://wokwi.com/projects/481765861301075969", response.content.decode("utf-8"))
