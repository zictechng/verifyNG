from django.urls import path
from payments.merchant_views import AdminMerchantListView, AdminMerchantDetailView, AdminMerchantApplicationReviewView
from dashboard.admin_views import (
    # Existing
    AdminMenuAccessView,
    AdminProfileView,
    AdminOverviewView,
    AdminReviewQueueView,
    AdminUserIdReviewView,
    AdminPlanToggleView,
    AdminSubscriptionActionView,
    AdminUserListView,
    AdminUserToggleStatusView,
    AdminUserChangeRoleView,
    AdminAuditLogsView,
    AdminCommunicationsView,
    # Users — extended
    AdminUserDetailView,
    AdminUserIdentityDocumentView,
    AdminUserSelfieDocumentView,
    AdminAlternativeVerificationDocumentView,
    AdminUserActivityExportView,
    AdminUserHardDeleteView,
    AdminUserBlockView,
    # Reports moderation
    AdminReportsView,
    AdminReportDetailView,
    AdminReportTransitionView,
    AdminReportDispatchNoticeView,
    AdminReportLegacyRedirectView,
    AdminDossierPaymentsView,
    AdminDossierPaymentActionView,
    # Disputes
    AdminDisputesView,
    AdminDisputeActionView,
    AdminDisputeLegacyRedirectView,
    # Verifications
    AdminVerificationsView,
    AdminVerificationActionView,
    AdminVerificationLegacyRedirectView,
    # Employer Profiles
    AdminEmployerProfilesView,
    AdminEmployerActionView,
    AdminEmployerCACDocumentView,
    AdminEmployerCACReviewView,
    AdminEmployerRepDocumentView,
    AdminEmployerDetailView,
    AdminEmployerActivityExportView,
    AdminEmployerLegacyRedirectView,
    # Subscriptions
    AdminSubscriptionsView,
    AdminExchangeRatesView,
    # Analytics
    AdminAnalyticsView,
    # System Logs
    AdminSystemLogsView,
    AdminActivityLogsView,
    AdminLoginLogsView,
    # Platform Settings
    AdminPlatformSettingsView,
    AdminSiteSettingsView,

    AdminCreateUserView,
    AdminUserServiceAccessView,
    AdminPlansView,
    AdminPlanCreateEditView,
    AdminCreditSubscriptionView,
    AdminUserWalletTopupView,
    AdminCertificatesView,
    AdminCertificateActionView,
    AdminCertificateDocumentView,
    AdminCertificateLegacyRedirectView,
    AdminDisputeDetailView,
    AdminNotificationsView,
    AdminVerificationDetailView,
    AdminCertificateDetailView,
    AdminFinancialReportView,
)

app_name = 'admin_portal'

