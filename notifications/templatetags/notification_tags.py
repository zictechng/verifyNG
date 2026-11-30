# notifications/templatetags/notification_tags.py
import re
from django import template
from django.utils.translation import gettext as _, get_language

register = template.Library()


@register.filter(name='getattr')
def getattr_filter(obj, attr):
    """Allow {{ obj|getattr:'field_name' }} in templates."""
    return getattr(obj, attr, False)


# Dynamic patterns with parameters (stores, references, reasons, plans, dates)
DYNAMIC_PATTERNS = [
    # Customer transaction dispute
    (
        re.compile(r"A customer transaction dispute\s*\(([^)]+)\)\s*was filed regarding your store\s*['\"]([^'\"]*)['\"]\.\s*Please review and resolve promptly\.", re.IGNORECASE),
        lambda m: f"Un litige de transaction client ({m.group(1)}) a été déposé concernant votre boutique '{m.group(2)}'. Veuillez l'examiner et le résoudre rapidement."
    ),
    # Dispute VNG-... regarding '...' was resolved. Your Verified Merchant Seal is active.
    (
        re.compile(r"Dispute\s+([A-Za-z0-9_-]+)\s+regarding\s*['\"]([^'\"]*)['\"]\s*was resolved\.\s*Your Verified Merchant Seal is active\.", re.IGNORECASE),
        lambda m: f"Le litige {m.group(1)} concernant '{m.group(2)}' a été résolu. Votre sceau de commerçant vérifié est actif."
    ),
    # Dispute VNG-... was marked as resolved by the customer...
    (
        re.compile(r"Dispute\s+([A-Za-z0-9_-]+)\s+was marked as resolved by the customer\.\s*Your Verified Merchant Seal has been restored to Active\.", re.IGNORECASE),
        lambda m: f"Le litige {m.group(1)} a été marqué comme résolu par le client. Votre sceau de commerçant vérifié a été rétabli comme Actif."
    ),
    (
        re.compile(r"Dispute\s+([A-Za-z0-9_-]+)\s+was marked as resolved\.\s*Your Verified Merchant Seal has been restored to Active\.", re.IGNORECASE),
        lambda m: f"Le litige {m.group(1)} a été marqué comme résolu. Votre sceau de commerçant vérifié a été rétabli comme Actif."
    ),
    # Dispute on report VNG-... has been accepted / rejected.
    (
        re.compile(r"Dispute on report\s+([A-Za-z0-9_-]+)\s+has been accepted\.", re.IGNORECASE),
        lambda m: f"La contestation sur le signalement {m.group(1)} a été acceptée."
    ),
    (
        re.compile(r"Dispute on report\s+([A-Za-z0-9_-]+)\s+has been rejected\.", re.IGNORECASE),
        lambda m: f"La contestation sur le signalement {m.group(1)} a été rejetée."
    ),
    # A dispute was submitted on report VNG-... and is under review.
    (
        re.compile(r"A dispute was submitted on report\s+([A-Za-z0-9_-]+)\s+and is under review\.", re.IGNORECASE),
        lambda m: f"Une contestation a été soumise sur le signalement {m.group(1)} et est en cours d'examen."
    ),
    # Report VNG-... status changed to disputed.
    (
        re.compile(r"Report\s+([A-Za-z0-9_-]+)\s+status changed to disputed\.", re.IGNORECASE),
        lambda m: f"Le statut du signalement {m.group(1)} a été changé en contesté."
    ),
    # A formal defense has been registered against your report [VNG-...]
    (
        re.compile(r"A formal defense has been registered against your report\s*\[([A-Za-z0-9_-]+)\]\.\s*Your 3-day right of rebuttal is now open to review the response and submit your final rebuttal\.", re.IGNORECASE),
        lambda m: f"Une défense officielle a été enregistrée contre votre signalement [{m.group(1)}]. Votre droit de réfutation de 3 jours est ouvert pour examiner la réponse et soumettre votre réfutation."
    ),
    # The complainant has submitted their formal rebuttal on report [VNG-...]
    (
        re.compile(r"The complainant has submitted their formal rebuttal on report\s*\[([A-Za-z0-9_-]+)\]\..*", re.IGNORECASE),
        lambda m: f"Le plaignant a soumis sa réfutation formelle sur le signalement [{m.group(1)}]. Tous les éléments de preuve sont en attente d'arbitrage de conformité."
    ),
    # Defense Filed & Rebuttal Window Open [VNG-...]
    (
        re.compile(r"Defense Filed & Rebuttal Window Open\s*\[([A-Za-z0-9_-]+)\]", re.IGNORECASE),
        lambda m: f"Défense déposée et délai de réfutation ouvert [{m.group(1)}]"
    ),
    # Rebuttal Submitted by Complainant [VNG-...]
    (
        re.compile(r"Rebuttal Submitted by Complainant\s*\[([A-Za-z0-9_-]+)\]", re.IGNORECASE),
        lambda m: f"Réfutation soumise par le plaignant [{m.group(1)}]"
    ),
    # Customer Dispute Filed Against Store (...)
    (
        re.compile(r"Customer Dispute Filed Against Store\s*\(([^)]+)\)", re.IGNORECASE),
        lambda m: f"Litige client déposé contre la boutique ({m.group(1)})"
    ),
    # Congratulations! Your Verified Merchant Seal for '...' is now active and live to the public.
    (
        re.compile(r"Congratulations!\s*Your Verified Merchant Seal for\s*['\"]([^'\"]*)['\"]\s*is now active and live to the public\.", re.IGNORECASE),
        lambda m: f"Félicitations ! Votre sceau de commerçant vérifié pour '{m.group(1)}' est désormais actif et visible par le public."
    ),
    # Your Verified Merchant Seal for '...' has been suspended: ...
    (
        re.compile(r"Your Verified Merchant Seal for\s*['\"]([^'\"]*)['\"]\s*has been suspended:\s*(.*)", re.IGNORECASE),
        lambda m: f"Votre sceau de commerçant vérifié pour '{m.group(1)}' a été suspendu : {m.group(2)}"
    ),
    # Your Verified Merchant Seal for '...' has been reactivated...
    (
        re.compile(r"Your Verified Merchant Seal for\s*['\"]([^'\"]*)['\"]\s*has been reactivated to Active by administration\.", re.IGNORECASE),
        lambda m: f"Votre sceau de commerçant vérifié pour '{m.group(1)}' a été réactivé en tant qu'Actif par l'administration."
    ),
    # Your application for '...' was not approved: ...
    (
        re.compile(r"Your application for\s*['\"]([^'\"]*)['\"]\s*was not approved:\s*(.*)", re.IGNORECASE),
        lambda m: f"Votre demande pour '{m.group(1)}' n'a pas été approuvée : {m.group(2)}"
    ),
    # Action Required: Information Requested for ...
    (
        re.compile(r"Action Required:\s*Information Requested for\s*(.*)", re.IGNORECASE),
        lambda m: f"Action requise : informations demandées pour {m.group(1)}"
    ),
    # Verification for ... could not be approved. Reason: ...
    (
        re.compile(r"Verification for\s+([^.]+)\s+could not be approved\.\s*Reason:\s*(.*)", re.IGNORECASE),
        lambda m: f"La vérification pour {m.group(1)} n'a pas pu être approuvée. Motif : {m.group(2)}"
    ),
    # CAC documentation for ... has been verified and approved...
    (
        re.compile(r"CAC documentation for\s+([^.]+)\s+has been verified and approved\..*", re.IGNORECASE),
        lambda m: f"La documentation CAC pour {m.group(1)} a été vérifiée et approuvée. La vérification des candidats et les rapports sont débloqués."
    ),
    # Verified company status for ... has been removed...
    (
        re.compile(r"Verified company status for\s+([^.]+)\s+has been removed\..*", re.IGNORECASE),
        lambda m: f"Le statut d'entreprise vérifiée pour {m.group(1)} a été retiré. Les vérifications de candidats sur la plateforme sont verrouillées."
    ),
    # Verification request VNG-VR-... has been completed.
    (
        re.compile(r"Verification request\s+([A-Za-z0-9_-]+)\s+has been completed\.", re.IGNORECASE),
        lambda m: f"La demande de vérification {m.group(1)} a été effectuée."
    ),
    # Your report VNG-... has been received and is queued for review.
    (
        re.compile(r"Your report\s+([A-Za-z0-9_-]+)\s+has been received and is queued for review\.", re.IGNORECASE),
        lambda m: f"Votre signalement {m.group(1)} a été reçu et est en attente d'examen."
    ),
    # Your verified profile standing has been temporarily suspended by compliance. Reason: ...
    (
        re.compile(r"Your verified profile standing has been temporarily suspended by compliance\.\s*Reason:\s*(.*)", re.IGNORECASE),
        lambda m: f"Le statut de vérification de votre profil a été temporairement suspendu par le service de conformité. Motif : {m.group(1)}"
    ),
    # Your profile verification standing has been suspended. Reason: ...
    (
        re.compile(r"Your profile verification standing has been suspended\.\s*Reason:\s*(.*)", re.IGNORECASE),
        lambda m: f"Le statut de vérification de votre profil a été suspendu. Motif : {m.group(1)}"
    ),
    # Your profile verification submission could not be approved. Reason: ...
    (
        re.compile(r"Your profile verification submission could not be approved\.\s*Reason:\s*(.*)", re.IGNORECASE),
        lambda m: f"Votre demande de vérification de profil n'a pas pu être approuvée. Motif : {m.group(1)}"
    ),
    # Your payment for the ... subscription could not be verified. Reason: ...
    (
        re.compile(r"Your payment for the\s+(.+?)\s+subscription could not be verified\.\s*Reason:\s*(.*)", re.IGNORECASE),
        lambda m: f"Votre paiement pour l'abonnement {m.group(1)} n'a pas pu être vérifié. Motif : {m.group(2)}"
    ),
    # Your payment for the ... subscription has been confirmed and activated. Valid until ...
    (
        re.compile(r"Your payment for the\s+(.+?)\s+subscription has been confirmed and activated\.\s*Valid until\s*(.*)", re.IGNORECASE),
        lambda m: f"Votre paiement pour l'abonnement {m.group(1)} a été confirmé et activé. Valable jusqu'au {m.group(2)}"
    ),
    # Subscription Activated: ...
    (
        re.compile(r"Subscription Activated:\s*(.*)", re.IGNORECASE),
        lambda m: f"Abonnement activé : {m.group(1)}"
    ),
    # Your payout bank account for '...' has been updated to ...
    (
        re.compile(r"Your payout bank account for\s*['\"]([^'\"]*)['\"]\s*has been updated to\s*(.*)", re.IGNORECASE),
        lambda m: f"Votre compte bancaire de versement pour '{m.group(1)}' a été mis à jour vers {m.group(2)}"
    ),
    # Your bank transfer payment for Evidence Dossier (...) has been confirmed...
    (
        re.compile(r"Your bank transfer payment for Evidence Dossier\s*\(([^)]+)\)\s*has been confirmed and verified\..*", re.IGNORECASE),
        lambda m: f"Votre virement bancaire pour le dossier de preuves ({m.group(1)}) a été confirmé et vérifié. Votre dossier juridique est prêt à être imprimé."
    ),
    # Company Verification Declined (...)
    (
        re.compile(r"Company Verification Declined\s*\(([^)]+)\)", re.IGNORECASE),
        lambda m: f"Vérification de l'entreprise refusée ({m.group(1)})"
    ),
    # No certificate found matching reference '...'
    (
        re.compile(r"No certificate found matching reference\s*['\"]([^'\"]*)['\"]\.\s*Please verify the certificate reference number and try again\.", re.IGNORECASE),
        lambda m: f"Aucun certificat correspondant à la référence '{m.group(1)}'. Veuillez vérifier le numéro de référence du certificat et réessayer."
    ),
    (
        re.compile(r"Certificate\s+([A-Za-z0-9_-]+)\s+has not been approved yet\s*\(([^)]*)\)\..*", re.IGNORECASE),
        lambda m: f"Le certificat {m.group(1)} n'a pas encore été approuvé ({m.group(2)}). Seuls les certificats approuvés/actifs peuvent être inscrits au service de mise à jour continue."
    ),
    (
        re.compile(r"Payment Successful!\s*Your payment Reference\s*([A-Za-z0-9_-]*)\s*for TrustPass Clearance Certificate has been confirmed\..*", re.IGNORECASE),
        lambda m: f"Paiement réussi ! Votre référence de paiement {m.group(1)} pour le certificat de conformité TrustPass a été confirmée. Vous pouvez maintenant poursuivre votre demande."
    ),
]

