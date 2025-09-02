import datetime, json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Doctor, Appointment, DoctorAvailability
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .serializers import RegisterSerializer, DoctorAvailabilitySerializer


# --- ADMIN PANEL VIEWS ---

@login_required
def admin_home(request):
    total_appointments = Appointment.objects.count()
    pending_appointments = Appointment.objects.filter(status="Scheduled").count()
    active_doctors = Doctor.objects.count()
    return render(request, "admin_panel/home.html", {
        "total_appointments": total_appointments,
        "pending_appointments": pending_appointments,
        "active_doctors": active_doctors,
    })


def admin_login(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        try:
            user = User.objects.get(email=email)
            if not user.is_staff:
                return render(request, "admin_panel/login.html", {"error": "Only staff can access admin panel."})

            authenticated_user = authenticate(request, username=user.username, password=password)
            if authenticated_user:
                login(request, authenticated_user)
                return redirect("admin_home")
            else:
                return render(request, "admin_panel/login.html", {"error": "Invalid credentials."})
        except User.DoesNotExist:
            return render(request, "admin_panel/login.html", {"error": "User does not exist."})
    return render(request, "admin_panel/login.html")


def admin_logout(request):
    logout(request)
    return redirect("admin_login")


def admin_register(request):
    if request.method == "POST":
        email = request.POST.get("email")
        username = request.POST.get("username")
        password = request.POST.get("password")

        if User.objects.filter(email=email).exists():
            return render(request, "admin_panel/register.html", {"error": "Email already registered."})
        if User.objects.filter(username=username).exists():
            return render(request, "admin_panel/register.html", {"error": "Username already taken."})

        User.objects.create_user(username=username, email=email, password=password, is_staff=True)
        return redirect("admin_login")
    return render(request, "admin_panel/register.html")


@login_required
def monitor_appointments(request):
    appointments = Appointment.objects.filter(archive=False).order_by("-appointment_datetime")
    return render(request, "admin_panel/appointments.html", {"appointments": appointments})


@login_required
@require_POST
def archive_appointment(request):
    appointment_id = request.POST.get("id")
    appointment = get_object_or_404(Appointment, pk=appointment_id)
    appointment.archive = True
    appointment.save()
    return JsonResponse({"success": True, "message": "Appointment archived."})


@login_required
def admin_profile(request):
    return render(request, "admin_panel/profile.html", {"user": request.user})


@login_required
def manage_doctors_availability(request):
    doctors = Doctor.objects.all()
    today = datetime.date.today()

    for doctor in doctors:
        try:
            availability = DoctorAvailability.objects.get(doctor=doctor, date=today)
            vacant_slots = availability.time_slots
        except DoctorAvailability.DoesNotExist:
            vacant_slots = []

        occupied_appointments = Appointment.objects.filter(
            doctor=doctor, appointment_datetime__date=today, status="Scheduled"
        )
        occupied_slots = [app.appointment_datetime.strftime("%I:%M %p") for app in occupied_appointments]

        doctor.occupied_slots = occupied_slots
        doctor.vacant_slots = vacant_slots

    return render(request, "admin_panel/manage_doctors_availability.html", {"doctors": doctors})


@login_required
@require_POST
def set_doctor_availability(request):
    doctor_id = request.POST.get("doctor_id")
    date_str = request.POST.get("date")
    time_slots_str = request.POST.get("time_slots")

    doctor = get_object_or_404(Doctor, pk=doctor_id)
    time_slots = json.loads(time_slots_str)

    DoctorAvailability.objects.update_or_create(
        doctor=doctor, date=date_str, defaults={"time_slots": time_slots}
    )
    return JsonResponse({"success": True, "message": "Availability saved."})


@login_required
def doctor_overview_patients_record(request):
    patients = Appointment.objects.filter(archive=False).order_by("patient_last_name")
    return render(request, "admin_panel/doctor_overview_patients_record.html", {"patients": patients})


@login_required
@require_POST
def archive_patient(request):
    patient = get_object_or_404(Appointment, pk=request.POST.get("id"))
    patient.archive = True
    patient.save()
    return JsonResponse({"success": True, "message": "Patient record archived."})


@login_required
def add_appointment(request):
    if request.method == "POST":
        doctor = get_object_or_404(Doctor, pk=request.POST.get("doctor_id"))
        appointment_datetime = datetime.datetime.fromisoformat(request.POST.get("appointment_datetime"))
        Appointment.objects.create(
            patient_first_name=request.POST.get("patient_first_name"),
            patient_last_name=request.POST.get("patient_last_name"),
            patient_age=request.POST.get("patient_age") or None,
            severity=request.POST.get("severity"),
            status=request.POST.get("status"),
            appointment_datetime=appointment_datetime,
            doctor=doctor
        )
        return redirect("monitor_appointments")

    doctors = Doctor.objects.all()
    return render(request, "admin_panel/add_appointment.html", {"doctors": doctors})


# --- API VIEWS (REST Framework) ---

class RegisterUserAPIView(APIView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "User registered successfully."}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginUserAPIView(APIView):
    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        try:
            user = User.objects.get(email__iexact=email)
            if user.is_staff:
                return Response({"message": "Admins cannot log in here."}, status=status.HTTP_401_UNAUTHORIZED)
            authenticated_user = authenticate(request, username=user.username, password=password)
        except User.DoesNotExist:
            authenticated_user = None

        if authenticated_user:
            return Response({"message": "Login successful.", "name": authenticated_user.username})
        return Response({"message": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)


class DoctorAvailabilityAPIView(APIView):
    def get(self, request):
        availabilities = DoctorAvailability.objects.all().order_by("date")
        serializer = DoctorAvailabilitySerializer(availabilities, many=True)
        return Response(serializer.data)


