from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from applications.user.models import User
from .models import Support, SupportMessage
from .panel import NewTicket, Conversation, apply_reply, listing, revision


class ManagerTicketTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.bulk_create([
            User(username="agent", nature="manager", mobile="09111111111", referral_code="AA1234"),
            User(username="member", nature="seller", mobile="09222222222", referral_code="BB1234"),
        ])
        cls.agent = User.objects.get(username="agent")
        cls.member = User.objects.get(username="member")
        cls.base = dict(user=cls.member.pk, subject="پیگیری", category="invoice", priority="urgent", text="سلام")

    def create_ticket(self):
        form = NewTicket(self.base)
        self.assertTrue(form.is_valid(),form.errors)
        ticket = form.create(self.agent)
        ticket.refresh_from_db()
        return ticket

    def test_outgoing_and_unread(self):
        ticket = self.create_ticket()
        msg = ticket.messages.get()
        self.assertEqual(msg.sender,self.agent)
        self.assertTrue(msg.is_admin_reply)
        self.assertFalse(msg.is_read)
        self.assertEqual(ticket.status,"open")
        self.assertFalse(listing({"has_unread":"1"})[0].exists())
        SupportMessage.objects.create(ticket=ticket,sender=self.member,text="عضو")
        found = listing({"q":"عضو","has_unread":"1","priority":"urgent"})[0].get()
        self.assertEqual(found.msg_count,2)

    def test_validation(self):
        self.assertIn("text",NewTicket(dict(self.base,text=" ")).errors)
        for data in (b"",b"not an image",b"x"*(5*1024*1024+1)):
            form = NewTicket(self.base,{"file":SimpleUploadedFile("a.png",data)})
            self.assertIn("file",form.errors)
        form = NewTicket(self.base,{"file":SimpleUploadedFile("a.pdf",b"%PDF-1.4\n%%EOF")})
        self.assertTrue(form.is_valid(),form.errors)

    def test_reply_and_concurrent_save(self):
        ticket = self.create_ticket()
        data = dict(status="open",priority="normal",action="send",revision=revision(ticket))
        self.assertIn("text",Conversation(ticket,data).errors)
        form = Conversation(ticket,dict(data,text="پاسخ"))
        self.assertTrue(form.is_valid(),form.errors)
        apply_reply(ticket.pk,self.agent,form.cleaned_data)
        with self.assertRaises(ValueError):
            apply_reply(ticket.pk,self.agent,form.cleaned_data)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status,"in_progress")
        self.assertEqual(ticket.messages.count(),2)

    def test_close_without_reply(self):
        ticket = self.create_ticket()
        apply_reply(ticket.pk,self.agent,dict(status="closed",priority="low",revision=revision(ticket),
                                              text="",reason="پایان"))
        ticket.refresh_from_db()
        self.assertEqual(ticket.closed_by,self.agent)
        self.assertEqual(ticket.messages.count(),1)
        with self.assertRaises(ValueError):
            apply_reply(ticket.pk,self.agent,dict(status="open",text="جدید"))

    def test_date_range(self):
        self.create_ticket()
        rows, ctx = listing({"start":"۱۴۰۳/۰۸/۰۱","end":"۱۴۰۳/۰۷/۰۱"})
        self.assertIn("end",ctx["filters"].errors)
        self.assertFalse(rows.exists())
