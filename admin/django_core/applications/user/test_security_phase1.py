from unittest.mock import patch
from django.test import TestCase
from django.core import signing
from django.utils.timezone import now
from applications.user.models import VerificationCode,JobCertificate


class AuthenticationPolicyTests(TestCase):
    def test_consumption_is_one_time_even_for_stale_instance(self):
        challenge,code=VerificationCode.create_code("09000000001","login")
        other=VerificationCode.objects.get(pk=challenge.pk)
        self.assertTrue(challenge.verify(code))
        self.assertFalse(other.verify(code))

    def test_attempt_limit(self):
        challenge,code=VerificationCode.create_code("09000000002","login")
        for _ in range(5):
            self.assertFalse(challenge.verify("invalid"))
        self.assertFalse(challenge.verify(code))

    def test_new_code_invalidates_only_matching_identifier_and_purpose(self):
        admin,first=VerificationCode.create_code("09000000003","admin_login")
        client,second=VerificationCode.create_code("09000000003","login")
        VerificationCode.create_code("09000000003","login")
        self.assertFalse(client.verify(second))
        self.assertTrue(admin.verify(first))

    def test_certificate_url_is_signed_and_expires(self):
        from urllib.parse import urlsplit,parse_qs
        cert=JobCertificate(file="certificates/example.pdf")
        grant=parse_qs(urlsplit(cert.file.url).query)["grant"][0]
        self.assertEqual(signing.loads(grant,salt="club.private.file",max_age=900),cert.file.name)
        with patch("django.core.signing.time.time",return_value=now().timestamp()+1200):
            with self.assertRaises(signing.SignatureExpired):
                signing.loads(grant,salt="club.private.file",max_age=900)
