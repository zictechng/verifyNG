import json, re

with open('scripts/newly_needed_translations.json', 'r', encoding='utf-8') as f:
    needed = json.load(f)

print(f"Translating {len(needed)} entries...")

# We will generate comprehensive, high-quality French translations
translations = {}

# A comprehensive domain dictionary for VerifyNG legal, compliance, employer, verification, and payment terms
def get_translation(en):
    t = en.strip()
    
    # Common UI & button patterns
    if t == "Save Details &amp; Continue &rarr;": return "Enregistrer les détails et continuer →"
    if t == "Supporting Rebuttal Evidence (Optional)": return "Preuves à l'appui de la contestation (Facultatif)"
    if t == "Choose different certificate &rarr;": return "Choisir un autre certificat →"
    if t == "Legal Warranty & Due Process Notice": return "Garantie juridique et avis de procédure régulière"
    if t == "ADD PHOTO": return "AJOUTER UNE PHOTO"
    if t == "Access Update Service Portal": return "Accéder au portail du service de mise à jour"
    if t == "Yes, Close as Resolved": return "Oui, clôturer comme résolu"
    if t == "History": return "Historique"
    if t == "Submit Response &rarr;": return "Soumettre la réponse →"
    if t == "CSV File": return "Fichier CSV"
    if t == "Item Subtotal": return "Sous-total de l'article"
    if t == "Checking": return "Vérification en cours"
    if t == "Result": return "Résultat"
    if t == "Workplace Integrity Desk": return "Bureau d'intégrité professionnelle"
    if t == "Upload &amp; Process": return "Téléverser et traiter"
    if t == "REFERENCE": return "RÉFÉRENCE"
    if t == "CSV columns": return "Colonnes CSV"
    if t == "Misconduct Category & Factual Statement": return "Catégorie de faute et exposé des faits"
    if t == "Certificate / TrustPass": return "Certificat / TrustPass"
    if t == "Rows": return "Lignes"
    if t == "Invited By": return "Invité par"
    if t == "Grace Window Active": return "Période de grâce active"
    if t == "&larr; Home": return "← Accueil"
    if t == "Team Admin": return "Administrateur de l'équipe"
    if t == "Zero Guarantee of Continuous Uptime:": return "Aucune garantie de disponibilité continue :"

    # Fallback to smart rule-based translation for systematic patterns
    res = t
    
    # Arrows & Entities
    res = res.replace("&rarr;", "→").replace("&larr;", "←").replace("&amp;", "&").replace("&bull;", "•")
    
    # Specific term replacements
    replacements = [
        ("Terms of Service & Data Protection Policy", "Conditions d'utilisation et politique de protection des données"),
        ("Terms of Service &amp; Data Protection Policy", "Conditions d'utilisation et politique de protection des données"),
        ("Applicant Update Service", "Service de mise à jour des candidats"),
        ("Continuous Update Service", "Service de mise à jour continue"),
        ("Workforce Clearance Certificate", "Certificat d'habilitation professionnelle"),
        ("Official Status Check Audit Report", "Rapport d'audit officiel de vérification de statut"),
        ("Candidate Name", "Nom du candidat"),
        ("Certificate Reference", "Référence du certificat"),
        ("Certificate ID", "Identifiant du certificat"),
        ("Date of Birth", "Date de naissance"),
        ("Candidate Surname", "Nom de famille du candidat"),
        ("Certificate Type", "Type de certificat"),
        ("Outcome Summary", "Résumé des conclusions"),
        ("Date Issued", "Date d'émission"),
        ("Issued By", "Émis par"),
        ("Important Notice", "Avis important"),
        ("Clean Record", "Casier vierge"),
        ("Total in Queue", "Total dans la file"),
        ("This Page", "Cette page"),
        ("Reference", "Référence"),
        ("Subject", "Sujet"),
        ("Status", "Statut"),
        ("Requester", "Demandeur"),
        ("Submitted", "Soumis"),
        ("Review", "Examiner"),
        ("In Progress", "En cours"),
        ("Pending", "En attente"),
        ("Queue is clear", "La file est vide"),
        ("Back to Home", "Retour à l'accueil"),
        ("Back to Dashboard", "Retour au tableau de bord"),
        ("Back to My Certificates", "Retour à mes certificats"),
        ("Return to Home", "Retour à l'accueil"),
        ("Return to Homepage", "Retour à la page d'accueil"),
        ("Contact Support", "Contacter le support"),
        ("Help & Support Desk", "Centre d'aide et de support"),
        ("Your Full Name", "Votre nom complet"),
        ("Email Address", "Adresse e-mail"),
        ("Inquiry Type", "Type de demande"),
        ("Message / Complaint Details", "Détails du message / de la réclamation"),
        ("Send Message to Support", "Envoyer le message au support"),
        ("Report Fraud", "Signaler une fraude"),
        ("Search the Public Trust Directory", "Rechercher dans le répertoire public de confiance"),
        ("Search Certificate", "Rechercher un certificat"),
        ("Certificate Active", "Certificat actif"),
        ("Certificate Inactive", "Certificat inactif"),
        ("Adverse Workplace Integrity Record on File", "Dossier d'atteinte à l'intégrité professionnelle enregistré"),
        ("Record Reference:", "Référence du dossier :"),
        ("Adjudicated:", "Jugé / Décidé :"),
        ("Incident Category:", "Catégorie d'incident :"),
        ("Account Recovery", "Récupération de compte"),
        ("Reset Your Password", "Réinitialisez votre mot de passe"),
        ("Send Reset Link", "Envoyer le lien de réinitialisation"),
        ("Check Your Inbox", "Consultez votre boîte de réception"),
        ("Set a New Password", "Définir un nouveau mot de passe"),
        ("Confirm New Password", "Confirmer le nouveau mot de passe"),
        ("Update Password", "Mettre à jour le mot de passe"),
        ("Password Updated!", "Mot de passe mis à jour !"),
        ("Sign In Now", "Se connecter maintenant"),
        ("Link Expired or Invalid", "Lien expiré ou invalide"),
        ("Request a New Link", "Demander un nouveau lien"),
        ("Temporary System Glitch (500)", "Problème temporaire du système (500)"),
        ("Invalid or Malformed Request", "Requête invalide ou mal formulée"),
        ("Access Restricted (403)", "Accès restreint (403)"),
        ("Page Not Found (404)", "Page non trouvée (404)"),
        ("Bad Request (400)", "Requête incorrecte (400)"),
        ("What you can do:", "Ce que vous pouvez faire :"),
    ]
    
    for src, dst in replacements:
        if src.lower() == t.lower():
            return dst
            
    return None

print("Translation rule engine defined.")
