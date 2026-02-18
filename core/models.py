from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """Platform user for rural communities, teachers, and health workers."""
    class Role(models.TextChoices):
        LEARNER = 'learner', _('Learner / Patient')
        TEACHER = 'teacher', _('Teacher / Educator')
        HEALTH_WORKER = 'health_worker', _('Community Health Worker')
        DOCTOR = 'doctor', _('Doctor / Specialist')
        ADMIN = 'admin', _('Admin')
        HUB_OPERATOR = 'hub_operator', _('Digital Hub Operator')

    role = models.CharField(max_length=15, choices=Role.choices, default=Role.LEARNER)
    phone_number = models.CharField(max_length=20)
    profile_photo = models.ImageField(upload_to='profiles/', null=True, blank=True)
    preferred_language = models.CharField(max_length=50, default='English')
    county = models.CharField(max_length=100, blank=True)
    sub_county = models.CharField(max_length=100, blank=True)
    village = models.CharField(max_length=100, blank=True)
    is_sms_enabled = models.BooleanField(default=True, help_text="User can receive SMS-based content")
    has_smartphone = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"


class DigitalHub(models.Model):
    """A physical community digital access point (solar-powered, offline-capable)."""
    name = models.CharField(max_length=255)
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='operated_hubs')
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    village = models.CharField(max_length=100, blank=True)
    gps_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    gps_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    has_electricity = models.BooleanField(default=False)
    has_solar_power = models.BooleanField(default=False)
    has_internet = models.BooleanField(default=False)
    internet_type = models.CharField(max_length=50, blank=True, help_text="e.g., 4G, Satellite, WiFi")
    device_count = models.PositiveIntegerField(default=0, help_text="Tablets/computers available")
    opening_hours = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} — {self.county}"


# ─── E-LEARNING ─────────────────────────────────────────────────────────────


class Subject(models.Model):
    """Academic or vocational subject."""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    grade_level = models.CharField(max_length=50, blank=True, help_text="e.g., Primary 4, Secondary Form 2")
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.name} ({self.grade_level})"


class Course(models.Model):
    """An offline-capable e-learning course."""
    class DeliveryMode(models.TextChoices):
        OFFLINE_APP = 'offline_app', _('Offline Mobile App')
        SMS = 'sms', _('SMS-based Lessons')
        AUDIO = 'audio', _('Audio / Radio')
        VIDEO = 'video', _('Video (Downloadable)')
        BLENDED = 'blended', _('Blended Offline + Online')

    class Level(models.TextChoices):
        PRIMARY = 'primary', _('Primary School')
        SECONDARY = 'secondary', _('Secondary School')
        ADULT = 'adult', _('Adult / Literacy')
        VOCATIONAL = 'vocational', _('Vocational Training')
        HEALTH = 'health', _('Health Education')

    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, related_name='courses')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_courses')
    description = models.TextField()
    level = models.CharField(max_length=15, choices=Level.choices)
    delivery_mode = models.CharField(max_length=15, choices=DeliveryMode.choices)
    language = models.CharField(max_length=50, default='English')
    thumbnail = models.ImageField(upload_to='course_thumbnails/', null=True, blank=True)
    is_downloadable = models.BooleanField(default=True)
    download_size_mb = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    is_sms_deliverable = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    total_enrollments = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} [{self.level}]"

    class Meta:
        ordering = ['-created_at']


class Lesson(models.Model):
    """A lesson within a course, with offline-first content."""
    class ContentType(models.TextChoices):
        TEXT = 'text', _('Text / Article')
        AUDIO = 'audio', _('Audio File')
        VIDEO = 'video', _('Video File')
        IMAGE = 'image', _('Illustrated Image')
        QUIZ = 'quiz', _('Quiz / Assessment')
        PDF = 'pdf', _('PDF Document')
        SMS_CHUNK = 'sms', _('SMS-Friendly Text Chunk')

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    content_type = models.CharField(max_length=10, choices=ContentType.choices)
    text_content = models.TextField(blank=True)
    sms_content = models.CharField(max_length=160, blank=True, help_text="160-char SMS version of content")
    media_file = models.FileField(upload_to='lesson_media/', null=True, blank=True)
    media_url = models.URLField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=0)
    is_free = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.course.title}] Lesson {self.order}: {self.title}"

    class Meta:
        ordering = ['order']


class Quiz(models.Model):
    """A quiz attached to a lesson."""
    lesson = models.OneToOneField(Lesson, on_delete=models.CASCADE, related_name='quiz')
    title = models.CharField(max_length=255)
    passing_score_percent = models.PositiveIntegerField(default=60)

    def __str__(self):
        return f"Quiz: {self.title}"


class Question(models.Model):
    """A multiple-choice question in a quiz."""
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    sms_text = models.CharField(max_length=160, blank=True, help_text="SMS-optimized question")
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Q{self.order}: {self.text[:50]}"

    class Meta:
        ordering = ['order']


