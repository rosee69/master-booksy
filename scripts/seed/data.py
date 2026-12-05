from datetime import time

from master_booksy.domain.enums.service_category import ServiceCategory

STUDIO_NAME = "ARUN — Professional Beauty Studio"
STUDIO_TIMEZONE = "Asia/Bangkok"
SEED_PASSWORD = "ArunStudio!"


# MASTERS

MASTERS = [
    {
        "display_name": "Bank Artit",
        "email": "bank.artit@gmail.com",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "bio": "Skincare specialist focused on premium facial "
        "treatments and personalized skincare rituals.",
    },
    {
        "display_name": "Copter Nuntapong",
        "email": "copter.nuntapong@gmail.com",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "bio": "Skincare specialist specializing in hydration and advanced facial treatments.",
    },
    {
        "display_name": "Atthaphan Phunsawat",
        "email": "khunatp@gmail.com",
        "category": ServiceCategory.NAIL_STUDIO,
        "bio": "Nail artist specializing in precision manicures and sophisticated nail designs.",
    },
    {
        "display_name": "Ohm Natthapoom",
        "email": "ohm.natthapoom@gmail.com",
        "category": ServiceCategory.NAIL_STUDIO,
        "bio": "Professional nail technician focused on premium nail care and creative designs.",
    },
    {
        "display_name": "Jaosua Sarin",
        "email": "jaosua.sarin@gmail.com",
        "category": ServiceCategory.HAIR_ATELIER,
        "bio": "Hairstylist specializing in modern haircuts and professional styling.",
    },
    {
        "display_name": "Tan Buranrat",
        "email": "tan.buranrat@gmail.com",
        "category": ServiceCategory.HAIR_ATELIER,
        "bio": "Hair color specialist focused on balayage, highlights and premium hair treatments.",
    },
    {
        "display_name": "Daou Pittaya",
        "email": "daou.pittaya@gmail.com",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "bio": "Makeup artist specializing in editorial and sophisticated evening looks.",
    },
    {
        "display_name": "Khaotung Thanawat",
        "email": "khaotung.thanawat@gmail.com",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "bio": "Professional makeup artist creating refined "
        "looks for special occasions and photoshoots.",
    },
]


# CLIENTS

CLIENTS = [
    {
        "full_name": "Victoria Rose",
        "email": "roseevee@gmail.com",
        "phone": "+66812345601",
    },
    {
        "full_name": "Liam Carter",
        "email": "liam.carter@gmail.com",
        "phone": "+66856789015",
    },
    {
        "full_name": "Emma Richardson",
        "email": "emma.richardson@gmail.com",
        "phone": "+66878901237",
    },
    {
        "full_name": "Lucas Martin",
        "email": "lucas.martin@gmail.com",
        "phone": "+66891487568",
    },
    {
        "full_name": "Ava Thompson",
        "email": "ava.thompson@gmail.com",
        "phone": "+66867890126",
    },
    {
        "full_name": "Ethan Parker",
        "email": "ethan.parker@gmail.com",
        "phone": "+66921399560",
    },
    {
        "full_name": "Isabella Garcia",
        "email": "isabella.garcia@gmail.com",
        "phone": "+66911345671",
    },
    {
        "full_name": "Krit Phongsawat",
        "email": "krit.phongsawat@gmail.com",
        "phone": "+66890523429",
    },
    {
        "full_name": "Oliver James",
        "email": "oliver.james@gmail.com",
        "phone": "+447100900111",
    },
    {
        "full_name": "Chloe Anderson",
        "email": "chloe.anderson@gmail.com",
        "phone": "+61491570133",
    },
    {
        "full_name": "Matteo Rossi",
        "email": "matteo.rossi@gmail.com",
        "phone": "+390611435678",
    },
]


# SERVICES — PRICES IN USD

