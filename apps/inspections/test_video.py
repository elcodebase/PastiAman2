from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse


class VideoTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("seller"))

    @patch("apps.inspections.video.start_scene", return_value="abc123")
    def test_upload_remembers_scene(self, start):
        video = SimpleUploadedFile("a.mp4", b"x", content_type="video/mp4")
        response = self.client.post(reverse("upload_video"), {"video": video}, follow=True)
        self.assertContains(response, 'id="job"')
        self.assertEqual(self.client.session["scene_id"], "abc123")

    @patch("apps.inspections.video.start_scene")
    def test_non_video_costs_nothing(self, start):
        file = SimpleUploadedFile("a.txt", b"x", content_type="text/plain")
        self.client.post(reverse("upload_video"), {"video": file})
        start.assert_not_called()

    def test_no_scene_no_download(self):
        self.assertEqual(self.client.get(reverse("video_file")).status_code, 404)
