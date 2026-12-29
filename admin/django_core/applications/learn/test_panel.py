from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from .models import Learn, LearnCategory
from .video_forms import VideoForm
from .views.video_views import filtered_videos


class LessonTests(TestCase):
    def setUp(self):
        self.cat = LearnCategory.objects.create(title="نصب")
        self.general = Learn.objects.create(category=self.cat, title="عمومی", video="a.mp4")
        self.seller = Learn.objects.create(category=self.cat, audience="seller", title="فاکتور", video="b.webm")
        self.executive = Learn.objects.create(category=self.cat, audience="executive", title="پروژه", video="c.mp4")

    def test_role_visibility(self):
        for role, expected in (("seller", [self.general, self.seller]),
                               ("executive", [self.general, self.executive]),
                               ("user", [self.general]), (None, [self.general])):
            self.assertCountEqual(Learn.published_for(role), expected)

    def test_incomplete_and_hidden(self):
        Learn.objects.create(category=self.cat, title="بدون فایل")
        Learn.objects.create(title="بدون دسته", video="d.webm")
        self.assertEqual(Learn.published_for("seller").count(), 2)
        Learn.objects.filter(pk=self.seller.pk).update(is_active=False)
        self.assertCountEqual(Learn.published_for("seller"), [self.general])
        self.cat.is_active = False
        self.cat.save()
        self.assertFalse(Learn.published_for("executive").exists())

    def test_search(self):
        self.assertEqual(filtered_videos({"q": "فروشندگان"}).get(), self.seller)
        self.assertEqual(filtered_videos({"q": "پروژه"}).get(), self.executive)
        self.assertEqual(filtered_videos({"q": "منتشر شده"}).count(), 3)

    def test_edit_preserves_file_and_title(self):
        data = {"title":"عنوان جدید", "category":self.cat.pk, "audience":"executive", "is_active":"on"}
        form = VideoForm(data, instance=self.seller)
        self.assertTrue(form.is_valid(), form.errors)
        video = form.save()
        self.assertEqual(video.video.name, "b.webm")
        self.assertEqual(video.title, data["title"])
        self.assertFalse(Learn.published_for("seller").filter(pk=video.pk).exists())

    def test_invalid_upload_and_audience(self):
        data = {"title":"ویدیو", "category": self.cat.pk, "audience":"other"}
        form = VideoForm(data, {"video": SimpleUploadedFile("test.mp4", b"invalid")})
        self.assertIn("video", form.errors)
        self.assertIn("audience", form.errors)
