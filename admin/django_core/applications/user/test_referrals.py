from django.test import TestCase
from applications.score.models import UserScoreLog
from .models import JobCertificate, User, UserInvitation
from .referrals import registrations


class ReferralReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.bulk_create([
            User(username="sender", first_name="سارا", last_name="رضایی",
                 mobile="09111111111", referral_code="AB1234"),
            User(username="colleague", mobile="09222222222", referral_code="AC4567"),
        ])
        cls.sender = User.objects.get(username="sender")
        cls.member = User.objects.get(username="colleague")
        cls.row = UserInvitation.objects.create(inviter=cls.sender, invited_user=cls.member,
                                                invited_mobile=cls.member.mobile)
        UserInvitation.objects.create(inviter=cls.sender, invited_mobile="09333333333")

    def test_only_registered_members_and_search(self):
        for text in ("", "سارا رضایی", "ab1234", self.member.mobile):
            self.assertEqual(registrations(text).get().pk, self.row.pk)
        self.assertFalse(registrations("09333333333").exists())

    def test_document_priority(self):
        self.assertEqual(registrations().get().doc_state, "followup")
        JobCertificate.objects.create(user=self.member, file="a.png", rejection_reason="ناخوانا")
        self.assertEqual(registrations().get().doc_state, "followup")
        JobCertificate.objects.create(user=self.member, file="b.png", type=JobCertificate.FileType.Technical)
        self.assertEqual(registrations(status="pending").get().pk, self.row.pk)
        JobCertificate.objects.bulk_create([JobCertificate(user=self.member, file="c.png", type=JobCertificate.FileType.Introduction,
                                      is_verified=True)])
        self.assertFalse(registrations(status="pending").exists())
        self.assertEqual(registrations(status="approved").get().pk, self.row.pk)

    def test_only_matching_inviter_credit(self):
        for user, role, points in ((self.sender, "inviter", 23), (self.member, "invited", 15)):
            UserScoreLog.objects.create(user=user, transaction_code="REFERRAL", direction="earned",
                reference_type="invitation", reference_id=f"{self.row.pk}:{role}", amount=points,
                balance_before=0, balance_after=points, idempotency_key=f"test:{role}")
        with self.assertNumQueries(1):
            item = registrations().get()
            self.assertEqual(item.awarded, 23)
            self.assertEqual(item.invited_user.mobile, self.member.mobile)

