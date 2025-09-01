from faker import Faker
import random

fake = Faker()

CATEGORIES = ["IT","SaaS","Finance","Education","Healthcare","Retail"]
CITIES = ["Mumbai","Pune","Bengaluru","Delhi","Hyderabad","Chennai","Jaipur"]

def fetch_facebook_leads(n=25):
    leads = []
    for _ in range(n):
        leads.append({
            "name": fake.name(),
            "email": fake.email(),
            "phone": fake.msisdn(),
            "location": random.choice(CITIES),
            "category": random.choice(CATEGORIES),
            "experience_years": random.randint(0,12),
            "budget": random.choice([10000,25000,50000,75000,100000,200000]),
            "source": "facebook"
        })
    return leads
