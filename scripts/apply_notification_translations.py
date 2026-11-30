import polib

po_path = r'locale\fr\LC_MESSAGES\django.po'
po = polib.pofile(po_path)

translations = {
    # Status badges and notification cards
    "Under Compliance Review":
        "En cours d'examen de conformité",
    "Verification Under Compliance Review":
        "Vérification en cours d'examen de conformité",
    "Pending Compliance Review":
        "En attente d'examen de conformité",
    "Profile Verification Expired":
        "Vérification du profil expirée",
    "Profile Verification Declined":
        "Vérification du profil refusée",
    "Previous Verification Declined":
        "Vérification précédente refusée",
    "Previous Verification Application Declined":
        "Demande de vérification précédente refusée",
    "Verification Suspended":
        "Vérification suspendue",
    "Corporate Verification Temporarily Suspended":
        "Vérification d'entreprise temporairement suspendue",
    "Verification Validity Expired":
        "Validité de la vérification expirée",
    "Verification Expired &bull; Document Renewal Required":
        "Vérification expirée &bull; Renouvellement de document requis",
    "Verification Expired &bull; Alternative Renewal Available":
        "Vérification expirée &bull; Renouvellement alternatif disponible",
    "Profile Approved &bull; Verified Standing":
        "Profil approuvé &bull; Statut vérifié",
    "Document Submitted &bull; Compliance Review in Progress":
        "Document soumis &bull; Examen de conformité en cours",
    "Alternative Verification Under Compliance Review":
        "Vérification alternative en cours d'examen de conformité",
    "Approved Community Reporter Standing Active":
        "Statut de déclarant communautaire approuvé actif",
    "Dismiss notification":
        "Ignorer la notification",
    "Close":
        "Fermer",
    "Renew verification →":
        "Renouveler la vérification →",
    "Upload updated ID proof →":
        "Télécharger une pièce d'identité mise à jour →",
    "Check status →":
        "Vérifier le statut →",
    "Reason:":
        "Motif :",
    "Your credentials could not be authenticated.":
        "Vos informations d'identification n'ont pas pu être authentifiées.",
    "Your verification submission could not be approved at this time.":
        "Votre demande de vérification n'a pas pu être approuvée pour le moment.",
    "Reason: Your alternative personhood proof could not be verified.":
        "Motif : Votre preuve alternative d'identité n'a pas pu être validée.",
    "Your verification documents have been submitted and are currently undergoing compliance review.":
        "Vos documents de vérification ont été soumis et font actuellement l'objet d'un examen de conformité.",
    "Your Alternative Personhood submission is currently undergoing compliance vetting.":
        "Votre soumission alternative d'identité fait actuellement l'objet d'un examen de conformité.",
    "Your selfie challenge and residential declaration are queued for compliance review.":
        "Votre défi selfie et votre déclaration de résidence sont en attente d'examen de conformité.",
    "Submitted %(time_ago)s ago.":
        "Soumis il y a %(time_ago)s.",
    "Verified on %(vdate)s":
        "Vérifié le %(vdate)s",
    "Your corporate registration credentials and representative documentation have been securely submitted to compliance review.":
        "Les pièces justificatives de votre entreprise et les documents de vos représentants ont été soumis en toute sécurité à l'examen de conformité.",
    "The corporate details or registration document could not be authenticated against regulatory records.":
        "Les informations ou le document d'enregistrement de l'entreprise n'ont pas pu être authentifiés auprès des registres officiels.",
    "A compliance discrepancy was flagged. Please review and update your credentials below to resolve.":
        "Une divergence de conformité a été signalée. Veuillez vérifier et mettre à jour vos justificatifs ci-dessous pour résoudre le problème.",
    "Your annual corporate filing or registration proof has expired. Please submit fresh documents below to renew verification.":
        "Votre déclaration annuelle ou votre attestation d'immatriculation a expiré. Veuillez soumettre de nouveaux documents ci-dessous pour renouveler votre vérification.",
    "Your account verification is being reviewed by compliance. You'll receive an update once your account is approved.":
        "La vérification de votre compte est en cours d'examen par le service de conformité. Vous recevrez une notification dès approbation.",
    "Your profile verification has reached its validity period. Please submit an updated document to restore verified status.":
        "La vérification de votre profil est arrivée à échéance. Veuillez soumettre un document mis à jour pour rétablir votre statut vérifié.",
    "Your verification credential has reached the end of its validity period. Please submit an updated document to restore active verified standing.":
        "Votre justificatif de vérification a atteint sa date d'expiration. Veuillez soumettre un document actualisé pour réactiver votre statut vérifié.",
    "You can now update and re-submit your proof, or switch to the alternative verification method below.":
        "Vous pouvez maintenant mettre à jour et soumettre à nouveau votre justificatif, ou choisir la méthode alternative ci-dessous.",
    "Your account verification standing has been paused by platform compliance. Please check your registered email for instructions.":
        "Le statut de vérification de votre compte a été suspendu par le service de conformité. Veuillez consulter vos e-mails pour prendre connaissance des instructions.",
    "Company Verification Under Compliance Review":
        "Vérification de l'entreprise en cours d'examen de conformité",
    "Your CAC incorporation certificate is currently under compliance review.":
        "Votre certificat d'immatriculation CAC est actuellement en cours d'examen de conformité.",
    "Your live personhood challenge has been approved by compliance. You are authorized to submit community fraud and misconduct reports.":
        "Votre vérification de présence a été validée par le service de conformité. Vous êtes habilité(e) à soumettre des signalements de fraude et de faute professionnelle.",
    "Your previous verification standing has expired. You may establish personhood below to renew your account without an official government ID.":
        "Votre statut de vérification précédent a expiré. Vous pouvez attester de votre identité ci-dessous pour renouveler votre compte sans pièce d'identité officielle.",
}

updated = 0
added = 0
entry_map = {e.msgid: e for e in po}

for msgid, msgstr in translations.items():
    if msgid in entry_map:
        e = entry_map[msgid]
        if e.msgstr != msgstr:
            e.msgstr = msgstr
            updated += 1
    else:
        new_entry = polib.POEntry(
            msgid=msgid,
            msgstr=msgstr,
            flags=[]
        )
        po.append(new_entry)
        added += 1

po.save(po_path)
po.save_as_mofile(r'locale\fr\LC_MESSAGES\django.mo')
print(f"Updated: {updated}, Added: {added}, Total entries: {len(po)}")
