# Path: applications/core/sms.py

from sms_ir import SmsIr

import os


def provider():
    return SmsIr(os.environ["SMS_IR_API_KEY"],os.environ["SMS_IR_LINE"])


def sms_verification_code(number, code):
    provider().send_verify_code(
        number=str(number),
        template_id=797820,
        parameters=[
            {
                "name": "code",
                "value": str(code),
            },
        ],
    )


def smsToMany(numbers, message):
    provider().send_bulk_sms(
        numbers,
        message,
    )
