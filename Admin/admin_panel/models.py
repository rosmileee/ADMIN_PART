from django.db import models
from django.contrib.auth.models import User

# This model is for a Doctor profile, linked to a Django User.
class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    specialty = models.CharField(max_length=100)
    # You can add other fields like 'contact_number', 'bio', etc.

    def __str__(self):
        # This will show a Doctor's full name if available, otherwise their username.
        return f"Dr. {self.user.get_full_name() or self.user.username}"


# This model stores patient appointments and records.
class Appointment(models.Model):
    # Choices for 'severity' field
    SEVERITY_CHOICES = (
        ('Normal', 'Normal'),
        ('Requires Attention', 'Requires Attention'),
    )

    # Choices for 'status' field
    STATUS_CHOICES = (
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    )

    patient_first_name = models.CharField(max_length=100)
    patient_last_name = models.CharField(max_length=100)
    patient_age = models.IntegerField(null=True, blank=True)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, null=True, blank=True)
    appointment_datetime = models.DateTimeField()
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Scheduled')
    severity = models.CharField(max_length=50, choices=SEVERITY_CHOICES, default='Normal')
    archive = models.BooleanField(default=False)
    # Add other fields like patient_notes, diagnosis, etc.

    def __str__(self):
        return f"Appointment with Dr. {self.doctor.user.last_name} for {self.patient_first_name} {self.patient_last_name}"


# This is the NEW model to store a doctor's available time slots.
class DoctorAvailability(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    date = models.DateField()
    
    # We will store a list of available time slot strings in JSON format.
    time_slots = models.JSONField(default=list)

    class Meta:
        # This ensures that a doctor can only have one availability record per day.
        unique_together = ('doctor', 'date') 

    def __str__(self):
        return f"Availability for Dr. {self.doctor.user.last_name} on {self.date}"
