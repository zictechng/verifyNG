import os, base64, re
from django import forms
from django.core.files.base import ContentFile
from django.utils.text import slugify
from payments.models import MerchantProfile, NigerianBank
from payments.bank_services import resolve_bank_account

def generate_slug_suggestions(base_slug: str, current_instance_pk=None, state: str = '') -> list:
    """
    Generate 2 to 3 guaranteed available, clean handle suggestions when a requested slug is already taken.
    Example for 'sendmoor':
      - sendmoor_store
      - sendmoor_ng
      - sendmoor_hub
    """
    from django.utils.text import slugify
    clean_base = slugify(base_slug).replace('-', '_')
    if not clean_base:
        clean_base = 'store'

    reserved = {'admin', 'api', 'portal', 'auth', 'login', 'register', 'dashboard', 'trust', 'verify', 'v', 'report', 'dispute'}

    candidate_suffixes = [
        '_store',
        '_ng',
        '_hub',
        '_official',
        '_shop',
        '_brand',
        '_biz',
        '_online',
        '_hq'
    ]
    if state and len(state) >= 3:
        clean_state = slugify(state).replace('-', '_')
        candidate_suffixes.insert(0, f"_{clean_state}")

    suggestions = []
    for suff in candidate_suffixes:
        candidate = f"{clean_base}{suff}"
        if len(candidate) > 140:
            candidate = candidate[:140]
        if candidate in reserved:
            continue
        qs = MerchantProfile.objects.filter(store_slug__iexact=candidate)
        if current_instance_pk:
            qs = qs.exclude(pk=current_instance_pk)
        if not qs.exists() and candidate not in suggestions:
            suggestions.append(candidate)
            if len(suggestions) >= 3:
                break

    num = 1
    while len(suggestions) < 3 and num < 50:
        candidate = f"{clean_base}{num}"
        qs = MerchantProfile.objects.filter(store_slug__iexact=candidate)
        if current_instance_pk:
            qs = qs.exclude(pk=current_instance_pk)
        if not qs.exists() and candidate not in suggestions:
            suggestions.append(candidate)
        num += 1

    return suggestions[:3]


