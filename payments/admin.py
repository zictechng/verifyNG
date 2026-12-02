
# payments/admin.py
from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils import timezone
from .models import Plan, PlanFeature, Subscription, Transaction, FreeUsageQuota, SiteSettings, MerchantProfile
from django.urls import reverse


class PlanFeatureInline(admin.TabularInline):
    model = PlanFeature
    extra = 1
    fields = ('feature_text', 'is_included', 'display_order')
    ordering = ['display_order']


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fields = ('free_check_limit', 'free_check_window_days', 'maintenance_mode')
    readonly_fields = ('updated_at',)

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'price_display', 'interval', 'check_limit_display',
        'is_active', 'is_featured', 'display_order', 'subscriber_count'
    )
    list_editable = ('is_active', 'is_featured', 'display_order')
    list_filter = ('is_active', 'is_featured', 'interval')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [PlanFeatureInline]
    fieldsets = (
        ('Plan Details', {
            'fields': ('name', 'slug', 'description', 'is_active', 'is_featured', 'display_order')
        }),
        ('Pricing', {
            'fields': ('price_kobo', 'currency', 'interval')
        }),
        ('Limits', {
            'fields': ('check_limit',),
            'description': 'Set -1 for unlimited checks.'
        }),
        ('Paystack Integration', {
            'fields': ('paystack_plan_code',),
            'classes': ('collapse',),
        }),
    )

    def price_display(self, obj):
        if obj.is_free:
            return format_html('<span style="color:#16a34a;font-weight:600;">Free</span>')
        return format_html('₦{:,.0f}', obj.price_naira)
    price_display.short_description = 'Price'

    def check_limit_display(self, obj):
        if obj.has_unlimited_checks:
            return format_html('<span style="color:#2563eb;">Unlimited</span>')
        return f"{obj.check_limit} checks"
    check_limit_display.short_description = 'Check Limit'

    def subscriber_count(self, obj):
        count = obj.subscriptions.filter(status='active').count()
        return format_html('<strong>{}</strong>', count)
    subscriber_count.short_description = 'Active Subscribers'


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'plan', 'status_badge', 'current_period_end',
        'days_remaining_display', 'cancel_at_period_end', 'created_at'
    )
    list_filter = ('status', 'plan', 'cancel_at_period_end')
    search_fields = ('user__username', 'user__email', 'paystack_subscription_code')
    readonly_fields = (
        'id', 'paystack_subscription_code', 'paystack_customer_code',
        'created_at', 'updated_at'
    )
    actions = ['cancel_subscriptions', 'extend_subscriptions_30_days']
    fieldsets = (
        ('Subscription', {
            'fields': ('id', 'user', 'plan', 'status', 'cancel_at_period_end')
        }),
        ('Period', {
            'fields': ('current_period_start', 'current_period_end', 'cancelled_at')
        }),
        ('Paystack', {
            'fields': ('paystack_subscription_code', 'paystack_customer_code'),
            'classes': ('collapse',),
        }),
        ('Meta', {
            'fields': ('created_at', 'updated_at', 'is_active'),
            'classes': ('collapse',),
        }),
    )

    def status_badge(self, obj):
        colours = {
            'active': '#16a34a', 'expired': '#6b7280',
            'cancelled': '#dc2626', 'past_due': '#d97706', 'pending': '#2563eb',
        }
        colour = colours.get(obj.status, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;">{}</span>',
            colour, obj.get_status_display().upper()
        )
    status_badge.short_description = 'Status'

    def days_remaining_display(self, obj):
        d = obj.days_remaining
        if d is None:
            return '—'
        if d == 0:
            return format_html('<span style="color:#dc2626;">Expires today</span>')
        return f"{d} days"
    days_remaining_display.short_description = 'Days Left'

    @admin.action(description='Cancel selected subscriptions')
    def cancel_subscriptions(self, request, queryset):
        now = timezone.now()
        updated = queryset.filter(status='active').update(
            status='cancelled', cancelled_at=now, updated_at=now
        )
        self.message_user(request, f"{updated} subscription(s) cancelled.")

    @admin.action(description='Extend selected subscriptions by 30 days')
    def extend_subscriptions_30_days(self, request, queryset):
        from datetime import timedelta
        now = timezone.now()
        count = 0
        for sub in queryset:
            base = max(sub.current_period_end or now, now)
            sub.current_period_end = base + timedelta(days=30)
            sub.status = 'active'
            sub.save(update_fields=['current_period_end', 'status', 'updated_at'])
            count += 1
        self.message_user(request, f"{count} subscription(s) extended by 30 days.")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'user', 'plan', 'amount_display',
        'status_badge', 'created_at'
    )
    list_filter = ('status', 'currency', 'plan')
    search_fields = ('reference', 'paystack_reference', 'user__username', 'user__email')
    readonly_fields = (
        'id', 'reference', 'paystack_reference', 'amount_kobo',
        'paystack_response', 'created_at', 'updated_at'
    )
    date_hierarchy = 'created_at'
    actions = ['approve_manual_payg_transactions']

    @admin.action(description="Approve & fulfill selected manual PAYG transactions")
    def approve_manual_payg_transactions(self, request, queryset):
        from django.conf import settings
        from django.core.mail import send_mail
        from django.utils import translation
        from django.utils.translation import gettext as _
        from .services import _fulfill_payg_transaction

        approved_count = 0
        for txn in queryset.filter(status='pending'):
            from django.utils import timezone
            resp = dict(txn.paystack_response or {})
            resp['approved_by'] = request.user.get_full_name() or request.user.username
            resp['approved_at'] = timezone.now().strftime('%d %b %Y, %H:%M UTC')
            txn.paystack_response = resp
            txn.status = 'success'
            txn.save(update_fields=['status', 'paystack_response', 'updated_at'])
            _fulfill_payg_transaction(txn, resp)

            lang = (txn.paystack_response or {}).get('lang') or 'en'
            if txn.user and txn.user.email:
                try:
                    with translation.override(lang):
                        subject = _("VerifyNG: Your payment has been approved")
                        body = _(
                            "Hello %(name)s,\n\n"
                            "Your manual bank transfer (Ref: %(ref)s, Amount: ₦%(amount)s) has been verified and approved. "
                            "Your service is now active.\n\n"
                            "Thank you for using VerifyNG."
                        ) % {
                            'name': txn.user.get_full_name() or txn.user.username,
                            'ref': txn.paystack_reference,
                            'amount': f"{txn.amount_naira:,.0f}",
                        }
                    send_mail(
                        subject,
                        body,
                        getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@verifyng.com'),
                        [txn.user.email],
                        fail_silently=True,
                    )
                except Exception:
                    pass
            approved_count += 1

        self.message_user(
            request,
            f"Approved and fulfilled {approved_count} pending transaction(s).",
            level=messages.SUCCESS,
        )
    fieldsets = (
        ('Transaction', {
            'fields': ('id', 'reference', 'paystack_reference', 'status', 'failure_reason')
        }),
        ('Amount', {
            'fields': ('amount_kobo', 'currency')
        }),
        ('Relations', {
            'fields': ('user', 'plan', 'subscription')
        }),
        ('Paystack Response', {
            'fields': ('paystack_response',),
            'classes': ('collapse',),
        }),
        ('Meta', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def amount_display(self, obj):
        return f"₦{obj.amount_naira:,.0f}"
    amount_display.short_description = 'Amount'

    def status_badge(self, obj):
        colours = {
            'success': '#16a34a', 'pending': '#2563eb',
            'failed': '#dc2626', 'refunded': '#d97706', 'abandoned': '#6b7280',
        }
        colour = colours.get(obj.status, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;">{}</span>',
            colour, obj.get_status_display().upper()
        )
    status_badge.short_description = 'Status'

    def has_add_permission(self, request):
        return False  # Transactions are system-generated only


@admin.register(FreeUsageQuota)
class FreeUsageQuotaAdmin(admin.ModelAdmin):
    list_display = ('user', 'checks_used', 'quota_period_start', 'updated_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('updated_at',)


@admin.register(MerchantProfile)
class MerchantProfileAdmin(admin.ModelAdmin):
    list_display = (
        'store_name', 'store_slug', 'merchant_type', 'user',
        'status_badge', 'business_or_id_status', 'is_whatsapp_verified', 'created_at'
    )
    list_filter = ('status', 'merchant_type', 'is_whatsapp_verified', 'use_verified_business', 'use_verified_id', 'bank_country')
    search_fields = ('store_name', 'store_slug', 'user__username', 'user__email', 'whatsapp_number', 'business_reg_number', 'id_number')
    readonly_fields = ('created_at', 'approved_at', 'approved_by', 'verified_business_link', 'government_id_preview')
    actions = ['request_more_information', 'approve_merchants', 'suspend_merchants']

    @admin.action(description="Request more information / specify required updates (Active for Rejected/Pending)")
    def request_more_information(self, request, queryset):
        # Handle form submission from intermediate template
        if 'apply_info_request' in request.POST:
            notes = request.POST.get('info_notes', '').strip()
            if not notes:
                notes = "Additional verification documents or clearer photographs are required before your merchant seal can be approved. Please review and update your submission."
            
            count = 0
            for m in queryset:
                m.status = 'rejected'
                m.rejection_reason = notes
                m.save(update_fields=['status', 'rejection_reason', 'updated_at'])
                count += 1

            self.message_user(
                request,
                f"Successfully sent 'Request More Information' notice to {count} merchant applicant(s).",
                level=messages.SUCCESS
            )
            return None

        from django.template.response import TemplateResponse
        context = {
            'title': "Request More Information from Applicant(s)",
            'queryset': queryset,
            'opts': self.model._meta,
            'action_checkbox_name': admin.helpers.ACTION_CHECKBOX_NAME,
        }
        return TemplateResponse(request, 'admin/payments/request_more_information_intermediate.html', context)

    @admin.action(description="Approve selected merchants & activate Verified Trust Seal")
    def approve_merchants(self, request, queryset):
        # Strict Compliance Rule: Rejected applications CANNOT be directly approved!
        rejected_count = queryset.filter(status='rejected').count()
        if rejected_count > 0:
            self.message_user(
                request,
                f"Blocked: {rejected_count} selected application(s) are currently declined/rejected. "
                "Per compliance policy, rejected applications cannot be directly approved by admin. "
                "Only 'Request More Information' is active on rejected applications until the vendor submits fresh evidence.",
                level=messages.ERROR
            )
            queryset = queryset.exclude(status='rejected')

        now = timezone.now()
        count = 0
        for merchant in queryset.filter(status__in=['pending', 'suspended']):
            merchant.status = 'active'
            merchant.approved_at = now
            merchant.approved_by = request.user
            merchant.rejection_reason = ""
            merchant.save(update_fields=['status', 'approved_at', 'approved_by', 'rejection_reason', 'updated_at'])
            count += 1
        if count > 0:
            self.message_user(request, f"Successfully approved {count} merchant(s). Verified Trust Seal is now active.", level=messages.SUCCESS)

    @admin.action(description="Suspend selected merchant seals (Active only)")
    def suspend_merchants(self, request, queryset):
        # Only active merchants can be suspended
        active_qs = queryset.filter(status='active')
        count = active_qs.update(status='suspended', updated_at=timezone.now())
        if count > 0:
            self.message_user(request, f"Successfully suspended {count} active merchant seal(s).", level=messages.WARNING)
        else:
            self.message_user(request, "No active merchants were selected to suspend.", level=messages.INFO)

    def save_model(self, request, obj, form, change):
        if change and obj.pk:
            old_obj = MerchantProfile.objects.filter(pk=obj.pk).first()
            if old_obj and old_obj.status == 'rejected' and obj.status == 'active':
                messages.error(
                    request,
                    "Compliance Enforcement: A rejected application cannot be forced to Active directly by admin. "
                    "Only 'Request More Information' is permitted on rejected profiles until the merchant re-submits fresh evidence."
                )
                obj.status = 'rejected'
        super().save_model(request, obj, form, change)
    fieldsets = (
        ('Store Identity', {
            'fields': ('user', 'merchant_type', 'store_name', 'store_slug', 'category', 'description', 'logo_image', 'status', 'rejection_reason')
        }),
        ('Corporate CAC Business Registration', {
            'fields': ('use_verified_business', 'verified_business_link', 'business_country', 'business_reg_number', 'cac_document'),
        }),
        ('Individual Government Identity', {
            'fields': ('use_verified_id', 'id_type', 'id_number', 'id_document', 'government_id_preview', 'identity_verification_status', 'identity_reference'),
        }),
        ('Channels & Contact', {
            'fields': ('whatsapp_number', 'is_whatsapp_verified', 'website_or_linktree', 'social_links')
        }),
        ('Operating Location', {
            'fields': ('display_location', 'operating_state', 'city_town', 'physical_address')
        }),
        ('Settlement Banking', {
            'fields': ('bank_country', 'bank_name', 'bank_code', 'bank_account', 'bank_account_name', 'display_bank_on_seal')
        }),
        ('Biometrics & Selfie', {
            'fields': ('selfie_image',)
        }),
        ('Audit & Telemetry', {
            'fields': ('submission_ip', 'submission_device', 'submission_browser', 'created_at', 'approved_at', 'approved_by'),
            'classes': ('collapse',)
        }),
    )

    def verified_business_link(self, obj):
        if obj.user and hasattr(obj.user, 'employer_profile'):
            emp = obj.user.employer_profile
            admin_url = reverse('admin:employer_employerprofile_change', args=[emp.id])
            status_text = "Verified" if emp.is_verified else "Pending Review"
            return format_html(
                '<div style="background:#ECFDF5; border:1px solid #A7F3D0; padding:10px 14px; border-radius:8px; display:inline-block;">'
                '<strong>Company:</strong> {} &bull; <strong>RC:</strong> {} &bull; <strong>Status:</strong> {}<br>'
                '<a href="{}" target="_blank" style="font-weight:bold; text-decoration:underline; color:#047857; margin-top:4px; display:inline-block;">'
                'View Full Employer Business Verification in Admin ↗'
                '</a></div>',
                emp.company_name, emp.company_rc_number or 'N/A', status_text, admin_url
            )
        return format_html('<span style="color:#6b7280;">No registered employer profile linked to this user.</span>')
    verified_business_link.short_description = 'Linked Business Profile'

    def government_id_preview(self, obj):
        html = []
        if obj.id_document:
            html.append(f'<a href="{obj.id_document.url}" target="_blank" style="font-weight:bold;">View Uploaded Document ↗</a>')
        if obj.identity_verification_status:
            html.append(f'<span>Status: <strong>{obj.get_identity_verification_status_display()}</strong></span>')
        return format_html(' &bull; '.join(html)) if html else "-"
    government_id_preview.short_description = 'Government ID Proof'

    def status_badge(self, obj):
        colors = {
            'active': '#16a34a', 'pending': '#2563eb',
            'rejected': '#dc2626', 'suspended': '#991b1b',
            'under_dispute': '#d97706', 'disputed': '#d97706'
        }
        color = colors.get(obj.status, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_status_display().upper()
        )
    status_badge.short_description = 'Status'

    def business_or_id_status(self, obj):
        if obj.merchant_type == 'business':
            if obj.use_verified_business:
                return format_html('<span style="color:#16a34a;font-weight:600;">✓ Verified Business Linked</span>')
            return f"CAC: {obj.business_reg_number or 'Submitted'}"
        else:
            if obj.use_verified_id:
                return format_html('<span style="color:#16a34a;font-weight:600;">✓ Verified ID Linked</span>')
            return f"{obj.get_id_type_display() if obj.id_type else 'Individual ID'}: {obj.id_number or '-'}"
    business_or_id_status.short_description = 'Verification Credential'


from payments.models import ExchangeRate


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ('target_currency', 'base_currency', 'rate', 'source', 'is_manual_override', 'updated_at')
    list_filter = ('is_manual_override', 'source')
    search_fields = ('target_currency',)