SERVICES = [
    # NAIL STUDIO
    {
        "name": "Classic Manicure",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Classic nail care with shaping, cuticle treatment and a polished finish.",
        "duration_minutes": 45,
        "price": 50,
    },
    {
        "name": "Gel Polish Manicure",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Professional manicure finished with long-lasting gel polish.",
        "duration_minutes": 75,
        "price": 75,
    },
    {
        "name": "Hard Gel Nail Extensions",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Premium nail extensions using hard gel for added length and strength.",
        "duration_minutes": 120,
        "price": 140,
    },
    {
        "name": "Acrylic Nail Extensions",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Durable acrylic nail extensions with custom shaping and finishing.",
        "duration_minutes": 120,
        "price": 130,
    },
    {
        "name": "Nail Art",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Custom decorative nail design with creative details and artistic accents.",
        "duration_minutes": 30,
        "price": 40,
    },
    {
        "name": "Classic Pedicure",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Complete foot and nail care with shaping and a clean finish.",
        "duration_minutes": 60,
        "price": 65,
    },
    {
        "name": "Gel Polish Pedicure",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Professional pedicure finished with long-lasting gel polish.",
        "duration_minutes": 90,
        "price": 90,
    },
    {
        "name": "Spa Pedicure",
        "category": ServiceCategory.NAIL_STUDIO,
        "description": "Relaxing foot treatment with exfoliation, "
        "hydration and detailed nail care.",
        "duration_minutes": 90,
        "price": 110,
    },
    # HAIR ATELIER
    {
        "name": "Women's Haircut & Blowout",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Personalized haircut followed by professional blow-dry styling.",
        "duration_minutes": 90,
        "price": 120,
    },
    {
        "name": "Men's Haircut",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Precision haircut tailored to individual style and preferences.",
        "duration_minutes": 60,
        "price": 75,
    },
    {
        "name": "Blowout",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Professional hair wash and blow-dry with a polished finish.",
        "duration_minutes": 60,
        "price": 65,
    },
    {
        "name": "Full Hair Color",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Full-head professional coloring for a refreshed and even result.",
        "duration_minutes": 150,
        "price": 220,
    },
    {
        "name": "Root Touch-Up",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Root color refresh for a seamless and consistent hair color.",
        "duration_minutes": 90,
        "price": 130,
    },
    {
        "name": "Balayage",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Hand-painted coloring technique creating soft, natural-looking dimension.",
        "duration_minutes": 240,
        "price": 400,
    },
    {
        "name": "Foil Highlights",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Customized foil highlights for brightness, depth and dimension.",
        "duration_minutes": 210,
        "price": 350,
    },
    {
        "name": "Hair Glossing / Toner",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Glossing treatment to refine tone and enhance hair shine.",
        "duration_minutes": 60,
        "price": 120,
    },
    {
        "name": "Keratin Smoothing Treatment",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Professional smoothing treatment for softer and more manageable hair.",
        "duration_minutes": 180,
        "price": 300,
    },
    {
        "name": "Deep Conditioning Treatment",
        "category": ServiceCategory.HAIR_ATELIER,
        "description": "Intensive conditioning treatment to improve softness and hydration.",
        "duration_minutes": 60,
        "price": 100,
    },
    # MAKEUP STUDIO
    {
        "name": "Day Makeup",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "description": "Natural and refined makeup for daytime occasions.",
        "duration_minutes": 60,
        "price": 100,
    },
    {
        "name": "Evening Makeup",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "description": "Elegant evening makeup for special events and celebrations.",
        "duration_minutes": 90,
        "price": 160,
    },
    {
        "name": "Bridal Makeup",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "description": "Personalized bridal makeup designed for a special wedding day.",
        "duration_minutes": 120,
        "price": 300,
    },
    {
        "name": "Editorial Makeup",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "description": "Creative fashion-inspired makeup "
        "for editorial and professional photoshoots.",
        "duration_minutes": 120,
        "price": 250,
    },
    {
        "name": "Makeup Trial",
        "category": ServiceCategory.MAKEUP_STUDIO,
        "description": "A preliminary makeup session to plan and test a desired look.",
        "duration_minutes": 90,
        "price": 180,
    },
    # SKIN CARE STUDIO
    {
        "name": "Deep Cleansing Facial",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "description": "Deep facial cleansing treatment focused on removing impurities.",
        "duration_minutes": 90,
        "price": 180,
    },
    {
        "name": "Hydrating Facial",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "description": "Hydration-focused facial treatment for refreshed and nourished skin.",
        "duration_minutes": 75,
        "price": 170,
    },
    {
        "name": "Chemical Peel",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "description": "Professional exfoliating treatment designed to improve skin texture.",
        "duration_minutes": 60,
        "price": 220,
    },
    {
        "name": "Microdermabrasion Facial",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "description": "Exfoliating facial treatment to refine the appearance of skin.",
        "duration_minutes": 60,
        "price": 200,
    },
    {
        "name": "Anti-Aging Facial",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "description": "Rejuvenating facial treatment focused on skin care and hydration.",
        "duration_minutes": 90,
        "price": 250,
    },
    {
        "name": "Facial Massage",
        "category": ServiceCategory.SKIN_CARE_STUDIO,
        "description": "Relaxing facial massage to complement a personalized skincare routine.",
        "duration_minutes": 45,
        "price": 100,
    },
]

