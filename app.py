from flask import Flask, render_template, request, redirect, send_file
import sqlite3
from reportlab.pdfgen import canvas
import io

app = Flask(__name__)
ADMIN_USERNAME = "Lifecare"
ADMIN_PASSWORD = "since2026"

# Store data temporarily
patients_list = []
appointments_list = []
billing_list = []

# Medicine Prices
medicine_prices = {
    "Paracetamol": 20,
    "Dolo 650": 35,
    "Cetirizine": 15,
    "Amoxicillin": 85,

    "Aspirin": 40,
    "Atorvastatin": 120,
    "Clopidogrel": 90,

    "Gabapentin": 180,
    "Pregabalin": 220,
    "Levetiracetam": 350,

    "Calcium Tablet": 150,
    "Vitamin D3": 180,
    "Diclofenac": 70,

    "Crocin Syrup": 45,
    "Zinc Syrup": 60,
    "ORS Powder": 25,

    "Clindamycin Gel": 130,
    "Hydrocortisone Cream": 95,
    "Ketoconazole Cream": 110,

    "Nasal Spray": 120,
    "Ear Drops": 90,
    "Throat Lozenges": 30,

    "Iron Tablet": 80,
    "Folic Acid": 60,
    "Calcium Supplement": 140,

    "Eye Drops": 100,
    "Artificial Tears": 150,

    "Escitalopram": 250,
    "Sertraline": 280
}

# Doctor Fees
doctor_fees = {
    "Dr. Sharma": 800,
    "Dr. Mehta": 1000,
    "Dr. Gupta": 900,
    "Dr. Reddy": 600,
    "Dr. Singh": 700,
    "Dr. Patel": 650,
    "Dr. Khan": 500,
    "Dr. Nair": 1000,
    "Dr. Joshi": 850,
    "Dr. Das": 1100
}

# Login Page
@app.route('/', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            return render_template('dashboard.html')

        return "Invalid Username or Password"

    return render_template('login.html')


# Dashboard
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


# Doctors
@app.route('/doctors')
def doctors():
    return render_template('doctors.html')


# Medicines
@app.route('/medicines')
def medicines():
    return render_template('medicines.html')


# Patients
import sqlite3
from flask import render_template, request

@app.route('/patients', methods=['GET', 'POST'])
def patients():

    conn = sqlite3.connect("hospital.db")
    cursor = conn.cursor()

    # ✅ If form submitted → save data
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        disease = request.form['disease']

        cursor.execute("""
            INSERT INTO patients (name, age, gender, phone, disease)
            VALUES (?, ?, ?, ?, ?)
        """, (name, age, gender, phone, disease))

        conn.commit()

    # ✅ ALWAYS fetch latest data
    cursor.execute("SELECT * FROM patients")
    patients_data = cursor.fetchall()

    conn.close()

    return render_template("patients.html", patients=patients_data)

#view patients
@app.route('/view_patients')
def view_patients():

    search = request.args.get('search', '')

    conn = sqlite3.connect("hospital.db")
    cursor = conn.cursor()

    if search:
        cursor.execute(
            "SELECT * FROM patients WHERE name LIKE ?",
            ('%' + search + '%',)
        )
    else:
        cursor.execute("SELECT * FROM patients")

    patients = cursor.fetchall()

    conn.close()

    return render_template(
        "view_patients.html",
        patients=patients
    )

#Delete patient
@app.route('/delete_patient/<int:id>')
def delete_patient(id):

    conn = sqlite3.connect("hospital.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM patients WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect('/view_patients')

# Appointments
import sqlite3

@app.route('/appointments', methods=['GET', 'POST'])
def appointments():

    if request.method == 'POST':

        patient = request.form['patient']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        doctor = request.form['doctor']
        date = request.form['date']
        time = request.form['time']

        conn = sqlite3.connect("hospital.db")
        cursor = conn.cursor()

        # Check if patient already exists
        cursor.execute(
            "SELECT * FROM patients WHERE name=? AND phone=?",
            (patient, phone)
        )

        existing_patient = cursor.fetchone()

        # If patient doesn't exist, register automatically
        if not existing_patient:

            cursor.execute("""
                INSERT INTO patients
                (name, age, gender, phone, disease)
                VALUES (?, ?, ?, ?, ?)
            """, (
                patient,
                age,
                gender,
                phone,
                "Not Specified"
            ))

            conn.commit()

        conn.close()

        # Save appointment
        appointments_list.append({
            "patient": patient,
            "doctor": doctor,
            "date": date,
            "time": time
        })

    return render_template(
        'appointments.html',
        appointments=appointments_list
    )

# Billing
@app.route('/billing', methods=['GET', 'POST'])
def billing():

    conn = sqlite3.connect("hospital.db")
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM patients")
    patients = cursor.fetchall()

    print("Patients:", patients)

    conn.close()

    if request.method == 'POST':

        patient = request.form['patient']
        doctor = request.form['doctor']

        selected_medicines = request.form.getlist('medicine')

        doctor_fee = doctor_fees.get(doctor, 0)

        medicine_fee = 0
        for med in selected_medicines:
            medicine_fee += medicine_prices.get(med, 0)

        total = doctor_fee + medicine_fee

        billing_list.append({
            "patient": patient,
            "doctor": doctor,
            "medicine": ", ".join(selected_medicines),
            "doctor_fee": doctor_fee,
            "medicine_fee": medicine_fee,
            "total": total
        })

    return render_template(
        'billing.html',
        patients=patients,
        bills=billing_list,
        medicines=medicine_prices.keys()
    )

#pdf generation
@app.route('/download_bill/<patient_name>')
def download_bill(patient_name):

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.drawString(100, 800, "LifeCare Hospital")
    pdf.drawString(100, 780, f"Patient Name: {patient_name}")

    y = 740
    found = False

    for bill in billing_list:

        if bill["patient"].strip().lower() == patient_name.strip().lower():

            found = True

            pdf.drawString(100, y, f"Doctor: {bill['doctor']}")
            y -= 20

            pdf.drawString(100, y, f"Medicine: {bill['medicine']}")
            y -= 20

            pdf.drawString(100, y, f"Doctor Fee: Rs. {bill['doctor_fee']}")
            y -= 20

            pdf.drawString(100, y, f"Medicine Fee: Rs. {bill['medicine_fee']}")
            y -= 20

            pdf.drawString(100, y, f"Total Bill: Rs. {bill['total']}")
            y -= 40

    if not found:
        pdf.drawString(100, y, "No billing records found.")

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{patient_name}_bill.pdf",
        mimetype="application/pdf"
    )

#patientlogin
@app.route('/patient-login', methods=['GET', 'POST'])
def patient_login():

    if request.method == 'POST':

        name = request.form.get('name')
        phone = request.form.get('phone')

        conn = sqlite3.connect("hospital.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM patients WHERE name=? AND phone=?",
            (name, phone)
        )

        patient = cursor.fetchone()

        conn.close()

        # If patient not found, send to appointment page
        if not patient:
            return redirect('/appointments')

        patient_appointments = []

        for appointment in appointments_list:
            if appointment['patient'] == patient[1]:
                patient_appointments.append(appointment)

        patient_bills = []

        for bill in billing_list:
            if bill['patient'] == patient[1]:
                patient_bills.append(bill)

        return render_template(
            'patient_portal.html',
            patient_name=patient[1],
            patient=patient,
            appointments=patient_appointments,
            bills=patient_bills
        )

    return render_template('patient_login.html')
    
if __name__ == '__main__':
   app.run(host="0.0.0.0", port=5000, debug=True)