# Exact notification titles and bodies
STATIC_NOTIFICATIONS = {
    # Titles
    "A dispute has been filed on your report": "Une contestation a été déposée sur votre signalement",
    "Additional Information Requested for Verification": "Informations complémentaires demandées pour la vérification",
    "Company CAC Verification Approved": "Vérification CAC de l'entreprise approuvée",
    "Company Verification Status Removed": "Statut de vérification de l'entreprise retiré",
    "Customer Dispute Filed Against Store 🟡": "Litige client déposé contre la boutique 🟡",
    "Dispute Resolved & Seal Restored 🟢": "Litige résolu et sceau rétabli 🟢",
    "Fraud report received": "Signalement de fraude reçu",
    "Identity Verification Approved": "Vérification d'identité approuvée",
    "Merchant Verification Update": "Mise à jour de la vérification commerçant",
    "Payment Approved: Legal Petition Unlocked": "Paiement approuvé : pétition juridique débloquée",
    "Profile Approved": "Profil approuvé",
    "Profile Verification Declined": "Vérification du profil refusée",
    "Profile Verification Expired": "Vérification du profil expirée",
    "Profile Verification Restored": "Vérification du profil rétablie",
    "Profile Verification Suspended": "Vérification du profil suspendue",
    "Report status updated to disputed": "Statut du signalement mis à jour : contesté",
    "Settlement Bank Update Approved 🟢": "Mise à jour de la banque de règlement approuvée 🟢",
    "Subscription Payment Declined": "Paiement de l'abonnement refusé",
    "Verified Merchant Seal Approved! 🟢": "Sceau de commerçant vérifié approuvé ! 🟢",
    "Verified Merchant Seal Restored 🟢": "Sceau de commerçant vérifié rétabli 🟢",
    "Verified Merchant Seal Suspended 🔴": "Sceau de commerçant vérifié suspendu 🔴",
    "Your dispute has been resolved": "Votre contestation a été résolue",
    "Your verification is complete": "Votre vérification est terminée",

    # Bodies
    "Your verified profile standing has been reinstated by compliance. Your Verified Badge and verified platform access are now active.":
        "Votre statut de profil vérifié a été rétabli par le service de conformité. Votre badge vérifié et vos accès à la plateforme sont actifs.",
    "Your National Identity Number (NIN) evidence has been reviewed and accepted by compliance. You now hold a Verified Profile badge with access to citizen reporting and trust features.":
        "Votre justificatif de numéro d'identité national (NIN) a été examiné et accepté. Vous détenez désormais un badge de profil vérifié donnant accès aux signalements citoyens.",
    "Your National Identity Number (NIN) verification has been approved. You now hold a Verified Profile badge with full platform access.":
        "Votre vérification de numéro d'identité national (NIN) a été approuvée. Vous disposez d'un badge de profil vérifié avec un accès complet à la plateforme.",
    "Your profile submission has been reviewed and accepted by compliance. You now hold a Verified Badge with access to the platform.":
        "Votre soumission de profil a été examinée et validée par la conformité. Vous détenez désormais un badge vérifié avec accès à la plateforme.",
    "Your verified profile standing has reached its validity period. Please submit an updated document to restore your Verified Badge.":
        "La période de validité de votre profil vérifié a expiré. Veuillez soumettre un document à jour pour restaurer votre badge vérifié.",
    "No active clearance certificate found matching this Reference ID.":
        "Aucun certificat de conformité actif trouvé correspondant à cet identifiant de référence.",
}