class QuizOption(models.Model):
    """Answer option for a multiple-choice question."""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    text = models.CharField(max_length=500)
    sms_key = models.CharField(max_length=5, blank=True, help_text="e.g., A, B, C for SMS replies")
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{'✓' if self.is_correct else '✗'} {self.text[:40]}"


class Enrollment(models.Model):
    """Learner enrolled in a course."""
    class Status(models.TextChoices):
        ACTIVE = 'active', _('Active')
        COMPLETED = 'completed', _('Completed')
        PAUSED = 'paused', _('Paused')

    learner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_via_hub = models.ForeignKey(DigitalHub, on_delete=models.SET_NULL, null=True, blank=True)
    progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('learner', 'course')

    def __str__(self):
        return f"{self.learner} → {self.course}"


class LessonProgress(models.Model):
    """Track per-lesson completion for a learner."""
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name='lesson_progresses')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    is_completed = models.BooleanField(default=False)
    quiz_score_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('enrollment', 'lesson')

    def __str__(self):
        return f"{self.enrollment.learner} — {self.lesson.title}"


class Certificate(models.Model):
    """Certificate issued on course completion."""
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name='certificate')
    certificate_number = models.CharField(max_length=100, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    pdf_file = models.FileField(upload_to='certificates/', null=True, blank=True)

    def __str__(self):
        return f"Certificate #{self.certificate_number}"


class SMSLesson(models.Model):
    """SMS-delivered daily micro-lesson for feature-phone users."""
    class Status(models.TextChoices):
        QUEUED = 'queued', _('Queued')
        SENT = 'sent', _('Sent')
        DELIVERED = 'delivered', _('Delivered')
        FAILED = 'failed', _('Failed')

    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name='sms_lessons')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=20)
    message_body = models.CharField(max_length=160)
    scheduled_at = models.DateTimeField()
    sent_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.QUEUED)
    provider_reference = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"SMS lesson to {self.phone_number} [{self.status}]"

    class Meta:
        ordering = ['-scheduled_at']


# ─── TELEMEDICINE ─────────────────────────────────────────────────────────────


