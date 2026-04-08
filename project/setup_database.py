import sqlite3
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()
conn = sqlite3.connect("clinic.db")
cursor = conn.cursor()

cursor.executescript("""
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS doctor;
DROP TABLE IF EXISTS appointment;
DROP TABLE IF EXISTS treatment;
DROP TABLE IF EXISTS invoice;

CREATE TABLE patients(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT,
            last_name TEXT,
            email TEXT,
            phone TEXT,
            date_of_birth DATE,
            gender TEXT,
            city TEXT,
            registered_date DATE
        );

CREATE TABLE doctor(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            specialization TEXT,
            department TEXT,
            phone TEXT
        );

CREATE TABLE appointment(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            doctor_id INTEGER,
            appointment_date DATETIME,
            status TEXT,
            notes TEXT
        );

CREATE TABLE treatment(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER,
            treatment_name TEXT,
            cost REAL,
            duration_minutes INTEGER
        );
    
CREATE TABLE invoice(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            invoice_date DATE,
            total_amount REAL,
            paid_amount REAL,
            status TEXT
        );
""")

# inserting doctors...
specializations = ["Dermatology", "Cardiology", "Orthopedics","General","Pediatrics"]
for _ in range(15):
    cursor.execute(
        "INSERT INTO doctor (name, specialization, department, phone) VALUES (?, ?, ?, ?)",
        (fake.name(), random.choice(specializations), "Dept", fake.phone_number()),
    )

# inserting patients...
cities=["Pune","Mumbai","Delhi","Nagpur","Nashik"]
for _ in range(200):
    cursor.execute(
        "INSERT INTO patients (first_name, last_name, email, phone, date_of_birth, gender, city, registered_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            fake.first_name(),
            fake.last_name(),
            fake.email(),
            fake.phone_number(),
            fake.date_of_birth(),
            random.choice(["M", "F"]),
            random.choice(cities),
            fake.date_this_year(),
        ),
    )
    
# inserting appointments...
for _ in range(500):
    cursor.execute(
        "INSERT INTO appointment (patient_id, doctor_id, appointment_date, status, notes) VALUES (?, ?, ?, ?, ?)",
        (
            random.randint(1, 200),
            random.randint(1, 15),
            fake.date_time_this_year(),
            random.choice(["Scheduled", "Completed", "Cancelled", "No-Show"]),
            fake.text() if random.random() > 0.3 else None,
        ),
    )

# inserting treatments...
for appt_id in range(1, 351):
    cursor.execute(
        "INSERT INTO treatment (appointment_id, treatment_name, cost, duration_minutes) VALUES (?, ?, ?, ?)",
        (
            random.randint(1, 500),
            random.choice(["Consultation", "X-ray", "Blood Test", "Ultrasound", "Surgery", "Checkup", "Therapy"]),
            round(random.uniform(50, 5000), 2),
            random.choice([15, 30, 45, 60, 90, 120]),
        ),
    )

# inserting invoices...
for patient_id in range(1, 301):
    cursor.execute(
        "INSERT INTO invoice (patient_id, invoice_date, total_amount, paid_amount, status) VALUES (?, ?, ?, ?, ?)",
        (
            patient_id,
            fake.date_this_year(),
            round(random.uniform(500, 15000), 2),
            round(random.uniform(0, 15000), 2),
            random.choice(["Paid", "Pending", "Overdue"]),
        ),
    )
    
conn.commit()

# Print summary statistics
counts = {
    'doctors': cursor.execute("SELECT COUNT(*) FROM doctor").fetchone()[0],
    'patients': cursor.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
    'appointments': cursor.execute("SELECT COUNT(*) FROM appointment").fetchone()[0],
    'treatments': cursor.execute("SELECT COUNT(*) FROM treatment").fetchone()[0],
    'invoices': cursor.execute("SELECT COUNT(*) FROM invoice").fetchone()[0],
}
conn.close()

print("✓ Database created successfully!")
print(f"  Created {counts['doctors']} doctors")
print(f"  Created {counts['patients']} patients")
print(f"  Created {counts['appointments']} appointments")
print(f"  Created {counts['treatments']} treatments")
print(f"  Created {counts['invoices']} invoices")