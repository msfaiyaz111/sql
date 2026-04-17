import pandas as pd
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

# Config
clients = [
    {"name": "MedStar Health", "region": "US-East"},
    {"name": "NHS Digital", "region": "UK"},
    {"name": "Apollo Hospitals", "region": "India"},
    {"name": "Kaiser Permanente", "region": "US-West"},
    {"name": "Sunway Medical", "region": "Malaysia"},
]

error_types = [
    "Spelling Error", "Wrong Medication Name", "Missing Diagnosis Code",
    "Incorrect Dosage", "Patient Name Mismatch", "Formatting Issue",
    "Incomplete Sentence", "Wrong Date", "None"
]

specialties = [
    "Cardiology", "Neurology", "Orthopedics", "General Medicine",
    "Pediatrics", "Oncology", "Radiology", "Emergency"
]

reviewers = [f"REV_{str(i).zfill(3)}" for i in range(1, 16)]

statuses = ["Completed", "Completed", "Completed", "Completed", "Rejected", "Pending Review"]

records = []
start_date = datetime(2024, 1, 1)

for i in range(1, 2001):
    client = random.choice(clients)
    date = start_date + timedelta(days=random.randint(0, 364))
    
    # Simulate realistic TAT based on region
    base_tat = {"US-East": 18, "UK": 22, "India": 14, "US-West": 20, "Malaysia": 25}
    tat = max(5, round(random.gauss(base_tat[client["region"]], 6), 1))
    
    error_count = random.choices([0, 1, 2, 3, 4], weights=[55, 25, 12, 5, 3])[0]
    error_type = "None" if error_count == 0 else random.choice(error_types[:-1])
    
    word_count = random.randint(150, 800)
    status = random.choice(statuses)
    if tat > 30:
        status = "SLA Breached"

    records.append({
        "transcription_id": f"TXN-{str(i).zfill(5)}",
        "client_name": client["name"],
        "region": client["region"],
        "specialty": random.choice(specialties),
        "date": date.strftime("%Y-%m-%d"),
        "month": date.strftime("%Y-%m"),
        "week": f"{date.isocalendar()[0]}-W{str(date.isocalendar()[1]).zfill(2)}",
        "turnaround_time_mins": round(tat * 60),  # convert hours to minutes
        "word_count": word_count,
        "error_count": error_count,
        "error_type": error_type,
        "reviewer_id": random.choice(reviewers),
        "status": status,
        "sla_breach": 1 if tat > 24 else 0,
        "quality_score": round(max(0, 100 - (error_count * 8) - (max(0, tat - 20) * 0.5)), 1)
    })

def main():
    df = pd.DataFrame(records)
    out_file = Path(__file__).resolve().parent / "transcription_data.csv"
    df.to_csv(out_file, index=False)
    print(f"✅ Dataset generated: {len(df)} records")
    print(df.head())
    print("\nColumn types:")
    print(df.dtypes)
    print("\nSLA Breach breakdown:")
    print(df["sla_breach"].value_counts())


if __name__ == "__main__":
    main()