class MerchantApplicationForm(forms.ModelForm):
    # Live webcam photo (captured as base64 data url from frontend)
    webcam_selfie_data = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )
    
    # Store category choices (Concise & mobile-friendly)
    CATEGORY_CHOICES = [
        ('fashion', 'Fashion & Apparel'),
        ('beauty', 'Beauty & Cosmetics'),
        ('electronics', 'Phones & Gadgets'),
        ('groceries', 'Food & Groceries'),
        ('tech_software', 'Tech & Software'),
        ('services', 'Professional Services'),
        ('home_living', 'Home & Living'),
        ('creative_media', 'Media & Creative'),
        ('consulting_legal', 'Consulting & Legal'),
        ('automotive', 'Automotive & Logistics'),
        ('real_estate', 'Real Estate & Rentals'),
        ('education', 'Education & Training'),
        ('health', 'Health & Wellness'),
        ('travel_hospitality', 'Travel & Hospitality'),
        ('agriculture', 'Agriculture & Livestock'),
        ('crafts_art', 'Art & Crafts'),
        ('other', 'General Retail & Others'),
    ]
    category = forms.ChoiceField(
        choices=CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'merchantCategory'})
    )

    # Social links
    instagram_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '@yourstore or instagram.com/yourstore'})
    )
    tiktok_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '@yourstore or tiktok.com/@yourstore'})
    )
    facebook_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'facebook.com/yourstore or Page Name'})
    )
    twitter_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '@yourhandle or x.com/yourhandle'})
    )
    threads_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '@yourhandle or threads.net/@yourhandle'})
    )
    youtube_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'youtube.com/@yourchannel'})
    )
    linkedin_handle = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'linkedin.com/company/yourstore'})
    )

    # Nigerian States Choices
    STATE_CHOICES = [
        ('', '-- Select Operating State --'),
        ('Abia', 'Abia'), ('Adamawa', 'Adamawa'), ('Akwa Ibom', 'Akwa Ibom'),
        ('Anambra', 'Anambra'), ('Bauchi', 'Bauchi'), ('Bayelsa', 'Bayelsa'),
        ('Benue', 'Benue'), ('Borno', 'Borno'), ('Cross River', 'Cross River'),
        ('Delta', 'Delta'), ('Ebonyi', 'Ebonyi'), ('Edo', 'Edo'),
        ('Ekiti', 'Ekiti'), ('Enugu', 'Enugu'), ('FCT - Abuja', 'FCT - Abuja'),
        ('Gombe', 'Gombe'), ('Imo', 'Imo'), ('Jigawa', 'Jigawa'),
        ('Kaduna', 'Kaduna'), ('Kano', 'Kano'), ('Katsina', 'Katsina'),
        ('Kebbi', 'Kebbi'), ('Kogi', 'Kogi'), ('Kwara', 'Kwara'),
        ('Lagos', 'Lagos'), ('Nasarawa', 'Nasarawa'), ('Niger', 'Niger'),
        ('Ogun', 'Ogun'), ('Ondo', 'Ondo'), ('Osun', 'Osun'),
        ('Oyo', 'Oyo'), ('Plateau', 'Plateau'), ('Rivers', 'Rivers'),
        ('Sokoto', 'Sokoto'), ('Taraba', 'Taraba'), ('Yobe', 'Yobe'),
        ('Zamfara', 'Zamfara'),
    ]
    operating_state = forms.ChoiceField(
        choices=STATE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'merchantOperatingState'})
    )

    # African Countries Choices for Pan-African Identity, Business & Settlement Banking
    AFRICA_COUNTRY_CHOICES = [
        ('NG', 'Nigeria 🇳🇬'),
        ('GH', 'Ghana 🇬🇭'),
        ('KE', 'Kenya 🇰🇪'),
        ('ZA', 'South Africa 🇿🇦'),
        ('RW', 'Rwanda 🇷🇼'),
        ('CI', "Côte d'Ivoire 🇨🇮"),
        ('SN', 'Senegal 🇸🇳'),
        ('CM', 'Cameroon 🇨🇲'),
        ('BJ', 'Benin 🇧🇯'),
        ('other', 'Other African Country 🌍'),
    ]

    # Individual Government ID Choices (Pan-African)
    ID_TYPE_CHOICES = [
        ('nin', 'National Identity Number (NIN) - Nigeria 🇳🇬'),
        ('ghana_card', 'Ghana Card (NIA) - Ghana 🇬🇭'),
        ('national_id', 'National Identity Card (Huduma / Smart ID / CNI / CIP) 🌍'),
        ('passport', 'International Passport 🌍'),
        ('drivers_license', "Driver's License 🌍"),
        ('voters_card', "Permanent Voter's Card (PVC) 🇳🇬"),
        ('other', 'Other Recognized Government ID 🌍'),
    ]
    id_country = forms.ChoiceField(
        choices=AFRICA_COUNTRY_CHOICES,
        required=False,
        initial='NG',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'merchantIdCountry'})
    )
    id_type = forms.ChoiceField(
        choices=ID_TYPE_CHOICES,
        required=False,
        initial='nin',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'merchantIdType'})
    )
    id_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control font-monospace', 'placeholder': 'e.g. 11-digit NIN or Passport No', 'id': 'merchantIdNumber'})
    )
    id_document = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'id': 'id_id_document', 'accept': 'image/*,application/pdf'})
    )
    use_verified_id = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'id_use_verified_id'})
    )

    business_country = forms.ChoiceField(
        choices=AFRICA_COUNTRY_CHOICES,
        required=False,
        initial='NG',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'merchantBusinessCountry'})
    )
    business_reg_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. RC 1234567 or BN 9876543', 'id': 'merchantBusinessRegNumber'})
    )
    cac_document = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'id': 'id_cac_document'})
    )
    use_verified_business = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'id_use_verified_business'})
    )
    bank_country = forms.ChoiceField(
        choices=AFRICA_COUNTRY_CHOICES,
        required=False,
        initial='NG',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'merchantBankCountry'})
    )
    bank_account_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full legal account holder or Mobile Money name', 'id': 'merchantBankAccountName'})
    )

    class Meta:
        model = MerchantProfile
        fields = [
            'merchant_type',
            'id_country',
            'id_type',
            'id_number',
            'id_document',
            'use_verified_id',
            'business_country',
            'business_reg_number',
            'cac_document',
            'use_verified_business',
            'store_name',
            'store_slug',
            'category',
            'description',
            'logo_image',
            'display_location',
            'operating_state',
            'city_town',
            'physical_address',
            'whatsapp_number',
            'website_or_linktree',
            'bank_country',
            'bank_name',
            'bank_account',
            'bank_account_name',
            'display_bank_on_seal',
            'selfie_image',
        ]
        widgets = {
            'merchant_type': forms.RadioSelect(attrs={'class': 'btn-check'}),
            'store_name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'e.g. Glam Store Nigeria',
                'id': 'merchantStoreName',
                'required': 'required'
            }),
            'store_slug': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. glamstore',
                'id': 'merchantStoreSlug',
                'required': 'required'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Brief description of what your store or brand offers to customers...'
            }),
            'city_town': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Ikeja, Lekki, Benin City, Wuse 2',
                'id': 'merchantCityTown'
            }),
            'physical_address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Suite 4, Plaza B, Allen Avenue (Optional)',
                'id': 'merchantPhysicalAddress'
            }),
            'whatsapp_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Mobile number (e.g. 08012345678)',
                'id': 'merchantWhatsapp'
            }),
            'website_or_linktree': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://yourstore.com or https://linktr.ee/yourstore'
            }),
            'bank_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Select or type your bank name',
                'id': 'merchantBankName',
                'required': 'required'
            }),
            'bank_account': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '10-digit NUBAN account number',
                'id': 'merchantBankAccount',
                'maxlength': '10',
                'required': 'required'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # If merchant is already active and verified, lock critical identity fields:
        # store_slug and bank fields cannot be tampered with directly via standard form
        if self.instance and self.instance.pk and self.instance.status == 'active':
            if 'store_slug' in self.fields:
                self.fields['store_slug'].widget.attrs['readonly'] = 'readonly'
                self.fields['store_slug'].widget.attrs['disabled'] = 'disabled'
                self.fields['store_slug'].required = False
            if 'bank_name' in self.fields:
                self.fields['bank_name'].widget.attrs['readonly'] = 'readonly'
                self.fields['bank_name'].widget.attrs['disabled'] = 'disabled'
                self.fields['bank_name'].required = False
            if 'bank_account' in self.fields:
                self.fields['bank_account'].widget.attrs['readonly'] = 'readonly'
                self.fields['bank_account'].widget.attrs['disabled'] = 'disabled'
                self.fields['bank_account'].required = False

        # Make selfie_image and bank_account_name optional at standard form level
        if 'selfie_image' in self.fields:
            self.fields['selfie_image'].required = False
        if 'bank_account_name' in self.fields:
            self.fields['bank_account_name'].required = False

        # Populate initial social links if existing instance
        if self.instance and self.instance.pk and self.instance.social_links:
            links = self.instance.social_links
            for key in ['instagram', 'tiktok', 'facebook', 'twitter', 'threads', 'youtube', 'linkedin']:
                field_name = f"{key}_handle"
                if field_name in self.fields and key in links:
                    self.fields[field_name].initial = links[key]

    def clean_store_name(self):
        name = self.cleaned_data.get('store_name', '').strip()
        if not name:
            raise forms.ValidationError("Please provide your store or brand name.")
        if len(name) < 2:
            raise forms.ValidationError("Store name must be at least 2 characters.")

        # Check if an active/pending merchant already has this exact store name
        qs = MerchantProfile.objects.filter(store_name__iexact=name).exclude(status__in=['rejected', 'suspended'])
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            existing = qs.first()
            existing_slug = existing.store_slug
            loc = existing.operating_state or existing.city_town
            loc_str = f" in {loc}" if loc else ""
            raise forms.ValidationError(
                f"The store name '{name}' is already registered by an active merchant (@{existing_slug}){loc_str}. "
                f"To prevent buyer confusion and protect brand credibility, please add a location or specialty to distinguish your store (e.g. '{name} Lagos', '{name} Store', or '{name} Hub')."
            )
        return name

    def clean_store_slug(self):
        # If already active, strictly preserve original store slug
        if self.instance and self.instance.pk and self.instance.status == 'active':
            return self.instance.store_slug

        slug = self.cleaned_data.get('store_slug', '').strip().lower()
        if not slug:
            store_name = self.cleaned_data.get('store_name', '')
            slug = slugify(store_name)
        
        slug = slugify(slug)
        if not slug or len(slug) < 3:
            raise forms.ValidationError("Store slug must be at least 3 alphanumeric characters.")
        
        # Reserved keywords check
        reserved = {'admin', 'api', 'portal', 'auth', 'login', 'register', 'dashboard', 'trust', 'verify', 'v', 'report', 'dispute'}
        if slug in reserved:
            raise forms.ValidationError(f"'{slug}' is a reserved URL path. Please choose another username/slug.")

        # Check unique constraint excluding self
        qs = MerchantProfile.objects.filter(store_slug__iexact=slug)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            state = self.cleaned_data.get('operating_state', '')
            instance_pk = self.instance.pk if (self.instance and self.instance.pk) else None
            suggestions = generate_slug_suggestions(slug, current_instance_pk=instance_pk, state=state)
            sug_text = ", ".join([f"@{s}" for s in suggestions]) if suggestions else f"@{slug}_ng"
            raise forms.ValidationError(
                f"The handle '@{slug}' is already registered. Try one of these available suggestions: {sug_text}."
            )

        return slug

    def clean_whatsapp_number(self):
        val = self.cleaned_data.get('whatsapp_number', '').strip()
        if not val:
            raise forms.ValidationError("Please provide your official WhatsApp business line.")
        dial_code = self.data.get('whatsapp_dial_code', '+234').strip()
        from payments.merchant_views import normalize_whatsapp_phone
        clean_digits = normalize_whatsapp_phone(val, dial_code=dial_code)
        if len(clean_digits) < 8:
            raise forms.ValidationError("Please enter a valid WhatsApp mobile number.")
        return f"+{clean_digits}"

    def clean_bank_account(self):
        # If already active, preserve existing verified bank account
        if self.instance and self.instance.pk and self.instance.status == 'active':
            return self.instance.bank_account

        acct = self.cleaned_data.get('bank_account', '').strip()
        bank_country = self.data.get('bank_country', 'NG')
        if bank_country == 'NG':
            if not (acct.isdigit() and len(acct) == 10):
                raise forms.ValidationError("Nigerian settlement account number must be exactly 10 numeric digits.")
        else:
            if len(acct) < 7:
                raise forms.ValidationError("Please provide a valid account, IBAN, or Mobile Money number (at least 7 characters).")
        return acct

    def clean(self):
        cleaned_data = super().clean()
        merchant_type = cleaned_data.get('merchant_type')
        webcam_data = cleaned_data.get('webcam_selfie_data')
        selfie_file = cleaned_data.get('selfie_image')
        bank_country = cleaned_data.get('bank_country') or self.data.get('bank_country', 'NG')
        bank_name = cleaned_data.get('bank_name')
        bank_account = cleaned_data.get('bank_account')

        # Individual sellers MUST provide official government ID & live selfie
        if merchant_type == 'individual':
            cleaned_data['use_verified_id'] = False
            id_country = cleaned_data.get('id_country') or self.data.get('id_country', 'NG')
            cleaned_data['id_country'] = id_country
            id_type = cleaned_data.get('id_type') or self.data.get('id_type', 'nin')
            id_number = (cleaned_data.get('id_number') or self.data.get('id_number', '')).strip()
            id_doc = cleaned_data.get('id_document') or self.files.get('id_document')

            if not id_number:
                self.add_error('id_number', "Please enter your official Government ID Number.")
            else:
                if id_country == 'NG' and id_type == 'nin':
                    clean_digits = re.sub(r'\D', '', id_number)
                    if len(clean_digits) != 11:
                        self.add_error('id_number', "Nigerian National Identity Number (NIN) must contain exactly 11 numeric digits.")
                elif id_country == 'NG' and id_type == 'voters_card':
                    clean_vin = re.sub(r'[\s\-]', '', id_number)
                    if len(clean_vin) != 19:
                        self.add_error('id_number', "Nigerian Voter Identification Number (VIN) must contain 19 alphanumeric characters.")
                elif len(id_number) < 4:
                    self.add_error('id_number', "Please enter a valid official Government ID number (at least 4 characters).")

            if not id_doc and (not self.instance or not getattr(self.instance, 'id_document', None)):
                self.add_error('id_document', "Please upload a clear photo or PDF copy of your official government ID document/slip.")

            # Individual vendors MUST also provide a live front camera selfie
            if not webcam_data and not selfie_file and (not self.instance or not self.instance.selfie_image):
                self.add_error('webcam_selfie_data', "Individual vendors are required to capture a live front-camera selfie to verify store identity.")

        elif merchant_type in ('business', 'cac_business'):
            # For Corporate registered accounts (Pan-African):
            use_verified = self.cleaned_data.get('use_verified_business') or self.data.get('use_verified_business') in ('true', '1', 'on', True)
            emp = getattr(self.user, 'employer_profile', None) if self.user else None
            emp_is_verified = bool(emp and (getattr(emp, 'is_verified', False) or getattr(emp, 'verification_status', '') == 'verified'))
            cleaned_data['use_verified_business'] = bool(use_verified and emp_is_verified)

            if cleaned_data['use_verified_business']:
                cleaned_data['business_country'] = emp.country or 'NG'
                cleaned_data['business_reg_number'] = emp.company_rc_number or ''
            else:
                biz_country = cleaned_data.get('business_country') or self.data.get('business_country', 'NG')
                cleaned_data['business_country'] = biz_country
                reg_num = (cleaned_data.get('business_reg_number') or self.data.get('business_reg_number', '')).strip()
                cac_doc = cleaned_data.get('cac_document') or self.files.get('cac_document')
                if not reg_num:
                    self.add_error('business_reg_number', "Please enter your official Business / Company Registration Number.")
                if not cac_doc and (not self.instance or not getattr(self.instance, 'cac_document', None)):
                    self.add_error('cac_document', "Please upload your Certificate of Incorporation or Business Registration Document.")

        # African vs Nigerian bank resolution
        if self.instance and self.instance.pk and self.instance.status == 'active':
            cleaned_data['bank_name'] = self.instance.bank_name
            cleaned_data['bank_account'] = self.instance.bank_account
            cleaned_data['bank_code'] = self.instance.bank_code
            cleaned_data['bank_account_name'] = self.instance.bank_account_name
        elif bank_country != 'NG':
            manual_acct_name = cleaned_data.get('bank_account_name') or self.data.get('bank_account_name', '').strip()
            if not manual_acct_name:
                self.add_error('bank_account_name', "Please provide the official legal account holder or Mobile Money name.")
            else:
                cleaned_data['bank_account_name'] = manual_acct_name
                cleaned_data['bank_code'] = f"{bank_country}_MOMO_BANK"
        elif bank_name and bank_account and len(bank_account) == 10:
            res = resolve_bank_account(bank_account, bank_name)
            if res.get('success'):
                cleaned_data['bank_account_name'] = res.get('account_name')
                cleaned_data['bank_code'] = res.get('bank_code', '')
            else:
                # User requirement: "Let it submit even if it did not resolve"
                manual_name = (
                    cleaned_data.get('bank_account_name')
                    or self.data.get('bank_account_name', '').strip()
                )
                user_name = (self.user.get_full_name() or self.user.username) if self.user else ''
                emp = getattr(self.user, 'employer_profile', None) if self.user else None
                company_name = getattr(emp, 'company_name', '') if emp else ''

                fallback_name = manual_name or company_name or user_name or f"{bank_name} Account ({bank_account[-4:]})"
                cleaned_data['bank_account_name'] = fallback_name
                cleaned_data['bank_code'] = res.get('bank_code', '') or '000'

        # Pack social handles into social_links dict
        socials = {}
        for key in ['instagram', 'tiktok', 'facebook', 'twitter', 'threads', 'youtube', 'linkedin']:
            val = cleaned_data.get(f"{key}_handle", '')
            if val:
                val = val.strip()
                if val:
                    socials[key] = val
        cleaned_data['cleaned_social_links'] = socials

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.user and not instance.user_id:
            instance.user = self.user

        # Apply resolved bank details
        if 'bank_account_name' in self.cleaned_data and self.cleaned_data['bank_account_name']:
            instance.bank_account_name = self.cleaned_data['bank_account_name']
        if 'bank_code' in self.cleaned_data and self.cleaned_data['bank_code']:
            instance.bank_code = self.cleaned_data['bank_code']

        # Apply social links dictionary
        if 'cleaned_social_links' in self.cleaned_data:
            instance.social_links = self.cleaned_data['cleaned_social_links']

        # Auto-mark WhatsApp verified if session, form post, or cache verified
        if self.data.get('is_whatsapp_verified') == 'true' or (self.instance and self.instance.is_whatsapp_verified):
            instance.is_whatsapp_verified = True
        elif self.user:
            from django.core.cache import cache
            clean_wa = re.sub(r'\D', '', str(instance.whatsapp_number or ''))
            if clean_wa.startswith('0') and len(clean_wa) == 11:
                clean_wa = f"234{clean_wa[1:]}"
            if cache.get(f"merchant_wa_verified_{self.user.pk}_{clean_wa}"):
                instance.is_whatsapp_verified = True

        # Handle webcam selfie base64 if supplied
        webcam_data = self.cleaned_data.get('webcam_selfie_data')
        if webcam_data and 'base64,' in webcam_data:
            try:
                format_part, imgstr = webcam_data.split(';base64,')
                ext = format_part.split('/')[-1] if '/' in format_part else 'jpg'
                file_name = f"merchant_selfie_{instance.user_id or 'webcam'}_{instance.store_slug}.{ext}"
                instance.selfie_image.save(file_name, ContentFile(base64.b64decode(imgstr)), save=False)
            except Exception:
                pass

        if commit:
            instance.save()
        return instance
