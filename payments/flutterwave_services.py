"""
payments/flutterwave_services.py
--------------------------------
Flutterwave v3 API service layer for Pan-African cards & Mobile Money
(MTN MoMo, M-Pesa, Airtel Money, Orange Money, Wave).
Reuses existing Transaction, _activate_subscription, and _fulfill_payg_transaction.
"""

import hmac
import logging
import uuid
import requests
from django.conf import settings
from django.db import transaction as db_transaction

from payments.models import Plan, Transaction
from payments.services import _activate_subscription, _fulfill_payg_transaction

logger = logging.getLogger(__name__)

FLW_BASE_URL = 'https://api.flutterwave.com/v3'


def _flw_headers() -> dict:
    return {
        'Authorization': f"Bearer {getattr(settings, 'FLUTTERWAVE_SECRET_KEY', '')}",
        'Content-Type': 'application/json',
    }


def is_flutterwave_configured() -> bool:
    return bool(getattr(settings, 'FLUTTERWAVE_SECRET_KEY', '').strip())


def _generate_flw_reference() -> str:
    return f"VNG-FLW-{uuid.uuid4().hex[:12].upper()}"


def _build_flw_callback_url() -> str:
    from core.site_utils import get_dynamic_base_url
    return f"{get_dynamic_base_url()}/payments/flutterwave/callback/"


def initialize_flutterwave_transaction(user, plan: Plan) -> dict:
    """Initialize a Flutterwave Standard checkout for a subscription Plan."""
    if not is_flutterwave_configured():
        raise RuntimeError("Flutterwave is not configured yet. Please add FLUTTERWAVE_SECRET_KEY to .env.")

    reference = _generate_flw_reference()
    txn = Transaction.objects.create(
        user=user,
        plan=plan,
        reference=reference,
        amount_kobo=plan.price_kobo,
        currency=plan.currency,
        status='pending',
    )

    payload = {
        'tx_ref': reference,
        'amount': str(plan.price_naira),
        'currency': plan.currency,
        'redirect_url': _build_flw_callback_url(),
        'customer': {
            'email': user.email,
            'name': user.get_full_name() or user.username,
        },
        'meta': {
            'user_id': str(user.id),
            'plan_id': str(plan.id),
            'plan_slug': plan.slug,
            'gateway': 'flutterwave',
        },
        'customizations': {
            'title': 'VerifyNG',
            'description': f"{plan.name} ({plan.get_interval_display()})",
        },
    }

    try:
        resp = requests.post(f"{FLW_BASE_URL}/payments", json=payload, headers=_flw_headers(), timeout=15)
        data = resp.json()
    except Exception as exc:
        txn.status = 'failed'
        txn.failure_reason = str(exc)
        txn.save(update_fields=['status', 'failure_reason', 'updated_at'])
        raise RuntimeError(f"Flutterwave connection failed: {exc}")

    if resp.status_code != 200 or data.get('status') != 'success':
        err_msg = data.get('message', 'Flutterwave initialization failed')
        txn.status = 'failed'
        txn.failure_reason = err_msg
        txn.paystack_response = data
        txn.save(update_fields=['status', 'failure_reason', 'paystack_response', 'updated_at'])
        raise RuntimeError(err_msg)

    link = (data.get('data') or {}).get('link', '')
    txn.paystack_response = data
    txn.save(update_fields=['paystack_response', 'updated_at'])
    return {'authorization_url': link, 'reference': reference}


def initialize_flutterwave_service_checkout(user, service_key: str, amount_naira: int, metadata: dict = None) -> dict:
    """Initialize a Flutterwave Pay-As-You-Go checkout for a platform service."""
    if not is_flutterwave_configured():
        raise RuntimeError("Flutterwave is not configured yet. Please add FLUTTERWAVE_SECRET_KEY to .env.")

    reference = _generate_flw_reference()
    amount_kobo = int(amount_naira) * 100
    meta = dict(metadata or {})
    meta.update({'user_id': str(user.id), 'service': service_key, 'type': 'payg_service', 'gateway': 'flutterwave'})

    txn = Transaction.objects.create(
        user=user,
        reference=reference,
        amount_kobo=amount_kobo,
        currency='NGN',
        status='pending',
        paystack_response={'metadata': meta},
    )

    payload = {
        'tx_ref': reference,
        'amount': str(amount_naira),
        'currency': 'NGN',
        'redirect_url': _build_flw_callback_url(),
        'customer': {
            'email': user.email,
            'name': user.get_full_name() or user.username,
        },
        'meta': meta,
        'customizations': {
            'title': 'VerifyNG',
            'description': f"VerifyNG Service: {service_key}",
        },
    }

    try:
        resp = requests.post(f"{FLW_BASE_URL}/payments", json=payload, headers=_flw_headers(), timeout=15)
        data = resp.json()
    except Exception as exc:
        txn.status = 'failed'
        txn.failure_reason = str(exc)
        txn.save(update_fields=['status', 'failure_reason', 'updated_at'])
        raise RuntimeError(f"Flutterwave connection failed: {exc}")

    if resp.status_code != 200 or data.get('status') != 'success':
        err_msg = data.get('message', 'Flutterwave initialization failed')
        txn.status = 'failed'
        txn.failure_reason = err_msg
        txn.paystack_response = data
        txn.save(update_fields=['status', 'failure_reason', 'paystack_response', 'updated_at'])
        raise RuntimeError(err_msg)

    link = (data.get('data') or {}).get('link', '')
    txn.paystack_response = {'data': {'metadata': meta}, 'flw_init': data}
    txn.save(update_fields=['paystack_response', 'updated_at'])
    return {'authorization_url': link, 'reference': reference}


def verify_flutterwave_transaction(tx_ref: str, transaction_id: str = None) -> dict:
    """Verify a Flutterwave transaction and fulfill subscription or PAYG service."""
    if not is_flutterwave_configured():
        raise RuntimeError("Flutterwave is not configured.")

    if transaction_id:
        url = f"{FLW_BASE_URL}/transactions/{transaction_id}/verify"
    else:
        url = f"{FLW_BASE_URL}/transactions/verify_by_reference?tx_ref={tx_ref}"

    resp = requests.get(url, headers=_flw_headers(), timeout=15)
    data = resp.json()
    flw_data = data.get('data') or {}

    with db_transaction.atomic():
        txn = Transaction.objects.select_for_update().get(reference=tx_ref)
        if txn.status == 'success':
            return {'status': 'success', 'transaction': txn}

        txn.paystack_reference = str(flw_data.get('id', '') or transaction_id or '')
        if data.get('status') == 'success' and flw_data.get('status') == 'successful':
            txn.status = 'success'
            txn.save(update_fields=['status', 'paystack_reference', 'updated_at'])
            if txn.plan_id:
                _activate_subscription(txn, flw_data)
            else:
                _fulfill_payg_transaction(txn, flw_data)
            return {'status': 'success', 'transaction': txn}

        txn.status = 'failed'
        txn.failure_reason = flw_data.get('processor_response') or data.get('message', 'Payment not successful')
        txn.save(update_fields=['status', 'failure_reason', 'paystack_reference', 'updated_at'])
        return {'status': 'failed', 'transaction': txn}


def verify_flutterwave_webhook(verif_hash: str) -> bool:
    """Verify Flutterwave webhook `verif-hash` header."""
    expected = getattr(settings, 'FLUTTERWAVE_WEBHOOK_HASH', '')
    if not expected or not verif_hash:
        return False
    return hmac.compare_digest(expected, verif_hash)
