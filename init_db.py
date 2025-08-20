"""
Database initialization script for zoorkhan supplement store
This script populates the database with categories and products based on the uploaded images
"""

from app import app, db
from models import User, Category, Product
from werkzeug.security import generate_password_hash

def init_database():
    """Initialize the database with sample data"""
    with app.app_context():
        # Clear existing data
        db.drop_all()
        db.create_all()
        
        print("Creating categories...")
        
        # Create categories
        categories = [
            Category(
                name="protein",
                name_persian="پروتئین",
                description="مکمل‌های پروتئینی برای رشد عضلات و بهبود عملکرد ورزشی"
            ),
            Category(
                name="creatine",
                name_persian="کراتین",
                description="مکمل‌های کراتین برای افزایش قدرت و استقامت عضلانی"
            ),
            Category(
                name="amino_acids",
                name_persian="آمینو اسید",
                description="آمینو اسیدهای ضروری برای بازسازی و تقویت عضلات"
            ),
            Category(
                name="pre_workout",
                name_persian="پری ورک اوت",
                description="مکمل‌های قبل از تمرین برای افزایش انرژی و تمرکز"
            ),
            Category(
                name="mass_gainer",
                name_persian="مس گینر",
                description="مکمل‌های افزایش وزن و حجم عضلانی"
            ),
            Category(
                name="nitric_oxide",
                name_persian="نیتریک اکساید",
                description="مکمل‌های نیتریک اکساید برای بهبود جریان خون و پمپ عضلانی"
            )
        ]
        
        for category in categories:
            db.session.add(category)
        
        db.session.commit()
        print(f"Created {len(categories)} categories")
        
        print("Creating products...")
        
        # Create products based on uploaded images
        products = [
            # USN Creatine Transport
            Product(
                name="Creatine Transport",
                name_persian="کراتین ترانسپورت USN",
                description="Advanced delivery system for creatine absorption with enhanced muscle performance",
                description_persian="سیستم پیشرفته انتقال کراتین برای بهبود جذب و افزایش عملکرد عضلانی. حاوی ۷ گرم کراتین در هر سرو با فرمول پیشرفته نیتروکور.",
                price=850000,
                image_filename="usn_creatine_transport.jpg",
                brand="USN",
                weight="500g",
                servings="30 سرو",
                flavor="بی طعم",
                stock_quantity=25,
                category_id=2  # creatine
            ),
            
            # AllMax Citrulline Malate
            Product(
                name="Citrulline Malate 2:1",
                name_persian="سیترولین مالات آل مکس",
                description="Promotes nitric oxide production, supports vascular blood flow and reduces muscle fatigue",
                description_persian="تولید نیتریک اکساید را تقویت کرده، جریان خون عروقی را بهبود می‌بخشد و خستگی عضلانی را کاهش می‌دهد. فرمول ۲:۱ با کیفیت بالا.",
                price=1200000,
                image_filename="allmax_citrulline_malate.jpg",
                brand="AllMax",
                weight="300g",
                servings="100 سرو",
                flavor="بی طعم",
                stock_quantity=15,
                category_id=6  # nitric oxide
            ),
            
            # Kevin Levrone Gold Beef Amino
            Product(
                name="Gold Beef Amino",
                name_persian="گلد بیف آمینو کوین لورون",
                description="High potency amino acid blend from hydrolyzed beef protein for muscle growth & recovery",
                description_persian="ترکیب آمینو اسیدهای قوی از پروتئین گوشت گاو هیدرولیز شده برای رشد و بازسازی عضلات. ۳۰۰ تبلت با ۲ گرم پروتئین در هر سرو.",
                price=950000,
                image_filename="kevin_levrone_gold_beef_amino.jpg",
                brand="Kevin Levrone",
                weight="300 تبلت",
                servings="150 سرو",
                flavor="بی طعم",
                stock_quantity=18,
                category_id=3  # amino acids
            ),
            
            # Applied Nutrition Pump 3G
            Product(
                name="Pump 3G Pre-Workout",
                name_persian="پامپ ۳G اپلاید نوتریشن",
                description="Next generation pre-workout with 250mg caffeine, 5g creatine, 3g AAKG, 3g beta-alanine",
                description_persian="پری ورک اوت نسل جدید با ۲۵۰ میلی‌گرم کافئین، ۵ گرم کراتین، ۳ گرم AAKG و ۳ گرم بتا آلانین. ۵۰ سرو انرژی و تمرکز بالا.",
                price=1350000,
                image_filename="applied_nutrition_pump_3g.jpg",
                brand="Applied Nutrition",
                weight="375g",
                servings="50 سرو",
                flavor="آبی یخ",
                stock_quantity=22,
                category_id=4  # pre workout
            ),
            
            # USN Hardcore Whey gH
            Product(
                name="Hardcore Whey gH",
                name_persian="هاردکور وی جی‌اچ USN",
                description="All-in-one high protein complex with 53g protein per serving, chocolate wafer flavor",
                description_persian="کمپلکس پروتئین چند منظوره با ۵۳ گرم پروتئین در هر سرو. طعم ویفر شکلاتی و فرمول پیشرفته برای رشد عضلات.",
                price=2200000,
                image_filename="usn_hardcore_whey_gh.jpg",
                brand="USN",
                weight="1.8kg",
                servings="60 سرو",
                flavor="ویفر شکلاتی",
                stock_quantity=12,
                category_id=1  # protein
            ),
            
            # MuscleTech Mass Tech Elite
            Product(
                name="Mass Tech Elite",
                name_persian="مس تک الیت ماسل تک",
                description="Scientifically superior musclebuilding mass gainer with 80g protein, 1010 calories, 10g creatine",
                description_persian="مس گینر پیشرفته علمی برای رشد عضلات با ۸۰ گرم پروتئین، ۱۰۱۰ کالری و ۱۰ گرم کراتین. طعم کوکیز و کرم.",
                price=3200000,
                image_filename="muscletech_mass_tech_elite.jpg",
                brand="MuscleTech",
                weight="2.72kg",
                servings="16 سرو",
                flavor="کوکیز و کرم",
                stock_quantity=8,
                category_id=5  # mass gainer
            ),
            
            # Rule1 Mass Gainer
            Product(
                name="Mass Gainer",
                name_persian="مس گینر رول وان",
                description="High-calorie weight gainer with 5:1 carbohydrate to protein formula, chocolate fudge flavor",
                description_persian="مس گینر پرکالری با فرمول ۵:۱ کربوهیدرات به پروتئین. ۱۲۲۰+ کالری و ۲۵۰+ گرم کربوهیدرات در هر سرو. طعم فاج شکلاتی.",
                price=2800000,
                image_filename="rule1_mass_gainer.jpg",
                brand="Rule1",
                weight="5.4kg",
                servings="16 سرو",
                flavor="فاج شکلاتی",
                stock_quantity=10,
                category_id=5  # mass gainer
            ),
            
            # MuscleTech Platinum Creatine
            Product(
                name="Platinum 100% Creatine",
                name_persian="پلاتینیوم کراتین ماسل تک",
                description="Scientifically researched micronized creatine monohydrate, ultra-pure formula",
                description_persian="کراتین مونوهیدرات میکرونیزه شده با تحقیقات علمی. فرمول فوق خالص برای افزایش قدرت، اندازه و عملکرد عضلانی.",
                price=750000,
                image_filename="muscletech_platinum_creatine.jpg",
                brand="MuscleTech",
                weight="400g",
                servings="80 سرو",
                flavor="بی طعم",
                stock_quantity=30,
                category_id=2  # creatine
            )
        ]
        
        for product in products:
            db.session.add(product)
        
        db.session.commit()
        print(f"Created {len(products)} products")
        
        print("Creating admin user...")
        
        # Create admin user
        admin_user = User(
            username="admin",
            email="admin@zoorkhan.com",
            first_name="مدیر",
            last_name="زورخان",
            phone="09123456789",
            address="تهران، ایران",
            is_admin=True
        )
        admin_user.set_password("admin123")
        db.session.add(admin_user)
        
        # Create sample customer user
        customer_user = User(
            username="customer",
            email="customer@example.com",
            first_name="علی",
            last_name="احمدی",
            phone="09987654321",
            address="تهران، خیابان ولیعصر، پلاک ۱۲۳"
        )
        customer_user.set_password("customer123")
        db.session.add(customer_user)
        
        db.session.commit()
        print("Created admin and customer users")
        
        print("\n" + "="*50)
        print("Database initialization completed successfully!")
        print("="*50)
        print("Admin credentials:")
        print("Username: admin")
        print("Password: admin123")
        print("\nCustomer credentials:")
        print("Username: customer") 
        print("Password: customer123")
        print("="*50)

if __name__ == "__main__":
    init_database()