@register.filter(name='translate_notification_text')
def translate_notification_text(text):
    """Translates in-app notification titles, django messages alerts, and status cards to the active language."""
    if not text:
        return ""
    text_str = str(text).strip()
    if get_language() != 'fr':
        return text_str

    # 1. Exact match in static notifications dictionary
    if text_str in STATIC_NOTIFICATIONS:
        return STATIC_NOTIFICATIONS[text_str]

    # 2. Dynamic regex pattern match (store names, reference IDs, custom reasons)
    for pattern, formatter in DYNAMIC_PATTERNS:
        match = pattern.match(text_str)
        if match:
            try:
                return formatter(match)
            except Exception:
                pass

    # 3. Exact match from gettext (.po / .mo)
    translated = _(text_str)
    if translated != text_str:
        return translated

    # 4. Fallback subphrase replacements
    replacements = [
        ("No certificate found matching reference", "Aucun certificat correspondant à la référence"),
        ("Please verify the certificate reference number and try again.", "Veuillez vérifier le numéro de référence du certificat et réessayer."),
        ("Your verification submission could not be approved at this time.", "Votre demande de vérification n'a pas pu être approuvée pour le moment."),
        ("Your credentials could not be authenticated.", "Vos identifiants n'ont pas pu être authentifiés."),
        ("Profile Verification Declined", "Vérification du profil refusée"),
        ("Profile Verification Suspended", "Vérification du profil suspendue"),
        ("Profile Verification Restored", "Vérification du profil rétablie"),
        ("Profile Verification Expired", "Vérification du profil expirée"),
        ("Under Compliance Review", "En cours d'examen de conformité"),
        ("Compliance Review in Progress", "Examen de conformité en cours"),
        ("Document Submitted", "Document soumis"),
        ("Verification Expired", "Vérification expirée"),
        ("Verification Pending", "Vérification en attente"),
        ("Verification Approved", "Vérification approuvée"),
        ("Dispute Filed", "Contestation déposée"),
        ("Dispute Under Review", "Contestation en cours d'examen"),
        ("Dispute Resolved", "Litige résolu"),
        ("Dispute Rejected", "Contestation rejetée"),
        ("Report Submitted", "Signalement soumis"),
        ("Report Approved", "Signalement approuvé"),
        ("Report Rejected", "Signalement rejeté"),
        ("Subscription Activated", "Abonnement activé"),
        ("Subscription Renewed", "Abonnement renouvelé"),
        ("Subscription Cancelled", "Abonnement annulé"),
        ("Payment Successful", "Paiement réussi"),
        ("Payment Failed", "Échec du paiement"),
        ("Seal Restored", "Sceau rétabli"),
        ("Merchant Verification Update", "Mise à jour de la vérification commerçant"),
        ("Customer Dispute", "Litige client"),
        ("Against Store", "Contre la boutique"),
        ("Your dispute has been resolved", "Votre contestation a été résolue"),
    ]
    for eng, fr in replacements:
        if eng in text_str:
            text_str = text_str.replace(eng, fr)

    return text_str