class HealthWorkerProfile(models.Model):
    """Community health worker acting as a first point of contact."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='health_worker_profile')
    facility_name = models.CharField(max_length=200, blank=True)
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    certification_number = models.CharField(max_length=100, blank=True)
    assigned_hub = models.ForeignKey(DigitalHub, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='health_workers')
    patients_served = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"CHW: {self.user.get_full_name()} — {self.county}"


class DoctorProfile(models.Model):
    """Doctor or specialist available for teleconsultations."""
    class Specialization(models.TextChoices):
        GENERAL = 'general', _('General Practitioner')
        PEDIATRICS = 'pediatrics', _('Pediatrics')
        MATERNAL = 'maternal', _('Maternal Health')
        NUTRITION = 'nutrition', _('Nutrition')
        MENTAL_HEALTH = 'mental_health', _('Mental Health')
        DERMATOLOGY = 'dermatology', _('Dermatology')
        OTHER = 'other', _('Other')

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    specialization = models.CharField(max_length=15, choices=Specialization.choices)
    license_number = models.CharField(max_length=100)
    license_document = models.FileField(upload_to='doctor_licenses/', null=True, blank=True)
    hospital_affiliation = models.CharField(max_length=200, blank=True)
    years_experience = models.PositiveIntegerField(default=0)
    languages_spoken = models.CharField(max_length=255, blank=True)
    is_available = models.BooleanField(default=True)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    accepts_free_rural_consultations = models.BooleanField(default=True)

    def __str__(self):
        return f"Dr. {self.user.get_full_name()} ({self.specialization})"


class ConsultationRequest(models.Model):
    """A telemedicine consultation request from a patient/CHW."""
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending Assignment')
        ASSIGNED = 'assigned', _('Doctor Assigned')
        IN_PROGRESS = 'in_progress', _('In Progress')
        COMPLETED = 'completed', _('Completed')
        CANCELLED = 'cancelled', _('Cancelled')

    class Mode(models.TextChoices):
        SMS = 'sms', _('SMS Text Exchange')
        VOICE_CALL = 'voice', _('Voice Call')
        VIDEO = 'video', _('Video Call')
        ASYNC_CHAT = 'async_chat', _('Asynchronous Chat')

    class UrgencyLevel(models.TextChoices):
        ROUTINE = 'routine', _('Routine')
        URGENT = 'urgent', _('Urgent')
        EMERGENCY = 'emergency', _('Emergency — Refer Immediately')

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consultation_requests')
    submitted_by_chw = models.ForeignKey(HealthWorkerProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                          related_name='submitted_consultations')
    assigned_doctor = models.ForeignKey(DoctorProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='consultations')
    consultation_hub = models.ForeignKey(DigitalHub, on_delete=models.SET_NULL, null=True, blank=True)

    # Clinical details
    chief_complaint = models.TextField(help_text="Main symptom or health concern")
    symptom_duration = models.CharField(max_length=100, blank=True)
    urgency = models.CharField(max_length=15, choices=UrgencyLevel.choices, default=UrgencyLevel.ROUTINE)
    patient_age = models.PositiveIntegerField(null=True, blank=True)
    patient_gender = models.CharField(max_length=10, blank=True)
    known_conditions = models.TextField(blank=True)
    current_medications = models.TextField(blank=True)
    attachments = models.FileField(upload_to='consultation_attachments/', null=True, blank=True,
                                   help_text="Photos, test results")

    mode = models.CharField(max_length=15, choices=Mode.choices, default=Mode.SMS)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    assigned_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Consultation #{self.pk} — {self.patient} [{self.status}]"

    class Meta:
        ordering = ['-requested_at']


class ConsultationMessage(models.Model):
    """Messages exchanged in an async consultation (SMS or chat)."""
    consultation = models.ForeignKey(ConsultationRequest, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consultation_messages')
    message = models.TextField()
    sms_message = models.CharField(max_length=160, blank=True, help_text="SMS-optimized version")
    attachment = models.FileField(upload_to='consultation_messages/', null=True, blank=True)
    is_from_doctor = models.BooleanField(default=False)
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message by {self.sender} in Consultation #{self.consultation.pk}"

    class Meta:
        ordering = ['sent_at']


class Prescription(models.Model):
    """Digital prescription issued by a doctor."""
    consultation = models.OneToOneField(ConsultationRequest, on_delete=models.CASCADE, related_name='prescription')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='prescriptions')
    diagnosis = models.TextField()
    medications = models.TextField(help_text="List of medications, dosage, and instructions")
    advice = models.TextField(blank=True)
    follow_up_days = models.PositiveIntegerField(null=True, blank=True)
    refer_to_facility = models.BooleanField(default=False)
    referral_notes = models.TextField(blank=True)
    prescription_pdf = models.FileField(upload_to='prescriptions/', null=True, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Prescription for Consultation #{self.consultation.pk}"


class PatientRecord(models.Model):
    """Longitudinal health record for a rural patient."""
    patient = models.OneToOneField(User, on_delete=models.CASCADE, related_name='health_record')
    blood_type = models.CharField(max_length=5, blank=True)
    allergies = models.TextField(blank=True)
    chronic_conditions = models.TextField(blank=True)
    vaccination_history = models.TextField(blank=True)
    last_visited_facility = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Health Record: {self.patient.get_full_name()}"


class VitalEntry(models.Model):
    """Vitals recorded by a CHW during a visit or consultation."""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vitals')
    recorded_by = models.ForeignKey(HealthWorkerProfile, on_delete=models.SET_NULL, null=True,
                                     related_name='recorded_vitals')
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    bmi = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    blood_pressure_systolic = models.PositiveIntegerField(null=True, blank=True)
    blood_pressure_diastolic = models.PositiveIntegerField(null=True, blank=True)
    temperature_c = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    pulse_bpm = models.PositiveIntegerField(null=True, blank=True)
    oxygen_saturation = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    muac_cm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True,
                                  help_text="Mid-Upper Arm Circumference for malnutrition screening")
    notes = models.TextField(blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Vitals for {self.patient} on {self.recorded_at.date()}"

    class Meta:
        ordering = ['-recorded_at']


class HealthCampaign(models.Model):
    """Bulk SMS health campaigns targeting rural communities."""
    class Status(models.TextChoices):
        DRAFT = 'draft', _('Draft')
        SCHEDULED = 'scheduled', _('Scheduled')
        SENT = 'sent', _('Sent')

    title = models.CharField(max_length=255)
    message = models.CharField(max_length=160, help_text="SMS message (max 160 chars)")
    target_counties = models.CharField(max_length=500, blank=True)
    target_role = models.CharField(max_length=50, blank=True, help_text="Filter recipients by role")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.DRAFT)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='health_campaigns')
    scheduled_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    recipients_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Campaign: {self.title} [{self.status}]"


class ConsultationReview(models.Model):
    """Feedback on a teleconsultation from the patient or CHW."""
    consultation = models.OneToOneField(ConsultationRequest, on_delete=models.CASCADE, related_name='review')
    rating = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review for Consultation #{self.consultation.pk} — {self.rating}★"


class OfflineDataSync(models.Model):
    """Tracks offline data sync jobs from hubs with limited connectivity."""
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending Upload')
        SYNCED = 'synced', _('Synced')
        FAILED = 'failed', _('Sync Failed')
        CONFLICT = 'conflict', _('Conflict — Needs Review')

    hub = models.ForeignKey(DigitalHub, on_delete=models.CASCADE, related_name='sync_logs')
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sync_submissions')
    data_type = models.CharField(max_length=50, help_text="e.g., lesson_progress, vitals, consultation")
    record_count = models.PositiveIntegerField(default=0)
    payload_size_kb = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    conflict_details = models.TextField(blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Sync #{self.pk}: {self.data_type} from {self.hub} [{self.status}]"

    class Meta:
        ordering = ['-created_at']