urlpatterns = [
    # ── Overview Dashboard ─────────────────────────────────────────────────
    path('', AdminOverviewView.as_view(), name='overview'),
    path('profile/', AdminProfileView.as_view(), name='profile'),
    path('review-queue/', AdminReviewQueueView.as_view(), name='review_queue'),

    # ── Analytics ─────────────────────────────────────────────────────────
    path('analytics/', AdminAnalyticsView.as_view(), name='analytics'),

    # ── User Management ────────────────────────────────────────────────────
    path('users/', AdminUserListView.as_view(), name='users'),
    path('users/<uuid:public_id>/', AdminUserDetailView.as_view(), name='user_detail'),
    path('users/<uuid:public_id>/review/', AdminUserIdReviewView.as_view(), name='user_id_review'),
    path('users/<uuid:public_id>/toggle-status/', AdminUserToggleStatusView.as_view(), name='user_toggle_status'),
    path('users/<uuid:public_id>/change-role/', AdminUserChangeRoleView.as_view(), name='user_change_role'),
    path('users/<uuid:public_id>/block/', AdminUserBlockView.as_view(), name='user_block'),
    path('users/<uuid:public_id>/hard-delete/', AdminUserHardDeleteView.as_view(), name='user_hard_delete'),
    path('users/<uuid:public_id>/export/', AdminUserActivityExportView.as_view(), name='user_activity_export'),
    path('users/<uuid:public_id>/id-document/', AdminUserIdentityDocumentView.as_view(), name='user_id_document'),
    path('users/<uuid:public_id>/id-selfie/', AdminUserSelfieDocumentView.as_view(), name='user_id_selfie'),
    path('alternative-verification/<int:submission_id>/document/<str:doc_field>/', AdminAlternativeVerificationDocumentView.as_view(), name='alternative_verification_document'),

        # ── User Creation ────────────────────────────────────────────────────────
    path('users/create/', AdminCreateUserView.as_view(), name='user_create'),

    # ── Per-user service access ──────────────────────────────────────────────
    path('users/<uuid:public_id>/service-access/', AdminUserServiceAccessView.as_view(), name='user_service_access'),

    # ── Reports Moderation ─────────────────────────────────────────────────
    path('reports/', AdminReportsView.as_view(), name='reports'),
    path('reports/<uuid:public_id>/', AdminReportDetailView.as_view(), name='report_detail'),
    path('reports/<uuid:public_id>/transition/', AdminReportTransitionView.as_view(), name='report_transition'),
    path('reports/<int:pk>/transition/', AdminReportTransitionView.as_view(), name='report_transition_legacy'),
    path('reports/<uuid:public_id>/dispatch-notice/', AdminReportDispatchNoticeView.as_view(), name='report_dispatch_notice'),
    path('reports/<int:pk>/dispatch-notice/', AdminReportDispatchNoticeView.as_view(), name='report_dispatch_notice_legacy'),
    path('reports/<int:pk>/', AdminReportLegacyRedirectView.as_view(), name='report_legacy_redirect'),

    # ── Dossier & Petition Payments ──────────────────────────────────────────
    path('dossier-payments/', AdminDossierPaymentsView.as_view(), name='dossier_payments'),
    path('dossier-payments/<int:pk>/action/', AdminDossierPaymentActionView.as_view(), name='dossier_payment_action'),

    # ── Disputes ────────────────────────────────────────────────────────────
    path('disputes/', AdminDisputesView.as_view(), name='disputes'),
    path('disputes/<uuid:public_id>/action/', AdminDisputeActionView.as_view(), name='dispute_action'),
    path('disputes/<int:pk>/action/', AdminDisputeActionView.as_view(), name='dispute_action_legacy'),
    path('disputes/<uuid:public_id>/', AdminDisputeDetailView.as_view(), name='dispute_detail'),
    path('disputes/<int:pk>/', AdminDisputeLegacyRedirectView.as_view(), name='dispute_legacy_redirect'),

    # ── Verifications ───────────────────────────────────────────────────────
    path('verifications/', AdminVerificationsView.as_view(), name='verifications'),
    path('verifications/<uuid:public_id>/action/', AdminVerificationActionView.as_view(), name='verification_action'),
    path('verifications/<int:pk>/action/', AdminVerificationActionView.as_view(), name='verification_action_legacy'),
    path('verifications/<uuid:public_id>/', AdminVerificationDetailView.as_view(), name='verification_detail'),
    path('verifications/<int:pk>/', AdminVerificationLegacyRedirectView.as_view(), name='verification_legacy_redirect'),

    # ── Employer Profiles ───────────────────────────────────────────────────
    path('employers/', AdminEmployerProfilesView.as_view(), name='employer_profiles'),
    path('employers/<uuid:public_id>/', AdminEmployerDetailView.as_view(), name='employer_detail'),
    path('employers/<uuid:public_id>/cac-review/', AdminEmployerCACReviewView.as_view(), name='employer_cac_review'),
    path('employers/<uuid:public_id>/action/', AdminEmployerActionView.as_view(), name='employer_action'),
    path('employers/<uuid:public_id>/cac-document/', AdminEmployerCACDocumentView.as_view(), name='employer_cac_document'),
    path('employers/<uuid:public_id>/rep-document/', AdminEmployerRepDocumentView.as_view(), name='employer_rep_document'),
    path('employers/<uuid:public_id>/export/', AdminEmployerActivityExportView.as_view(), name='employer_activity_export'),
    path('employers/<int:pk>/', AdminEmployerLegacyRedirectView.as_view(), name='employer_legacy_redirect'),
    
    # ── Subscriptions / Payments ────────────────────────────────────────────
    path('subscriptions/', AdminSubscriptionsView.as_view(), name='subscriptions'),
    path('payg-transfers/', __import__('payments.admin_portal_views', fromlist=['AdminPaygTransfersView']).AdminPaygTransfersView.as_view(), name='payg_transfers'),
    path('payg-transfers/<uuid:pk>/approve/', __import__('payments.admin_portal_views', fromlist=['AdminPaygTransferApproveView']).AdminPaygTransferApproveView.as_view(), name='payg_transfer_approve'),
    path('exchange-rates/', AdminExchangeRatesView.as_view(), name='exchange_rates'),
    path('subscriptions/<uuid:pk>/action/', AdminSubscriptionActionView.as_view(), name='subscription_action'),
    path('plans/', AdminPlansView.as_view(), name='plans'),
    path('plans/new/', AdminPlanCreateEditView.as_view(), name='plan_create'),
    path('plans/<int:pk>/edit/', AdminPlanCreateEditView.as_view(), name='plan_edit'),
    path('plans/<int:pk>/toggle/', AdminPlanToggleView.as_view(), name='plan_toggle'),
    path('users/<uuid:public_id>/credit-subscription/', AdminCreditSubscriptionView.as_view(), name='credit_subscription'),
    path('users/<uuid:public_id>/wallet-topup/', AdminUserWalletTopupView.as_view(), name='wallet_topup'),

    # ── Logs ────────────────────────────────────────────────────────────────
    path('logs/system/', AdminSystemLogsView.as_view(), name='system_logs'),
    path('logs/activity/', AdminActivityLogsView.as_view(), name='activity_logs'),
    path('access/menu/', AdminMenuAccessView.as_view(), name='menu_access'),
    path('logs/login/', AdminLoginLogsView.as_view(), name='login_logs'),
    path('notifications/', AdminNotificationsView.as_view(), name='notifications'),
    # ── Communications ──────────────────────────────────────────────────────

    path('communications/', AdminCommunicationsView.as_view(), name='communications'),

    # ── Audit Logs (legacy — keep working) ─────────────────────────────────
    path('audit-logs/', AdminAuditLogsView.as_view(), name='audit_logs'),

    # ── Merchant Trust Badges ────────────────────────────────────────────────
    path('merchants/', AdminMerchantListView.as_view(), name='merchants'),
    path('merchants/<int:pk>/', AdminMerchantDetailView.as_view(), name='merchant_detail'),
    path('merchants/<int:pk>/review/', AdminMerchantApplicationReviewView.as_view(), name='merchant_application_review'),

    # ── Platform Settings ────────────────────────────────────────────────────
    path('settings/platform/', AdminPlatformSettingsView.as_view(), name='platform_settings'),
    path('settings/site/', AdminSiteSettingsView.as_view(), name='site_settings'),

    # ── Certificates ─────────────────────────────────────────────────────────
    path('certificates/', AdminCertificatesView.as_view(), name='certificates'),
    path('certificates/<uuid:public_id>/action/', AdminCertificateActionView.as_view(), name='certificate_action'),
    path('certificates/<int:pk>/action/', AdminCertificateActionView.as_view(), name='certificate_action_legacy'),
    path('certificates/<uuid:public_id>/document/', AdminCertificateDocumentView.as_view(), name='certificate_document'),
    path('certificates/<int:pk>/document/', AdminCertificateDocumentView.as_view(), name='certificate_document_legacy'),
    path('certificates/<uuid:public_id>/', AdminCertificateDetailView.as_view(), name='certificate_detail'),
    path('certificates/<int:pk>/', AdminCertificateLegacyRedirectView.as_view(), name='certificate_legacy_redirect'),

    # ── Financial Reports ──────────────────────────────────────────────────────
    path('financial/', AdminFinancialReportView.as_view(), name='financial_report'),
]

