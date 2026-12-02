import logging
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.mail import EmailMultiAlternatives, send_mail
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.translation import gettext as _
from django.views import View

from .models import PaymentAuditLog, Transaction
from .services import _fulfill_payg_transaction


class _AdminStaffMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser or self.request.user.has_perm('payments.view_transaction')


class AdminPaygTransfersView(_AdminStaffMixin, View):
    def get(self, request):
        status_filter = request.GET.get('status', '')
        q = (request.GET.get('q') or '').strip()
        sort = request.GET.get('sort', '-created_at')
        allowed_sorts = {'-created_at', 'created_at', '-amount_kobo', 'amount_kobo'}
        if sort not in allowed_sorts:
            sort = '-created_at'

        qs = Transaction.objects.select_related('user', 'plan').order_by(sort)
        if status_filter in ('pending', 'success', 'failed'):
            qs = qs.filter(status=status_filter)
        if q:
            qs = qs.filter(
                Q(paystack_reference__icontains=q)
                | Q(user__username__icontains=q)
                | Q(user__email__icontains=q)
                | Q(plan__name__icontains=q)
            )

        try:
            per_page = int(request.GET.get('per_page', 15))
        except (TypeError, ValueError):
            per_page = 15
        if per_page not in (15, 25, 50, 100):
            per_page = 15

        paginator = Paginator(qs, per_page)
        page_obj = paginator.get_page(request.GET.get('page'))
        pending_count = Transaction.objects.filter(status='pending').count()

        return render(request, 'admin_portal/payg_transfers.html', {
            'transfers': page_obj,
            'page_obj': page_obj,
            'status_filter': status_filter,
            'q': q,
            'sort': sort,
            'per_page': per_page,
            'pending_count': pending_count,
        })


class AdminPaygTransferApproveView(_AdminStaffMixin, View):
    def post(self, request, pk):
        txn = get_object_or_404(Transaction, pk=pk)
        if txn.status != 'pending':
            messages.info(request, f"Transaction {txn.paystack_reference} is already {txn.status}.")
            return redirect('admin_portal:payg_transfers')

        action_type = request.POST.get('action_type', 'approve')
        note = (request.POST.get('note') or '').strip()

        from django.utils import timezone
        resp = dict(txn.paystack_response or {})
        admin_name = request.user.get_full_name() or request.user.username
        now_str = timezone.now().strftime('%d %b %Y, %H:%M UTC')

        if action_type == 'reject':
            resp['rejected_by'] = admin_name
            resp['rejected_at'] = now_str
            if note:
                resp['rejection_note'] = note
            txn.paystack_response = resp
            txn.status = 'failed'
            txn.failure_reason = note or 'Rejected by administrator'
            txn.save(update_fields=['status', 'paystack_response', 'failure_reason', 'updated_at'])
        else:
            resp['approved_by'] = admin_name
            resp['approved_at'] = now_str
            txn.paystack_response = resp
            txn.status = 'success'
            txn.save(update_fields=['status', 'paystack_response', 'updated_at'])
            _fulfill_payg_transaction(txn, resp)

        # Audit log (PaymentAuditLog + System AuditLog)
        try:
            PaymentAuditLog.objects.create(
                user=txn.user,
                transaction=txn,
                event_type='manual_transfer_rejected' if action_type == 'reject' else 'manual_transfer_approved',
                details={
                    'admin': admin_name,
                    'note': note,
                    'service_key': resp.get('service_key', ''),
                    'reference': txn.paystack_reference,
                },
            )
        except Exception:
            pass
        try:
            from reports.models import AuditLog
            AuditLog.objects.create(
                performed_by=request.user,
                action=f"Payment {'Rejected' if action_type == 'reject' else 'Approved'}: {txn.paystack_reference or txn.reference} (₦{txn.amount_naira:,.0f}) for {txn.user.username}",
                details={
                    'reference': txn.paystack_reference or txn.reference,
                    'amount': f"₦{txn.amount_naira:,.0f}",
                    'service': resp.get('service_key') or (txn.plan.name if txn.plan else ''),
                    'user': txn.user.username,
                    'note': note,
                    'status': 'rejected' if action_type == 'reject' else 'approved',
                },
            )
        except Exception:
            pass

        lang = resp.get('lang') or 'en'
        txn_ref = txn.paystack_reference or txn.reference
        translated_note = note
        if note and lang and not lang.startswith('en'):
            from .models import _auto_translate_text
            translated_note = _auto_translate_text(note, lang)

        if txn.user:
            with translation.override(lang):
                if action_type == 'reject':
                    notif_title = _("Payment Rejected")
                    notif_msg = _(
                        "Your manual bank transfer (Ref: %(ref)s, Amount: ₦%(amount)s) was rejected. %(reason)s"
                    ) % {
                        'ref': txn_ref,
                        'amount': f"{txn.amount_naira:,.0f}",
                        'reason': translated_note,
                    }
                    subject = _("VerifyNG: Your payment was rejected")
                    body = _(
                        "Hello %(name)s,\n\n"
                        "Your manual bank transfer (Ref: %(ref)s, Amount: ₦%(amount)s) could not be approved.\n"
                        "Reason: %(reason)s\n\n"
                        "Please contact support if you need assistance."
                    ) % {
                        'name': txn.user.get_full_name() or txn.user.username,
                        'ref': txn_ref,
                        'amount': f"{txn.amount_naira:,.0f}",
                        'reason': translated_note or _("No reason provided"),
                    }
                else:
                    notif_title = _("Payment Approved")
                    notif_msg = _(
                        "Your manual bank transfer (Ref: %(ref)s, Amount: ₦%(amount)s) has been approved and your service is now active."
                    ) % {
                        'ref': txn_ref,
                        'amount': f"{txn.amount_naira:,.0f}",
                    }
                    subject = _("VerifyNG: Your payment has been approved")
                    body = _(
                        "Hello %(name)s,\n\n"
                        "Your manual bank transfer (Ref: %(ref)s, Amount: ₦%(amount)s) has been verified and approved. "
                        "Your service is now active.\n\n"
                        "Thank you for using VerifyNG."
                    ) % {
                        'name': txn.user.get_full_name() or txn.user.username,
                        'ref': txn_ref,
                        'amount': f"{txn.amount_naira:,.0f}",
                    }

            # In-app notification
            try:
                from notifications.models import Notification
                Notification.objects.create(
                    user=txn.user,
                    title=notif_title,
                    message=notif_msg.strip(),
                )
            except Exception:
                pass

            # Email notification (HTML template)
            if txn.user.email:
                try:
                    with translation.override(lang):
                        html_body = render_to_string('emails/generic_notification.html', {
                            'site_name': getattr(settings, 'SITE_NAME', 'VerifyNG'),
                            'subject': subject,
                            'heading': notif_title,
                            'user_name': txn.user.get_full_name() or txn.user.username,
                            'body_html': f"<p>{notif_msg.strip()}</p>",
                            'support_email': getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@verifyng.com'),
                        })
                    from core.tasks import send_email_notification_task
                    send_email_notification_task.delay(
                        recipient_email=txn.user.email,
                        subject=subject,
                        message_body=body,
                        html_message=html_body,
                        language=lang,
                    )
                except Exception as exc:
                    logging.getLogger(__name__).exception("Failed to send PAYG approval email: %s", exc)

        messages.success(
            request,
            f"{'Rejected' if action_type == 'reject' else 'Approved'} {txn.paystack_reference}."
        )
        return redirect('admin_portal:payg_transfers')