SCHEDULES = [
    # Bank Artit
    {
        "master_email": "bank.artit@gmail.com",
        "weekday": 1,
        "opens_at": time(9, 0),
        "closes_at": time(17, 0),
    },
    {
        "master_email": "bank.artit@gmail.com",
        "weekday": 2,
        "opens_at": time(10, 0),
        "closes_at": time(12, 0),
    },
    {
        "master_email": "bank.artit@gmail.com",
        "weekday": 4,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "bank.artit@gmail.com",
        "weekday": 5,
        "opens_at": time(9, 0),
        "closes_at": time(17, 0),
    },
    {
        "master_email": "bank.artit@gmail.com",
        "weekday": 6,
        "opens_at": time(9, 0),
        "closes_at": time(16, 0),
    },
    # Copter Nuntapong
    {
        "master_email": "copter.nuntapong@gmail.com",
        "weekday": 0,
        "opens_at": time(12, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "copter.nuntapong@gmail.com",
        "weekday": 2,
        "opens_at": time(12, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "copter.nuntapong@gmail.com",
        "weekday": 3,
        "opens_at": time(12, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "copter.nuntapong@gmail.com",
        "weekday": 5,
        "opens_at": time(11, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "copter.nuntapong@gmail.com",
        "weekday": 6,
        "opens_at": time(12, 0),
        "closes_at": time(20, 0),
    },
    # Atthaphan Phunsawat
    {
        "master_email": "khunatp@gmail.com",
        "weekday": 0,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khunatp@gmail.com",
        "weekday": 1,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khunatp@gmail.com",
        "weekday": 3,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khunatp@gmail.com",
        "weekday": 4,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khunatp@gmail.com",
        "weekday": 6,
        "opens_at": time(10, 0),
        "closes_at": time(17, 0),
    },
    # Ohm Natthapoom
    {
        "master_email": "ohm.natthapoom@gmail.com",
        "weekday": 0,
        "opens_at": time(14, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "ohm.natthapoom@gmail.com",
        "weekday": 1,
        "opens_at": time(14, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "ohm.natthapoom@gmail.com",
        "weekday": 2,
        "opens_at": time(14, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "ohm.natthapoom@gmail.com",
        "weekday": 4,
        "opens_at": time(14, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "ohm.natthapoom@gmail.com",
        "weekday": 5,
        "opens_at": time(13, 0),
        "closes_at": time(20, 0),
    },
    # Jaosua Sarin
    {
        "master_email": "jaosua.sarin@gmail.com",
        "weekday": 0,
        "opens_at": time(9, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "jaosua.sarin@gmail.com",
        "weekday": 2,
        "opens_at": time(9, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "jaosua.sarin@gmail.com",
        "weekday": 3,
        "opens_at": time(9, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "jaosua.sarin@gmail.com",
        "weekday": 4,
        "opens_at": time(9, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "jaosua.sarin@gmail.com",
        "weekday": 6,
        "opens_at": time(9, 0),
        "closes_at": time(19, 0),
    },
    # Tan Buranrat
    {
        "master_email": "tan.buranrat@gmail.com",
        "weekday": 1,
        "opens_at": time(11, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "tan.buranrat@gmail.com",
        "weekday": 2,
        "opens_at": time(11, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "tan.buranrat@gmail.com",
        "weekday": 3,
        "opens_at": time(11, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "tan.buranrat@gmail.com",
        "weekday": 5,
        "opens_at": time(11, 0),
        "closes_at": time(20, 0),
    },
    {
        "master_email": "tan.buranrat@gmail.com",
        "weekday": 6,
        "opens_at": time(11, 0),
        "closes_at": time(19, 0),
    },
    # Daou Pittaya
    {
        "master_email": "daou.pittaya@gmail.com",
        "weekday": 0,
        "opens_at": time(13, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "daou.pittaya@gmail.com",
        "weekday": 1,
        "opens_at": time(13, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "daou.pittaya@gmail.com",
        "weekday": 3,
        "opens_at": time(13, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "daou.pittaya@gmail.com",
        "weekday": 4,
        "opens_at": time(13, 0),
        "closes_at": time(19, 0),
    },
    {
        "master_email": "daou.pittaya@gmail.com",
        "weekday": 5,
        "opens_at": time(12, 0),
        "closes_at": time(19, 0),
    },
    # Khaotung Thanawat
    {
        "master_email": "khaotung.thanawat@gmail.com",
        "weekday": 0,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khaotung.thanawat@gmail.com",
        "weekday": 2,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khaotung.thanawat@gmail.com",
        "weekday": 4,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khaotung.thanawat@gmail.com",
        "weekday": 5,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
    {
        "master_email": "khaotung.thanawat@gmail.com",
        "weekday": 6,
        "opens_at": time(10, 0),
        "closes_at": time(18, 0),
    },
]
