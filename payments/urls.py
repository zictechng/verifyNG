# payments/urls.py
from django.urls import path
from . import views
from .merchant_views import (
    MerchantLandingView,
    MerchantApplyView,
    MerchantBankChangeRequestView,
    CheckMerchantHandleAjaxView,
    SendMerchantWhatsAppOTPAjaxView,
    VerifyMerchantWhatsAppOTPAjaxView,
)
views.MerchantLandingView = MerchantLandingView
views.MerchantApplyView = MerchantApplyView
views.MerchantBankChangeRequestView = MerchantBankChangeRequestView
views.CheckMerchantHandleAjaxView = CheckMerchantHandleAjaxView
views.SendMerchantWhatsAppOTPAjaxView = SendMerchantWhatsAppOTPAjaxView
views.VerifyMerchantWhatsAppOTPAjaxView = VerifyMerchantWhatsAppOTPAjaxView

app_name = 'payments'

urlpatterns = [
    path('', views.plans_list, name='plans'),
    path('review/<slug:plan_slug>/', views.checkout_review, name='checkout_review'),
    path('review/service/<str:service_key>/', views.service_checkout_review, name='service_checkout_review'),
    path('manual-transfer-submitted/', views.manual_transfer_submitted, name='manual_transfer_submitted'),
    path('success/', views.payment_success, name='payment_success'),
    path('checkout/service/<str:service_key>/', views.service_checkout_execute, name='service_checkout_execute'),
    path('checkout/<slug:plan_slug>/', views.checkout, name='checkout'),
    path('callback/', views.payment_callback, name='callback'),
    path('webhook/', views.paystack_webhook, name='webhook'),
    path('flutterwave/checkout/<slug:plan_slug>/', views.flutterwave_checkout, name='flutterwave_checkout'),
    path('flutterwave/service/<str:service_key>/', views.flutterwave_service_checkout, name='flutterwave_service_checkout'),
    path('flutterwave/callback/', views.flutterwave_callback, name='flutterwave_callback'),
    path('flutterwave/webhook/', views.flutterwave_webhook, name='flutterwave_webhook'),
    path('my-subscription/', views.my_subscription, name='my_subscription'),
    path('cancel/', views.cancel_subscription, name='cancel'),
    path('history/', views.transaction_history, name='history'),
    path('dismiss-banner/', views.dismiss_prepaid_banner, name='dismiss_prepaid_banner'),
    path('set-display-country/<str:country_code>/', views.set_display_country, name='set_display_country'),
    # Verified Merchant Trust Seal URLs
    path('trust-badge/', views.MerchantLandingView.as_view(), name='merchant_landing'),
    path('trust-badge/apply/', views.MerchantApplyView.as_view(), name='merchant_apply'),
    path('trust-badge/request-bank-change/', views.MerchantBankChangeRequestView.as_view(), name='merchant_request_bank_change'),
    path('trust-badge/check-handle/', views.CheckMerchantHandleAjaxView.as_view(), name='merchant_check_handle'),
    path('trust-badge/send-whatsapp-otp/', views.SendMerchantWhatsAppOTPAjaxView.as_view(), name='merchant_send_whatsapp_otp'),
    path('trust-badge/verify-whatsapp-otp/', views.VerifyMerchantWhatsAppOTPAjaxView.as_view(), name='merchant_verify_whatsapp_otp'),
]
